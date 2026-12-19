"""Soft-corner geometry helper: converts sharp polygon/path tips into slightly rounded tips."""

from __future__ import annotations

import math

from vectorai.model.geometry import Point2D, fmt_num


def rounded_polygon_d(
    points: list[Point2D] | list[list[float]],
    *,
    radius: float = 4.0,
    closed: bool = True,
    precision: int = 2,
) -> str:
    """Convert a polygon or polyline into an SVG path with slightly rounded tips (no razor-sharp corners)."""
    pts = [p if isinstance(p, Point2D) else Point2D(float(p[0]), float(p[1])) for p in points]
    n = len(pts)
    if n < 2:
        return ""
    if n == 2 or radius <= 0.0:
        parts = [f"M {fmt_num(pts[0].x, precision)} {fmt_num(pts[0].y, precision)}"]
        for p in pts[1:]:
            parts.append(f"L {fmt_num(p.x, precision)} {fmt_num(p.y, precision)}")
        if closed:
            parts.append("Z")
        return " ".join(parts)

    r_req = float(radius)
    parts: list[str] = []

    for i in range(n):
        if not closed and (i == 0 or i == n - 1):
            cmd = "M" if i == 0 else "L"
            parts.append(f"{cmd} {fmt_num(pts[i].x, precision)} {fmt_num(pts[i].y, precision)}")
            continue

        p_prev = pts[(i - 1) % n]
        p_curr = pts[i]
        p_next = pts[(i + 1) % n]

        v1x, v1y = p_prev.x - p_curr.x, p_prev.y - p_curr.y
        v2x, v2y = p_next.x - p_curr.x, p_next.y - p_curr.y
        len1 = math.hypot(v1x, v1y)
        len2 = math.hypot(v2x, v2y)

        if len1 < 1e-6 or len2 < 1e-6:
            cmd = "M" if not parts else "L"
            parts.append(f"{cmd} {fmt_num(p_curr.x, precision)} {fmt_num(p_curr.y, precision)}")
            continue

        r_eff = min(r_req, len1 * 0.4, len2 * 0.4)
        in_x = p_curr.x + (v1x / len1) * r_eff
        in_y = p_curr.y + (v1y / len1) * r_eff
        out_x = p_curr.x + (v2x / len2) * r_eff
        out_y = p_curr.y + (v2y / len2) * r_eff

        cmd = "M" if not parts else "L"
        parts.append(f"{cmd} {fmt_num(in_x, precision)} {fmt_num(in_y, precision)}")
        parts.append(
            f"Q {fmt_num(p_curr.x, precision)} {fmt_num(p_curr.y, precision)} "
            f"{fmt_num(out_x, precision)} {fmt_num(out_y, precision)}"
        )

    if closed:
        parts.append("Z")
    return " ".join(parts)
