"""Deterministic geometric constraint solver for VectorAI-Tools scenes."""

from __future__ import annotations

from typing import Any

from vectorai.model.geometry import Transform2D
from vectorai.model.scene import Scene


def _apply_world_delta(scene: Scene, node_id: str, world_delta: Transform2D) -> None:
    ctx = scene._find_with_parent_transform(node_id)
    if ctx is None:
        raise ValueError(f"Constraint target {node_id!r} not found")
    node, _, parent_world = ctx
    if parent_world.is_identity():
        node.transform = world_delta.compose(node.transform)
    else:
        local_delta = parent_world.inverse().compose(world_delta).compose(parent_world)
        node.transform = local_delta.compose(node.transform)


def solve_constraints(scene: Scene, *, iterations: int = 2) -> list[dict[str, Any]]:
    """Deterministically enforce all geometric constraints attached to a Scene."""
    applied: list[dict[str, Any]] = []
    if not scene.constraints:
        return applied

    for _ in range(max(1, iterations)):
        for idx, c in enumerate(scene.constraints):
            kind = str(c["kind"])
            target_id = str(c["target"])
            if scene.find_node(target_id) is None:
                raise ValueError(f"constraints[{idx}] ({kind}): target {target_id!r} not found")

            if kind == "attach_anchor":
                ref_id = str(c["reference"])
                target_anchor = str(c.get("target_anchor", "center"))
                ref_anchor = str(c.get("ref_anchor", "center"))
                offset = c.get("offset", [0.0, 0.0])
                ox, oy = float(offset[0]), float(offset[1])
                p_tgt = scene.world_anchor(target_id, target_anchor)
                p_ref = scene.world_anchor(ref_id, ref_anchor)
                dx = (p_ref.x + ox) - p_tgt.x
                dy = (p_ref.y + oy) - p_tgt.y
                if abs(dx) > 1e-6 or abs(dy) > 1e-6:
                    _apply_world_delta(scene, target_id, Transform2D.translate(dx, dy))
                    applied.append({"index": idx, "kind": kind, "target": target_id, "dx": round(dx, 3), "dy": round(dy, 3)})

            elif kind == "align_with":
                ref = str(c.get("reference", "canvas"))
                ref_box = scene.viewport_bbox if ref == "canvas" else scene.world_bbox(ref)
                tgt_box = scene.world_bbox(target_id)
                if ref_box is None or tgt_box is None:
                    continue
                margin = float(c.get("margin", 0.0))
                dx = 0.0
                dy = 0.0
                h = c.get("horizontal")
                v = c.get("vertical")
                if h == "left":
                    dx = (ref_box.min_x + margin) - tgt_box.min_x
                elif h == "center":
                    dx = ref_box.cx - tgt_box.cx
                elif h == "right":
                    dx = (ref_box.max_x - margin) - tgt_box.max_x
                if v == "top":
                    dy = (ref_box.min_y + margin) - tgt_box.min_y
                elif v == "center":
                    dy = ref_box.cy - tgt_box.cy
                elif v == "bottom":
                    dy = (ref_box.max_y - margin) - tgt_box.max_y
                if abs(dx) > 1e-6 or abs(dy) > 1e-6:
                    _apply_world_delta(scene, target_id, Transform2D.translate(dx, dy))
                    applied.append({"index": idx, "kind": kind, "target": target_id, "dx": round(dx, 3), "dy": round(dy, 3)})

            elif kind == "keep_inside":
                ref = str(c.get("reference", "canvas"))
                ref_box = scene.viewport_bbox if ref == "canvas" else scene.world_bbox(ref)
                tgt_box = scene.world_bbox(target_id)
                if ref_box is None or tgt_box is None:
                    continue
                pad = float(c.get("padding", 0.0))
                min_x, min_y = ref_box.min_x + pad, ref_box.min_y + pad
                max_x, max_y = ref_box.max_x - pad, ref_box.max_y - pad
                dx = 0.0
                dy = 0.0
                if tgt_box.min_x < min_x:
                    dx = min_x - tgt_box.min_x
                elif tgt_box.max_x > max_x:
                    dx = max_x - tgt_box.max_x
                if tgt_box.min_y < min_y:
                    dy = min_y - tgt_box.min_y
                elif tgt_box.max_y > max_y:
                    dy = max_y - tgt_box.max_y
                if abs(dx) > 1e-6 or abs(dy) > 1e-6:
                    _apply_world_delta(scene, target_id, Transform2D.translate(dx, dy))
                    applied.append({"index": idx, "kind": kind, "target": target_id, "dx": round(dx, 3), "dy": round(dy, 3)})

            elif kind == "match_size":
                ref = str(c["reference"])
                ref_box = scene.world_bbox(ref)
                tgt_box = scene.world_bbox(target_id)
                if ref_box is None or tgt_box is None or tgt_box.width <= 1e-9 or tgt_box.height <= 1e-9:
                    continue
                ratio = float(c.get("ratio", 1.0))
                axis = str(c.get("axis", "both"))
                sx = (ref_box.width * ratio / tgt_box.width) if axis in ("both", "x") else 1.0
                sy = (ref_box.height * ratio / tgt_box.height) if axis in ("both", "y") else 1.0
                if axis == "proportional":
                    s = min(ref_box.width * ratio / tgt_box.width, ref_box.height * ratio / tgt_box.height)
                    sx = sy = s
                if abs(sx - 1.0) > 1e-6 or abs(sy - 1.0) > 1e-6:
                    _apply_world_delta(scene, target_id, Transform2D.scale(sx, sy, cx=tgt_box.cx, cy=tgt_box.cy))
                    applied.append({"index": idx, "kind": kind, "target": target_id, "sx": round(sx, 4), "sy": round(sy, 4)})
            else:
                raise ValueError(
                    f"Unsupported constraint kind {kind!r}; expected attach_anchor, align_with, keep_inside, or match_size"
                )
    return applied
