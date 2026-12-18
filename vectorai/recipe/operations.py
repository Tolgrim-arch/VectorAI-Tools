"""Extensible operation handlers for building and incrementally editing vector scenes."""

from __future__ import annotations

from collections.abc import Callable
from copy import deepcopy
from typing import Any

from vectorai.model.geometry import (
    Point2D,
    Transform2D,
    arc_path_d,
    calligraphic_stroke_d,
    regular_polygon_points,
    smooth_curve_path_d,
    star_points,
)
from vectorai.model.nodes import (
    CircleNode,
    EllipseNode,
    GroupNode,
    LayerNode,
    LineNode,
    PathNode,
    PolygonNode,
    PolylineNode,
    RectNode,
    TextNode,
    VectorNode,
    node_from_dict,
)
from vectorai.model.scene import Scene
from vectorai.model.style import Style, def_from_dict
from vectorai.recipe.schema import STYLE_FIELDS

OpHandler = Callable[[Scene, dict[str, Any]], None]

OP_REGISTRY: dict[str, OpHandler] = {}


def register_op(name: str) -> Callable[[OpHandler], OpHandler]:
    """Register a deterministic scene operation handler."""
    def decorator(fn: OpHandler) -> OpHandler:
        OP_REGISTRY[name] = fn
        return fn

    return decorator


def _extract_style(op: dict[str, Any]) -> Style:
    merged: dict[str, Any] = {}
    if "style" in op and op["style"] is not None:
        if not isinstance(op["style"], dict):
            raise ValueError("'style' must be an object")
        merged.update(op["style"])
    for key in STYLE_FIELDS:
        if key in op:
            merged[key] = op[key]
    return Style.from_dict(merged)


def _common_node_kwargs(scene: Scene, op: dict[str, Any], prefix: str) -> dict[str, Any]:
    node_id = str(op["id"]) if op.get("id") is not None else scene.next_id(prefix)
    raw_anchors = op.get("anchors") or {}
    return {
        "id": node_id,
        "name": op.get("name"),
        "tags": [str(t) for t in op.get("tags", [])],
        "pivot": Point2D.from_any(op["pivot"]) if op.get("pivot") is not None else None,
        "anchors": {str(k): Point2D.from_any(v) for k, v in raw_anchors.items()},
        "visible": bool(op.get("visible", True)),
        "style": _extract_style(op),
        "transform": Transform2D.from_any(op.get("transform")),
        "metadata": dict(op.get("metadata", {})),
    }


def _attach_node(scene: Scene, node: VectorNode, op: dict[str, Any]) -> None:
    scene.add_node(
        node,
        layer_id=str(op.get("layer", "main")),
        parent_id=str(op["parent"]) if op.get("parent") is not None else None,
        index=int(op["index"]) if op.get("index") is not None else None,
    )


# ---------------------------------------------------------------------------
# Structure & Defs
# ---------------------------------------------------------------------------


@register_op("layer")
def _op_layer(scene: Scene, op: dict[str, Any]) -> None:
    layer_id = str(op["id"])
    existing = scene.get_layer(layer_id)
    if existing is not None:
        if "name" in op:
            existing.name = op["name"]
        if "visible" in op:
            existing.visible = bool(op["visible"])
        style_updates = _extract_style(op).to_dict()
        if style_updates:
            existing.style = existing.style.merged_with(style_updates)
        if "transform" in op:
            existing.transform = Transform2D.from_any(op["transform"])
        if "metadata" in op:
            existing.metadata.update(op["metadata"])
        return
    layer = LayerNode(
        id=layer_id,
        name=op.get("name"),
        visible=bool(op.get("visible", True)),
        style=_extract_style(op),
        transform=Transform2D.from_any(op.get("transform")),
        metadata=dict(op.get("metadata", {})),
    )
    scene.layers.append(layer)


@register_op("group")
def _op_group(scene: Scene, op: dict[str, Any]) -> None:
    node = GroupNode(**_common_node_kwargs(scene, op, "group"))
    _attach_node(scene, node, op)


@register_op("def")
def _op_def(scene: Scene, op: dict[str, Any]) -> None:
    data = {k: v for k, v in op.items() if k != "op"}
    scene.add_def(def_from_dict(data))


# ---------------------------------------------------------------------------
# Low-level primitives
# ---------------------------------------------------------------------------


@register_op("rect")
def _op_rect(scene: Scene, op: dict[str, Any]) -> None:
    node = RectNode(
        **_common_node_kwargs(scene, op, "rect"),
        x=float(op.get("x", 0.0)),
        y=float(op.get("y", 0.0)),
        width=float(op["width"]),
        height=float(op["height"]),
        rx=float(op["rx"]) if op.get("rx") is not None else None,
        ry=float(op["ry"]) if op.get("ry") is not None else None,
    )
    _attach_node(scene, node, op)


@register_op("circle")
def _op_circle(scene: Scene, op: dict[str, Any]) -> None:
    node = CircleNode(
        **_common_node_kwargs(scene, op, "circle"),
        cx=float(op["cx"]),
        cy=float(op["cy"]),
        r=float(op["r"]),
    )
    _attach_node(scene, node, op)


@register_op("ellipse")
def _op_ellipse(scene: Scene, op: dict[str, Any]) -> None:
    node = EllipseNode(
        **_common_node_kwargs(scene, op, "ellipse"),
        cx=float(op["cx"]),
        cy=float(op["cy"]),
        rx=float(op["rx"]),
        ry=float(op["ry"]),
    )
    _attach_node(scene, node, op)


@register_op("line")
def _op_line(scene: Scene, op: dict[str, Any]) -> None:
    node = LineNode(
        **_common_node_kwargs(scene, op, "line"),
        x1=float(op["x1"]),
        y1=float(op["y1"]),
        x2=float(op["x2"]),
        y2=float(op["y2"]),
    )
    _attach_node(scene, node, op)


@register_op("polyline")
def _op_polyline(scene: Scene, op: dict[str, Any]) -> None:
    pts = [Point2D.from_any(p) for p in op["points"]]
    node = PolylineNode(**_common_node_kwargs(scene, op, "polyline"), points=pts)
    _attach_node(scene, node, op)


@register_op("polygon")
def _op_polygon(scene: Scene, op: dict[str, Any]) -> None:
    pts = [Point2D.from_any(p) for p in op["points"]]
    node = PolygonNode(**_common_node_kwargs(scene, op, "polygon"), points=pts)
    _attach_node(scene, node, op)


@register_op("path")
def _op_path(scene: Scene, op: dict[str, Any]) -> None:
    node = PathNode(**_common_node_kwargs(scene, op, "path"), d=str(op["d"]))
    _attach_node(scene, node, op)


@register_op("text")
def _op_text(scene: Scene, op: dict[str, Any]) -> None:
    node = TextNode(
        **_common_node_kwargs(scene, op, "text"),
        x=float(op["x"]),
        y=float(op["y"]),
        text=str(op["text"]),
    )
    _attach_node(scene, node, op)


# ---------------------------------------------------------------------------
# High-level geometric builders
# ---------------------------------------------------------------------------


@register_op("regular_polygon")
def _op_regular_polygon(scene: Scene, op: dict[str, Any]) -> None:
    pts = regular_polygon_points(
        cx=float(op["cx"]),
        cy=float(op["cy"]),
        radius=float(op["r"]),
        sides=int(op["sides"]),
        rotation_deg=float(op.get("rotation", -90.0)),
    )
    node = PolygonNode(**_common_node_kwargs(scene, op, "polygon"), points=pts)
    _attach_node(scene, node, op)


@register_op("star")
def _op_star(scene: Scene, op: dict[str, Any]) -> None:
    pts = star_points(
        cx=float(op["cx"]),
        cy=float(op["cy"]),
        outer_radius=float(op["outer_r"]),
        inner_radius=float(op["inner_r"]),
        points=int(op.get("points", 5)),
        rotation_deg=float(op.get("rotation", -90.0)),
    )
    node = PolygonNode(**_common_node_kwargs(scene, op, "star"), points=pts)
    _attach_node(scene, node, op)


@register_op("arc")
def _op_arc(scene: Scene, op: dict[str, Any]) -> None:
    d = arc_path_d(
        cx=float(op["cx"]),
        cy=float(op["cy"]),
        rx=float(op["rx"]),
        ry=float(op["ry"]),
        start_deg=float(op["start_deg"]),
        end_deg=float(op["end_deg"]),
        close=str(op.get("close", "none")),
    )
    node = PathNode(**_common_node_kwargs(scene, op, "arc"), d=d)
    _attach_node(scene, node, op)


@register_op("smooth_curve")
def _op_smooth_curve(scene: Scene, op: dict[str, Any]) -> None:
    pts = [Point2D.from_any(p) for p in op["points"]]
    d = smooth_curve_path_d(
        points=pts,
        closed=bool(op.get("closed", False)),
        tension=float(op.get("tension", 0.25)),
    )
    node = PathNode(**_common_node_kwargs(scene, op, "curve"), d=d)
    _attach_node(scene, node, op)


@register_op("calligraphic_stroke")
def _op_calligraphic_stroke(scene: Scene, op: dict[str, Any]) -> None:
    pts = [Point2D.from_any(p) for p in op["points"]]
    d = calligraphic_stroke_d(
        points=pts,
        widths=op["widths"],
        closed=bool(op.get("closed", False)),
        precision=int(op.get("precision", 3)),
    )
    kwargs = _common_node_kwargs(scene, op, "calligraphy")
    if bool(op.get("closed", False)) and kwargs["style"].fill_rule is None:
        kwargs["style"] = kwargs["style"].merged_with({"fill_rule": "evenodd"})
    node = PathNode(**kwargs, d=d)
    _attach_node(scene, node, op)


# ---------------------------------------------------------------------------
# Incremental editing operations
# ---------------------------------------------------------------------------


_MUTABLE_GEOM_FIELDS: dict[str, set[str]] = {
    "rect": {"x", "y", "width", "height", "rx", "ry"},
    "circle": {"cx", "cy", "r"},
    "ellipse": {"cx", "cy", "rx", "ry"},
    "line": {"x1", "y1", "x2", "y2"},
    "polyline": {"points"},
    "polygon": {"points"},
    "path": {"d"},
    "text": {"x", "y", "text"},
}


@register_op("update")
def _op_update(scene: Scene, op: dict[str, Any]) -> None:
    target_id = str(op["target"])
    node = scene.find_node(target_id)
    if node is None:
        raise ValueError(f"update target {target_id!r} not found")
    if "name" in op:
        node.name = op["name"]
    if "visible" in op:
        node.visible = bool(op["visible"])
    if "metadata" in op:
        if not isinstance(op["metadata"], dict):
            raise ValueError("update 'metadata' must be an object")
        node.metadata.update(op["metadata"])
    if "set" in op:
        updates = op["set"]
        if not isinstance(updates, dict):
            raise ValueError("update 'set' must be an object")
        allowed = _MUTABLE_GEOM_FIELDS.get(node.kind, set())
        for key, value in updates.items():
            if key not in allowed:
                raise ValueError(
                    f"Cannot set field {key!r} on node {target_id!r} of kind {node.kind!r}; "
                    f"allowed: {sorted(allowed)}"
                )
            if key == "points":
                setattr(node, key, [Point2D.from_any(p) for p in value])
            elif key in ("d", "text"):
                setattr(node, key, str(value))
            elif value is None and key in ("rx", "ry"):
                setattr(node, key, None)
            else:
                val = float(value)
                if key in ("width", "height", "r", "rx", "ry") and val < 0:
                    raise ValueError(f"{key} must be >= 0, got {val}")
                setattr(node, key, val)


@register_op("restyle")
def _op_restyle(scene: Scene, op: dict[str, Any]) -> None:
    target_id = str(op["target"])
    node = scene.find_node(target_id)
    if node is None:
        raise ValueError(f"restyle target {target_id!r} not found")
    updates: dict[str, Any] = {}
    if "style" in op and op["style"] is not None:
        if not isinstance(op["style"], dict):
            raise ValueError("restyle 'style' must be an object")
        updates.update(op["style"])
    for key in STYLE_FIELDS:
        if key in op:
            updates[key] = op[key]
    node.style = node.style.merged_with(updates)


@register_op("transform")
def _op_transform(scene: Scene, op: dict[str, Any]) -> None:
    target_id = str(op["target"])
    node = scene.find_node(target_id)
    if node is None:
        raise ValueError(f"transform target {target_id!r} not found")
    t_spec = {
        k: v
        for k, v in op.items()
        if k in ("matrix", "translate", "rotate", "scale", "pivot", "skew_x", "skew_y")
    }
    delta = Transform2D.from_any(t_spec)
    if bool(op.get("replace", False)):
        node.transform = delta
    else:
        node.transform = delta.compose(node.transform)


@register_op("remove")
def _op_remove(scene: Scene, op: dict[str, Any]) -> None:
    scene.remove_node(str(op["target"]))


@register_op("reorder")
def _op_reorder(scene: Scene, op: dict[str, Any]) -> None:
    target_id = str(op["target"])
    found = scene.find_node_with_parent(target_id)
    if found is None:
        raise ValueError(f"reorder target {target_id!r} not found")
    node, current_parent = found

    if current_parent is None:
        # Reorder a top-level layer
        scene.layers = [layer for layer in scene.layers if layer.id != target_id]
        position = op.get("position")
        if position == "back":
            scene.layers.insert(0, node)  # type: ignore[arg-type]
        elif position == "front":
            scene.layers.append(node)  # type: ignore[arg-type]
        elif "index" in op:
            scene.layers.insert(int(op["index"]), node)  # type: ignore[arg-type]
        else:
            scene.layers.append(node)  # type: ignore[arg-type]
        return

    current_parent.children = [c for c in current_parent.children if c.id != target_id]
    if op.get("parent") is not None:
        dest = scene.find_node(str(op["parent"]))
        if not isinstance(dest, GroupNode):
            raise ValueError(f"reorder destination parent {op['parent']!r} is not a layer or group")
    elif op.get("layer") is not None:
        dest = scene.ensure_layer(str(op["layer"]))
    else:
        dest = current_parent

    position = op.get("position")
    if position == "back":
        dest.children.insert(0, node)
    elif position == "front":
        dest.children.append(node)
    elif "index" in op:
        dest.children.insert(int(op["index"]), node)
    else:
        dest.children.append(node)


def _reassign_cloned_ids(data: dict[str, Any], scene: Scene, root_id: str | None) -> None:
    if root_id is not None:
        data["id"] = root_id
    else:
        data["id"] = scene.next_id(str(data.get("kind", "node")))
    for child in data.get("children", []):
        _reassign_cloned_ids(child, scene, None)


@register_op("clone")
def _op_clone(scene: Scene, op: dict[str, Any]) -> None:
    target_id = str(op["target"])
    found = scene.find_node_with_parent(target_id)
    if found is None:
        raise ValueError(f"clone target {target_id!r} not found")
    source, source_parent = found
    cloned_dict = deepcopy(source.to_dict())
    desired_id = str(op["id"]) if op.get("id") is not None else None
    _reassign_cloned_ids(cloned_dict, scene, desired_id)
    cloned = node_from_dict(cloned_dict)

    if "transform" in op and op["transform"] is not None:
        delta = Transform2D.from_any(op["transform"])
        cloned.transform = delta.compose(cloned.transform)
    style_updates = _extract_style(op).to_dict()
    if style_updates:
        cloned.style = cloned.style.merged_with(style_updates)

    if isinstance(cloned, LayerNode):
        scene.layers.append(cloned)
        return

    parent_id = (
        str(op["parent"])
        if op.get("parent") is not None
        else (source_parent.id if source_parent is not None and op.get("layer") is None else None)
    )
    layer_id = str(op.get("layer", "main"))
    index = int(op["index"]) if op.get("index") is not None else None
    scene.add_node(cloned, layer_id=layer_id, parent_id=parent_id, index=index)


@register_op("set_palette")
def _op_set_palette(scene: Scene, op: dict[str, Any]) -> None:
    colors = op["colors"]
    if not isinstance(colors, dict):
        raise ValueError("set_palette 'colors' must be an object")
    for k, v in colors.items():
        scene.palette[str(k)] = str(v)


@register_op("set_canvas")
def _op_set_canvas(scene: Scene, op: dict[str, Any]) -> None:
    if "width" in op:
        w = float(op["width"])
        if w <= 0:
            raise ValueError(f"canvas width must be positive, got {w}")
        scene.width = w
    if "height" in op:
        h = float(op["height"])
        if h <= 0:
            raise ValueError(f"canvas height must be positive, got {h}")
        scene.height = h
    if "view_box" in op:
        vb = op["view_box"]
        if len(vb) != 4 or float(vb[2]) <= 0 or float(vb[3]) <= 0:
            raise ValueError(f"Invalid view_box: {vb!r}")
        scene.view_box = (float(vb[0]), float(vb[1]), float(vb[2]), float(vb[3]))
    if "background" in op:
        scene.background = op["background"]
    if "title" in op:
        scene.title = op["title"]
    if "description" in op:
        scene.description = op["description"]
