"""High-level curve builders, fillet/chamfer, simplification, smoothing, extrusion, and variable strokes."""

from __future__ import annotations

import math
from collections.abc import Sequence

from vectorai.model.geometry import Point2D, fmt_num, points_to_path_d, smooth_curve_path_d


def bezier_path_d(
    points: Sequence[Point2D],
    *,
    degree: str = "cubic",
    closed: bool = False,
    precision: int = 3,
) -> str:
    """Build an explicit quadratic or cubic Bezier SVG path from control points.

    - quadratic: expects 2*k + 1 points (start, ctrl, end, ctrl, end, ...)
    - cubic: expects 3*k + 1 points (start, c1, c2, end, c1, c2, end, ...)
    """
    n = len(points)
    if degree == "quadratic":
        if n < 3 or (n - 1) % 2 != 0:
            raise ValueError(f"Quadratic bezier requires 2*k + 1 points (>=3), got {n}")
        parts = [f"M {fmt_num(points[0].x, precision)} {fmt_num(points[0].y, precision)}"]
        for i in range(1, n, 2):
            c, e = points[i], points[i + 1]
            parts.append(
                f"Q {fmt_num(c.x, precision)} {fmt_num(c.y, precision)} "
                f"{fmt_num(e.x, precision)} {fmt_num(e.y, precision)}"
            )
    elif degree == "cubic":
        if n < 4 or (n - 1) % 3 != 0:
            raise ValueError(f"Cubic bezier requires 3*k + 1 points (>=4), got {n}")
        parts = [f"M {fmt_num(points[0].x, precision)} {fmt_num(points[0].y, precision)}"]
        for i in range(1, n, 3):
            c1, c2, e = points[i], points[i + 1], points[i + 2]
            parts.append(
                f"C {fmt_num(c1.x, precision)} {fmt_num(c1.y, precision)} "
                f"{fmt_num(c2.x, precision)} {fmt_num(c2.y, precision)} "
                f"{fmt_num(e.x, precision)} {fmt_num(e.y, precision)}"
            )
    else:
        raise ValueError(f"Bezier degree must be 'quadratic' or 'cubic', got {degree!r}")

    if closed:
        parts.append("Z")
    return " ".join(parts)


def spline_path_d(
    points: Sequence[Point2D],
    *,
    mode: str = "catmull_rom",
    tension: float = 0.25,
    closed: bool = False,
    precision: int = 3,
) -> str:
    """Interpolate a C1-continuous spline through intuitive control points."""
    if mode not in ("catmull_rom", "cardinal", "natural"):
        raise ValueError(f"Spline mode must be 'catmull_rom', 'cardinal', or 'natural', got {mode!r}")
    if mode == "cardinal":
        # Cardinal tension s in [0, 1]: tangent scale = (1 - s) / 2, cubic handle = scale / 3
        eff_tension = max(0.0, min(1.0, (1.0 - tension) / 6.0))
        return smooth_curve_path_d(points, closed=closed, tension=eff_tension, precision=precision)
    if mode == "natural":
        # Natural cubic-like smoothness using centripetal tension 1/6
        return smooth_curve_path_d(points, closed=closed, tension=1.0 / 6.0, precision=precision)
    return smooth_curve_path_d(points, closed=closed, tension=tension, precision=precision)


def fillet_polygon_d(
    points: Sequence[Point2D],
    radius: float,
    *,
    closed: bool = True,
    precision: int = 3,
) -> str:
    """Round polygon/polyline corners with exact tangent circular arcs clamped to prevent inversion."""
    pts = list(points)
    n = len(pts)
    if n < 3:
        return points_to_path_d(pts, closed=closed, precision=precision)
    if radius < 0:
        raise ValueError(f"fillet radius must be >= 0, got {radius}")
    if radius == 0:
        return points_to_path_d(pts, closed=closed, precision=precision)

    parts: list[str] = []
    start_index = 0 if closed else 1
    end_index = n if closed else n - 1

    if not closed:
        parts.append(f"M {fmt_num(pts[0].x, precision)} {fmt_num(pts[0].y, precision)}")

    first_entry: Point2D | None = None
    for i in range(start_index, end_index):
        p_prev = pts[(i - 1) % n]
        p_curr = pts[i]
        p_next = pts[(i + 1) % n]

        v1x, v1y = p_prev.x - p_curr.x, p_prev.y - p_curr.y
        v2x, v2y = p_next.x - p_curr.x, p_next.y - p_curr.y
        len1 = math.hypot(v1x, v1y)
        len2 = math.hypot(v2x, v2y)

        if len1 <= 1e-9 or len2 <= 1e-9:
            cmd = "M" if not parts else "L"
            parts.append(f"{cmd} {fmt_num(p_curr.x, precision)} {fmt_num(p_curr.y, precision)}")
            continue

        u1x, u1y = v1x / len1, v1y / len1
        u2x, u2y = v2x / len2, v2y / len2
        dot = max(-1.0, min(1.0, u1x * u2x + u1y * u2y))
        angle = math.acos(dot)

        if angle <= 1e-5 or abs(angle - math.pi) <= 1e-5:
            cmd = "M" if not parts else "L"
            parts.append(f"{cmd} {fmt_num(p_curr.x, precision)} {fmt_num(p_curr.y, precision)}")
            continue

        tan_half = math.tan(angle / 2.0)
        max_dist = min(len1, len2) * 0.49
        dist = min(radius / tan_half, max_dist)
        eff_r = dist * tan_half

        entry = Point2D(p_curr.x + u1x * dist, p_curr.y + u1y * dist)
        exit_pt = Point2D(p_curr.x + u2x * dist, p_curr.y + u2y * dist)

        if not parts:
            first_entry = entry
            parts.append(f"M {fmt_num(entry.x, precision)} {fmt_num(entry.y, precision)}")
        else:
            parts.append(f"L {fmt_num(entry.x, precision)} {fmt_num(entry.y, precision)}")

        # Cross product determines arc sweep direction in SVG (y-down) coordinates
        cross = u1x * u2y - u1y * u2x
        sweep = 0 if cross > 0 else 1
        fr = fmt_num(eff_r, precision)
        parts.append(
            f"A {fr} {fr} 0 0 {sweep} {fmt_num(exit_pt.x, precision)} {fmt_num(exit_pt.y, precision)}"
        )

    if not closed:
        parts.append(f"L {fmt_num(pts[-1].x, precision)} {fmt_num(pts[-1].y, precision)}")
    else:
        if first_entry is not None:
            parts.append("Z")
    return " ".join(parts)


def chamfer_polygon_d(
    points: Sequence[Point2D],
    distance: float,
    *,
    closed: bool = True,
    precision: int = 3,
) -> str:
    """Bevel (chamfer) polygon/polyline corners by cutting `distance` along adjacent edges."""
    pts = list(points)
    n = len(pts)
    if n < 3 or distance == 0:
        return points_to_path_d(pts, closed=closed, precision=precision)
    if distance < 0:
        raise ValueError(f"chamfer distance must be >= 0, got {distance}")

    out_pts: list[Point2D] = []
    if not closed:
        out_pts.append(pts[0])

    start_index = 0 if closed else 1
    end_index = n if closed else n - 1
    for i in range(start_index, end_index):
        p_prev = pts[(i - 1) % n]
        p_curr = pts[i]
        p_next = pts[(i + 1) % n]

        v1x, v1y = p_prev.x - p_curr.x, p_prev.y - p_curr.y
        v2x, v2y = p_next.x - p_curr.x, p_next.y - p_curr.y
        len1 = math.hypot(v1x, v1y)
        len2 = math.hypot(v2x, v2y)
        if len1 <= 1e-9 or len2 <= 1e-9:
            out_pts.append(p_curr)
            continue
        d1 = min(distance, len1 * 0.49)
        d2 = min(distance, len2 * 0.49)
        out_pts.append(Point2D(p_curr.x + (v1x / len1) * d1, p_curr.y + (v1y / len1) * d1))
        out_pts.append(Point2D(p_curr.x + (v2x / len2) * d2, p_curr.y + (v2y / len2) * d2))

    if not closed:
        out_pts.append(pts[-1])
    return points_to_path_d(out_pts, closed=closed, precision=precision)


def simplify_points(points: Sequence[Point2D], tolerance: float) -> list[Point2D]:
    """Simplify a polyline using the exact Ramer-Douglas-Peucker algorithm."""
    if tolerance < 0:
        raise ValueError(f"simplify tolerance must be >= 0, got {tolerance}")
    pts = list(points)
    if len(pts) <= 2 or tolerance == 0:
        return pts

    def _perp_dist(p: Point2D, a: Point2D, b: Point2D) -> float:
        dx, dy = b.x - a.x, b.y - a.y
        denom = math.hypot(dx, dy)
        if denom <= 1e-12:
            return p.distance_to(a)
        return abs(dy * p.x - dx * p.y + b.x * a.y - b.y * a.x) / denom

    def _rdp(seq: list[Point2D]) -> list[Point2D]:
        if len(seq) <= 2:
            return seq
        a, b = seq[0], seq[-1]
        max_d = -1.0
        idx = 0
        for i in range(1, len(seq) - 1):
            d = _perp_dist(seq[i], a, b)
            if d > max_d:
                max_d = d
                idx = i
        if max_d > tolerance:
            left = _rdp(seq[: idx + 1])
            right = _rdp(seq[idx:])
            return left[:-1] + right
        return [a, b]

    return _rdp(pts)


def smooth_points_chaikin(
    points: Sequence[Point2D],
    *,
    iterations: int = 2,
    closed: bool = True,
) -> list[Point2D]:
    """Smooth a polygon/polyline via Chaikin corner-cutting subdivision."""
    if iterations < 0:
        raise ValueError(f"smooth iterations must be >= 0, got {iterations}")
    pts = list(points)
    for _ in range(iterations):
        n = len(pts)
        if n < 3:
            break
        nxt: list[Point2D] = []
        if not closed:
            nxt.append(pts[0])
        edge_count = n if closed else n - 1
        for i in range(edge_count):
            a = pts[i]
            b = pts[(i + 1) % n]
            nxt.append(Point2D(0.75 * a.x + 0.25 * b.x, 0.75 * a.y + 0.25 * b.y))
            nxt.append(Point2D(0.25 * a.x + 0.75 * b.x, 0.25 * a.y + 0.75 * b.y))
        if not closed:
            nxt.append(pts[-1])
        pts = nxt
    return pts


def extrude_contour_paths(
    points: Sequence[Point2D],
    dx: float,
    dy: float,
    *,
    closed: bool = True,
    precision: int = 3,
) -> tuple[list[str], str]:
    """Extrude a 2D contour by (dx, dy), returning (side_face_paths, shifted_front_path)."""
    pts = list(points)
    n = len(pts)
    if n < 2:
        raise ValueError("extrude requires at least 2 points")

    shifted = [Point2D(p.x + dx, p.y + dy) for p in pts]
    side_paths: list[str] = []
    edge_count = n if closed else n - 1
    for i in range(edge_count):
        a0, a1 = pts[i], pts[(i + 1) % n]
        b0, b1 = shifted[i], shifted[(i + 1) % n]
        quad = [a0, a1, b1, b0]
        side_paths.append(points_to_path_d(quad, closed=True, precision=precision))

    front_path = points_to_path_d(shifted, closed=closed, precision=precision)
    return side_paths, front_path


def variable_stroke_path_d(
    points: Sequence[Point2D],
    widths: Sequence[float] | float,
    *,
    cap: str = "flat",
    closed: bool = False,
    precision: int = 3,
) -> str:
    """Generate a closed variable-width stroke contour with 'flat', 'round', or 'pointed' caps."""
    if cap not in ("flat", "round", "pointed"):
        raise ValueError(f"variable_stroke cap must be 'flat', 'round', or 'pointed', got {cap!r}")
    pts = list(points)
    n = len(pts)
    if n < 2:
        raise ValueError(f"variable_stroke requires at least 2 points, got {n}")
    if isinstance(widths, (int, float)):
        w_list = [float(widths)] * n
    else:
        w_list = [float(w) for w in widths]
        if len(w_list) != n:
            raise ValueError(f"widths length ({len(w_list)}) must match points length ({n})")
    if any(w < 0 for w in w_list):
        raise ValueError("variable_stroke widths must be >= 0")

    left: list[Point2D] = []
    right: list[Point2D] = []
    tangents: list[Point2D] = []

    for i in range(n):
        p_prev = pts[(i - 1) % n] if closed else pts[max(0, i - 1)]
        p_next = pts[(i + 1) % n] if closed else pts[min(n - 1, i + 1)]
        tx, ty = p_next.x - p_prev.x, p_next.y - p_prev.y
        ln = math.hypot(tx, ty)
        ux, uy = (tx / ln, ty / ln) if ln > 1e-9 else (1.0, 0.0)
        nx, ny = -uy, ux
        tangents.append(Point2D(ux, uy))
        hw = w_list[i] * 0.5
        left.append(Point2D(pts[i].x + nx * hw, pts[i].y + ny * hw))
        right.append(Point2D(pts[i].x - nx * hw, pts[i].y - ny * hw))

    if closed:
        outer = points_to_path_d(left, closed=True, precision=precision)
        inner = points_to_path_d(list(reversed(right)), closed=True, precision=precision)
        return f"{outer} {inner}"

    end_cap_pts: list[Point2D] = []
    start_cap_pts: list[Point2D] = []

    if cap == "pointed":
        if w_list[-1] > 0:
            end_cap_pts.append(
                Point2D(
                    pts[-1].x + tangents[-1].x * w_list[-1] * 0.75,
                    pts[-1].y + tangents[-1].y * w_list[-1] * 0.75,
                )
            )
        if w_list[0] > 0:
            start_cap_pts.append(
                Point2D(
                    pts[0].x - tangents[0].x * w_list[0] * 0.75,
                    pts[0].y - tangents[0].y * w_list[0] * 0.75,
                )
            )
    elif cap == "round":
        # Semicircular end cap around pts[-1]
        hw_end = w_list[-1] * 0.5
        if hw_end > 1e-6:
            base_ang = math.atan2(left[-1].y - pts[-1].y, left[-1].x - pts[-1].x)
            for k in range(1, 6):
                a = base_ang - math.pi * (k / 6.0)
                end_cap_pts.append(Point2D(pts[-1].x + hw_end * math.cos(a), pts[-1].y + hw_end * math.sin(a)))
        hw_start = w_list[0] * 0.5
        if hw_start > 1e-6:
            base_ang = math.atan2(right[0].y - pts[0].y, right[0].x - pts[0].x)
            for k in range(1, 6):
                a = base_ang - math.pi * (k / 6.0)
                start_cap_pts.append(Point2D(pts[0].x + hw_start * math.cos(a), pts[0].y + hw_start * math.sin(a)))

    contour = left + end_cap_pts + list(reversed(right)) + start_cap_pts
    return points_to_path_d(contour, closed=True, precision=precision)
