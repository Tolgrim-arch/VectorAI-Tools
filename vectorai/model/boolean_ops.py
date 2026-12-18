"""Deterministic 2D boolean and offset operations on closed vector shapes (optional shapely backend)."""

from __future__ import annotations

import math
from typing import Any

from vectorai.model.geometry import (
    _PATH_TOKEN_RE,
    Point2D,
    Transform2D,
    _sample_cubic,
    _sample_quad,
    fmt_num,
)
from vectorai.model.nodes import (
    CircleNode,
    EllipseNode,
    GroupNode,
    PathNode,
    PolygonNode,
    RectNode,
    VectorNode,
)

VALID_BOOLEAN_MODES = frozenset({"union", "difference", "intersection", "xor"})
VALID_JOIN_STYLES = frozenset({"round", "miter", "bevel"})


def _require_shapely() -> Any:
    try:
        import shapely
        import shapely.geometry
        import shapely.ops
    except ImportError as exc:
        raise RuntimeError(
            "Boolean and offset operations require 'shapely'. "
            "Install with: pip install 'vectorai-tools[boolean]'"
        ) from exc
    return shapely


def _sample_ellipse_ring(
    cx: float, cy: float, rx: float, ry: float, segments: int
) -> list[tuple[float, float]]:
    return [
        (
            cx + rx * math.cos(2.0 * math.pi * i / segments),
            cy + ry * math.sin(2.0 * math.pi * i / segments),
        )
        for i in range(segments)
    ]


def _sample_rounded_rect_ring(
    x: float, y: float, w: float, h: float, rx: float, ry: float, corner_steps: int = 8
) -> list[tuple[float, float]]:
    rx = min(rx, w / 2.0)
    ry = min(ry, h / 2.0)
    if rx <= 0 or ry <= 0:
        return [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]
    corners = [
        (x + w - rx, y + ry, -math.pi / 2.0, 0.0),
        (x + w - rx, y + h - ry, 0.0, math.pi / 2.0),
        (x + rx, y + h - ry, math.pi / 2.0, math.pi),
        (x + rx, y + ry, math.pi, 1.5 * math.pi),
    ]
    pts: list[tuple[float, float]] = []
    for ccx, ccy, a0, a1 in corners:
        for i in range(corner_steps + 1):
            a = a0 + (a1 - a0) * (i / corner_steps)
            pts.append((ccx + rx * math.cos(a), ccy + ry * math.sin(a)))
    return pts


def _sample_path_subpaths(d: str, curve_steps: int = 16) -> list[list[tuple[float, float]]]:
    """Flatten an SVG path `d` string into polygonal subpaths."""
    tokens = _PATH_TOKEN_RE.findall(d)
    if not tokens:
        return []

    subpaths: list[list[tuple[float, float]]] = []
    current: list[tuple[float, float]] = []
    idx = 0
    n = len(tokens)
    cmd = ""
    cx, cy = 0.0, 0.0
    sx, sy = 0.0, 0.0
    last_ctrl: Point2D | None = None
    last_cmd = ""

    def is_cmd(tok: str) -> bool:
        return len(tok) == 1 and tok.isalpha()

    def next_float() -> float:
        nonlocal idx
        if idx >= n or is_cmd(tokens[idx]):
            raise ValueError(f"Unexpected end of parameters for SVG path command {cmd!r}")
        val = float(tokens[idx])
        idx += 1
        return val

    while idx < n:
        if is_cmd(tokens[idx]):
            cmd = tokens[idx]
            idx += 1
        if cmd in ("Z", "z"):
            cx, cy = sx, sy
            if current:
                subpaths.append(current)
                current = []
            last_ctrl = None
            last_cmd = cmd
            continue

        rel = cmd.islower()
        upper = cmd.upper()

        if upper == "M":
            if current:
                subpaths.append(current)
            x, y = next_float(), next_float()
            cx, cy = (cx + x, cy + y) if rel else (x, y)
            sx, sy = cx, cy
            current = [(cx, cy)]
            last_ctrl = None
            last_cmd = cmd
            cmd = "l" if rel else "L"
        elif upper == "L":
            x, y = next_float(), next_float()
            cx, cy = (cx + x, cy + y) if rel else (x, y)
            current.append((cx, cy))
            last_ctrl = None
            last_cmd = cmd
        elif upper == "H":
            x = next_float()
            cx = cx + x if rel else x
            current.append((cx, cy))
            last_ctrl = None
            last_cmd = cmd
        elif upper == "V":
            y = next_float()
            cy = cy + y if rel else y
            current.append((cx, cy))
            last_ctrl = None
            last_cmd = cmd
        elif upper == "C":
            x1, y1 = next_float(), next_float()
            x2, y2 = next_float(), next_float()
            x, y = next_float(), next_float()
            p0 = Point2D(cx, cy)
            if rel:
                p1 = Point2D(cx + x1, cy + y1)
                p2 = Point2D(cx + x2, cy + y2)
                p3 = Point2D(cx + x, cy + y)
            else:
                p1, p2, p3 = Point2D(x1, y1), Point2D(x2, y2), Point2D(x, y)
            current.extend((p.x, p.y) for p in _sample_cubic(p0, p1, p2, p3, steps=curve_steps))
            cx, cy = p3.x, p3.y
            last_ctrl = p2
            last_cmd = cmd
        elif upper == "S":
            x2, y2 = next_float(), next_float()
            x, y = next_float(), next_float()
            p0 = Point2D(cx, cy)
            if last_cmd.upper() in ("C", "S") and last_ctrl is not None:
                p1 = Point2D(2 * cx - last_ctrl.x, 2 * cy - last_ctrl.y)
            else:
                p1 = p0
            if rel:
                p2 = Point2D(cx + x2, cy + y2)
                p3 = Point2D(cx + x, cy + y)
            else:
                p2, p3 = Point2D(x2, y2), Point2D(x, y)
            current.extend((p.x, p.y) for p in _sample_cubic(p0, p1, p2, p3, steps=curve_steps))
            cx, cy = p3.x, p3.y
            last_ctrl = p2
            last_cmd = cmd
        elif upper == "Q":
            x1, y1 = next_float(), next_float()
            x, y = next_float(), next_float()
            p0 = Point2D(cx, cy)
            if rel:
                p1 = Point2D(cx + x1, cy + y1)
                p2 = Point2D(cx + x, cy + y)
            else:
                p1, p2 = Point2D(x1, y1), Point2D(x, y)
            current.extend((p.x, p.y) for p in _sample_quad(p0, p1, p2, steps=curve_steps))
            cx, cy = p2.x, p2.y
            last_ctrl = p1
            last_cmd = cmd
        elif upper == "T":
            x, y = next_float(), next_float()
            p0 = Point2D(cx, cy)
            if last_cmd.upper() in ("Q", "T") and last_ctrl is not None:
                p1 = Point2D(2 * cx - last_ctrl.x, 2 * cy - last_ctrl.y)
            else:
                p1 = p0
            p2 = Point2D(cx + x, cy + y) if rel else Point2D(x, y)
            current.extend((p.x, p.y) for p in _sample_quad(p0, p1, p2, steps=curve_steps))
            cx, cy = p2.x, p2.y
            last_ctrl = p1
            last_cmd = cmd
        elif upper == "A":
            _rx, _ry = next_float(), next_float()
            _rot = next_float()
            _large = next_float()
            _sweep = next_float()
            x, y = next_float(), next_float()
            cx, cy = (cx + x, cy + y) if rel else (x, y)
            current.append((cx, cy))
            last_ctrl = None
            last_cmd = cmd
        else:
            raise ValueError(f"Unsupported SVG path command {cmd!r}")

    if current:
        subpaths.append(current)
    return subpaths


def _transform_ring(
    ring: list[tuple[float, float]], transform: Transform2D
) -> list[tuple[float, float]]:
    if transform.is_identity():
        return ring
    return [(pt.x, pt.y) for pt in (transform.apply(Point2D(x, y)) for x, y in ring)]


def node_to_shapely(
    node: VectorNode,
    parent_transform: Transform2D | None = None,
    *,
    segments: int = 48,
) -> Any:
    """Convert a closed VectorNode (or GroupNode of closed shapes) to a Shapely geometry."""
    shapely = _require_shapely()
    combined = (
        parent_transform.compose(node.transform)
        if parent_transform is not None
        else node.transform
    )

    if isinstance(node, GroupNode):
        geoms = [
            node_to_shapely(child, combined, segments=segments)
            for child in node.children
            if child.visible
        ]
        geoms = [g for g in geoms if not g.is_empty]
        if not geoms:
            return shapely.geometry.GeometryCollection()
        return shapely.ops.unary_union(geoms)

    if isinstance(node, RectNode):
        rx = node.rx if node.rx is not None else (node.ry or 0.0)
        ry = node.ry if node.ry is not None else rx
        ring = _sample_rounded_rect_ring(node.x, node.y, node.width, node.height, rx, ry)
        return shapely.geometry.Polygon(_transform_ring(ring, combined)).buffer(0)

    if isinstance(node, CircleNode):
        ring = _sample_ellipse_ring(node.cx, node.cy, node.r, node.r, segments)
        return shapely.geometry.Polygon(_transform_ring(ring, combined)).buffer(0)

    if isinstance(node, EllipseNode):
        ring = _sample_ellipse_ring(node.cx, node.cy, node.rx, node.ry, segments)
        return shapely.geometry.Polygon(_transform_ring(ring, combined)).buffer(0)

    if isinstance(node, PolygonNode):
        ring = [(p.x, p.y) for p in node.points]
        if len(ring) < 3:
            raise ValueError(f"Polygon {node.id!r} needs at least 3 points for boolean ops")
        return shapely.geometry.Polygon(_transform_ring(ring, combined)).buffer(0)

    if isinstance(node, PathNode):
        subpaths = [sp for sp in _sample_path_subpaths(node.d) if len(sp) >= 3]
        if not subpaths:
            raise ValueError(f"Path {node.id!r} has no closed polygonal subpaths for boolean ops")
        polys = [
            shapely.geometry.Polygon(_transform_ring(sp, combined)).buffer(0)
            for sp in subpaths
        ]
        # Combine subpaths with symmetric difference to honor evenodd holes naturally
        acc = polys[0]
        for p in polys[1:]:
            acc = acc.symmetric_difference(p)
        return acc.buffer(0)

    raise ValueError(
        f"Node {node.id!r} of kind {node.kind!r} is not a closed shape supported by boolean/offset ops"
    )


def _ring_to_svg_subpath(coords: Any, precision: int) -> str:
    pts = list(coords)
    if len(pts) > 1 and pts[0] == pts[-1]:
        pts = pts[:-1]
    if len(pts) < 3:
        return ""
    parts = [f"M {fmt_num(pts[0][0], precision)} {fmt_num(pts[0][1], precision)}"]
    for x, y in pts[1:]:
        parts.append(f"L {fmt_num(x, precision)} {fmt_num(y, precision)}")
    parts.append("Z")
    return " ".join(parts)


def shapely_to_svg_path(geom: Any, *, precision: int = 3) -> tuple[str, bool]:
    """Convert a Shapely Polygon/MultiPolygon into an SVG path `d` string and `has_holes` flag."""
    if geom.is_empty:
        return "", False

    polys: list[Any] = []
    gtype = geom.geom_type
    if gtype == "Polygon":
        polys = [geom]
    elif gtype == "MultiPolygon":
        polys = list(geom.geoms)
    elif gtype == "GeometryCollection":
        polys = [g for g in geom.geoms if g.geom_type in ("Polygon", "MultiPolygon")]
        flat: list[Any] = []
        for g in polys:
            if g.geom_type == "MultiPolygon":
                flat.extend(g.geoms)
            else:
                flat.append(g)
        polys = flat

    subpaths: list[str] = []
    has_holes = False
    for poly in polys:
        ext = _ring_to_svg_subpath(poly.exterior.coords, precision)
        if ext:
            subpaths.append(ext)
        for interior in poly.interiors:
            hole = _ring_to_svg_subpath(interior.coords, precision)
            if hole:
                subpaths.append(hole)
                has_holes = True
    return " ".join(subpaths), has_holes


def boolean_nodes(
    nodes_with_transforms: list[tuple[VectorNode, Transform2D]],
    mode: str,
    *,
    segments: int = 48,
    precision: int = 3,
) -> tuple[str, bool]:
    """Compute a deterministic boolean combination of 2+ closed vector nodes."""
    if mode not in VALID_BOOLEAN_MODES:
        raise ValueError(
            f"Invalid boolean mode {mode!r}; expected one of {sorted(VALID_BOOLEAN_MODES)}"
        )
    if len(nodes_with_transforms) < 2:
        raise ValueError("Boolean operations require at least 2 target nodes")

    geoms = [
        node_to_shapely(node, p_world, segments=segments)
        for node, p_world in nodes_with_transforms
    ]
    acc = geoms[0]
    for g in geoms[1:]:
        if mode == "union":
            acc = acc.union(g)
        elif mode == "difference":
            acc = acc.difference(g)
        elif mode == "intersection":
            acc = acc.intersection(g)
        elif mode == "xor":
            acc = acc.symmetric_difference(g)
    return shapely_to_svg_path(acc, precision=precision)


def offset_node(
    node: VectorNode,
    parent_transform: Transform2D,
    distance: float,
    *,
    join_style: str = "round",
    segments: int = 48,
    precision: int = 3,
) -> tuple[str, bool]:
    """Compute an outward (distance > 0) or inward (distance < 0) offset of a closed shape."""
    if join_style not in VALID_JOIN_STYLES:
        raise ValueError(
            f"Invalid offset join_style {join_style!r}; expected one of {sorted(VALID_JOIN_STYLES)}"
        )
    geom = node_to_shapely(node, parent_transform, segments=segments)
    buffered = geom.buffer(float(distance), join_style=join_style, quad_segs=max(4, segments // 4))
    return shapely_to_svg_path(buffered, precision=precision)
