"""Expressive silhouettes, skeleton-to-volume construction, and brush pressure simulation."""

from __future__ import annotations

import math
import random
from collections.abc import Sequence
from typing import Any

from vectorai.geometry.curves import variable_stroke_path_d
from vectorai.geometry.deform import resample_subpath_uniform
from vectorai.geometry.path_ir import EditablePath, Subpath
from vectorai.model.geometry import Point2D, fmt_num, points_to_path_d, smooth_curve_path_d


def _capsule_polygon(a: Point2D, b: Point2D, ra: float, rb: float, arc_steps: int = 12) -> list[Point2D]:
    """Build a smooth tapered capsule polygon connecting circle (a, ra) to circle (b, rb)."""
    dx, dy = b.x - a.x, b.y - a.y
    dist = math.hypot(dx, dy)
    if dist <= 1e-6 or dist <= abs(ra - rb) + 1e-6:
        r = max(ra, rb)
        c = a if ra >= rb else b
        return [
            Point2D(c.x + r * math.cos(2.0 * math.pi * i / (arc_steps * 2)), c.y + r * math.sin(2.0 * math.pi * i / (arc_steps * 2)))
            for i in range(arc_steps * 2)
        ]

    base_angle = math.atan2(dy, dx)
    # External tangent angle offset
    sin_beta = max(-0.999, min(0.999, (ra - rb) / dist))
    beta = math.asin(sin_beta)

    ang_a_start = base_angle + math.pi * 0.5 - beta
    ang_a_end = base_angle + math.pi * 1.5 + beta
    ang_b_start = base_angle - math.pi * 0.5 + beta
    ang_b_end = base_angle + math.pi * 0.5 - beta

    pts: list[Point2D] = []
    for i in range(arc_steps + 1):
        ang = ang_a_start + (ang_a_end - ang_a_start) * (i / arc_steps)
        pts.append(Point2D(a.x + ra * math.cos(ang), a.y + ra * math.sin(ang)))
    for i in range(arc_steps + 1):
        ang = ang_b_start + (ang_b_end - ang_b_start) * (i / arc_steps)
        pts.append(Point2D(b.x + rb * math.cos(ang), b.y + rb * math.sin(ang)))
    return pts


def skeleton_volume_d(
    bones: Sequence[dict[str, Any]],
    *,
    arc_steps: int = 12,
    precision: int = 3,
) -> str:
    """Construct a unified pure-vector silhouette from a skeleton of tapered bones/masses.

    Each bone is `{"a": [x, y], "b": [x, y], "ra": r1, "rb": r2}` (or `"r"` for uniform radius).
    Uses shapely unary_union when available for a clean seamless outer silhouette; falls back
    to multi-subpath capsules otherwise.
    """
    if not bones:
        raise ValueError("skeleton_volume requires at least one bone")

    capsules: list[list[Point2D]] = []
    for idx, bone in enumerate(bones):
        a = Point2D.from_any(bone["a"])
        b = Point2D.from_any(bone.get("b", bone["a"]))
        ra = float(bone.get("ra", bone.get("r", 12.0)))
        rb = float(bone.get("rb", bone.get("r", ra)))
        if ra <= 0 or rb <= 0:
            raise ValueError(f"bones[{idx}] radii must be positive, got ({ra}, {rb})")
        capsules.append(_capsule_polygon(a, b, ra, rb, arc_steps=arc_steps))

    try:
        import shapely.geometry
        import shapely.ops

        from vectorai.model.boolean_ops import shapely_to_svg_path

        polys = [shapely.geometry.Polygon([(p.x, p.y) for p in cap]).buffer(0) for cap in capsules]
        merged = shapely.ops.unary_union(polys)
        d, _ = shapely_to_svg_path(merged, precision=precision)
        return d
    except ImportError:
        return " ".join(points_to_path_d(cap, closed=True, precision=precision) for cap in capsules)


def spine_volume_d(
    spine: Sequence[Sequence[float]],
    *,
    arc_steps: int = 12,
    precision: int = 3,
) -> str:
    """Build a continuous organic volume from a spine chain of `[x, y, radius]` control joints."""
    if len(spine) < 2:
        raise ValueError("spine_volume requires at least 2 joints of [x, y, radius]")
    bones = []
    for i in range(len(spine) - 1):
        p0, p1 = spine[i], spine[i + 1]
        bones.append({"a": [p0[0], p0[1]], "b": [p1[0], p1[1]], "ra": p0[2], "rb": p1[2]})
    return skeleton_volume_d(bones, arc_steps=arc_steps, precision=precision)


def expressive_silhouette_d(
    points: Sequence[Point2D],
    *,
    asymmetry: float = 0.12,
    tension: float = 0.25,
    pinch: float = 0.0,
    seed: int = 42,
    closed: bool = True,
    precision: int = 3,
) -> str:
    """Transform a base contour into an expressive silhouette with controlled asymmetry and flow."""
    pts = list(points)
    if len(pts) < 3:
        return points_to_path_d(pts, closed=closed, precision=precision)

    cx = sum(p.x for p in pts) / len(pts)
    cy = sum(p.y for p in pts) / len(pts)
    rng = random.Random(seed)
    phase = rng.uniform(0.0, 2.0 * math.pi)
    asym = max(0.0, min(0.6, float(asymmetry)))

    sculpted: list[Point2D] = []
    for p in pts:
        dx, dy = p.x - cx, p.y - cy
        ang = math.atan2(dy, dx)
        # Controlled directional asymmetry (breaks mechanical perfection without random noise)
        scale = 1.0 + asym * math.sin(ang + phase) + asym * 0.45 * math.cos(2.0 * ang - phase)
        if pinch != 0.0:
            # Pinch inward/outward along vertical midpoint
            scale *= 1.0 - pinch * math.cos(2.0 * ang)
        sculpted.append(Point2D(cx + dx * scale, cy + dy * scale))

    return smooth_curve_path_d(sculpted, closed=closed, tension=tension, precision=precision)


def compute_pressure_widths(
    count: int,
    *,
    profile: str = "taper_both",
    min_width: float = 1.5,
    max_width: float = 10.0,
    custom_pressures: Sequence[float] | None = None,
    tangents: Sequence[Point2D] | None = None,
    nib_angle_deg: float = 45.0,
) -> list[float]:
    """Compute per-sample stroke widths from a brush pressure profile."""
    if count < 2:
        raise ValueError(f"pressure profile requires count >= 2, got {count}")
    if min_width < 0 or max_width < 0:
        raise ValueError("min_width and max_width must be >= 0")

    if custom_pressures is not None:
        cp = [max(0.0, min(1.0, float(v))) for v in custom_pressures]
        if len(cp) < 2:
            raise ValueError("custom_pressures requires at least 2 values")
        out: list[float] = []
        for i in range(count):
            u = i / (count - 1)
            pos = u * (len(cp) - 1)
            lo = int(math.floor(pos))
            hi = min(len(cp) - 1, lo + 1)
            frac = pos - lo
            p = cp[lo] + (cp[hi] - cp[lo]) * frac
            out.append(min_width + (max_width - min_width) * p)
        return out

    nib_rad = math.radians(nib_angle_deg)
    nib_x, nib_y = math.cos(nib_rad), math.sin(nib_rad)

    widths: list[float] = []
    for i in range(count):
        t = i / (count - 1)
        if profile == "taper_both":
            p = math.sin(math.pi * t)
        elif profile == "taper_end":
            p = 1.0 - t * t
        elif profile == "taper_start":
            p = 1.0 - (1.0 - t) ** 2
        elif profile == "swell":
            p = 0.35 + 0.65 * (math.sin(math.pi * t) ** 2)
        elif profile == "uniform":
            p = 1.0
        elif profile == "calligraphic":
            if tangents is not None and i < len(tangents):
                tx, ty = tangents[i].x, tangents[i].y
                # Broad when moving perpendicular to nib angle, thin when parallel
                p = abs(tx * nib_y - ty * nib_x)
            else:
                p = 0.5 + 0.5 * math.sin(math.pi * t)
        else:
            raise ValueError(
                f"Unsupported brush pressure profile {profile!r}; "
                "expected taper_both, taper_end, taper_start, swell, uniform, or calligraphic"
            )
        widths.append(min_width + (max_width - min_width) * max(0.0, min(1.0, p)))
    return widths


def brush_stroke_d(
    path: EditablePath,
    *,
    profile: str = "taper_both",
    min_width: float = 1.5,
    max_width: float = 10.0,
    samples: int = 32,
    cap: str = "pointed",
    nib_angle_deg: float = 45.0,
    pressures: Sequence[float] | None = None,
    precision: int = 3,
) -> str:
    """Render an EditablePath as a pure-vector variable-width brush stroke."""
    if not path.subpaths:
        raise ValueError("brush_stroke requires a non-empty path")
    parts: list[str] = []
    for sp in path.subpaths:
        assert isinstance(sp, Subpath)
        n = max(4, int(samples))
        pts = resample_subpath_uniform(sp, n)
        tangents = [
            sp.point_and_tangent_at_fraction(i / n if sp.closed else i / (n - 1))[1]
            for i in range(n)
        ]
        widths = compute_pressure_widths(
            n,
            profile=profile,
            min_width=min_width,
            max_width=max_width,
            custom_pressures=pressures,
            tangents=tangents,
            nib_angle_deg=nib_angle_deg,
        )
        parts.append(
            variable_stroke_path_d(pts, widths, cap=cap, closed=sp.closed, precision=precision)
        )
    return " ".join(parts)


def format_point_list(pts: Sequence[Point2D], precision: int = 3) -> str:
    return " ".join(f"{fmt_num(p.x, precision)},{fmt_num(p.y, precision)}" for p in pts)
