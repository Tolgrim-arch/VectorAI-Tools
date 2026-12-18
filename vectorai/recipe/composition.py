"""Spatial composition, alignment, distribution, symmetry, and array operations."""

from __future__ import annotations

import math
from copy import deepcopy
from typing import Any

from vectorai.model.geometry import BBox, Point2D, Transform2D
from vectorai.model.nodes import GroupNode, LayerNode, VectorNode, node_from_dict
from vectorai.model.scene import Scene
from vectorai.recipe.operations import _reassign_cloned_ids, register_op


def _find_node_context(
    scene: Scene, node_id: str
) -> tuple[VectorNode, GroupNode | None, Transform2D]:
    """Return (node, parent_container, parent_world_transform) for node_id."""
    def _search(
        container: GroupNode, parent_world: Transform2D
    ) -> tuple[VectorNode, GroupNode, Transform2D] | None:
        container_world = parent_world.compose(container.transform)
        for child in container.children:
            if child.id == node_id:
                return (child, container, container_world)
            if isinstance(child, GroupNode):
                found = _search(child, container_world)
                if found is not None:
                    return found
        return None

    identity = Transform2D.identity()
    for layer in scene.layers:
        if layer.id == node_id:
            return (layer, None, identity)
        found = _search(layer, identity)
        if found is not None:
            return found
    raise ValueError(f"Target node {node_id!r} not found")


def _apply_world_transform(
    node: VectorNode, parent_world: Transform2D, world_delta: Transform2D
) -> None:
    """Apply a world-space transformation delta cleanly in the node's local parent space."""
    if parent_world.is_identity():
        node.transform = world_delta.compose(node.transform)
    else:
        local_delta = parent_world.inverse().compose(world_delta).compose(parent_world)
        node.transform = local_delta.compose(node.transform)


def _normalize_targets(raw: Any) -> list[str]:
    if isinstance(raw, str):
        return [raw]
    if isinstance(raw, list) and all(isinstance(x, str) for x in raw) and raw:
        return list(raw)
    raise ValueError("'targets' must be a non-empty node ID string or list of node ID strings")


def _clone_node_into(
    scene: Scene,
    source: VectorNode,
    source_parent: GroupNode | None,
    *,
    new_id: str | None = None,
    layer_id: str | None = None,
    parent_id: str | None = None,
) -> VectorNode:
    cloned_dict = deepcopy(source.to_dict())
    _reassign_cloned_ids(cloned_dict, scene, new_id)
    cloned = node_from_dict(cloned_dict)
    if isinstance(cloned, LayerNode):
        scene.layers.append(cloned)
        return cloned
    dest_parent = (
        parent_id
        if parent_id is not None
        else (source_parent.id if source_parent is not None and layer_id is None else None)
    )
    scene.add_node(cloned, layer_id=layer_id or "main", parent_id=dest_parent)
    return cloned


@register_op("align")
def _op_align(scene: Scene, op: dict[str, Any]) -> None:
    target_ids = _normalize_targets(op.get("targets", op.get("target")))
    horizontal = op.get("horizontal")
    vertical = op.get("vertical")
    if horizontal is None and vertical is None:
        raise ValueError("align requires at least one of 'horizontal' or 'vertical'")
    if horizontal not in (None, "left", "center", "right"):
        raise ValueError(f"Invalid align horizontal mode: {horizontal!r}")
    if vertical not in (None, "top", "center", "bottom"):
        raise ValueError(f"Invalid align vertical mode: {vertical!r}")

    margin = float(op.get("margin", 0.0))
    contexts: list[tuple[VectorNode, Transform2D, BBox]] = []
    for tid in target_ids:
        node, _parent, p_world = _find_node_context(scene, tid)
        bbox = node.world_bbox(p_world)
        if bbox is None:
            raise ValueError(f"align target {tid!r} has no visible bounding box")
        contexts.append((node, p_world, bbox))

    relative_to = str(op.get("relative_to", "canvas"))
    if relative_to == "canvas":
        ref_bbox = scene.viewport_bbox
    elif relative_to == "selection":
        acc = contexts[0][2]
        for _, _, b in contexts[1:]:
            acc = acc.union(b)
        ref_bbox = acc
    else:
        ref_node, _rp, ref_parent_world = _find_node_context(scene, relative_to)
        rb = ref_node.world_bbox(ref_parent_world)
        if rb is None:
            raise ValueError(f"align reference {relative_to!r} has no visible bounding box")
        ref_bbox = rb

    for node, p_world, bbox in contexts:
        dx = 0.0
        dy = 0.0
        if horizontal == "left":
            dx = (ref_bbox.min_x + margin) - bbox.min_x
        elif horizontal == "center":
            dx = ref_bbox.cx - bbox.cx
        elif horizontal == "right":
            dx = (ref_bbox.max_x - margin) - bbox.max_x

        if vertical == "top":
            dy = (ref_bbox.min_y + margin) - bbox.min_y
        elif vertical == "center":
            dy = ref_bbox.cy - bbox.cy
        elif vertical == "bottom":
            dy = (ref_bbox.max_y - margin) - bbox.max_y

        if dx != 0.0 or dy != 0.0:
            _apply_world_transform(node, p_world, Transform2D.translate(dx, dy))


@register_op("distribute")
def _op_distribute(scene: Scene, op: dict[str, Any]) -> None:
    target_ids = _normalize_targets(op["targets"])
    axis = str(op.get("axis", "x"))
    if axis not in ("x", "y"):
        raise ValueError(f"distribute axis must be 'x' or 'y', got {axis!r}")
    mode = str(op.get("mode", "space_between"))
    if mode not in ("space_between", "centers"):
        raise ValueError(f"distribute mode must be 'space_between' or 'centers', got {mode!r}")
    bounds = str(op.get("bounds", "selection"))
    if bounds not in ("selection", "canvas"):
        raise ValueError(f"distribute bounds must be 'selection' or 'canvas', got {bounds!r}")
    margin = float(op.get("margin", 0.0))

    min_items = 2 if bounds == "canvas" else 3
    if len(target_ids) < min_items:
        raise ValueError(f"distribute with bounds={bounds!r} requires at least {min_items} targets")

    items: list[tuple[VectorNode, Transform2D, BBox]] = []
    for tid in target_ids:
        node, _parent, p_world = _find_node_context(scene, tid)
        bbox = node.world_bbox(p_world)
        if bbox is None:
            raise ValueError(f"distribute target {tid!r} has no visible bounding box")
        items.append((node, p_world, bbox))

    # Preserve spatial order along the requested axis
    items.sort(key=lambda item: item[2].cx if axis == "x" else item[2].cy)
    n = len(items)

    if bounds == "canvas":
        vp = scene.viewport_bbox
        start_edge = (vp.min_x if axis == "x" else vp.min_y) + margin
        end_edge = (vp.max_x if axis == "x" else vp.max_y) - margin
    else:
        start_edge = items[0][2].min_x if axis == "x" else items[0][2].min_y
        end_edge = items[-1][2].max_x if axis == "x" else items[-1][2].max_y

    if mode == "space_between":
        total_size = sum(b.width if axis == "x" else b.height for _, _, b in items)
        gap = (end_edge - start_edge - total_size) / (n - 1)
        cursor = start_edge
        for node, p_world, bbox in items:
            cur_min = bbox.min_x if axis == "x" else bbox.min_y
            size = bbox.width if axis == "x" else bbox.height
            delta = cursor - cur_min
            if delta != 0.0:
                t = Transform2D.translate(delta, 0.0) if axis == "x" else Transform2D.translate(0.0, delta)
                _apply_world_transform(node, p_world, t)
            cursor += size + gap
    else:
        if bounds == "canvas":
            first_c = start_edge + (items[0][2].width if axis == "x" else items[0][2].height) / 2.0
            last_c = end_edge - (items[-1][2].width if axis == "x" else items[-1][2].height) / 2.0
        else:
            first_c = items[0][2].cx if axis == "x" else items[0][2].cy
            last_c = items[-1][2].cx if axis == "x" else items[-1][2].cy
        step = (last_c - first_c) / (n - 1)
        for idx, (node, p_world, bbox) in enumerate(items):
            target_c = first_c + idx * step
            cur_c = bbox.cx if axis == "x" else bbox.cy
            delta = target_c - cur_c
            if delta != 0.0:
                t = Transform2D.translate(delta, 0.0) if axis == "x" else Transform2D.translate(0.0, delta)
                _apply_world_transform(node, p_world, t)


@register_op("fit_to_viewbox")
def _op_fit_to_viewbox(scene: Scene, op: dict[str, Any]) -> None:
    target = str(op.get("target", "all"))
    padding = float(op.get("padding", 0.0))
    allow_upscale = bool(op.get("allow_upscale", True))

    vp = scene.viewport_bbox
    avail_w = vp.width - 2.0 * padding
    avail_h = vp.height - 2.0 * padding
    if avail_w <= 0 or avail_h <= 0:
        raise ValueError(f"padding {padding} leaves non-positive area in viewBox {vp.width}x{vp.height}")

    if target == "all":
        bbox = scene.content_bbox()
        if bbox is None or bbox.is_empty():
            raise ValueError("fit_to_viewbox: scene has no visible non-empty content")
        nodes_to_move = [(layer, Transform2D.identity()) for layer in scene.layers]
    else:
        node, _parent, p_world = _find_node_context(scene, target)
        bbox = node.world_bbox(p_world)
        if bbox is None or bbox.is_empty():
            raise ValueError(f"fit_to_viewbox: target {target!r} has empty bounding box")
        nodes_to_move = [(node, p_world)]

    scale_x = avail_w / bbox.width if bbox.width > 0 else float("inf")
    scale_y = avail_h / bbox.height if bbox.height > 0 else float("inf")
    scale = min(scale_x, scale_y)
    if not math.isfinite(scale):
        scale = 1.0
    if not allow_upscale:
        scale = min(1.0, scale)

    world_delta = (
        Transform2D.translate(vp.cx, vp.cy)
        .compose(Transform2D.scale(scale, scale))
        .compose(Transform2D.translate(-bbox.cx, -bbox.cy))
    )
    for node, p_world in nodes_to_move:
        _apply_world_transform(node, p_world, world_delta)


@register_op("mirror")
def _op_mirror(scene: Scene, op: dict[str, Any]) -> None:
    target_id = str(op["target"])
    axis = str(op.get("axis", "x"))
    if axis not in ("x", "y"):
        raise ValueError(f"mirror axis must be 'x' or 'y', got {axis!r}")

    node, parent, p_world = _find_node_context(scene, target_id)
    origin_spec = op.get("origin", "canvas_center")
    if origin_spec == "canvas_center":
        vp = scene.viewport_bbox
        origin = vp.cx if axis == "x" else vp.cy
    elif origin_spec == "self_center":
        bbox = node.world_bbox(p_world)
        if bbox is None:
            raise ValueError(f"mirror target {target_id!r} has no visible bounding box")
        origin = bbox.cx if axis == "x" else bbox.cy
    else:
        origin = float(origin_spec)

    if axis == "x":
        world_delta = Transform2D.scale(-1.0, 1.0, cx=origin, cy=0.0)
    else:
        world_delta = Transform2D.scale(1.0, -1.0, cx=0.0, cy=origin)

    if bool(op.get("in_place", False)):
        _apply_world_transform(node, p_world, world_delta)
        return

    new_id = str(op["id"]) if op.get("id") is not None else None
    cloned = _clone_node_into(
        scene,
        node,
        parent,
        new_id=new_id,
        layer_id=str(op["layer"]) if op.get("layer") is not None else None,
        parent_id=str(op["parent"]) if op.get("parent") is not None else None,
    )
    _, _, cloned_parent_world = _find_node_context(scene, cloned.id)
    _apply_world_transform(cloned, cloned_parent_world, world_delta)


@register_op("linear_array")
def _op_linear_array(scene: Scene, op: dict[str, Any]) -> None:
    target_id = str(op["target"])
    count = int(op["count"])
    if count < 1:
        raise ValueError(f"linear_array count must be >= 1, got {count}")
    step = op["step"]
    if not isinstance(step, list) or len(step) != 2:
        raise ValueError(f"linear_array step must be [dx, dy], got {step!r}")
    dx, dy = float(step[0]), float(step[1])
    prefix = str(op.get("id_prefix", f"{target_id}_"))

    source, parent, _p_world = _find_node_context(scene, target_id)
    for i in range(1, count):
        cloned = _clone_node_into(scene, source, parent, new_id=f"{prefix}{i}")
        _, _, cp_world = _find_node_context(scene, cloned.id)
        _apply_world_transform(cloned, cp_world, Transform2D.translate(dx * i, dy * i))


@register_op("grid_array")
def _op_grid_array(scene: Scene, op: dict[str, Any]) -> None:
    target_id = str(op["target"])
    rows = int(op["rows"])
    cols = int(op["cols"])
    if rows < 1 or cols < 1:
        raise ValueError(f"grid_array rows and cols must be >= 1, got ({rows}, {cols})")
    spacing = op["spacing"]
    if not isinstance(spacing, list) or len(spacing) != 2:
        raise ValueError(f"grid_array spacing must be [dx, dy], got {spacing!r}")
    dx, dy = float(spacing[0]), float(spacing[1])
    prefix = str(op.get("id_prefix", f"{target_id}_"))

    source, parent, _p_world = _find_node_context(scene, target_id)
    for r in range(rows):
        for c in range(cols):
            if r == 0 and c == 0:
                continue
            cloned = _clone_node_into(scene, source, parent, new_id=f"{prefix}{r}_{c}")
            _, _, cp_world = _find_node_context(scene, cloned.id)
            _apply_world_transform(cloned, cp_world, Transform2D.translate(dx * c, dy * r))


@register_op("radial_array")
def _op_radial_array(scene: Scene, op: dict[str, Any]) -> None:
    target_id = str(op["target"])
    count = int(op["count"])
    if count < 2:
        raise ValueError(f"radial_array count must be >= 2, got {count}")

    vp = scene.viewport_bbox
    center = op.get("center", [vp.cx, vp.cy])
    cx, cy = float(center[0]), float(center[1])
    start_deg = float(op.get("start_deg", 0.0))
    end_deg = float(op.get("end_deg", 360.0))
    rotate_items = bool(op.get("rotate_items", True))
    prefix = str(op.get("id_prefix", f"{target_id}_"))

    source, parent, p_world = _find_node_context(scene, target_id)
    source_bbox = source.world_bbox(p_world)
    full_circle = abs((end_deg - start_deg) % 360.0) <= 1e-6 and abs(end_deg - start_deg) >= 360.0 - 1e-6
    denom = count if full_circle else (count - 1)
    step_deg = (end_deg - start_deg) / denom

    for i in range(1, count):
        angle = start_deg + i * step_deg
        cloned = _clone_node_into(scene, source, parent, new_id=f"{prefix}{i}")
        _, _, cp_world = _find_node_context(scene, cloned.id)
        if rotate_items:
            delta = Transform2D.rotate(angle, cx=cx, cy=cy)
        else:
            if source_bbox is None:
                raise ValueError(f"radial_array with rotate_items=False requires visible bbox on {target_id!r}")
            orig_c = Point2D(source_bbox.cx, source_bbox.cy)
            rot_c = Transform2D.rotate(angle, cx=cx, cy=cy).apply(orig_c)
            delta = Transform2D.translate(rot_c.x - orig_c.x, rot_c.y - orig_c.y)
        _apply_world_transform(cloned, cp_world, delta)
