"""PHASE 10 benchmark A: 30 s vertical (9:16) spot for VectorAI-Tools starring the mascot NODO.

NODO is an original lineless-flat mascot: a mint "anchor point" squircle with two bezier-handle
antennae (the visual signature of vector editing). Pipeline (public engine APIs only):
  Scene builders -> Shot(Timeline) -> Storyboard -> render_storyboard_media (Python MP4 + sheet)
  -> compile_storyboard_to_hyperframes_html -> `npx hyperframes render` (external).
Run: python benchmarks/phase10/A/spot.py
"""

from __future__ import annotations

import json
from pathlib import Path

import vectorai as va

HERE = Path(__file__).resolve().parent
W, H = 540.0, 960.0
FPS = 24
S = va.Style
FONT = "DejaVu Sans, Inter, sans-serif"
MONO = "DejaVu Sans Mono, monospace"

PAL = {
    "night": "#151a2e",
    "night2": "#1f2642",
    "mint": "#3fe0b0",
    "mint_dark": "#22b48a",
    "mint_light": "#8af2d2",
    "coral": "#ff6b5b",
    "sun": "#ffd24a",
    "cream": "#fff4e2",
    "ink": "#151a2e",
    "violet": "#7a6cff",
}

FACE = va.FaceStyle(
    eye_shape="round", eye_spacing=30, eye_rx=11, eye_ry=13, sclera=True, sclera_color="#ffffff",
    iris_color=PAL["ink"], pupil_color="#05070f", iris_ratio=0.62, highlight=True, lid_color=PAL["mint_dark"],
    brow_style="block", brow_color=PAL["ink"], brow_width=16, brow_thickness=4, brow_gap=8,
    mouth_y=28, mouth_width=24, mouth_color="#5a2027", tongue_color=PAL["coral"], teeth_color="#ffffff",
    cheek_color=PAL["coral"], cheek_rx=8, cheek_ry=5, cheek_offset=(40.0, 16.0),
)


def pts(seq):
    return [va.Point2D(float(x), float(y)) for x, y in seq]


# --------------------------------------------------------------------------- mascot
def nodo(nid: str, cx: float, cy: float, expr: str = "joy", scale: float = 1.0) -> va.GroupNode:
    """NODO, built around (cx, cy) = body centre; native size ~ 180 x 260 at scale 1."""
    k = scale
    g = va.GroupNode(id=nid)
    g.metadata["pivot"] = [cx, cy + 90 * k]  # feet pivot for squash / hop

    def X(v: float) -> float:
        return cx + v * k

    def Y(v: float) -> float:
        return cy + v * k

    g.children.append(va.EllipseNode(id=f"{nid}_shadow", cx=X(0), cy=Y(112), rx=78 * k, ry=10 * k,
                                     style=S(fill="#000000", opacity=0.25)))
    # feet
    for side, sx in (("l", -38), ("r", 38)):
        g.children.append(va.EllipseNode(id=f"{nid}_foot_{side}", cx=X(sx), cy=Y(98), rx=24 * k, ry=14 * k,
                                         style=S(fill=PAL["mint_dark"])))
    # bezier-handle antennae (handle bar + knob), lineless: thin rounded rects
    ant = va.GroupNode(id=f"{nid}_antennae")
    for side, sgn, col in (("l", -1, PAL["coral"]), ("r", 1, PAL["sun"])):
        bar = va.RectNode(id=f"{nid}_ant_{side}_bar", x=X(sgn * 34 - 3), y=Y(-150), width=6 * k, height=60 * k,
                          rx=3 * k, style=S(fill=PAL["mint_dark"]))
        bar.transform = va.Transform2D.translate(X(sgn * 34), Y(-90)).compose(
            va.Transform2D.rotate(sgn * 28)).compose(va.Transform2D.translate(-X(sgn * 34), -Y(-90)))
        ant.children.append(bar)
        kx, ky = X(sgn * 34 + sgn * 28), Y(-142)
        ant.children.append(va.RectNode(id=f"{nid}_ant_{side}_knob", x=kx - 11 * k, y=ky - 11 * k, width=22 * k,
                                        height=22 * k, rx=5 * k, style=S(fill=col)))
    ant.metadata["pivot"] = [cx, Y(-90)]
    g.children.append(ant)
    # body: squircle "anchor point"
    g.children.append(va.RectNode(id=f"{nid}_body", x=X(-90), y=Y(-100), width=180 * k, height=196 * k, rx=74 * k,
                                  style=S(fill=PAL["mint"])))
    # lineless form shadow (clipped by shape choice: lower crescent inside body)
    g.children.append(va.PathNode(
        id=f"{nid}_body_shade",
        d=(f"M{X(-88)},{Y(20)} C{X(-60)},{Y(70)} {X(60)},{Y(70)} {X(88)},{Y(20)} L{X(88)},{Y(22)} "
           f"C{X(86)},{Y(70)} {X(50)},{Y(96)} {X(0)},{Y(96)} C{X(-50)},{Y(96)} {X(-86)},{Y(70)} {X(-88)},{Y(22)} Z"),
        style=S(fill=PAL["mint_dark"], opacity=0.55)))
    g.children.append(va.EllipseNode(id=f"{nid}_body_light", cx=X(-46), cy=Y(-62), rx=22 * k, ry=12 * k,
                                     style=S(fill=PAL["mint_light"], opacity=0.8)))
    # belly "node" emblem: little diamond anchor
    g.children.append(va.PolygonNode(id=f"{nid}_emblem", points=pts([(X(0), Y(44)), (X(14), Y(58)), (X(0), Y(72)), (X(-14), Y(58))]),
                                     style=S(fill=PAL["cream"])))
    # arms
    for side, sgn in (("l", -1), ("r", 1)):
        arm = va.EllipseNode(id=f"{nid}_arm_{side}", cx=X(sgn * 96), cy=Y(18), rx=16 * k, ry=26 * k,
                             style=S(fill=PAL["mint_dark"]))
        arm.metadata["pivot"] = [X(sgn * 88), Y(0)]
        g.children.append(arm)
    face = va.build_face(f"{nid}_face", X(0), Y(-30), expr, FACE, scale=1.45 * k)
    g.children.append(face)
    return g


# --------------------------------------------------------------------------- helpers
def base(bg: str = PAL["night"]) -> va.Scene:
    sc = va.Scene(width=W, height=H, background=bg, title="NODO spot")
    sc.add_layer("bg")
    sc.add_layer("stage")
    sc.add_layer("typography")
    return sc


def layer(sc: va.Scene, lid: str) -> va.LayerNode:
    return next(lay for lay in sc.layers if lay.id == lid)


def text(tid: str, x: float, y: float, s: str, size: float, fill: str = PAL["cream"], weight: str | int = "800",
         anchor: str = "middle", family: str = FONT) -> va.TextNode:
    return va.TextNode(id=tid, x=x, y=y, text=s, style=S(fill=fill, font_size=size, font_weight=weight,
                                                           font_family=family, text_anchor=anchor))


def dots(sc: va.Scene, color: str = PAL["night2"]) -> None:
    g = va.GroupNode(id="bg_grid")
    for i in range(7):
        for j in range(12):
            g.children.append(va.CircleNode(id=f"bg_dot_{i}_{j}", cx=30 + i * 80, cy=40 + j * 80, r=3, style=S(fill=color)))
    layer(sc, "bg").children.append(g)


def fade_in(tid: str, t0: float, dur: float = 0.35, dy: float = 30.0) -> list[va.Track]:
    return [
        va.Track(tid, "opacity", [va.Keyframe(0, 0.0), va.Keyframe(t0, 0.0), va.Keyframe(t0 + dur, 1.0)]),
        va.Track(tid, "ty", [va.Keyframe(0, dy), va.Keyframe(t0, dy), va.Keyframe(t0 + dur, 0.0, "ease_out")]),
    ]


def pop(tid: str, t0: float, dur: float = 0.4) -> list[va.Track]:
    return [
        va.Track(tid, "opacity", [va.Keyframe(0, 0.0), va.Keyframe(t0, 0.0), va.Keyframe(t0 + 0.12, 1.0)]),
        va.Track(tid, "scale_x", [va.Keyframe(0, 0.2), va.Keyframe(t0, 0.2), va.Keyframe(t0 + dur, 1.0, "spring")]),
        va.Track(tid, "scale_y", [va.Keyframe(0, 0.2), va.Keyframe(t0, 0.2), va.Keyframe(t0 + dur, 1.0, "spring")]),
    ]


def wave(arm: str, t0: float, cycles: int = 3, period: float = 0.36) -> list[va.Track]:
    kf = [va.Keyframe(0, 0.0), va.Keyframe(t0, 0.0)]
    for c in range(cycles):
        kf.append(va.Keyframe(t0 + c * period + period * 0.5, -55.0, "ease_in_out"))
        kf.append(va.Keyframe(t0 + (c + 1) * period, -25.0, "ease_in_out"))
    kf.append(va.Keyframe(t0 + cycles * period + 0.2, 0.0, "ease_in_out"))
    return [va.Track(arm, "rotation_deg", kf)]


def antenna_wiggle(nid: str, t0: float, dur: float) -> list[va.Track]:
    n = max(2, int(dur / 0.5))
    kf = [va.Keyframe(t0 + i * dur / n, (6.0 if i % 2 else -6.0), "ease_in_out") for i in range(n + 1)]
    return [va.Track(f"{nid}_antennae", "rotation_deg", [va.Keyframe(0, 0.0)] + kf)]


def shot(sid: str, sc: va.Scene, dur: float, tracks: list[va.Track], role: str,
         trans: va.TransitionSpec | None = None) -> va.Shot:
    tl = va.Timeline(duration=dur, fps=FPS, tracks=va.merge_tracks(tracks))
    if trans is not None:
        tl.transitions.append(trans)
    return va.Shot(id=sid, scene=sc, timeline=tl, narrative_role=role)


# --------------------------------------------------------------------------- shots
def s1_hook() -> va.Shot:  # 0-4.5 s
    sc = base()
    dots(sc)
    st = layer(sc, "stage")
    st.children.append(nodo("nodo", W / 2, 560, "curious", 1.15))
    ty = layer(sc, "typography")
    ty.children.append(text("h1_a", W / 2, 170, "Your AI agent", 46))
    ty.children.append(text("h1_b", W / 2, 228, "writes SVG...", 46, PAL["mint"]))
    ty.children.append(text("h1_c", W / 2, 840, "but can it SEE it?", 40, PAL["sun"]))
    tr = va.macro_punch_in("nodo", start=0.15, duration=0.5, from_scale=0.2, drop_y=60)
    tr += fade_in("h1_a", 0.5) + fade_in("h1_b", 0.8) + fade_in("h1_c", 2.2, dy=-20)
    tr += va.acting_beat("nodo", "breathe", 0.9, duration=1.2, cycles=1)
    tr += antenna_wiggle("nodo", 1.0, 2.0)
    tr += va.acting_beat("nodo", "lean", 2.4, duration=1.6)
    return shot("hook", sc, 4.5, tr, "hook",
                va.TransitionSpec(id="t_hook", kind="flash_cut", start_t=4.35, duration=0.15, color=PAL["cream"], accent_color=None))


def s2_problem() -> va.Shot:  # 4.5-9 s
    sc = base("#2a1830")
    st = layer(sc, "stage")
    junk = va.GroupNode(id="junk")
    shapes = [(80, 260, 120, 60, 18, PAL["coral"]), (330, 220, 150, 90, -24, PAL["violet"]),
              (120, 420, 90, 140, 40, PAL["sun"]), (360, 400, 130, 50, -8, "#5b6b8c"),
              (60, 600, 160, 40, 65, "#5b6b8c")]
    for i, (x, y, w, h, r, c) in enumerate(shapes):
        rn = va.RectNode(id=f"junk_{i}", x=x, y=y, width=w, height=h, rx=6, style=S(fill=c, opacity=0.85))
        rn.transform = va.Transform2D.translate(x + w / 2, y + h / 2).compose(va.Transform2D.rotate(r)).compose(
            va.Transform2D.translate(-x - w / 2, -y - h / 2))
        junk.children.append(rn)
    st.children.append(junk)
    st.children.append(nodo("nodo2", 380, 690, "surprise", 0.85))
    ty = layer(sc, "typography")
    ty.children.append(text("p_a", W / 2, 130, "Valid XML.", 50))
    ty.children.append(text("p_b", W / 2, 190, "Broken art.", 50, PAL["coral"]))
    tr = []
    for i in range(len(shapes)):
        tr += pop(f"junk_{i}", 0.2 + i * 0.18, 0.35)
        tr += [va.Track(f"junk_{i}", "rotation_deg", [va.Keyframe(0, 0.0), va.Keyframe(1.5, 0.0),
                                                     va.Keyframe(4.4, (-1) ** i * 12.0, "ease_in_out")])]
    tr += fade_in("p_a", 0.3) + fade_in("p_b", 1.0)
    tr += fade_in("nodo2", 1.4, dy=80)
    tr += va.acting_beat("nodo2", "shiver", 2.0, duration=0.8, amplitude=1.3)
    tr += va.acting_beat("nodo2", "nod", 3.0, duration=1.0)
    return shot("problem", sc, 4.5, tr, "problem",
                va.TransitionSpec(id="t_prob", kind="iris_wipe", start_t=4.05, duration=0.45, color=PAL["night"],
                                  accent_color=PAL["mint"], direction="cover"))


def terminal(gid: str, x: float, y: float, w: float, lines: list[tuple[str, str]]) -> va.GroupNode:
    g = va.GroupNode(id=gid)
    h = 70 + 40 * len(lines)
    g.children.append(va.RectNode(id=f"{gid}_bg", x=x, y=y, width=w, height=h, rx=18, style=S(fill="#0b0f1c")))
    g.children.append(va.RectNode(id=f"{gid}_bar", x=x, y=y, width=w, height=36, rx=18, style=S(fill="#262d4a")))
    g.children.append(va.RectNode(id=f"{gid}_bar2", x=x, y=y + 18, width=w, height=18, style=S(fill="#262d4a")))
    for i, c in enumerate((PAL["coral"], PAL["sun"], PAL["mint"])):
        g.children.append(va.CircleNode(id=f"{gid}_dot{i}", cx=x + 24 + i * 22, cy=y + 18, r=6, style=S(fill=c)))
    for i, (s, c) in enumerate(lines):
        g.children.append(text(f"{gid}_l{i}", x + 22, y + 74 + i * 40, s, 21, c, "700", "start", MONO))
    return g


def s3_solution() -> va.Shot:  # 9-15 s
    sc = base()
    dots(sc)
    st = layer(sc, "stage")
    st.children.append(terminal("term", 40, 250, 460, [
        ("$ pip install -e .", PAL["cream"]),
        ("$ vectorai render spot.json", PAL["mint"]),
        ("$ vectorai preview --sheet", PAL["mint"]),
        ("  ok: true  (0 issues)", PAL["sun"]),
    ]))
    st.children.append(nodo("nodo3", 150, 700, "joy", 0.8))
    ty = layer(sc, "typography")
    ty.children.append(text("s_a", W / 2, 130, "Meet VectorAI-Tools", 40, PAL["mint"]))
    ty.children.append(text("s_b", W / 2, 180, "a vector engine built for agents", 26, PAL["cream"], "600"))
    ty.children.append(text("s_c", 400, 700, "Build.", 34, PAL["cream"], "800"))
    ty.children.append(text("s_d", 400, 745, "Render.", 34, PAL["mint"], "800"))
    ty.children.append(text("s_e", 400, 790, "See it.", 34, PAL["sun"], "800"))
    tr = fade_in("s_a", 0.2) + fade_in("s_b", 0.5)
    tr += pop("term", 0.7, 0.45)
    for i in range(4):
        tr += [va.Track(f"term_l{i}", "opacity", [va.Keyframe(0, 0.0), va.Keyframe(1.2 + i * 0.6, 0.0),
                                                  va.Keyframe(1.3 + i * 0.6, 1.0, "linear")])]
    tr += va.macro_punch_in("nodo3", start=1.0, duration=0.45, from_scale=0.3, drop_y=40)
    tr += va.acting_beat("nodo3", "hop", 3.8, duration=0.8, amplitude=0.7)
    tr += wave("nodo3_arm_l", 4.0, 3)
    tr += fade_in("s_c", 3.6, dy=0) + fade_in("s_d", 4.0, dy=0) + fade_in("s_e", 4.4, dy=0)
    return shot("solution", sc, 6.0, tr, "solution",
                va.TransitionSpec(id="t_sol", kind="flash_cut", start_t=5.85, duration=0.15, color=PAL["mint"], accent_color=None))


def card(gid: str, y: float, title: str, sub: str, accent: str) -> va.GroupNode:
    g = va.GroupNode(id=gid)
    g.children.append(va.RectNode(id=f"{gid}_bg", x=50, y=y, width=440, height=104, rx=26, style=S(fill=PAL["night2"])))
    g.children.append(va.RectNode(id=f"{gid}_chip", x=72, y=y + 26, width=52, height=52, rx=14, style=S(fill=accent)))
    g.children.append(text(f"{gid}_t", 146, y + 48, title, 27, PAL["cream"], "800", "start"))
    g.children.append(text(f"{gid}_s", 146, y + 80, sub, 19, "#aab3d6", "600", "start"))
    return g


def s4_features() -> va.Shot:  # 15-21 s
    sc = base()
    st = layer(sc, "stage")
    st.children.append(card("c1", 200, "Render > Observe > Fix", "agents check their own PNGs", PAL["mint"]))
    st.children.append(card("c2", 322, "Lineless flat art", "pro style direction built in", PAL["coral"]))
    st.children.append(card("c3", 444, "SVG  PNG  MP4", "+ HyperFrames export", PAL["sun"]))
    st.children.append(nodo("nodo4", W / 2, 760, "determination", 0.8))
    ty = layer(sc, "typography")
    ty.children.append(text("f_a", W / 2, 140, "One loop. Real pixels.", 40))
    tr = fade_in("f_a", 0.2)
    for i, gid in enumerate(("c1", "c2", "c3")):
        tr += fade_in(gid, 0.6 + i * 0.7, dy=60)
    tr += fade_in("nodo4", 0.3, dy=120)
    tr += va.acting_beat("nodo4", "nod", 0.9, duration=0.6)
    tr += va.acting_beat("nodo4", "nod", 1.6, duration=0.6)
    tr += va.acting_beat("nodo4", "nod", 2.3, duration=0.6)
    tr += va.acting_beat("nodo4", "bounce", 3.4, duration=0.5, cycles=3)
    tr += antenna_wiggle("nodo4", 3.0, 3.0)
    return shot("features", sc, 6.0, tr, "features",
                va.TransitionSpec(id="t_feat", kind="iris_wipe", start_t=5.55, duration=0.45, color=PAL["mint"],
                                  accent_color=PAL["sun"], direction="cover"))


def s5_deps() -> va.Shot:  # 21-25 s
    sc = base(PAL["cream"])
    st = layer(sc, "stage")
    st.children.append(nodo("nodo5", W / 2, 640, "joy", 1.0))
    ty = layer(sc, "typography")
    ty.children.append(text("d_a", W / 2, 190, "dependencies = []", 44, PAL["ink"], "800", "middle", MONO))
    ty.children.append(text("d_b", W / 2, 260, "stdlib-only core", 32, PAL["ink"], "700"))
    ty.children.append(text("d_c", W / 2, 305, "deterministic + offline", 32, PAL["night2"], "700"))
    tr = pop("d_a", 0.2, 0.45) + fade_in("d_b", 0.9) + fade_in("d_c", 1.3)
    tr += fade_in("nodo5", 0.0, dy=0)
    tr += va.acting_beat("nodo5", "hop", 1.5, duration=0.8, amplitude=0.9)
    tr += va.acting_beat("nodo5", "hop", 2.5, duration=0.8, amplitude=0.6)
    tr += va.acting_beat("nodo5", "breathe", 3.3, duration=0.7)
    return shot("deps", sc, 4.0, tr, "proof",
                va.TransitionSpec(id="t_dep", kind="flash_cut", start_t=3.85, duration=0.15, color=PAL["night"], accent_color=None))


def s6_cta() -> va.Shot:  # 25-30 s
    sc = base()
    dots(sc)
    st = layer(sc, "stage")
    star = va.PolygonNode(id="star", points=pts([(270, 128), (286, 168), (330, 170), (296, 196), (308, 238), (270, 214),
                                             (232, 238), (244, 196), (210, 170), (254, 168)]), style=S(fill=PAL["sun"]))
    star.metadata["pivot"] = [270.0, 185.0]
    st.children.append(star)
    st.children.append(nodo("nodo6", W / 2, 540, "joy", 1.0))
    btn = va.GroupNode(id="btn")
    btn.children.append(va.RectNode(id="btn_bg", x=60, y=740, width=420, height=84, rx=42, style=S(fill=PAL["mint"])))
    btn.children.append(text("btn_t", W / 2, 793, "Star it on GitHub", 32, PAL["ink"], "800"))
    btn.metadata["pivot"] = [270.0, 782.0]
    st.children.append(btn)
    ty = layer(sc, "typography")
    ty.children.append(text("cta_a", W / 2, 300, "Give your agent eyes.", 38))
    ty.children.append(text("cta_url", W / 2, 875, "github.com/Tolgrim-arch/VectorAI-Tools", 21, PAL["cream"], "700"))
    tr = pop("star", 0.1, 0.5)
    tr += [va.Track("star", "rotation_deg", [va.Keyframe(0, 0.0), va.Keyframe(0.1, -40.0), va.Keyframe(0.8, 0.0, "spring"),
                                             va.Keyframe(5.0, 20.0, "ease_in_out")])]
    tr += fade_in("cta_a", 0.4)
    tr += va.macro_punch_in("nodo6", start=0.2, duration=0.5, from_scale=0.3, drop_y=50)
    tr += wave("nodo6_arm_r", 1.0, 4)
    tr += pop("btn", 1.6, 0.5)
    tr += [va.Track("btn", "scale_x", [va.Keyframe(2.3, 1.0), va.Keyframe(2.7, 1.06, "ease_in_out"), va.Keyframe(3.1, 1.0, "ease_in_out"),
                                       va.Keyframe(3.5, 1.06, "ease_in_out"), va.Keyframe(3.9, 1.0, "ease_in_out")]),
           va.Track("btn", "scale_y", [va.Keyframe(2.3, 1.0), va.Keyframe(2.7, 1.06, "ease_in_out"), va.Keyframe(3.1, 1.0, "ease_in_out"),
                                       va.Keyframe(3.5, 1.06, "ease_in_out"), va.Keyframe(3.9, 1.0, "ease_in_out")])]
    tr += fade_in("cta_url", 2.0, dy=10)
    tr += va.acting_beat("nodo6", "bounce", 2.8, duration=0.5, cycles=3)
    return shot("cta", sc, 5.0, tr, "cta")


def build_storyboard() -> va.Storyboard:
    shots = [s1_hook(), s2_problem(), s3_solution(), s4_features(), s5_deps(), s6_cta()]
    return va.Storyboard(shots=shots, width=W, height=H, fps=FPS, title="NODO x VectorAI-Tools (30s)")


def main() -> None:
    sb = build_storyboard()
    total = sum(s.timeline.duration for s in sb.shots)
    out: dict = {"total_duration_s": total}
    # mascot turnaround still
    ms = base()
    layer(ms, "stage").children.append(nodo("nodo", W / 2, 500, "joy", 1.4))
    va.write_svg(ms, HERE / "nodo_mascot.svg")
    out["python_mp4"] = va.render_storyboard_media(sb, HERE / "spot_python.mp4", review_sheet_path=HERE / "review_sheet.png")
    va.render_storyboard_media(sb, HERE / "spot_preview.gif", fps=8, scale=0.4)
    html = va.compile_storyboard_to_hyperframes_html(sb, HERE / "hyperframes" / "index.html", composition_id="nodo-spot")
    out["hyperframes_html"] = str(html)
    from vectorai.inspect.art_direction import audit_storyboard_shots

    out["audit"] = audit_storyboard_shots(sb)
    text_ = json.dumps(out, indent=2, default=str).replace(str(HERE) + "/", "").replace(str(HERE), ".")
    (HERE / "spot_report.json").write_text(text_, encoding="utf-8")
    print(text_[:3000])


if __name__ == "__main__":
    main()
