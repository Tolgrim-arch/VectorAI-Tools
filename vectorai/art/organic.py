"""Organic & handcrafted vector geometry: smooth low-frequency irregularity, blobs, cutout/painted edges, and painterly strokes."""

from __future__ import annotations

import math
from typing import Any

from vectorai.geometry.path_ir import parse_svg_path
from vectorai.geometry.validation import validate_node_geometry
from vectorai.model.geometry import Point2D, fmt_num
from vectorai.model.nodes import PathNode

VALID_HANDCRAFTED_MODES = frozenset({"wobble", "cutout", "painted"})


def _seeded_phase(seed: int, harmonic: int) -> float:
    return ((seed * 1.61803398875 + harmonic * 2.3999632297) % 1.0) * math.tau


def _low_freq_harmonic(t_norm: float, frequency: float, seed: int) -> float:
    """Smooth, deterministic low-frequency sum of 3 harmonics in [-1, 1] (never spiky per-node noise)."""
    f = max(1.0, float(frequency))
    ang = t_norm * math.tau
    v = (
        0.58 * math.sin(ang * f + _seeded_phase(seed, 1))
        + 0.28 * math.sin(ang * (f * 2.0 + 1.0) + _seeded_phase(seed, 2))
        + 0.14 * math.cos(ang * max(1.0, f - 1.0) + _seeded_phase(seed, 3))
    )
    return max(-1.0, min(1.0, v))


def _catmull_rom_to_cubic_d(pts: list[Point2D], *, closed: bool = True, tension: float = 0.5, precision: int = 2) -> str:
    """Convert an ordered point list into a smooth C1-continuous cubic Bezier SVG path."""
    n = len(pts)
    if n < 2:
        return ""
    if n == 2:
        return (
            f"M {fmt_num(pts[0].x, precision)} {fmt_num(pts[0].y, precision)} "
            f"L {fmt_num(pts[1].x, precision)} {fmt_num(pts[1].y, precision)}"
            + (" Z" if closed else "")
        )
    alpha = max(0.05, min(1.0, float(tension))) / 3.0
    parts = [f"M {fmt_num(pts[0].x, precision)} {fmt_num(pts[0].y, precision)}"]
    seg_count = n if closed else n - 1
    for i in range(seg_count):
        p0 = pts[(i - 1) % n] if closed else pts[max(0, i - 1)]
        p1 = pts[i]
        p2 = pts[(i + 1) % n]
        p3 = pts[(i + 2) % n] if closed else pts[min(n - 1, i + 2)]
        c1x = p1.x + (p2.x - p0.x) * alpha
        c1y = p1.y + (p2.y - p0.y) * alpha
        c2x = p2.x - (p3.x - p1.x) * alpha
        c2y = p2.y - (p3.y - p1.y) * alpha
        parts.append(
            f"C {fmt_num(c1x, precision)} {fmt_num(c1y, precision)} "
            f"{fmt_num(c2x, precision)} {fmt_num(c2y, precision)} "
            f"{fmt_num(p2.x, precision)} {fmt_num(p2.y, precision)}"
        )
    if closed:
        parts.append("Z")
    return " ".join(parts)


def organic_curve_d(
    points: list[Point2D] | list[list[float]],
    *,
    closed: bool = True,
    smoothness: float = 0.5,
    irregularity: float = 0.0,
    frequency: float = 2.0,
    seed: int = 42,
    scale_adaptive: bool = True,
    precision: int = 2,
) -> str:
    """Build a C1-continuous organic curve with optional scale-adaptive low-frequency irregularity."""
    pts = [p if isinstance(p, Point2D) else Point2D(float(p[0]), float(p[1])) for p in points]
    if len(pts) < 2:
        raise ValueError("organic_curve_d requires at least 2 points")

    if irregularity > 0.0 and len(pts) >= 3:
        min_x = min(p.x for p in pts)
        max_x = max(p.x for p in pts)
        min_y = min(p.y for p in pts)
        max_y = max(p.y for p in pts)
        diag = math.hypot(max_x - min_x, max_y - min_y) or 1.0
        amp = (diag * 0.035 if scale_adaptive else 6.0) * max(0.0, min(1.0, float(irregularity)))
        n = len(pts)
        displaced: list[Point2D] = []
        for i, p in enumerate(pts):
            p_prev = pts[(i - 1) % n] if closed else pts[max(0, i - 1)]
            p_next = pts[(i + 1) % n] if closed else pts[min(n - 1, i + 1)]
            tx, ty = p_next.x - p_prev.x, p_next.y - p_prev.y
            tlen = math.hypot(tx, ty) or 1.0
            nx, ny = -ty / tlen, tx / tlen
            wave = _low_freq_harmonic(i / n, frequency, seed)
            displaced.append(Point2D(p.x + nx * amp * wave, p.y + ny * amp * wave))
        pts = displaced

    return _catmull_rom_to_cubic_d(pts, closed=closed, tension=smoothness, precision=precision)


def organic_blob_d(
    cx: float,
    cy: float,
    rx: float,
    ry: float | None = None,
    *,
    lobes: int = 5,
    irregularity: float = 0.22,
    asymmetry: float = 0.14,
    rotation_deg: float = 0.0,
    seed: int = 42,
    precision: int = 2,
) -> str:
    """Generate a customizable, C1-smooth organic blob with natural lobes and controlled asymmetry."""
    eff_rx = max(1.0, float(rx))
    eff_ry = max(1.0, float(ry if ry is not None else rx))
    n_pts = max(8, int(lobes) * 2 + 4)
    irr = max(0.0, min(0.65, float(irregularity)))
    asym = max(0.0, min(0.5, float(asymmetry)))
    rot = math.radians(float(rotation_deg))
    cos_r, sin_r = math.cos(rot), math.sin(rot)

    pts: list[Point2D] = []
    for i in range(n_pts):
        t = i / n_pts
        ang = t * math.tau
        lobe_mod = 1.0 + irr * _low_freq_harmonic(t, max(2.0, float(lobes)), seed)
        asym_mod = 1.0 + asym * math.sin(ang + _seeded_phase(seed, 5))
        lx = eff_rx * lobe_mod * asym_mod * math.cos(ang)
        ly = eff_ry * lobe_mod * math.sin(ang)
        wx = cx + lx * cos_r - ly * sin_r
        wy = cy + lx * sin_r + ly * cos_r
        pts.append(Point2D(wx, wy))
    return _catmull_rom_to_cubic_d(pts, closed=True, tension=0.55, precision=precision)


def handcrafted_contour_d(
    path_d: str,
    *,
    mode: str = "painted",
    intensity: float = 0.35,
    frequency: float = 3.0,
    seed: int = 42,
    scale_adaptive: bool = True,
    samples: int = 36,
    precision: int = 2,
) -> str:
    """Apply intentional handcrafted imperfection ('wobble', 'cutout', or 'painted') to any SVG path."""
    m = mode.strip().lower()
    if m not in VALID_HANDCRAFTED_MODES:
        raise ValueError(f"Unknown handcrafted mode {mode!r}; expected one of {sorted(VALID_HANDCRAFTED_MODES)}")
    ep = parse_svg_path(path_d)
    if not ep.subpaths or not ep.subpaths[0].segments:
        return path_d
    sp = ep.subpaths[0]
    closed = sp.closed

    # Sample evenly along segments
    n_segs = len(sp.segments)
    per_seg = max(2, round(max(12, int(samples)) / n_segs))
    pts: list[Point2D] = []
    for seg in sp.segments:
        for j in range(per_seg):
            pts.append(seg.point_at(j / per_seg))
    if not closed:
        pts.append(sp.segments[-1].point_at(1.0))

    min_x = min(p.x for p in pts)
    max_x = max(p.x for p in pts)
    min_y = min(p.y for p in pts)
    max_y = max(p.y for p in pts)
    diag = math.hypot(max_x - min_x, max_y - min_y) or 1.0
    amp = (diag * 0.025 if scale_adaptive else 5.0) * max(0.0, min(1.0, float(intensity)))

    n = len(pts)
    out_pts: list[Point2D] = []
    for i, p in enumerate(pts):
        p_prev = pts[(i - 1) % n] if closed else pts[max(0, i - 1)]
        p_next = pts[(i + 1) % n] if closed else pts[min(n - 1, i + 1)]
        tx, ty = p_next.x - p_prev.x, p_next.y - p_prev.y
        tlen = math.hypot(tx, ty) or 1.0
        nx, ny = -ty / tlen, tx / tlen
        t_norm = i / n
        if m == "wobble":
            disp = amp * _low_freq_harmonic(t_norm, frequency, seed)
        elif m == "cutout":
            # Crisp paper-cutout facets with rhythmic hand-snipped variation
            disp = amp * (0.7 * _low_freq_harmonic(t_norm, frequency, seed) + 0.3 * math.sin(i * 1.9 + seed))
        else:  # painted
            disp = amp * (0.8 * _low_freq_harmonic(t_norm, frequency, seed) + 0.2 * math.cos(t_norm * math.tau * (frequency * 3.0) + seed))
        out_pts.append(Point2D(p.x + nx * disp, p.y + ny * disp))

    if m == "cutout":
        # Paper cutout preserves crisp straight-cut facets
        parts = [f"M {fmt_num(out_pts[0].x, precision)} {fmt_num(out_pts[0].y, precision)}"]
        for p in out_pts[1:]:
            parts.append(f"L {fmt_num(p.x, precision)} {fmt_num(p.y, precision)}")
        if closed:
            parts.append("Z")
        return " ".join(parts)

    return _catmull_rom_to_cubic_d(out_pts, closed=closed, tension=0.45 if m == "painted" else 0.55, precision=precision)


def deform_silhouette_local_d(
    path_d: str,
    *,
    focus_x: float,
    focus_y: float,
    radius: float,
    dx: float,
    dy: float,
    samples: int = 32,
    precision: int = 2,
) -> str:
    """Locally push/pull a silhouette around (focus_x, focus_y) with smooth cosine falloff."""
    ep = parse_svg_path(path_d)
    if not ep.subpaths or not ep.subpaths[0].segments:
        return path_d
    sp = ep.subpaths[0]
    rad = max(1.0, float(radius))
    per_seg = max(2, round(max(12, int(samples)) / len(sp.segments)))
    pts: list[Point2D] = []
    for seg in sp.segments:
        for j in range(per_seg):
            pts.append(seg.point_at(j / per_seg))
    if not sp.closed:
        pts.append(sp.segments[-1].point_at(1.0))

    deformed: list[Point2D] = []
    for p in pts:
        dist = math.hypot(p.x - focus_x, p.y - focus_y)
        if dist < rad:
            w = 0.5 * (1.0 + math.cos(math.pi * dist / rad))
            deformed.append(Point2D(p.x + dx * w, p.y + dy * w))
        else:
            deformed.append(p)
    return _catmull_rom_to_cubic_d(deformed, closed=sp.closed, tension=0.45, precision=precision)


def painterly_stroke_d(
    points: list[Point2D] | list[list[float]],
    *,
    base_width: float = 8.0,
    taper_start: float = 0.25,
    taper_end: float = 0.25,
    cap_style: str = "round",
    wobble: float = 0.15,
    seed: int = 42,
    precision: int = 2,
) -> str:
    """Convert a spine polyline into a closed variable-width vector brushstroke with rounded or pointed ends."""
    pts = [p if isinstance(p, Point2D) else Point2D(float(p[0]), float(p[1])) for p in points]
    if len(pts) < 2:
        raise ValueError("painterly_stroke_d requires at least 2 spine points")
    bw = max(0.5, float(base_width))
    ts = max(0.0, min(0.49, float(taper_start)))
    te = max(0.0, min(0.49, float(taper_end)))
    wb = max(0.0, min(0.5, float(wobble)))

    n = len(pts)
    left_edge: list[Point2D] = []
    right_edge: list[Point2D] = []
    for i, p in enumerate(pts):
        t = i / max(1, n - 1)
        p_prev = pts[max(0, i - 1)]
        p_next = pts[min(n - 1, i + 1)]
        tx, ty = p_next.x - p_prev.x, p_next.y - p_prev.y
        tlen = math.hypot(tx, ty) or 1.0
        nx, ny = -ty / tlen, tx / tlen

        profile = 1.0
        if ts > 0 and t < ts:
            profile = min(profile, t / ts if cap_style == "pointed" else math.sqrt(max(0.04, t / ts)))
        if te > 0 and t > (1.0 - te):
            u = (1.0 - t) / te
            profile = min(profile, u if cap_style == "pointed" else math.sqrt(max(0.04, u)))

        mod = 1.0 + wb * _low_freq_harmonic(t, 2.5, seed)
        half_w = max(0.15 if cap_style == "pointed" else 0.4, 0.5 * bw * profile * mod)
        left_edge.append(Point2D(p.x + nx * half_w, p.y + ny * half_w))
        right_edge.append(Point2D(p.x - nx * half_w, p.y - ny * half_w))

    if cap_style == "pointed" and n >= 3:
        outline = [pts[0]] + left_edge[1:-1] + [pts[-1]] + list(reversed(right_edge[1:-1]))
    else:
        outline = left_edge + list(reversed(right_edge))
    return _catmull_rom_to_cubic_d(outline, closed=True, tension=0.45, precision=precision)


def validate_organic_integrity(path_d: str) -> dict[str, Any]:
    """Distinguish intentional organic imperfection from defective geometry (self-intersections, NaNs, collapse)."""
    issues = validate_node_geometry(PathNode(id="_organic_check", d=path_d))
    fatal = [iss for iss in issues if iss.get("severity") == "error"]
    self_int = [iss for iss in issues if iss.get("code") == "self_intersection"]
    return {
        "valid_organic": len(fatal) == 0 and len(self_int) == 0,
        "intentional_imperfection_safe": len(fatal) == 0 and len(self_int) == 0,
        "defective_issues": fatal + self_int,
        "all_issues": issues,
    }
