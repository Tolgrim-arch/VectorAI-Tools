"""Modular character design, arbitrary anatomical hierarchies, expressions, poses, prop anchors, and structural auditing.

Reuses ``SkeletonRig``, ``Bone``, ``solve_two_bone_ik``, ``set_anatomical_pivot``,
``Scene``, ``GroupNode``, and ``Transform2D`` without creating competing rigging formats
or rigid avatar generators.
"""

from __future__ import annotations

import copy
from dataclasses import dataclass, field
from typing import Any

from vectorai.art.rig_motion import SkeletonRig
from vectorai.model.geometry import Point2D, Transform2D, normalize_point
from vectorai.model.nodes import GroupNode, LayerNode, VectorNode
from vectorai.model.scene import Scene
from vectorai.model.style import Style


@dataclass
class CharacterIdentity:
    """Reusable visual and narrative identity for an original character (humanoid or non-humanoid)."""

    name: str
    archetype: str = "original"
    personality: list[str] = field(default_factory=list)
    narrative_role: str = ""
    shape_language: str = ""
    proportions: dict[str, float] = field(default_factory=dict)
    palette: dict[str, str] = field(default_factory=dict)
    distinctive_traits: list[str] = field(default_factory=list)
    costume_and_accessories: list[str] = field(default_factory=list)
    intentional_asymmetries: list[str] = field(default_factory=list)
    invariant_parts: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "archetype": self.archetype,
            "personality": list(self.personality),
            "narrative_role": self.narrative_role,
            "shape_language": self.shape_language,
            "proportions": dict(self.proportions),
            "palette": dict(self.palette),
            "distinctive_traits": list(self.distinctive_traits),
            "costume_and_accessories": list(self.costume_and_accessories),
            "intentional_asymmetries": list(self.intentional_asymmetries),
            "invariant_parts": list(self.invariant_parts),
            "notes": list(self.notes),
        }


@dataclass(frozen=True)
class ExpressionSpec:
    """Multi-component facial expression spec (eyes, gaze, eyelids, brows, mouth, cheeks, head tilt)."""

    name: str
    gaze_x: float = 0.0
    gaze_y: float = 0.0
    blink: float = 0.0
    lid_angle: float = 0.0
    eye_scale_y: float = 1.0
    brow_left_angle: float = 0.0
    brow_right_angle: float = 0.0
    brow_lift: float = 0.0
    mouth_viseme: str = "smile"
    cheek_opacity: float = 0.35
    head_tilt_deg: float = 0.0
    extras: dict[str, Any] = field(default_factory=dict)


EXPRESSION_PRESETS: dict[str, ExpressionSpec] = {
    "joy": ExpressionSpec(
        name="joy",
        gaze_y=-0.1,
        eye_scale_y=1.05,
        brow_left_angle=-6.0,
        brow_right_angle=6.0,
        brow_lift=-4.0,
        mouth_viseme="open_happy",
        cheek_opacity=0.55,
        head_tilt_deg=4.0,
    ),
    "surprise": ExpressionSpec(
        name="surprise",
        eye_scale_y=1.22,
        brow_left_angle=-10.0,
        brow_right_angle=10.0,
        brow_lift=-9.0,
        mouth_viseme="o_oh",
        cheek_opacity=0.25,
        head_tilt_deg=-3.0,
    ),
    "determination": ExpressionSpec(
        name="determination",
        gaze_x=0.15,
        lid_angle=10.0,
        eye_scale_y=0.88,
        brow_left_angle=14.0,
        brow_right_angle=-14.0,
        brow_lift=3.0,
        mouth_viseme="determined",
        cheek_opacity=0.2,
        head_tilt_deg=-4.0,
    ),
    "shy": ExpressionSpec(
        name="shy",
        gaze_x=-0.3,
        gaze_y=0.2,
        blink=0.15,
        brow_left_angle=-12.0,
        brow_right_angle=12.0,
        brow_lift=-2.0,
        mouth_viseme="smile",
        cheek_opacity=0.7,
        head_tilt_deg=8.0,
    ),
    "sadness": ExpressionSpec(
        name="sadness",
        gaze_y=0.35,
        blink=0.25,
        lid_angle=-12.0,
        brow_left_angle=-16.0,
        brow_right_angle=16.0,
        brow_lift=-2.0,
        mouth_viseme="frown",
        cheek_opacity=0.15,
        head_tilt_deg=-6.0,
    ),
    "curious": ExpressionSpec(
        name="curious",
        gaze_x=0.25,
        gaze_y=-0.15,
        brow_left_angle=-12.0,
        brow_right_angle=4.0,
        brow_lift=-5.0,
        mouth_viseme="o_oh",
        cheek_opacity=0.3,
        head_tilt_deg=10.0,
    ),
}


@dataclass
class CharacterPose:
    """Reusable static pose definition applicable to any compatible CharacterModel."""

    name: str
    view: str = "front"
    root_offset: tuple[float, float] = (0.0, 0.0)
    line_of_action_deg: float = 0.0
    part_rotations: dict[str, float] = field(default_factory=dict)
    part_offsets: dict[str, tuple[float, float]] = field(default_factory=dict)
    part_scales: dict[str, tuple[float, float]] = field(default_factory=dict)
    expression: ExpressionSpec | str | None = None
    notes: str = ""


@dataclass
class AnchorSpec:
    """Semantic attachment point bound to an anatomical part (e.g. hand_grip, tray_hold, hat_mount)."""

    id: str
    part_id: str
    offset: Point2D = field(default_factory=lambda: Point2D(0.0, 0.0))


@dataclass
class PartSpec:
    """Anatomical part node with parent relationship, optional pivot, and explicit z-order."""

    id: str
    node: VectorNode
    parent_id: str | None = None
    pivot: Point2D | None = None
    z_index: int = 0


class CharacterModel:
    """Modular, topology-agnostic character assembly with poses, prop anchors, silhouette export, and rigging hooks."""

    def __init__(
        self,
        identity: CharacterIdentity,
        *,
        skeleton: SkeletonRig | None = None,
    ) -> None:
        self.identity = identity
        self.skeleton = skeleton
        self.parts: dict[str, PartSpec] = {}
        self.anchors: dict[str, AnchorSpec] = {}
        self.attached_props: list[tuple[str, VectorNode, str]] = []  # (anchor_id, node, "front"|"back")

    def add_part(
        self,
        part_id: str,
        node: VectorNode,
        *,
        parent_id: str | None = None,
        pivot: tuple[float, float] | Point2D | None = None,
        z_index: int = 0,
    ) -> PartSpec:
        """Register an anatomical component in this character's hierarchy."""
        piv = normalize_point(pivot) if pivot is not None else None
        if piv is not None:
            node.pivot = piv
        spec = PartSpec(id=part_id, node=node, parent_id=parent_id, pivot=piv, z_index=z_index)
        self.parts[part_id] = spec
        return spec

    def add_anchor(
        self,
        anchor_id: str,
        part_id: str,
        offset: tuple[float, float] | Point2D = (0.0, 0.0),
    ) -> AnchorSpec:
        """Define a semantic anchor point bound to ``part_id``."""
        spec = AnchorSpec(id=anchor_id, part_id=part_id, offset=normalize_point(offset))
        self.anchors[anchor_id] = spec
        return spec

    def attach_prop(
        self,
        prop_node: VectorNode,
        anchor_id: str,
        *,
        layer_order: str = "front",
    ) -> None:
        """Attach an object/prop to a semantic anchor in front of or behind the target part."""
        if layer_order not in ("front", "back"):
            raise ValueError(f"layer_order must be 'front' or 'back', got {layer_order!r}")
        if anchor_id not in self.anchors:
            raise ValueError(
                f"Anchor {anchor_id!r} not found in character {self.identity.name!r}. "
                f"Available anchors: {sorted(self.anchors.keys())}."
            )
        self.attached_props.append((anchor_id, prop_node, layer_order))

    def build_group(self, pose: CharacterPose | None = None, *, group_id: str | None = None) -> GroupNode:
        """Materialize the character (with optional pose and attached props) as a hierarchical GroupNode."""
        root_id = group_id or f"char_{self.identity.name.lower().replace(' ', '_')}"
        root = GroupNode(id=root_id)
        if pose is not None:
            tx, ty = pose.root_offset
            xform = Transform2D.translate(tx, ty)
            if pose.line_of_action_deg:
                xform = xform.compose(Transform2D.rotate(pose.line_of_action_deg))
            root.transform = xform

        # Clone part nodes and wrap each in a transformable GroupNode
        wrappers: dict[str, GroupNode] = {}
        for pid, spec in self.parts.items():
            grp = GroupNode(id=f"{root_id}_{pid}")
            node_copy = copy.deepcopy(spec.node)
            grp.children.append(node_copy)

            if pose is not None:
                rot = pose.part_rotations.get(pid, 0.0)
                ox, oy = pose.part_offsets.get(pid, (0.0, 0.0))
                sx, sy = pose.part_scales.get(pid, (1.0, 1.0))
                if rot or ox or oy or sx != 1.0 or sy != 1.0:
                    px = spec.pivot.x if spec.pivot is not None else 0.0
                    py = spec.pivot.y if spec.pivot is not None else 0.0
                    t = Transform2D.translate(ox, oy)
                    if rot or sx != 1.0 or sy != 1.0:
                        t = (
                            t.compose(Transform2D.translate(px, py))
                            .compose(Transform2D.rotate(rot))
                            .compose(Transform2D.scale(sx, sy))
                            .compose(Transform2D.translate(-px, -py))
                        )
                    grp.transform = t
            wrappers[pid] = grp

        # Attach props at their semantic anchors
        for anchor_id, prop_node, layer_order in self.attached_props:
            anc = self.anchors[anchor_id]
            if anc.part_id not in wrappers:
                continue
            prop_copy = copy.deepcopy(prop_node)
            if anc.offset.x or anc.offset.y:
                prop_copy.transform = Transform2D.translate(anc.offset.x, anc.offset.y).compose(prop_copy.transform)
            target_grp = wrappers[anc.part_id]
            if layer_order == "back":
                target_grp.children.insert(0, prop_copy)
            else:
                target_grp.children.append(prop_copy)

        # Assemble hierarchy sorted by z_index
        ordered_specs = sorted(self.parts.values(), key=lambda s: s.z_index)
        for spec in ordered_specs:
            grp = wrappers[spec.id]
            if spec.parent_id is not None and spec.parent_id in wrappers:
                wrappers[spec.parent_id].children.append(grp)
            else:
                root.children.append(grp)
        return root

    def to_scene(
        self,
        *,
        width: float = 512.0,
        height: float = 512.0,
        background: str = "#f6f1e7",
        pose: CharacterPose | None = None,
        title: str | None = None,
    ) -> Scene:
        """Render this CharacterModel into a standalone Scene."""
        sc = Scene(
            width=width,
            height=height,
            background=background,
            palette=dict(self.identity.palette),
            title=title or f"{self.identity.name} ({pose.name if pose else 'default'})",
            metadata={"art_direction": "lineless_flat_art", "character_identity": self.identity.to_dict()},
        )
        sc.add_layer("character")
        sc.add_node(self.build_group(pose=pose), layer_id="character")
        return sc

    def to_silhouette_scene(
        self,
        *,
        width: float = 512.0,
        height: float = 512.0,
        background: str = "#f6f1e7",
        silhouette_color: str = "#1a202c",
        pose: CharacterPose | None = None,
    ) -> Scene:
        """Render a pure monochrome silhouette of the character for instant silhouette-readability checks."""
        sc = self.to_scene(
            width=width,
            height=height,
            background=background,
            pose=pose,
            title=f"{self.identity.name} — Silhouette",
        )
        for node in sc.iter_nodes():
            if isinstance(node, (LayerNode, GroupNode)):
                continue
            has_fill = bool(node.style.fill) and node.style.fill.lower() != "none"
            has_stroke = bool(node.style.stroke) and node.style.stroke.lower() != "none"
            if has_fill:
                node.style = Style(fill=silhouette_color, stroke="none", opacity=1.0)
            elif has_stroke:
                node.style = Style(
                    fill="none",
                    stroke=silhouette_color,
                    stroke_width=node.style.stroke_width or 2.0,
                    stroke_linecap=node.style.stroke_linecap,
                )
        return sc


def audit_character_structure(
    model: CharacterModel,
    *,
    poses: list[CharacterPose] | None = None,
) -> dict[str, Any]:
    """Audit a CharacterModel for structural errors, cyclic hierarchies, broken anchors, and missing invariants.

    Never invents numeric charisma or beauty scores and never penalizes non-humanoid anatomies.
    """
    objective_errors: list[dict[str, Any]] = []
    heuristic_warnings: list[dict[str, Any]] = []

    # 1. Missing parent references & cycle detection
    for pid, spec in model.parts.items():
        if spec.parent_id is not None and spec.parent_id not in model.parts:
            objective_errors.append(
                {
                    "code": "missing_parent_part",
                    "part_id": pid,
                    "parent_id": spec.parent_id,
                    "message": f"Part {pid!r} references missing parent {spec.parent_id!r}.",
                }
            )
        # Walk up parent chain to detect cycles
        visited: set[str] = {pid}
        cur = spec.parent_id
        while cur is not None and cur in model.parts:
            if cur in visited:
                objective_errors.append(
                    {
                        "code": "cyclic_hierarchy",
                        "part_id": pid,
                        "message": f"Cyclic parent hierarchy detected involving part {pid!r}.",
                    }
                )
                break
            visited.add(cur)
            cur = model.parts[cur].parent_id

    # 2. Broken anchors
    for aid, anc in model.anchors.items():
        if anc.part_id not in model.parts:
            objective_errors.append(
                {
                    "code": "broken_anchor_reference",
                    "anchor_id": aid,
                    "part_id": anc.part_id,
                    "message": f"Anchor {aid!r} references missing part {anc.part_id!r}.",
                }
            )

    # 3. Declared invariant parts check (part ids or ids of nodes nested inside parts)
    nested_ids: set[str] = set()
    for spec in model.parts.values():
        stack: list[VectorNode] = [spec.node]
        while stack:
            node = stack.pop()
            nested_ids.add(node.id)
            stack.extend(getattr(node, "children", []) or [])
    for inv in model.identity.invariant_parts:
        if inv not in model.parts and inv not in nested_ids:
            objective_errors.append(
                {
                    "code": "missing_invariant_part",
                    "part_id": inv,
                    "message": (
                        f"Declared invariant part {inv!r} is missing from CharacterModel. "
                        "invariant_parts must list part ids or node ids (e.g. 'head', 'antenna_nib'); "
                        "put prose descriptions in distinctive_traits."
                    ),
                }
            )

    # 4. Pose part reference check
    for pose in poses or []:
        for pid in set(pose.part_rotations) | set(pose.part_offsets) | set(pose.part_scales):
            if pid not in model.parts:
                heuristic_warnings.append(
                    {
                        "code": "pose_targets_unknown_part",
                        "pose": pose.name,
                        "part_id": pid,
                        "message": f"Pose {pose.name!r} targets unknown part {pid!r}.",
                    }
                )

    return {
        "ok": len(objective_errors) == 0,
        "character": model.identity.name,
        "part_count": len(model.parts),
        "anchor_count": len(model.anchors),
        "objective_errors": objective_errors,
        "heuristic_warnings": heuristic_warnings,
    }


__all__ = [
    "EXPRESSION_PRESETS",
    "AnchorSpec",
    "CharacterIdentity",
    "CharacterModel",
    "CharacterPose",
    "ExpressionSpec",
    "PartSpec",
    "audit_character_structure",
    "limb_volume_d",
]


def limb_volume_d(
    root: tuple[float, float] | list[float],
    target: tuple[float, float] | list[float],
    len1: float,
    len2: float,
    *,
    radii: tuple[float, float, float] = (10.0, 8.0, 6.0),
    bend_dir: int = 1,
    arc_steps: int = 12,
    precision: int = 2,
) -> tuple[str, dict[str, Any]]:
    """Posable two-segment limb as ONE filled lineless volume.

    Solves the elbow/knee with `solve_two_bone_ik` and sweeps a tapered volume through
    root -> joint -> end with radii `(r_root, r_joint, r_end)`, so the upper and lower
    segments are a single connected shape (no floating parts, no outline). Returns
    `(d, ik)` where `ik` holds `root`, `joint`, `effector` for attaching hands, feet,
    sleeves or props. Pose a character by moving `target`, not by rotating rigid pieces.
    """
    from vectorai.art.rig_motion import solve_two_bone_ik
    from vectorai.art.silhouette import spine_volume_d

    ik = solve_two_bone_ik(root, target, len1, len2, bend_dir=bend_dir)
    r0, r1, r2 = (max(0.5, float(r)) for r in radii)
    (rx, ry), (jx, jy), (ex, ey) = ik["root"], ik["joint"], ik["effector"]
    d = spine_volume_d([[rx, ry, r0], [jx, jy, r1], [ex, ey, r2]], arc_steps=arc_steps, precision=precision)
    return d, ik
