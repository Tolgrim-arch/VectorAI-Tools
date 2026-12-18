"""Scene-level semantic operations: use, place_relative, constraints, anchors, and tags."""

from __future__ import annotations

from typing import Any

from vectorai.model.constraints import solve_constraints
from vectorai.model.geometry import Point2D, Transform2D
from vectorai.model.nodes import UseNode
from vectorai.model.scene import Scene
from vectorai.recipe.composition import _apply_world_transform, _find_node_context
from vectorai.recipe.operations import _attach_node, _common_node_kwargs, register_op


@register_op("use")
def _op_use(scene: Scene, op: dict[str, Any]) -> None:
    href = str(op["href"]).lstrip("#")
    if scene.find_node(href) is None:
        raise ValueError(f"use href target {href!r} not found in scene")
    node = UseNode(
        **_common_node_kwargs(scene, op, "use"),
        href=href,
        x=float(op.get("x", 0.0)),
        y=float(op.get("y", 0.0)),
    )
    _attach_node(scene, node, op)


@register_op("place_relative")
def _op_place_relative(scene: Scene, op: dict[str, Any]) -> None:
    """Position a target node relative to another node ('above', 'below', 'left_of', 'right_of', 'centered_on', 'anchor')."""
    target_id = str(op["target"])
    ref_id = str(op["reference"])
    relation = str(op["relation"])
    gap = float(op.get("gap", 0.0))
    offset = op.get("offset", [0.0, 0.0])
    ox, oy = float(offset[0]), float(offset[1])

    node, _, parent_world = _find_node_context(scene, target_id)
    tgt_box = node.world_bbox(parent_world)
    ref_box = scene.world_bbox(ref_id)
    if tgt_box is None or ref_box is None:
        raise ValueError(f"place_relative requires visible bounding boxes on {target_id!r} and {ref_id!r}")

    dx, dy = 0.0, 0.0
    if relation == "above":
        dx = ref_box.cx - tgt_box.cx
        dy = (ref_box.min_y - gap) - tgt_box.max_y
    elif relation == "below":
        dx = ref_box.cx - tgt_box.cx
        dy = (ref_box.max_y + gap) - tgt_box.min_y
    elif relation == "left_of":
        dx = (ref_box.min_x - gap) - tgt_box.max_x
        dy = ref_box.cy - tgt_box.cy
    elif relation == "right_of":
        dx = (ref_box.max_x + gap) - tgt_box.min_x
        dy = ref_box.cy - tgt_box.cy
    elif relation == "centered_on":
        dx = ref_box.cx - tgt_box.cx
        dy = ref_box.cy - tgt_box.cy
    elif relation == "anchor":
        p_tgt = scene.world_anchor(target_id, str(op.get("target_anchor", "center")))
        p_ref = scene.world_anchor(ref_id, str(op.get("ref_anchor", "center")))
        dx = p_ref.x - p_tgt.x
        dy = p_ref.y - p_tgt.y
    else:
        raise ValueError(
            f"Unsupported relation {relation!r}; expected above, below, left_of, right_of, centered_on, or anchor"
        )

    _apply_world_transform(node, parent_world, Transform2D.translate(dx + ox, dy + oy))


@register_op("add_constraint")
def _op_add_constraint(scene: Scene, op: dict[str, Any]) -> None:
    entry = {k: v for k, v in op.items() if k not in ("op", "solve")}
    scene.constraints.append(entry)
    if bool(op.get("solve", True)):
        solve_constraints(scene)


@register_op("solve_constraints")
def _op_solve_constraints(scene: Scene, op: dict[str, Any]) -> None:
    solve_constraints(scene, iterations=int(op.get("iterations", 2)))


@register_op("set_anchors")
def _op_set_anchors(scene: Scene, op: dict[str, Any]) -> None:
    target_id = str(op["target"])
    node = scene.find_node(target_id)
    if node is None:
        raise ValueError(f"set_anchors target {target_id!r} not found")
    if "pivot" in op:
        node.pivot = Point2D.from_any(op["pivot"]) if op["pivot"] is not None else None
    if "anchors" in op and op["anchors"] is not None:
        for k, v in op["anchors"].items():
            if v is None:
                node.anchors.pop(str(k), None)
            else:
                node.anchors[str(k)] = Point2D.from_any(v)


@register_op("set_tags")
def _op_set_tags(scene: Scene, op: dict[str, Any]) -> None:
    target_id = str(op["target"])
    node = scene.find_node(target_id)
    if node is None:
        raise ValueError(f"set_tags target {target_id!r} not found")
    if "tags" in op and op["tags"] is not None:
        node.tags = [str(t) for t in op["tags"]]
    for t in op.get("add", []):
        st = str(t)
        if st not in node.tags:
            node.tags.append(st)
    for t in op.get("remove", []):
        st = str(t)
        if st in node.tags:
            node.tags.remove(st)
