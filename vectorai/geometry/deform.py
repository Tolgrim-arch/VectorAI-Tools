"""Shape morphing, FFD lattice & parametric deformation, custom symmetry, and organic procedural geometry."""

from __future__ import annotations

import math
import random
from collections.abc import Callable
from typing import Any

from vectorai.geometry.path_ir import (
    ArcSegment,
    CubicBezier,
    EditablePath,
    LineSegment,
    QuadBezier,
    Subpath,
    parse_svg_path,
)
from vectorai.model.geometry import (
    BBox,
    Point2D,
    Transform2D,
    fmt_num,
    points_to_path_d,
    smooth_curve_path_d,
)
from vectorai.model.nodes import (
    CircleNode,
    EllipseNode,
    LineNode,
    PathNode,
    PolygonNode,
    PolylineNode,
    RectNode,
    VectorNode,
)


def node_to_editable_path(node: VectorNode, *, segments: int = 32) -> EditablePath:
    """Convert any geometric primitive node into an EditablePath in local coordinates."""
    if isinstance(node, PathNode):
        return parse_svg_path(node.d)
    if isinstance(node, LineNode):
        return EditablePath([Subpath([LineSegment(Point2D(node.x1, node.y1), Point2D(node.x2, node.y2))], closed=False)])
    if isinstance(node, PolylineNode):
        segs = [LineSegment(node.points[i], node.points[i + 1]) for i in range(len(node.points) - 1)]
        return EditablePath([Subpath(segs, closed=False)])
    if isinstance(node, PolygonNode):
        n = len(node.points)
        segs = [LineSegment(node.points[i], node.points[(i + 1) % n]) for i in range(n)] if n >= 2 else []
        return EditablePath([Subpath(segs, closed=True)])
    if isinstance(node, RectNode):
        x, y, w, h = node.x, node.y, node.width, node.height
        pts = [Point2D(x, y), Point2D(x + w, y), Point2D(x + w, y + h), Point2D(x, y + h)]
        segs = [LineSegment(pts[i], pts[(i + 1) % 4]) for i in range(4)]
        return EditablePath([Subpath(segs, closed=True)])
    if isinstance(node, CircleNode):
        pts = [
            Point2D(
                node.cx + node.r * math.cos(2.0 * math.pi * i / segments),
                node.cy + node.r * math.sin(2.0 * math.pi * i / segments),
            )
            for i in range(segments)
        ]
        segs = [LineSegment(pts[i], pts[(i + 1) % segments]) for i in range(segments)]
        return EditablePath([Subpath(segs, closed=True)])
    if isinstance(node, EllipseNode):
        pts = [
            Point2D(
                node.cx + node.rx * math.cos(2.0 * math.pi * i / segments),
                node.cy + node.ry * math.sin(2.0 * math.pi * i / segments),
            )
            for i in range(segments)
        ]
        segs = [LineSegment(pts[i], pts[(i + 1) % segments]) for i in range(segments)]
        return EditablePath([Subpath(segs, closed=True)])
    raise ValueError(f"Cannot convert node {node.id!r} of kind {node.kind!r} to EditablePath")


def resample_subpath_uniform(subpath: Subpath, count: int) -> list[Point2D]:
    """Resample a Subpath into `count` points spaced uniformly by arc length."""
    if count < 2:
        raise ValueError(f"resample count must be >= 2, got {count}")
    if subpath.closed:
        return [subpath.point_and_tangent_at_fraction(i / count)[0] for i in range(count)]
    return [subpath.point_and_tangent_at_fraction(i / (count - 1))[0] for i in range(count)]


def _align_closed_loop(a: list[Point2D], b: list[Point2D]) -> list[Point2D]:
    """Rotate (and optionally reverse) closed point loop `b` to minimize squared distance to `a`."""
    n = len(a)
    best_cost = float("inf")
    best_loop = b
    for candidate in (b, list(reversed(b))):
        for shift in range(n):
            cost = sum(
                (a[i].x - candidate[(i + shift) % n].x) ** 2
                + (a[i].y - candidate[(i + shift) % n].y) ** 2
                for i in range(n)
            )
            if cost < best_cost:
                best_cost = cost
                best_loop = [candidate[(i + shift) % n] for i in range(n)]
    return best_loop


def morph_paths(
    path_a: EditablePath,
    path_b: EditablePath,
    t: float,
    *,
    samples: int = 64,
    smooth: bool = False,
    precision: int = 3,
) -> str:
    """Interpolate smoothly between two compatible paths at parameter t in [0, 1]."""
    if not path_a.subpaths or not path_b.subpaths:
        raise ValueError("morph requires two non-empty paths")
    sp_a = path_a.subpaths[0]
    sp_b = path_b.subpaths[0]
    closed = sp_a.closed and sp_b.closed

    pts_a = resample_subpath_uniform(sp_a, samples)
    pts_b = resample_subpath_uniform(sp_b, samples)
    if closed:
        pts_b = _align_closed_loop(pts_a, pts_b)

    blended = [
        Point2D(
            pts_a[i].x + (pts_b[i].x - pts_a[i].x) * t,
            pts_a[i].y + (pts_b[i].y - pts_a[i].y) * t,
        )
        for i in range(samples)
    ]
    if smooth:
        return smooth_curve_path_d(blended, closed=closed, tension=0.2, precision=precision)
    return points_to_path_d(blended, closed=closed, precision=precision)


def _bernstein(n: int, i: int, u: float) -> float:
    return math.comb(n, i) * (u**i) * ((1.0 - u) ** (n - i))


def build_lattice_mapper(
    bbox: BBox,
    rows: int,
    cols: int,
    offsets: dict[tuple[int, int], tuple[float, float]],
) -> Callable[[Point2D], Point2D]:
    """Create a 2D Bernstein Free-Form Deformation (FFD) mapping function over bbox."""
    if rows < 2 or cols < 2:
        raise ValueError(f"lattice requires rows >= 2 and cols >= 2, got ({rows}, {cols})")
    w = bbox.width if bbox.width > 1e-9 else 1.0
    h = bbox.height if bbox.height > 1e-9 else 1.0
    m = rows - 1
    n = cols - 1

    def _map(pt: Point2D) -> Point2D:
        u = max(0.0, min(1.0, (pt.x - bbox.min_x) / w))
        v = max(0.0, min(1.0, (pt.y - bbox.min_y) / h))
        dx_total = 0.0
        dy_total = 0.0
        for r in range(rows):
            bv = _bernstein(m, r, v)
            for c in range(cols):
                off = offsets.get((r, c))
                if off is not None:
                    bu = _bernstein(n, c, u)
                    weight = bu * bv
                    dx_total += weight * off[0]
                    dy_total += weight * off[1]
        return Point2D(pt.x + dx_total, pt.y + dy_total)

    return _map


def deform_editable_path(
    path: EditablePath,
    mapper: Callable[[Point2D], Point2D],
) -> EditablePath:
    """Warp every anchor and Bezier handle in an EditablePath using `mapper`."""
    new_subpaths: list[Subpath] = []
    for sp in path.subpaths:
        new_segs = []
        for seg in sp.segments:
            if isinstance(seg, LineSegment):
                new_segs.append(LineSegment(mapper(seg.p0), mapper(seg.p1)))
            elif isinstance(seg, QuadBezier):
                new_segs.append(QuadBezier(mapper(seg.p0), mapper(seg.p1), mapper(seg.p2)))
            elif isinstance(seg, CubicBezier):
                new_segs.append(CubicBezier(mapper(seg.p0), mapper(seg.p1), mapper(seg.p2), mapper(seg.p3)))
            elif isinstance(seg, ArcSegment):
                # Subdivide arcs into line/curve segments so non-affine deformations preserve curvature
                pts = seg.sample(16)
                for i in range(len(pts) - 1):
                    new_segs.append(LineSegment(mapper(pts[i]), mapper(pts[i + 1])))
        new_subpaths.append(Subpath(new_segs, closed=sp.closed))
    return EditablePath(new_subpaths)


def build_parametric_warp(
    bbox: BBox,
    mode: str,
    params: dict[str, Any],
) -> Callable[[Point2D], Point2D]:
    """Build a parametric deformation mapper ('wave', 'bend', 'twist', 'taper')."""
    w = bbox.width if bbox.width > 1e-9 else 1.0
    h = bbox.height if bbox.height > 1e-9 else 1.0
    cx, cy = bbox.cx, bbox.cy

    if mode == "wave":
        amp = float(params.get("amplitude", 12.0))
        freq = float(params.get("frequency", 2.0))
        phase = float(params.get("phase", 0.0))
        axis = str(params.get("axis", "x"))

        def _wave(pt: Point2D) -> Point2D:
            if axis == "x":
                u = (pt.x - bbox.min_x) / w
                return Point2D(pt.x, pt.y + amp * math.sin(2.0 * math.pi * freq * u + phase))
            v = (pt.y - bbox.min_y) / h
            return Point2D(pt.x + amp * math.sin(2.0 * math.pi * freq * v + phase), pt.y)

        return _wave

    if mode == "twist":
        angle_rad = math.radians(float(params.get("angle", 45.0)))
        max_r = max(math.hypot(w * 0.5, h * 0.5), 1e-9)

        def _twist(pt: Point2D) -> Point2D:
            dx, dy = pt.x - cx, pt.y - cy
            r = math.hypot(dx, dy)
            theta = angle_rad * (r / max_r)
            c, s = math.cos(theta), math.sin(theta)
            return Point2D(cx + dx * c - dy * s, cy + dx * s + dy * c)

        return _twist

    if mode == "taper":
        amount = float(params.get("amount", 0.4))
        axis = str(params.get("axis", "y"))

        def _taper(pt: Point2D) -> Point2D:
            if axis == "y":
                v = (pt.y - bbox.min_y) / h
                scale = max(0.05, 1.0 - amount * (1.0 - v))
                return Point2D(cx + (pt.x - cx) * scale, pt.y)
            u = (pt.x - bbox.min_x) / w
            scale = max(0.05, 1.0 - amount * (1.0 - u))
            return Point2D(pt.x, cy + (pt.y - cy) * scale)

        return _taper

    if mode == "bend":
        strength = float(params.get("strength", 0.25))
        axis = str(params.get("axis", "x"))

        def _bend(pt: Point2D) -> Point2D:
            if axis == "x":
                u = ((pt.x - cx) / (w * 0.5))
                return Point2D(pt.x, pt.y + strength * h * (u * u))
            v = ((pt.y - cy) / (h * 0.5))
            return Point2D(pt.x + strength * w * (v * v), pt.y)

        return _bend

    raise ValueError(f"Unsupported deform mode {mode!r}; expected 'lattice', 'wave', 'twist', 'taper', or 'bend'")


def reflect_across_line(p1: Point2D, p2: Point2D) -> Transform2D:
    """Return an exact 2D affine reflection matrix across the infinite line through p1 and p2."""
    dx, dy = p2.x - p1.x, p2.y - p1.y
    len_sq = dx * dx + dy * dy
    if len_sq <= 1e-12:
        raise ValueError("Custom symmetry axis requires two distinct points")
    ux, uy = dx / math.sqrt(len_sq), dy / math.sqrt(len_sq)
    # Reflection matrix about unit vector (ux, uy) through origin:
    # [[2*ux^2 - 1, 2*ux*uy], [2*ux*uy, 2*uy^2 - 1]]
    a = 2.0 * ux * ux - 1.0
    b = 2.0 * ux * uy
    c = b
    d = 2.0 * uy * uy - 1.0
    refl = Transform2D(a, b, c, d, 0.0, 0.0)
    return Transform2D.translate(p1.x, p1.y).compose(refl).compose(Transform2D.translate(-p1.x, -p1.y))


# ---------------------------------------------------------------------------
# Deterministic Organic Procedural Geometry
# ---------------------------------------------------------------------------


def organic_blob_d(
    cx: float,
    cy: float,
    radius: float,
    *,
    lobes: int = 5,
    irregularity: float = 0.22,
    samples: int = 24,
    seed: int = 42,
    precision: int = 3,
) -> str:
    """Generate a smooth closed organic blob using seeded Fourier radial harmonics."""
    if radius <= 0:
        raise ValueError(f"organic blob radius must be positive, got {radius}")
    if samples < 6:
        raise ValueError(f"organic blob requires samples >= 6, got {samples}")
    rng = random.Random(seed)
    p1 = rng.uniform(0.0, 2.0 * math.pi)
    p2 = rng.uniform(0.0, 2.0 * math.pi)
    p3 = rng.uniform(0.0, 2.0 * math.pi)
    irr = max(0.0, min(0.75, float(irregularity)))

    pts: list[Point2D] = []
    for i in range(samples):
        theta = 2.0 * math.pi * i / samples
        mod = (
            1.0
            + irr * 0.6 * math.sin(lobes * theta + p1)
            + irr * 0.3 * math.sin((lobes + 2) * theta + p2)
            + irr * 0.15 * math.cos(max(2, lobes - 1) * theta + p3)
        )
        r = radius * max(0.2, mod)
        pts.append(Point2D(cx + r * math.cos(theta), cy + r * math.sin(theta)))
    return smooth_curve_path_d(pts, closed=True, tension=0.22, precision=precision)


def organic_wave_d(
    x0: float,
    y0: float,
    x1: float,
    y1: float,
    *,
    amplitude: float = 20.0,
    cycles: float = 2.5,
    irregularity: float = 0.25,
    samples: int = 24,
    seed: int = 42,
    precision: int = 3,
) -> str:
    """Generate an organic open flowing curve between (x0, y0) and (x1, y1)."""
    if samples < 3:
        raise ValueError("organic wave requires samples >= 3")
    rng = random.Random(seed)
    p1 = rng.uniform(0.0, 2.0 * math.pi)
    p2 = rng.uniform(0.0, 2.0 * math.pi)

    dx, dy = x1 - x0, y1 - y0
    dist = math.hypot(dx, dy)
    nx, ny = (-dy / dist, dx / dist) if dist > 1e-9 else (0.0, -1.0)

    pts: list[Point2D] = []
    for i in range(samples):
        t = i / (samples - 1)
        envelope = math.sin(math.pi * t)
        offset = amplitude * envelope * (
            math.sin(2.0 * math.pi * cycles * t + p1)
            + irregularity * math.sin(2.0 * math.pi * (cycles * 2.3) * t + p2)
        )
        pts.append(Point2D(x0 + dx * t + nx * offset, y0 + dy * t + ny * offset))
    return smooth_curve_path_d(pts, closed=False, tension=0.25, precision=precision)


def organic_branch_d(
    x: float,
    y: float,
    length: float,
    angle_deg: float = -90.0,
    *,
    depth: int = 4,
    spread_deg: float = 28.0,
    decay: float = 0.72,
    seed: int = 42,
    precision: int = 3,
) -> str:
    """Generate a deterministic recursive organic branching multi-subpath SVG string."""
    if depth < 1 or depth > 8:
        raise ValueError(f"organic branch depth must be in 1..8, got {depth}")
    rng = random.Random(seed)
    segments: list[str] = []

    def _grow(bx: float, by: float, ln: float, ang: float, level: int) -> None:
        if level <= 0 or ln <= 1.0:
            return
        rad = math.radians(ang)
        ex = bx + ln * math.cos(rad)
        ey = by + ln * math.sin(rad)
        # Slight organic curve via quadratic midpoint
        mx = (bx + ex) * 0.5 + rng.uniform(-ln * 0.08, ln * 0.08)
        my = (by + ey) * 0.5 + rng.uniform(-ln * 0.08, ln * 0.08)
        segments.append(
            f"M {fmt_num(bx, precision)} {fmt_num(by, precision)} "
            f"Q {fmt_num(mx, precision)} {fmt_num(my, precision)} "
            f"{fmt_num(ex, precision)} {fmt_num(ey, precision)}"
        )
        jitter_l = rng.uniform(-6.0, 6.0)
        jitter_r = rng.uniform(-6.0, 6.0)
        _grow(ex, ey, ln * decay, ang - spread_deg + jitter_l, level - 1)
        _grow(ex, ey, ln * decay, ang + spread_deg + jitter_r, level - 1)

    _grow(x, y, length, angle_deg, depth)
    return " ".join(segments)
