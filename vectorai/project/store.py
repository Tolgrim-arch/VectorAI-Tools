"""Versioned, reproducible vector project store with atomic transactions, scope isolation, undo/redo, and diffs."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from vectorai.model.constraints import solve_constraints
from vectorai.model.nodes import GroupNode, VectorNode
from vectorai.model.scene import Scene
from vectorai.recipe.runner import run_recipe
from vectorai.recipe.schema import RECIPE_SCHEMA_VERSION

PROJECT_SCHEMA_VERSION = 1


def _node_flat_dict(node: VectorNode) -> dict[str, Any]:
    """Serialize a node's own properties (without recursing into children) for accurate node-level diffing."""
    data = node.to_dict()
    if isinstance(node, GroupNode):
        data["children_ids"] = [c.id for c in node.children]
        data.pop("children", None)
    return data


def diff_scenes(scene_a: Scene, scene_b: Scene) -> dict[str, Any]:
    """Compute a deterministic, semantic diff between two Scene versions."""
    nodes_a = {n.id: n for n in scene_a.iter_nodes()}
    nodes_b = {n.id: n for n in scene_b.iter_nodes()}

    added = sorted(set(nodes_b) - set(nodes_a))
    removed = sorted(set(nodes_a) - set(nodes_b))
    modified: list[dict[str, Any]] = []

    for nid in sorted(set(nodes_a) & set(nodes_b)):
        da = _node_flat_dict(nodes_a[nid])
        db = _node_flat_dict(nodes_b[nid])
        if da != db:
            changed_fields = sorted(
                k for k in (set(da) | set(db)) if da.get(k) != db.get(k)
            )
            wb_a = scene_a.world_bbox(nid)
            wb_b = scene_b.world_bbox(nid)
            modified.append(
                {
                    "id": nid,
                    "name": nodes_b[nid].name,
                    "kind": nodes_b[nid].kind,
                    "changed_fields": changed_fields,
                    "bbox_before": wb_a.to_dict() if wb_a is not None else None,
                    "bbox_after": wb_b.to_dict() if wb_b is not None else None,
                }
            )

    canvas_changes: dict[str, Any] = {}
    for attr in ("width", "height", "view_box", "background", "title", "description"):
        va = getattr(scene_a, attr)
        vb = getattr(scene_b, attr)
        if va != vb:
            canvas_changes[attr] = {"before": va, "after": vb}

    palette_changes: dict[str, Any] = {}
    for key in sorted(set(scene_a.palette) | set(scene_b.palette)):
        if scene_a.palette.get(key) != scene_b.palette.get(key):
            palette_changes[key] = {"before": scene_a.palette.get(key), "after": scene_b.palette.get(key)}

    defs_a = {d.id: d.to_dict() for d in scene_a.defs}
    defs_b = {d.id: d.to_dict() for d in scene_b.defs}
    defs_added = sorted(set(defs_b) - set(defs_a))
    defs_removed = sorted(set(defs_a) - set(defs_b))
    defs_modified = sorted(k for k in (set(defs_a) & set(defs_b)) if defs_a[k] != defs_b[k])

    return {
        "schema_version": 1,
        "hash_before": scene_a.content_hash(),
        "hash_after": scene_b.content_hash(),
        "identical": scene_a.content_hash() == scene_b.content_hash(),
        "canvas_changes": canvas_changes,
        "palette_changes": palette_changes,
        "defs": {"added": defs_added, "removed": defs_removed, "modified": defs_modified},
        "nodes": {
            "added": added,
            "removed": removed,
            "modified": modified,
        },
        "summary": {
            "added": len(added),
            "removed": len(removed),
            "modified": len(modified),
        },
    }


@dataclass(slots=True)
class Revision:
    """Immutable revision entry in a Project's modification history."""

    rev: int
    label: str
    scene_hash: str
    ops: list[dict[str, Any]]
    snapshot: dict[str, Any]
    scope: str | None = None
    changed_summary: dict[str, int] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        out: dict[str, Any] = {
            "rev": self.rev,
            "label": self.label,
            "scene_hash": self.scene_hash,
            "ops": list(self.ops),
            "changed_summary": dict(self.changed_summary),
            "snapshot": self.snapshot,
        }
        if self.scope is not None:
            out["scope"] = self.scope
        return out

    def summary(self) -> dict[str, Any]:
        return {
            "rev": self.rev,
            "label": self.label,
            "scene_hash": self.scene_hash,
            "op_count": len(self.ops),
            "scope": self.scope,
            "changed_summary": dict(self.changed_summary),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Revision:
        return cls(
            rev=int(data["rev"]),
            label=str(data.get("label", "")),
            scene_hash=str(data["scene_hash"]),
            ops=list(data.get("ops", [])),
            snapshot=dict(data["snapshot"]),
            scope=data.get("scope"),
            changed_summary=dict(data.get("changed_summary", {})),
        )


@dataclass(slots=True)
class Project:
    """Versioned, editable vector project with atomic transactions, scope guards, undo/redo, and diffs."""

    name: str
    scene: Scene
    history: list[Revision] = field(default_factory=list)
    cursor: int = 0
    metadata: dict[str, Any] = field(default_factory=dict)
    project_schema_version: int = PROJECT_SCHEMA_VERSION

    @classmethod
    def create(
        cls,
        name: str = "Untitled",
        *,
        width: float = 512.0,
        height: float = 512.0,
        background: str | None = None,
    ) -> Project:
        scene = Scene(width=width, height=height, background=background)
        scene.ensure_layer("main", name="Main")
        return cls.from_scene(scene, name=name)

    @classmethod
    def from_scene(cls, scene: Scene, *, name: str = "Untitled", label: str = "Initial scene") -> Project:
        snap = scene.to_dict()
        rev0 = Revision(
            rev=0,
            label=label,
            scene_hash=scene.content_hash(),
            ops=[],
            snapshot=snap,
            changed_summary={"added": len(scene.all_ids()), "removed": 0, "modified": 0},
        )
        return cls(name=name, scene=Scene.from_dict(snap), history=[rev0], cursor=0)

    @property
    def current_rev(self) -> int:
        return self.history[self.cursor].rev

    def get_revision_scene(self, rev: int) -> Scene:
        for item in self.history:
            if item.rev == rev:
                return Scene.from_dict(item.snapshot)
        raise ValueError(f"Revision {rev} not found in project history")

    def apply_transaction(
        self,
        ops: list[dict[str, Any]] | dict[str, Any],
        *,
        label: str = "Edit",
        scope: str | None = None,
        solve: bool = True,
        base_dir: Path | None = None,
    ) -> dict[str, Any]:
        """Atomically execute ops on a cloned scene; rolls back on error or scope violation."""
        if isinstance(ops, list):
            recipe: dict[str, Any] = {"schema_version": RECIPE_SCHEMA_VERSION, "ops": ops}
            op_list = ops
        elif isinstance(ops, dict):
            recipe = ops
            op_list = list(ops.get("ops", []))
        else:
            raise ValueError(f"Transaction payload must be a list of ops or recipe dict, got {type(ops).__name__}")

        before_scene = Scene.from_dict(self.scene.to_dict())
        candidate = Scene.from_dict(self.scene.to_dict())

        allowed_before: set[str] | None = None
        if scope is not None:
            if before_scene.find_node(scope) is None:
                raise ValueError(f"Transaction scope node {scope!r} not found")
            allowed_before = before_scene.subtree_ids(scope)

        # Execute atomically on candidate; any exception leaves self.scene untouched
        res = run_recipe(recipe, base_dir=base_dir, initial_scene=candidate)
        if solve and candidate.constraints:
            solve_constraints(candidate)

        diff = diff_scenes(before_scene, candidate)

        # Enforce strict scope isolation if requested
        if scope is not None and allowed_before is not None:
            allowed_after = candidate.subtree_ids(scope) if candidate.find_node(scope) is not None else set()
            allowed_all = allowed_before | allowed_after
            unauthorized: list[str] = []
            for nid in diff["nodes"]["added"]:
                if nid not in allowed_all:
                    unauthorized.append(nid)
            for nid in diff["nodes"]["removed"]:
                if nid not in allowed_all:
                    unauthorized.append(nid)
            for mod in diff["nodes"]["modified"]:
                if mod["id"] not in allowed_all:
                    # Allow parent container ONLY if its sole change is children_ids from removing/adding scope itself
                    if not (mod["changed_fields"] == ["children_ids"] and scope in (diff["nodes"]["removed"] + diff["nodes"]["added"])):
                        unauthorized.append(mod["id"])
            if unauthorized:
                raise ValueError(
                    f"Scope isolation violated (scope={scope!r}): unauthorized change(s) to {sorted(set(unauthorized))}; transaction rolled back."
                )

        # Commit revision (truncate redo branch if cursor is not at tip)
        if self.cursor < len(self.history) - 1:
            self.history = self.history[: self.cursor + 1]
        next_rev = self.history[-1].rev + 1 if self.history else 0
        new_revision = Revision(
            rev=next_rev,
            label=label,
            scene_hash=candidate.content_hash(),
            ops=op_list,
            snapshot=candidate.to_dict(),
            scope=scope,
            changed_summary=diff["summary"],
        )
        self.history.append(new_revision)
        self.cursor = len(self.history) - 1
        self.scene = candidate

        return {
            "rev": next_rev,
            "label": label,
            "scope": scope,
            "ops_executed": res.ops_executed,
            "warnings": res.warnings,
            "scene_hash": candidate.content_hash(),
            "diff": diff,
        }

    def undo(self, steps: int = 1) -> dict[str, Any]:
        if steps < 1:
            raise ValueError("undo steps must be >= 1")
        if self.cursor == 0:
            raise ValueError("Already at initial revision; nothing to undo")
        self.cursor = max(0, self.cursor - steps)
        rev = self.history[self.cursor]
        self.scene = Scene.from_dict(rev.snapshot)
        return {"rev": rev.rev, "label": rev.label, "scene_hash": rev.scene_hash, "cursor": self.cursor}

    def redo(self, steps: int = 1) -> dict[str, Any]:
        if steps < 1:
            raise ValueError("redo steps must be >= 1")
        if self.cursor >= len(self.history) - 1:
            raise ValueError("Already at latest revision; nothing to redo")
        self.cursor = min(len(self.history) - 1, self.cursor + steps)
        rev = self.history[self.cursor]
        self.scene = Scene.from_dict(rev.snapshot)
        return {"rev": rev.rev, "label": rev.label, "scene_hash": rev.scene_hash, "cursor": self.cursor}

    def diff(self, from_rev: int | None = None, to_rev: int | None = None) -> dict[str, Any]:
        if to_rev is None:
            to_rev = self.current_rev
        if from_rev is None:
            from_idx = max(0, self.cursor - 1)
            from_rev = self.history[from_idx].rev
        scene_a = self.get_revision_scene(from_rev)
        scene_b = self.get_revision_scene(to_rev)
        report = diff_scenes(scene_a, scene_b)
        report["from_rev"] = from_rev
        report["to_rev"] = to_rev
        return report

    def history_summary(self) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        for idx, rev in enumerate(self.history):
            entry = rev.summary()
            entry["active"] = idx == self.cursor
            out.append(entry)
        return out

    def to_dict(self) -> dict[str, Any]:
        return {
            "project_schema_version": self.project_schema_version,
            "name": self.name,
            "cursor": self.cursor,
            "scene": self.scene.to_dict(),
            "history": [r.to_dict() for r in self.history],
            "metadata": dict(self.metadata),
        }

    def save(self, path: str | Path) -> Path:
        out = Path(path)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(self.to_dict(), indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
        return out

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Project:
        ver = int(data.get("project_schema_version", PROJECT_SCHEMA_VERSION))
        if ver != PROJECT_SCHEMA_VERSION:
            raise ValueError(f"Unsupported project_schema_version {ver}; expected {PROJECT_SCHEMA_VERSION}")
        history = [Revision.from_dict(r) for r in data.get("history", [])]
        cursor = int(data.get("cursor", max(0, len(history) - 1)))
        scene = Scene.from_dict(data["scene"])
        return cls(
            name=str(data.get("name", "Untitled")),
            scene=scene,
            history=history,
            cursor=cursor,
            metadata=dict(data.get("metadata", {})),
            project_schema_version=ver,
        )

    @classmethod
    def load(cls, path: str | Path) -> Project:
        resolved = Path(path).resolve()
        if not resolved.exists():
            raise FileNotFoundError(f"Project file not found: {resolved}")
        raw = json.loads(resolved.read_text(encoding="utf-8-sig"))
        return cls.from_dict(raw)
