"""Deterministic recipe loader, validator, and executor."""

from __future__ import annotations

import difflib
import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from vectorai.model.scene import Scene
from vectorai.model.style import def_from_dict
from vectorai.recipe import art_ops as _art_ops  # noqa: F401
from vectorai.recipe import composition as _composition  # noqa: F401
from vectorai.recipe import geometry_ops as _geometry_ops  # noqa: F401
from vectorai.recipe import scene_ops as _scene_ops  # noqa: F401
from vectorai.recipe import universal_ops as _universal_ops  # noqa: F401
from vectorai.recipe.operations import OP_REGISTRY
from vectorai.recipe.schema import RECIPE_SCHEMA_VERSION, lint_op, lint_recipe_top_level


@dataclass(slots=True)
class RecipeResult:
    """Result of executing a deterministic vector recipe."""

    scene: Scene
    warnings: list[str] = field(default_factory=list)
    ops_executed: int = 0
    recipe_hash: str = ""
    extends_chain: list[str] = field(default_factory=list)


def _hash_payload(data: dict[str, Any]) -> str:
    canonical = json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _is_saved_scene_doc(data: dict[str, Any]) -> bool:
    """Detect whether an `extends` file is a serialized Scene JSON rather than a Recipe."""
    return "layers" in data and "ops" not in data


def _load_json_file(path: Path) -> dict[str, Any]:
    raw = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(raw, dict):
        raise ValueError(f"Expected JSON object in {path}, got {type(raw).__name__}")
    return raw


def _apply_canvas(scene: Scene, canvas: dict[str, Any]) -> None:
    if not isinstance(canvas, dict):
        raise ValueError("'canvas' must be a JSON object")
    if "width" in canvas:
        w = float(canvas["width"])
        if w <= 0:
            raise ValueError(f"canvas.width must be positive, got {w}")
        scene.width = w
    if "height" in canvas:
        h = float(canvas["height"])
        if h <= 0:
            raise ValueError(f"canvas.height must be positive, got {h}")
        scene.height = h
    if "view_box" in canvas:
        vb = canvas["view_box"]
        if not isinstance(vb, list) or len(vb) != 4:
            raise ValueError(f"canvas.view_box must be [x, y, w, h], got {vb!r}")
        vx, vy, vw, vh = (float(v) for v in vb)
        if vw <= 0 or vh <= 0:
            raise ValueError(f"canvas.view_box width and height must be positive, got ({vw}, {vh})")
        scene.view_box = (vx, vy, vw, vh)
    elif "width" in canvas or "height" in canvas:
        scene.view_box = (0.0, 0.0, scene.width, scene.height)
    if "background" in canvas:
        scene.background = canvas["background"]
    if "title" in canvas:
        scene.title = canvas["title"]
    if "description" in canvas:
        scene.description = canvas["description"]


def run_recipe(
    recipe: dict[str, Any],
    *,
    base_dir: Path | None = None,
    initial_scene: Scene | None = None,
    _visited: set[Path] | None = None,
) -> RecipeResult:
    """Validate and execute a declarative or incremental vector recipe deterministically."""
    if not isinstance(recipe, dict):
        raise ValueError(f"Recipe must be a JSON object, got {type(recipe).__name__}")

    version = int(recipe.get("schema_version", RECIPE_SCHEMA_VERSION))
    if version != RECIPE_SCHEMA_VERSION:
        raise ValueError(
            f"Unsupported recipe schema_version {version}; expected {RECIPE_SCHEMA_VERSION}"
        )

    warnings = lint_recipe_top_level(recipe)
    extends_chain: list[str] = []
    ops_executed = 0

    if initial_scene is not None:
        scene = initial_scene
    elif "extends" in recipe and recipe["extends"] is not None:
        ext_ref = str(recipe["extends"])
        root = base_dir or Path.cwd()
        ext_path = (root / ext_ref).resolve()
        visited = set() if _visited is None else set(_visited)
        if ext_path in visited:
            raise ValueError(f"Circular recipe extends reference detected: {ext_path}")
        if not ext_path.exists():
            raise FileNotFoundError(f"Extended recipe or scene not found: {ext_path}")
        visited.add(ext_path)
        ext_data = _load_json_file(ext_path)
        if _is_saved_scene_doc(ext_data):
            scene = Scene.from_dict(ext_data)
            extends_chain.append(str(ext_path))
        else:
            parent_result = run_recipe(ext_data, base_dir=ext_path.parent, _visited=visited)
            scene = parent_result.scene
            warnings = parent_result.warnings + warnings
            ops_executed += parent_result.ops_executed
            extends_chain = [*parent_result.extends_chain, str(ext_path)]
    else:
        scene = Scene()

    if "canvas" in recipe and recipe["canvas"] is not None:
        _apply_canvas(scene, recipe["canvas"])

    if "palette" in recipe and recipe["palette"] is not None:
        if not isinstance(recipe["palette"], dict):
            raise ValueError("'palette' must be an object mapping token names to paint strings")
        for k, v in recipe["palette"].items():
            scene.palette[str(k)] = str(v)

    if "defs" in recipe and recipe["defs"] is not None:
        if not isinstance(recipe["defs"], list):
            raise ValueError("'defs' must be a list of definition objects")
        for idx, item in enumerate(recipe["defs"]):
            try:
                scene.add_def(def_from_dict(item))
            except (KeyError, TypeError, ValueError) as exc:
                raise ValueError(f"defs[{idx}]: {exc}") from exc

    if "metadata" in recipe and recipe["metadata"] is not None:
        if not isinstance(recipe["metadata"], dict):
            raise ValueError("'metadata' must be a JSON object")
        scene.metadata.update(recipe["metadata"])

    ops = recipe.get("ops", [])
    if not isinstance(ops, list):
        raise ValueError("'ops' must be a list of operation objects")

    for index, op in enumerate(ops):
        if not isinstance(op, dict):
            raise ValueError(f"ops[{index}]: expected JSON object, got {type(op).__name__}")
        op_name = op.get("op")
        if not isinstance(op_name, str) or not op_name:
            raise ValueError(f"ops[{index}]: missing required string field 'op'")
        handler = OP_REGISTRY.get(op_name)
        if handler is None:
            suggestion = difflib.get_close_matches(op_name, sorted(OP_REGISTRY), n=1, cutoff=0.5)
            hint = f" (did you mean {suggestion[0]!r}?)" if suggestion else ""
            raise ValueError(f"ops[{index}]: unknown op {op_name!r}{hint}")
        warnings.extend(lint_op(op, index))
        try:
            handler(scene, op)
        except KeyError as exc:
            raise ValueError(f"ops[{index}] ({op_name}): missing required field {exc}") from exc
        except (ValueError, TypeError, IndexError) as exc:
            raise ValueError(f"ops[{index}] ({op_name}): {exc}") from exc
        ops_executed += 1

    return RecipeResult(
        scene=scene,
        warnings=list(dict.fromkeys(warnings)),
        ops_executed=ops_executed,
        recipe_hash=_hash_payload(recipe),
        extends_chain=extends_chain,
    )


def run_recipe_file(path: str | Path) -> RecipeResult:
    """Load and execute a recipe JSON file from disk."""
    resolved = Path(path).resolve()
    data = _load_json_file(resolved)
    return run_recipe(data, base_dir=resolved.parent, _visited={resolved})
