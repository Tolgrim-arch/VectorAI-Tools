"""Lineless flat faces driven by `ExpressionSpec`.

`build_face` turns a multi-component `ExpressionSpec` (gaze, blink, lid angle, eye
scale, asymmetric brows, mouth shape, cheeks) into filled, outline-free vector
shapes. A `FaceStyle` holds a character's facial design (eye shape, spacing,
iris/sclera, brow and mouth design, colours) so that different characters keep
different faces while sharing the same expression vocabulary.

All shapes are solid fills (no strokes), so faces stay consistent with the
default lineless flat art direction. Every component has a semantic id
(`<id>_eye_l_iris`, `<id>_brow_r`, `<id>_mouth_cavity`, ...) for later animation.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field, replace
from typing import Any

from vectorai.model.geometry import fmt_num
from vectorai.model.nodes import EllipseNode, GroupNode, PathNode
from vectorai.model.style import Style

EYE_SHAPES = ("oval", "round", "almond", "bead", "led")
BROW_STYLES = ("tapered", "block", "none")
MOUTH_SHAPES = (
    "smile",
    "grin",
    "open_happy",
    "o_oh",
    "frown",
    "determined",
    "smirk",
    "flat",
    "worried",
    "open_a",
    "cat",
)


@dataclass
class FaceStyle:
    """Per-character facial design. Distances are in face units (scaled by `scale`)."""

    eye_shape: str = "oval"
    eye_spacing: float = 26.0
    eye_rx: float = 9.0
    eye_ry: float = 12.0
    eye_tilt_deg: float = 0.0
    sclera: bool = True
    sclera_color: str = "#ffffff"
    iris_color: str = "#3b2a22"
    pupil_color: str = "#14110f"
    iris_ratio: float = 0.72
    highlight: bool = True
    lid_color: str = "#f2c4a0"
    brow_style: str = "tapered"
    brow_color: str = "#3b2a22"
    brow_width: float = 18.0
    brow_thickness: float = 4.0
    brow_gap: float = 7.0
    mouth_y: float = 26.0
    mouth_width: float = 22.0
    mouth_color: str = "#5a2027"
    tongue_color: str = "#e27a72"
    teeth_color: str | None = "#fffaf2"
    cheek_color: str | None = "#f19b8a"
    cheek_rx: float = 8.0
    cheek_ry: float = 5.0
    cheek_offset: tuple[float, float] = (34.0, 14.0)
    nose: str = "none"  # "none" | "dot" | "button"
    nose_color: str = "#d9957a"
    extras: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.eye_shape not in EYE_SHAPES:
            raise ValueError(f"eye_shape must be one of {EYE_SHAPES}, got {self.eye_shape!r}")
        if self.brow_style not in BROW_STYLES:
            raise ValueError(f"brow_style must be one of {BROW_STYLES}, got {self.brow_style!r}")


def _p(v: float) -> str:
    return fmt_num(v, 2)


def _poly_d(points: list[tuple[float, float]]) -> str:
    if not points:
        return ""
    head = f"M {_p(points[0][0])} {_p(points[0][1])}"
    return head + "".join(f" L {_p(x)} {_p(y)}" for x, y in points[1:]) + " Z"


def _ellipse_pts(cx: float, cy: float, rx: float, ry: float, rot_deg: float = 0.0, n: int = 40) -> list[tuple[float, float]]:
    c, s = math.cos(math.radians(rot_deg)), math.sin(math.radians(rot_deg))
    out = []
    for i in range(n):
        a = math.tau * i / n
        x, y = rx * math.cos(a), ry * math.sin(a)
        out.append((cx + x * c - y * s, cy + x * s + y * c))
    return out


def _eye_outline(shape: str, cx: float, cy: float, rx: float, ry: float, tilt: float, side: int) -> list[tuple[float, float]]:
    """Closed eye contour polygon for a design shape."""
    if shape in ("round", "bead"):
        r = min(rx, ry) if shape == "round" else min(rx, ry) * 0.75
        return _ellipse_pts(cx, cy, r, r if shape == "round" else r * 1.15, 0.0)
    if shape == "almond":
        pts = []
        n = 40
        for i in range(n):
            a = math.tau * i / n
            x = rx * math.cos(a)
            # pointed corners: vertical extent tapers with |cos|
            y = ry * math.sin(a) * (1.0 - 0.35 * abs(math.cos(a)) ** 3)
            pts.append((x, y))
        c, s = math.cos(math.radians(tilt * side)), math.sin(math.radians(tilt * side))
        return [(cx + x * c - y * s, cy + x * s + y * c) for x, y in pts]
    if shape == "led":
        # rounded rectangle "screen pixel" eye
        hw, hh, r = rx, ry, min(rx, ry) * 0.45
        pts: list[tuple[float, float]] = []
        for qx, qy, a0 in ((hw - r, -hh + r, -90), (hw - r, hh - r, 0), (-hw + r, hh - r, 90), (-hw + r, -hh + r, 180)):
            for k in range(7):
                a = math.radians(a0 + 90 * k / 6)
                pts.append((cx + qx + r * math.cos(a), cy + qy + r * math.sin(a)))
        return pts
    return _ellipse_pts(cx, cy, rx, ry, tilt * side)


def _clip_above(points: list[tuple[float, float]], line_y: float, slope: float, cx: float) -> list[tuple[float, float]]:
    """Part of a convex polygon above the line y = line_y + slope * (x - cx) (Sutherland-Hodgman)."""

    def f(pt: tuple[float, float]) -> float:
        return pt[1] - (line_y + slope * (pt[0] - cx))

    out: list[tuple[float, float]] = []
    n = len(points)
    for i in range(n):
        a, b = points[i], points[(i + 1) % n]
        fa, fb = f(a), f(b)
        if fa <= 0:
            out.append(a)
        if (fa <= 0) != (fb <= 0):
            t = fa / (fa - fb)
            out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    return out


def _clip_below(points: list[tuple[float, float]], line_y: float, slope: float, cx: float) -> list[tuple[float, float]]:
    flipped = [(x, -y) for x, y in points]
    return [(x, -y) for x, y in _clip_above(flipped, -line_y, -slope, cx)]


def _happy_arc_d(cx: float, cy: float, rx: float, ry: float, thickness: float, invert: bool = False) -> str:
    """Filled crescent for closed 'happy' (^) or 'sad' (v) eyes."""
    k = -1.0 if invert else 1.0
    top = cy - k * ry * 0.55
    inner = cy - k * (ry * 0.55 - thickness * 1.6)
    return (
        f"M {_p(cx - rx)} {_p(cy + k * ry * 0.25)} "
        f"Q {_p(cx)} {_p(top - k * ry * 0.5)} {_p(cx + rx)} {_p(cy + k * ry * 0.25)} "
        f"Q {_p(cx + rx * 0.85)} {_p(cy + k * ry * 0.25 + thickness * 0.6)} {_p(cx + rx * 0.7)} {_p(cy + k * ry * 0.2 + thickness * 0.5)} "
        f"Q {_p(cx)} {_p(inner - k * ry * 0.35)} {_p(cx - rx * 0.7)} {_p(cy + k * ry * 0.2 + thickness * 0.5)} "
        f"Q {_p(cx - rx * 0.85)} {_p(cy + k * ry * 0.25 + thickness * 0.6)} {_p(cx - rx)} {_p(cy + k * ry * 0.25)} Z"
    )


def _brow_d(cx: float, cy: float, width: float, thickness: float, angle_deg: float, side: int, style: str, arch: float) -> str:
    """Filled tapered (or block) brow; positive angle lowers the inner end (frown)."""
    hw = width / 2
    c, s = math.cos(math.radians(angle_deg * -side)), math.sin(math.radians(angle_deg * -side))

    def rot(x: float, y: float) -> tuple[float, float]:
        return (cx + x * c - y * s, cy + x * s + y * c)

    t = thickness
    if style == "block":
        pts = [(-hw, -t / 2), (hw, -t / 2), (hw, t / 2), (-hw, t / 2)]
        return _poly_d([rot(x, y) for x, y in pts])
    # tapered: thick at the inner end (towards the face centre), thin at the outer end
    inner = -side * hw
    outer = side * hw
    a = -arch * width
    p_in_top, p_in_bot = rot(inner, -t * 0.6), rot(inner, t * 0.6)
    p_out = rot(outer, t * 0.1)
    ctrl_top, ctrl_bot = rot(0.0, a - t * 0.55), rot(0.0, a + t * 0.45)
    return (
        f"M {_p(p_in_bot[0])} {_p(p_in_bot[1])} L {_p(p_in_top[0])} {_p(p_in_top[1])} "
        f"Q {_p(ctrl_top[0])} {_p(ctrl_top[1])} {_p(p_out[0])} {_p(p_out[1])} "
        f"Q {_p(ctrl_bot[0])} {_p(ctrl_bot[1])} {_p(p_in_bot[0])} {_p(p_in_bot[1])} Z"
    )


def mouth_shape_d(shape: str, cx: float, cy: float, width: float) -> tuple[str, bool]:
    """Filled lineless mouth contour. Returns (d, is_open)."""
    s = shape.strip().lower()
    if s not in MOUTH_SHAPES:
        raise ValueError(f"Unknown mouth shape {shape!r}; expected one of {MOUTH_SHAPES}")
    w = width / 2
    if s in ("smile", "frown", "worried"):
        k = 1.0 if s == "smile" else -1.0
        lift = w * (0.35 if s == "smile" else 0.25)
        th = max(1.6, width * 0.09)
        skew = 0.0 if s != "worried" else w * 0.25
        y0 = cy - k * lift * 0.5
        return (
            f"M {_p(cx - w)} {_p(y0 - skew * 0.3)} Q {_p(cx)} {_p(cy + k * lift * 1.2)} {_p(cx + w)} {_p(y0 + skew * 0.3)} "
            f"Q {_p(cx + w + th * 0.4)} {_p(y0 - k * th * 0.6)} {_p(cx + w - th * 0.6)} {_p(y0 - k * th * 0.8)} "
            f"Q {_p(cx)} {_p(cy + k * (lift * 1.2 - th * 2.0))} {_p(cx - w + th * 0.6)} {_p(y0 - k * th * 0.8)} "
            f"Q {_p(cx - w - th * 0.4)} {_p(y0 - k * th * 0.6)} {_p(cx - w)} {_p(y0 - skew * 0.3)} Z",
            False,
        )
    if s in ("flat", "determined"):
        th = max(1.6, width * 0.1)
        dip = w * 0.12 if s == "determined" else 0.0
        return (
            f"M {_p(cx - w)} {_p(cy + dip)} Q {_p(cx)} {_p(cy - th * 0.6)} {_p(cx + w * 0.9)} {_p(cy - dip * 0.4)} "
            f"Q {_p(cx + w)} {_p(cy + th * 0.5)} {_p(cx + w * 0.85)} {_p(cy + th * 0.7)} "
            f"Q {_p(cx)} {_p(cy + th)} {_p(cx - w)} {_p(cy + dip + th * 0.6)} Z",
            False,
        )
    if s == "smirk":
        th = max(1.6, width * 0.09)
        return (
            f"M {_p(cx - w * 0.8)} {_p(cy + w * 0.08)} Q {_p(cx + w * 0.2)} {_p(cy + w * 0.3)} {_p(cx + w)} {_p(cy - w * 0.35)} "
            f"Q {_p(cx + w + th * 0.3)} {_p(cy - w * 0.25)} {_p(cx + w * 0.9)} {_p(cy - w * 0.15)} "
            f"Q {_p(cx + w * 0.2)} {_p(cy + w * 0.3 - th * 1.6)} {_p(cx - w * 0.8)} {_p(cy + w * 0.08 - th)} Z",
            False,
        )
    if s == "cat":
        th = max(1.5, width * 0.08)
        q = w * 0.5
        return (
            f"M {_p(cx - w)} {_p(cy - q * 0.3)} Q {_p(cx - q)} {_p(cy + q)} {_p(cx)} {_p(cy)} "
            f"Q {_p(cx + q)} {_p(cy + q)} {_p(cx + w)} {_p(cy - q * 0.3)} "
            f"Q {_p(cx + q)} {_p(cy + q - th * 1.8)} {_p(cx)} {_p(cy - th)} "
            f"Q {_p(cx - q)} {_p(cy + q - th * 1.8)} {_p(cx - w)} {_p(cy - q * 0.3)} Z",
            False,
        )
    if s == "o_oh":
        rx, ry = w * 0.42, w * 0.55
        return (" ".join(f"{'M' if i == 0 else 'L'} {_p(x)} {_p(y)}" for i, (x, y) in enumerate(_ellipse_pts(cx, cy + ry * 0.3, rx, ry))) + " Z", True)
    if s == "open_a":
        rx, ry = w * 0.62, w * 0.5
        return (" ".join(f"{'M' if i == 0 else 'L'} {_p(x)} {_p(y)}" for i, (x, y) in enumerate(_ellipse_pts(cx, cy + ry * 0.4, rx, ry))) + " Z", True)
    # open_happy / grin: flat-ish top, round bottom ("D" turned down)
    depth = w * (1.1 if s == "open_happy" else 0.75)
    top_lift = w * (0.18 if s == "open_happy" else 0.3)
    return (
        f"M {_p(cx - w)} {_p(cy - top_lift)} Q {_p(cx)} {_p(cy + top_lift * 0.2)} {_p(cx + w)} {_p(cy - top_lift)} "
        f"C {_p(cx + w * 0.9)} {_p(cy + depth * 0.9)} {_p(cx - w * 0.9)} {_p(cy + depth * 0.9)} {_p(cx - w)} {_p(cy - top_lift)} Z",
        True,
    )


_VISEME_ALIASES = {
    "open_happy": "open_happy",
    "smile": "smile",
    "o_oh": "o_oh",
    "surprised": "o_oh",
    "open_o": "o_oh",
    "determined": "determined",
    "frown": "frown",
    "closed": "flat",
    "neutral": "flat",
}


def build_face(
    face_id: str,
    cx: float,
    cy: float,
    expression: Any = "neutral",
    style: FaceStyle | None = None,
    *,
    scale: float = 1.0,
    turn: float = 0.0,
) -> GroupNode:
    """Build a lineless face for `expression` (an `ExpressionSpec`, preset name, or None).

    `(cx, cy)` is the point between the eyes. `turn` in [-1, 1] shifts features
    sideways and narrows the far eye to suggest a three-quarter view (no 3D).
    The expression's `head_tilt_deg` is stored in `metadata["head_tilt_deg"]`
    for the caller to apply to the whole head group.
    """
    from vectorai.art.character_design import EXPRESSION_PRESETS, ExpressionSpec

    st = style or FaceStyle()
    if expression is None or (isinstance(expression, str) and expression == "neutral"):
        ex = ExpressionSpec(name="neutral", mouth_viseme="flat", cheek_opacity=0.0)
    elif isinstance(expression, str):
        if expression not in EXPRESSION_PRESETS:
            raise ValueError(f"Unknown expression {expression!r}; presets: {sorted(EXPRESSION_PRESETS)}")
        ex = EXPRESSION_PRESETS[expression]
    else:
        ex = expression
    extras = dict(ex.extras or {})
    sc = float(scale)
    turn = max(-1.0, min(1.0, float(turn)))
    g = GroupNode(id=face_id, metadata={"head_tilt_deg": ex.head_tilt_deg, "expression": ex.name}, tags=["face"])
    shift = turn * st.eye_spacing * 0.45 * sc

    happy_closed = bool(extras.get("eyes_closed_happy")) or (ex.blink >= 0.95 and ex.mouth_viseme in ("open_happy", "smile"))
    sad_closed = ex.blink >= 0.95 and not happy_closed

    for side_name, side in (("l", -1), ("r", 1)):
        far = (turn > 0 and side < 0) or (turn < 0 and side > 0)
        narrow = 1.0 - 0.35 * abs(turn) if far else 1.0 + 0.05 * abs(turn)
        ex_cx = cx + side * st.eye_spacing * sc * (1.0 - 0.25 * abs(turn) if far else 1.0) + shift
        rx = st.eye_rx * sc * narrow
        ry = st.eye_ry * sc * ex.eye_scale_y * float(extras.get(f"eye_scale_{side_name}", 1.0))
        eid = f"{face_id}_eye_{side_name}"
        eye = GroupNode(id=eid, tags=["eye"])
        eye.metadata["pivot"] = [ex_cx, cy]
        if happy_closed or sad_closed:
            eye.children.append(
                PathNode(
                    id=f"{eid}_closed",
                    d=_happy_arc_d(ex_cx, cy, rx * 1.05, ry, max(1.8, ry * 0.18), invert=sad_closed),
                    style=Style(fill=st.pupil_color),
                )
            )
        else:
            outline = _eye_outline(st.eye_shape, ex_cx, cy, rx, ry, st.eye_tilt_deg, side)
            gx = max(-1.0, min(1.0, ex.gaze_x + turn * 0.35))
            gy = max(-1.0, min(1.0, ex.gaze_y))
            if st.sclera and st.eye_shape not in ("bead", "led"):
                eye.children.append(PathNode(id=f"{eid}_sclera", d=_poly_d(outline), style=Style(fill=st.sclera_color)))
                ir = min(rx, ry) * st.iris_ratio
                icx = ex_cx + gx * max(0.0, rx - ir * 0.85)
                icy = cy + gy * max(0.0, ry - ir * 0.9)
                iris_pts = _ellipse_pts(icx, icy, ir * narrow ** 0.5, ir * 1.05)
                eye.children.append(PathNode(id=f"{eid}_iris", d=_poly_d(iris_pts), style=Style(fill=st.iris_color)))
                eye.children.append(
                    EllipseNode(id=f"{eid}_pupil", cx=icx, cy=icy, rx=ir * 0.5, ry=ir * 0.55, style=Style(fill=st.pupil_color))
                )
                hl_x, hl_y = icx + ir * 0.35, icy - ir * 0.4
            else:
                dx, dy = gx * rx * 0.25, gy * ry * 0.25
                eye.children.append(
                    PathNode(id=f"{eid}_iris", d=_poly_d([(x + dx, y + dy) for x, y in outline]), style=Style(fill=st.pupil_color if st.eye_shape != "led" else st.iris_color))
                )
                hl_x, hl_y = ex_cx + dx + rx * 0.3, cy + dy - ry * 0.35
            if st.highlight:
                hr = max(1.0, min(rx, ry) * 0.24)
                eye.children.append(EllipseNode(id=f"{eid}_glint", cx=hl_x, cy=hl_y, rx=hr, ry=hr, style=Style(fill="#ffffff")))
            # Upper lid: blink + angled lid (positive lid_angle = inner corner lowered, i.e. intense)
            blink = max(0.0, min(0.95, ex.blink))
            lid_angle = ex.lid_angle
            if blink > 0.02 or abs(lid_angle) > 0.5:
                top = min(y for _, y in outline)
                bottom = max(y for _, y in outline)
                line_y = top + (bottom - top) * (0.05 + blink)
                slope = math.tan(math.radians(lid_angle)) * side * -1.0
                lid_poly = _clip_above(_eye_outline(st.eye_shape, ex_cx, cy, rx * 1.08, ry * 1.08, st.eye_tilt_deg, side), line_y, slope, ex_cx)
                if len(lid_poly) >= 3:
                    lid_fill = st.lid_color if st.sclera else st.extras.get("screen_color", st.lid_color)
                    eye.children.append(PathNode(id=f"{eid}_lid", d=_poly_d(lid_poly), style=Style(fill=lid_fill)))
            lower = float(extras.get("lower_lid", 0.0))
            if lower > 0.01:
                top = min(y for _, y in outline)
                bottom = max(y for _, y in outline)
                lp = _clip_below(_eye_outline(st.eye_shape, ex_cx, cy, rx * 1.08, ry * 1.08, st.eye_tilt_deg, side), bottom - (bottom - top) * lower, 0.0, ex_cx)
                if len(lp) >= 3:
                    eye.children.append(PathNode(id=f"{eid}_lower_lid", d=_poly_d(lp), style=Style(fill=st.lid_color)))
        g.children.append(eye)

        if st.brow_style != "none":
            angle = ex.brow_left_angle if side < 0 else ex.brow_right_angle
            # ExpressionSpec convention: left/right angles are mirrored (-x / +x for "raised inner").
            inner_down = angle * (-side)
            by = cy - (st.eye_ry * sc * ex.eye_scale_y + st.brow_gap * sc) + ex.brow_lift * sc
            g.children.append(
                PathNode(
                    id=f"{face_id}_brow_{side_name}",
                    d=_brow_d(ex_cx, by, st.brow_width * sc * narrow, st.brow_thickness * sc, inner_down, side, st.brow_style, float(extras.get("brow_arch", 0.12))),
                    style=Style(fill=st.brow_color),
                    tags=["brow"],
                )
            )

        if st.cheek_color and ex.cheek_opacity > 0.01:
            ox, oy = st.cheek_offset
            g.children.append(
                EllipseNode(
                    id=f"{face_id}_cheek_{side_name}",
                    cx=cx + side * ox * sc * (0.75 if far else 1.0) + shift * 1.1,
                    cy=cy + oy * sc,
                    rx=st.cheek_rx * sc * narrow,
                    ry=st.cheek_ry * sc,
                    style=Style(fill=st.cheek_color, opacity=round(min(1.0, ex.cheek_opacity), 3)),
                    tags=["cheek"],
                )
            )

    if st.nose != "none":
        nx, ny = cx + shift * 1.4, cy + st.mouth_y * sc * 0.45
        r = (2.2 if st.nose == "dot" else 3.6) * sc
        g.children.append(EllipseNode(id=f"{face_id}_nose", cx=nx, cy=ny, rx=r * 1.2, ry=r, style=Style(fill=st.nose_color)))

    mshape = str(extras.get("mouth", _VISEME_ALIASES.get(ex.mouth_viseme, ex.mouth_viseme)))
    mx, my = cx + shift * 1.3, cy + st.mouth_y * sc
    mw = st.mouth_width * sc * float(extras.get("mouth_scale", 1.0)) * (1.0 - 0.2 * abs(turn))
    d, is_open = mouth_shape_d(mshape, mx, my, mw)
    mouth = GroupNode(id=f"{face_id}_mouth", tags=["mouth"])
    mouth.metadata["pivot"] = [mx, my]
    mouth.children.append(PathNode(id=f"{face_id}_mouth_cavity", d=d, style=Style(fill=st.mouth_color)))
    if is_open:
        if mshape in ("open_happy", "open_a"):
            mouth.children.append(
                EllipseNode(id=f"{face_id}_mouth_tongue", cx=mx, cy=my + mw * 0.36, rx=mw * 0.26, ry=mw * 0.14, style=Style(fill=st.tongue_color))
            )
        if st.teeth_color and mshape in ("grin", "open_happy"):
            tw = mw * (0.42 if mshape == "open_happy" else 0.38)
            ty = my - mw * (0.06 if mshape == "open_happy" else 0.12)
            mouth.children.append(
                PathNode(
                    id=f"{face_id}_mouth_teeth",
                    d=f"M {_p(mx - tw)} {_p(ty - mw * 0.02)} Q {_p(mx)} {_p(ty + mw * 0.06)} {_p(mx + tw)} {_p(ty - mw * 0.02)} L {_p(mx + tw * 0.9)} {_p(ty + mw * 0.12)} Q {_p(mx)} {_p(ty + mw * 0.18)} {_p(mx - tw * 0.9)} {_p(ty + mw * 0.12)} Z",
                    style=Style(fill=st.teeth_color),
                )
            )
    g.children.append(mouth)
    return g


def face_style_variant(style: FaceStyle, **changes: Any) -> FaceStyle:
    """Return a copy of `style` with `changes` applied (keeps character identity, varies one trait)."""
    return replace(style, **changes)

