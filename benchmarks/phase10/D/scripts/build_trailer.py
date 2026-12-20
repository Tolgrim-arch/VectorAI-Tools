"""Benchmark phase10/D — 25s vertical cozy-game trailer "CAFÉ BOO: Turno de Noche".

Builds a 6-shot VectorAI-Tools Storyboard (1080x1920, 24 fps), saves preproduction
artifacts, the storyboard JSON, per-shot key-frame SVGs, and compiles a self-contained
HyperFrames HTML composition (index.html) for `npx hyperframes render`.
Project-specific code only; the engine (vectorai/) is used as-is.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))

from vectorai.art.choreography import TransitionSpec  # noqa: E402
from vectorai.art.motion_engine import ColorKeyframe, Keyframe, Timeline  # noqa: E402
from vectorai.art.particles import ParticleEmitter  # noqa: E402
from vectorai.art.preproduction import CreativeBrief, StyleBible  # noqa: E402
from vectorai.art.storyboard import Shot, Storyboard, compile_storyboard_to_hyperframes_html  # noqa: E402
from vectorai.model.geometry import Transform2D  # noqa: E402
from vectorai.model.nodes import CircleNode, EllipseNode, GroupNode, PathNode, RectNode, TextNode  # noqa: E402
from vectorai.model.scene import Scene  # noqa: E402
from vectorai.model.style import GradientStop, LinearGradientDef, RadialGradientDef, Style  # noqa: E402

OUT = Path(__file__).resolve().parents[1]
W, H = 1080, 1920
FONT = "Inter, DejaVu Sans, sans-serif"

# ---------------------------------------------------------------- palette
NIGHT = "#1F1B3D"
PLUM = "#2E2754"
PLUM_2 = "#3B3166"
MOON = "#FCEBC2"
AMBER = "#FFB65C"
HONEY = "#F7C873"
CREAM = "#FFF4E0"
LATTE = "#C98B5B"
ESPRESSO = "#5A3A2E"
WOOD = "#8A5A3C"
WOOD_D = "#6B4430"
SAGE = "#8FBF95"
SAGE_D = "#5E9470"
BLUSH = "#FF9FB2"
GHOST = "#EEF3FF"
GHOST_SH = "#C5D2F2"
INK = "#2B2550"


def st(fill: str, **kw) -> Style:
    return Style(fill=fill, **kw)


def kf(*pairs, easing: str = "ease_out") -> list[Keyframe]:
    return [Keyframe(t=t, value=v, easing=easing) for t, v in pairs]


def new_scene(bg: str) -> Scene:
    s = Scene(width=W, height=H, view_box=(0, 0, W, H))
    s.background = bg
    return s


def add_text(s: Scene, layer: str, nid: str, x: float, y: float, text: str, size: float,
             fill: str = CREAM, weight: int = 800, spacing: float | None = None) -> None:
    s.add_node(
        TextNode(id=nid, x=x, y=y, text=text,
                 style=Style(fill=fill, font_family=FONT, font_size=size, font_weight=weight,
                             text_anchor="middle", letter_spacing=spacing)),
        layer_id=layer,
    )


def text_in(tl: Timeline, nid: str, t0: float, dy: float = 40.0, t_out: float | None = None) -> None:
    op = [(0.0, 0.0), (t0, 0.0), (t0 + 0.45, 1.0)]
    if t_out is not None:
        op += [(t_out, 1.0), (t_out + 0.3, 0.0)]
    tl.add_track(nid, "opacity", kf(*op))
    tl.add_track(nid, "ty", kf((0.0, dy), (t0, dy), (t0 + 0.55, 0.0)))


def pop_in(tl: Timeline, nid: str, t0: float, dur: float = 0.5) -> None:
    for p in ("scale_x", "scale_y"):
        tl.add_track(nid, p, [Keyframe(0.0, 0.0), Keyframe(t0, 0.0, "hold"),
                              Keyframe(t0 + dur, 1.0, "anticipation_overshoot")])


def caption_plate(s: Scene, layer: str, nid: str, y: float, h: float = 230) -> None:
    s.add_node(RectNode(id=nid, x=70, y=y, width=W - 140, height=h, rx=56,
                        style=st(NIGHT, fill_opacity=0.78)), layer_id=layer)


# ---------------------------------------------------------------- characters
def ghost(s: Scene, parent_layer: str, p: str, x: float, y: float, k: float = 1.0,
          apron: bool = True, glow: bool = True) -> str:
    """Boo, the little ghost barista. Returns the root group id `{p}`. Lineless flat art."""
    g = GroupNode(id=p, transform=Transform2D.translate(x, y).compose(Transform2D.scale(k, k)))
    s.add_node(g, layer_id=parent_layer)
    if glow:
        s.add_node(CircleNode(id=f"{p}_glow", cx=0, cy=-10, r=210, style=st("url(#ghost_glow)")), parent_id=p)
    body = GroupNode(id=f"{p}_body")
    s.add_node(body, parent_id=p)
    hem = "Q 83,128 67,96 Q 50,128 33,96 Q 17,128 0,96 Q -17,128 -33,96 Q -50,128 -67,96 Q -83,128 -100,92"
    s.add_node(PathNode(id=f"{p}_shape", d=f"M -100,10 C -100,-82 -56,-132 0,-132 C 56,-132 100,-82 100,10 L 100,92 {hem} Z",
                        style=st(GHOST)), parent_id=f"{p}_body")
    s.add_node(PathNode(id=f"{p}_shade", d=f"M 52,-118 C 86,-96 100,-58 100,10 L 100,92 Q 83,128 67,96 C 80,40 82,-40 52,-118 Z",
                        style=st(GHOST_SH)), parent_id=f"{p}_body")
    s.add_node(EllipseNode(id=f"{p}_shine", cx=-52, cy=-78, rx=16, ry=26,
                           transform=Transform2D.rotate(25), style=st("#FFFFFF", opacity=0.9)), parent_id=f"{p}_body")
    if apron:
        s.add_node(PathNode(id=f"{p}_apron", d="M -58,22 L 58,22 Q 62,78 46,104 L -46,104 Q -62,78 -58,22 Z",
                            style=st(LATTE)), parent_id=f"{p}_body")
        s.add_node(RectNode(id=f"{p}_pocket", x=-22, y=52, width=44, height=26, rx=8, style=st("#B0764B")),
                   parent_id=f"{p}_body")
        s.add_node(CircleNode(id=f"{p}_bean", cx=0, cy=65, r=6, style=st(ESPRESSO)), parent_id=f"{p}_body")
    for side, sx in (("l", -1), ("r", 1)):
        s.add_node(EllipseNode(id=f"{p}_arm_{side}", cx=sx * 104, cy=18, rx=22, ry=34,
                               transform=Transform2D.identity(), style=st(GHOST if side == "l" else GHOST_SH)),
                   parent_id=f"{p}_body")
    s.add_node(EllipseNode(id=f"{p}_eye_l", cx=-36, cy=-44, rx=12, ry=17, style=st(INK)), parent_id=f"{p}_body")
    s.add_node(EllipseNode(id=f"{p}_eye_r", cx=36, cy=-44, rx=12, ry=17, style=st(INK)), parent_id=f"{p}_body")
    s.add_node(CircleNode(id=f"{p}_hl_l", cx=-32, cy=-50, r=4.5, style=st("#FFFFFF")), parent_id=f"{p}_body")
    s.add_node(CircleNode(id=f"{p}_hl_r", cx=40, cy=-50, r=4.5, style=st("#FFFFFF")), parent_id=f"{p}_body")
    s.add_node(EllipseNode(id=f"{p}_blush_l", cx=-62, cy=-14, rx=16, ry=9, style=st(BLUSH, opacity=0.8)), parent_id=f"{p}_body")
    s.add_node(EllipseNode(id=f"{p}_blush_r", cx=62, cy=-14, rx=16, ry=9, style=st(BLUSH, opacity=0.8)), parent_id=f"{p}_body")
    s.add_node(PathNode(id=f"{p}_mouth", d="M -12,-20 Q 0,-4 12,-20 Q 0,-12 -12,-20 Z", style=st(INK)), parent_id=f"{p}_body")
    return p


def ghost_life(tl: Timeline, p: str, dur: float, bob: float = 14.0) -> None:
    """Idle float + blink for Boo."""
    n = int(dur / 0.9) + 2
    tl.add_track(f"{p}_body", "ty", [Keyframe(i * 0.9, (-bob if i % 2 else bob), "ease_in_out") for i in range(n)])
    tl.behaviors.append({"kind": "blink", "targets": [f"{p}_eye_l", f"{p}_eye_r"], "interval": 2.2, "duration": 0.14})


def cup(s: Scene, parent: str, p: str, x: float, y: float, k: float = 1.0, color: str = CREAM) -> None:
    g = GroupNode(id=p, transform=Transform2D.translate(x, y).compose(Transform2D.scale(k, k)))
    if parent in {ly.id for ly in s.layers}:
        s.add_node(g, layer_id=parent)
    else:
        s.add_node(g, parent_id=parent)
    s.add_node(EllipseNode(id=f"{p}_sh", cx=0, cy=62, rx=74, ry=12, style=st(INK, opacity=0.25)), parent_id=p)
    s.add_node(EllipseNode(id=f"{p}_saucer", cx=0, cy=56, rx=86, ry=16, style=st("#E8D9C0")), parent_id=p)
    s.add_node(PathNode(id=f"{p}_handle", d="M 48,-6 C 92,-10 92,42 44,40 L 44,26 C 70,26 70,6 48,8 Z", style=st(color)), parent_id=p)
    s.add_node(PathNode(id=f"{p}_body", d="M -58,-20 L 58,-20 C 58,30 36,54 0,54 C -36,54 -58,30 -58,-20 Z", style=st(color)), parent_id=p)
    s.add_node(EllipseNode(id=f"{p}_coffee", cx=0, cy=-20, rx=58, ry=13, style=st(LATTE)), parent_id=p)


def add_defs(s: Scene) -> None:
    s.add_def(RadialGradientDef(id="ghost_glow", stops=[GradientStop(0.0, "#BFD3FF", 0.55), GradientStop(1.0, "#BFD3FF", 0.0)]))
    s.add_def(RadialGradientDef(id="warm_glow", stops=[GradientStop(0.0, AMBER, 0.7), GradientStop(1.0, AMBER, 0.0)]))
    s.add_def(LinearGradientDef(id="sky", x1=0, y1=0, x2=0, y2=1,
                                stops=[GradientStop(0.0, "#141130"), GradientStop(0.6, PLUM), GradientStop(1.0, "#4A3B78")]))
    s.add_def(LinearGradientDef(id="wall", x1=0, y1=0, x2=0, y2=1,
                                stops=[GradientStop(0.0, PLUM), GradientStop(1.0, "#45386F")]))


def stars(s: Scene, layer: str, n: int = 26, seed: int = 7, ymax: float = 900) -> list[str]:
    ids = []
    v = seed
    for i in range(n):
        v = (v * 1103515245 + 12345) % 2147483648
        x = 40 + (v % 1000)
        v = (v * 1103515245 + 12345) % 2147483648
        y = 60 + (v % int(ymax))
        r = 3 + (i % 3) * 2
        nid = f"star_{i}"
        s.add_node(CircleNode(id=nid, cx=x, cy=y, r=r, style=st(MOON, opacity=0.85)), layer_id=layer)
        ids.append(nid)
    return ids


def twinkle(tl: Timeline, ids: list[str], dur: float) -> None:
    for i, nid in enumerate(ids[::2]):
        ph = (i * 0.37) % 1.2
        tl.add_track(nid, "opacity", [Keyframe(t, 0.25 if j % 2 else 0.95, "ease_in_out")
                                      for j, t in enumerate([ph + k * 0.8 for k in range(int(dur / 0.8) + 1)])])


def interior(s: Scene, layer: str) -> None:
    """Shared cafe interior backdrop: wall, round window with moon, shelves, counter."""
    s.add_node(RectNode(id="wall", x=0, y=0, width=W, height=H, style=st("url(#wall)")), layer_id=layer)
    s.add_node(CircleNode(id="win", cx=760, cy=470, r=190, style=st("#1A1636")), layer_id=layer)
    s.add_node(CircleNode(id="win_moon", cx=820, cy=420, r=70, style=st(MOON)), layer_id=layer)
    s.add_node(RectNode(id="win_bar_v", x=752, y=280, width=16, height=380, style=st(PLUM_2)), layer_id=layer)
    s.add_node(RectNode(id="win_bar_h", x=570, y=462, width=380, height=16, style=st(PLUM_2)), layer_id=layer)
    for i, y in enumerate((360, 600)):
        s.add_node(RectNode(id=f"shelf_{i}", x=60, y=y, width=360, height=22, rx=8, style=st(WOOD)), layer_id=layer)
        for j in range(4):
            col = (HONEY, SAGE, BLUSH, LATTE)[(i + j) % 4]
            s.add_node(RectNode(id=f"jar_{i}_{j}", x=80 + j * 84, y=y - 92, width=62, height=92, rx=18, style=st(col)),
                       layer_id=layer)
            s.add_node(RectNode(id=f"lid_{i}_{j}", x=86 + j * 84, y=y - 104, width=50, height=18, rx=6, style=st(WOOD_D)),
                       layer_id=layer)
    s.add_node(CircleNode(id="lamp_glow", cx=540, cy=230, r=330, style=st("url(#warm_glow)", opacity=0.55)), layer_id=layer)
    s.add_node(RectNode(id="lamp_cord", x=536, y=0, width=8, height=170, style=st(INK)), layer_id=layer)
    s.add_node(PathNode(id="lamp_shade", d="M 470,230 Q 540,140 610,230 Z", style=st(AMBER)), layer_id=layer)


def counter(s: Scene, layer: str, y: float = 1180) -> None:
    s.add_node(RectNode(id="counter_top", x=-20, y=y, width=W + 40, height=48, rx=16, style=st("#A9714C")), layer_id=layer)
    s.add_node(RectNode(id="counter_front", x=0, y=y + 40, width=W, height=H - y, style=st(WOOD)), layer_id=layer)
    for i in range(6):
        s.add_node(RectNode(id=f"plank_{i}", x=i * 180 + 84, y=y + 70, width=10, height=H - y, style=st(WOOD_D, opacity=0.5)),
                   layer_id=layer)


# ---------------------------------------------------------------- shots
def shot_hook() -> Shot:
    d = 4.0
    s = new_scene(NIGHT)
    add_defs(s)
    s.ensure_layer("sky")
    s.add_node(RectNode(id="sky_rect", x=0, y=0, width=W, height=H, style=st("url(#sky)")), layer_id="sky")
    st_ids = stars(s, "sky", ymax=760)
    s.add_node(CircleNode(id="moon", cx=860, cy=640, r=100, style=st(MOON)), layer_id="sky")
    s.add_node(CircleNode(id="moon_bite", cx=905, cy=612, r=86, style=st("#1D1940")), layer_id="sky")
    s.ensure_layer("city")
    for i, (x, w_, h_) in enumerate([(0, 200, 520), (180, 160, 640), (320, 220, 460), (720, 180, 600), (880, 220, 520)]):
        s.add_node(RectNode(id=f"bld_{i}", x=x, y=1500 - h_, width=w_, height=h_ + 420, style=st("#251F48")), layer_id="city")
        for j in range(3):
            s.add_node(RectNode(id=f"bwin_{i}_{j}", x=x + 40 + (j % 2) * 70, y=1500 - h_ + 60 + j * 120, width=34, height=48, rx=6,
                                style=st("#3A3168")), layer_id="city")
    s.ensure_layer("cafe")
    s.add_node(RectNode(id="cafe_wall", x=250, y=900, width=580, height=760, rx=24, style=st("#4B3F7E")), layer_id="cafe")
    s.add_node(PathNode(id="cafe_roof", d="M 220,920 L 540,700 L 860,920 Z", style=st("#5E3F6E")), layer_id="cafe")
    s.add_node(CircleNode(id="cafe_glow", cx=540, cy=1240, r=420, style=st("url(#warm_glow)")), layer_id="cafe")
    s.add_node(RectNode(id="cafe_window", x=310, y=1130, width=460, height=240, rx=30, style=st(AMBER)), layer_id="cafe")
    s.add_node(RectNode(id="cafe_window_bar", x=532, y=1130, width=16, height=240, style=st("#4B3F7E")), layer_id="cafe")
    ghost(s, "cafe", "peek", 430, 1300, k=0.55, apron=False, glow=False)
    for i in range(7):
        s.add_node(PathNode(id=f"awn_{i}", d=f"M {290 + i * 72},1040 L {362 + i * 72},1040 L {362 + i * 72},1090 Q {326 + i * 72},1120 {290 + i * 72},1090 Z",
                            style=st(BLUSH if i % 2 == 0 else CREAM)), layer_id="cafe")
    s.add_node(RectNode(id="sign_plate", x=360, y=940, width=360, height=80, rx=40, style=st(NIGHT)), layer_id="cafe")
    add_text(s, "cafe", "sign_text", 540, 996, "CAFÉ BOO", 52, fill=HONEY, spacing=4)
    s.add_node(RectNode(id="street", x=0, y=1640, width=W, height=280, style=st("#191533")), layer_id="cafe")
    s.ensure_layer("txt")
    add_text(s, "txt", "hook_1", 540, 380, "Cuando la ciudad", 84)
    add_text(s, "txt", "hook_2", 540, 480, "se va a dormir...", 84, fill=HONEY)

    tl = Timeline(duration=d, fps=24)
    twinkle(tl, st_ids, d)
    tl.add_track("__camera__", "cam_zoom", kf((0.0, 1.0), (d, 1.08), easing="ease_in_out"))
    tl.add_track("__camera__", "cam_y", kf((0.0, 960), (d, 1010), easing="ease_in_out"))
    # neon sign flickers on, window warms up
    tl.add_track("sign_text", "opacity", [Keyframe(0, 0.1), Keyframe(1.0, 0.1, "hold"), Keyframe(1.1, 1.0, "hold"),
                                          Keyframe(1.2, 0.2, "hold"), Keyframe(1.35, 1.0, "hold")])
    tl.add_color_track("cafe_window", "fill", [ColorKeyframe(0, "#3A3168"), ColorKeyframe(1.0, "#3A3168"), ColorKeyframe(1.6, AMBER)])
    tl.add_track("cafe_glow", "opacity", kf((0, 0.0), (1.0, 0.0), (1.8, 1.0)))
    tl.add_track("peek", "opacity", kf((0, 0.0), (2.0, 0.0), (2.4, 1.0)))
    tl.add_track("peek", "ty", kf((0, 60), (2.0, 60), (2.6, 0.0), easing="spring"))
    text_in(tl, "hook_1", 0.2)
    text_in(tl, "hook_2", 0.8)
    return Shot(id="hook", scene=s, timeline=tl, duration=d, narrative_role="hook",
                transition_out=TransitionSpec(id="tr1", kind="iris_wipe", duration=0.6, color=NIGHT, accent_color=HONEY,
                                              origin=(430, 1300)))


def shot_meet() -> Shot:
    d = 4.5
    s = new_scene(PLUM)
    add_defs(s)
    s.ensure_layer("bg")
    interior(s, "bg")
    s.ensure_layer("char")
    ghost(s, "char", "boo", 540, 960, k=1.9)
    s.ensure_layer("fg")
    counter(s, "fg", 1240)
    cup(s, "fg", "cup_a", 860, 1180, k=0.9)
    caption_plate(s, "fg", "cap_bg", 1480, 300)
    add_text(s, "fg", "meet_1", 540, 1590, "...Boo abre", 76)
    add_text(s, "fg", "meet_2", 540, 1690, "su cafetería", 76, fill=HONEY)
    s.ensure_layer("top")
    add_text(s, "top", "meet_tag", 540, 170, "UN PEQUEÑO FANTASMA · UNA GRAN CAFETERÍA", 34, fill=MOON, weight=700, spacing=2)

    tl = Timeline(duration=d, fps=24)
    tl.add_track("boo", "ty", kf((0, 700), (0.2, 700), (1.2, 0.0), easing="spring"))
    tl.add_track("boo", "opacity", kf((0, 0.0), (0.2, 0.0), (0.6, 1.0)))
    ghost_life(tl, "boo", d)
    tl.add_track("boo_arm_l", "rotation_deg", [Keyframe(t, v, "ease_in_out") for t, v in
                                               [(0, 0), (1.3, 0), (1.55, -40), (1.8, 10), (2.05, -40), (2.3, 10), (2.55, -40), (2.9, 0)]])
    tl.add_track("cap_bg", "opacity", kf((0, 0), (1.0, 0), (1.3, 1)))
    text_in(tl, "meet_1", 1.2)
    text_in(tl, "meet_2", 1.6)
    text_in(tl, "meet_tag", 2.2, dy=-20)
    tl.add_track("__camera__", "cam_zoom", kf((0, 1.0), (d, 1.06), easing="ease_in_out"))
    tl.add_emitter(ParticleEmitter(id="motes", kind="floating_bokeh", origin=(540, 900), start_t=0.0, duration=d,
                                   count=14, colors=[HONEY, MOON, "#BFD3FF"], size=14, radius=480, seed=3))
    return Shot(id="meet", scene=s, timeline=tl, duration=d, narrative_role="character",
                transition_out=TransitionSpec(id="tr2", kind="blob_wipe", duration=0.6, color=HONEY, accent_color=CREAM))


def shot_brew() -> Shot:
    d = 4.5
    s = new_scene("#F3DDB8")
    add_defs(s)
    s.ensure_layer("bg")
    s.add_node(RectNode(id="tile_bg", x=0, y=0, width=W, height=H, style=st("#F3DDB8")), layer_id="bg")
    for r in range(10):
        for c in range(6):
            if (r + c) % 2 == 0:
                s.add_node(RectNode(id=f"tile_{r}_{c}", x=c * 180, y=r * 180, width=180, height=180,
                                    style=st("#EED1A4")), layer_id="bg")
    s.ensure_layer("machine")
    s.add_node(RectNode(id="mach_body", x=140, y=420, width=560, height=720, rx=70, style=st("#D9714E")), layer_id="machine")
    s.add_node(RectNode(id="mach_top", x=180, y=360, width=480, height=90, rx=40, style=st("#B85A3C")), layer_id="machine")
    s.add_node(CircleNode(id="mach_gauge", cx=420, cy=560, r=78, style=st(CREAM)), layer_id="machine")
    s.add_node(RectNode(id="mach_needle", x=416, y=500, width=8, height=64, rx=4, style=st(ESPRESSO)), layer_id="machine")
    s.add_node(RectNode(id="mach_head", x=300, y=700, width=240, height=90, rx=26, style=st("#8C3F2A")), layer_id="machine")
    s.add_node(RectNode(id="mach_spout", x=400, y=786, width=40, height=40, rx=8, style=st(ESPRESSO)), layer_id="machine")
    s.add_node(RectNode(id="pour", x=410, y=826, width=20, height=200, rx=10, style=st(ESPRESSO)), layer_id="machine")
    s.add_node(RectNode(id="mach_tray", x=200, y=1100, width=440, height=60, rx=20, style=st("#8C3F2A")), layer_id="machine")
    cup(s, "machine", "brew_cup", 420, 1040, k=1.25)
    s.add_node(PathNode(id="latte_heart", d="M 420,1030 C 380,1000 386,968 410,972 C 416,973 420,980 420,986 C 420,980 424,973 430,972 C 454,968 460,1000 420,1030 Z",
                        style=st(CREAM)), layer_id="machine")
    s.ensure_layer("char")
    ghost(s, "char", "barista", 850, 760, k=1.2)
    s.ensure_layer("fg")
    s.add_node(RectNode(id="counter_b", x=0, y=1160, width=W, height=760, style=st(WOOD)), layer_id="fg")
    caption_plate(s, "fg", "cap_b", 1430, 330)
    add_text(s, "fg", "brew_1", 540, 1550, "Prepara lattes", 80)
    add_text(s, "fg", "brew_2", 540, 1660, "a la luz de la luna", 64, fill=HONEY)
    s.add_node(RectNode(id="ui_chip", x=60, y=110, width=420, height=96, rx=48, style=st(NIGHT, fill_opacity=0.85)), layer_id="fg")
    add_text(s, "fg", "ui_chip_t", 270, 175, "PEDIDO: LATTE", 40, fill=MOON)

    tl = Timeline(duration=d, fps=24)
    ghost_life(tl, "barista", d, bob=10)
    tl.add_track("barista_arm_l", "rotation_deg", [Keyframe(t, v, "ease_in_out") for t, v in
                                                   [(0, 0), (0.5, 35), (0.8, 20), (1.1, 35), (1.4, 20), (1.8, 0)]])
    tl.add_track("mach_needle", "rotation_deg", kf((0, -60), (0.6, -60), (1.4, 50), (2.6, 50), (3.0, 0), easing="ease_in_out"))
    tl.add_track("pour", "scale_y", kf((0, 0.0), (0.8, 0.0), (1.1, 1.0), (2.4, 1.0), (2.6, 0.0)))
    tl.add_track("pour", "opacity", kf((0, 0), (0.8, 0), (0.85, 1), (2.5, 1), (2.6, 0)))
    tl.add_track("latte_heart", "opacity", kf((0, 0), (2.6, 0), (2.9, 1)))
    pop_in(tl, "latte_heart", 2.6, 0.5)
    tl.add_track("ui_chip", "tx", kf((0, -520), (0.2, -520), (0.7, 0), easing="spring"))
    tl.add_track("ui_chip_t", "tx", kf((0, -520), (0.2, -520), (0.7, 0), easing="spring"))
    tl.add_track("cap_b", "opacity", kf((0, 0), (0.3, 0), (0.6, 1)))
    text_in(tl, "brew_1", 0.5)
    text_in(tl, "brew_2", 0.9)
    tl.add_track("__camera__", "cam_zoom", kf((0, 1.0), (2.4, 1.0), (3.2, 1.05), easing="ease_in_out"))
    tl.add_track("__camera__", "cam_y", kf((0, 960), (2.4, 960), (3.2, 1000), easing="ease_in_out"))
    tl.add_emitter(ParticleEmitter(id="steam", kind="floating_bokeh", origin=(420, 900), start_t=2.6, duration=1.9,
                                   count=10, colors=["#FFFFFF", CREAM], size=18, radius=120, seed=11))
    tl.add_emitter(ParticleEmitter(id="heart_spark", kind="sparkle_twinkle", origin=(420, 980), start_t=2.8, duration=1.4,
                                   count=10, colors=[HONEY, BLUSH, "#FFFFFF"], size=16, radius=170, seed=5))
    return Shot(id="brew", scene=s, timeline=tl, duration=d, narrative_role="gameplay_core",
                transition_out=TransitionSpec(id="tr3", kind="angled_wipe", duration=0.55, color=PLUM, accent_color=HONEY))


def critter_cat(s: Scene, layer: str, p: str, x: float, y: float) -> None:
    s.add_node(GroupNode(id=p, transform=Transform2D.translate(x, y)), layer_id=layer)
    s.add_node(EllipseNode(id=f"{p}_b", cx=0, cy=40, rx=95, ry=110, style=st("#8A7FC0")), parent_id=p)
    s.add_node(PathNode(id=f"{p}_ears", d="M -78,-70 L -60,-150 L -18,-96 Z M 78,-70 L 60,-150 L 18,-96 Z", style=st("#8A7FC0")), parent_id=p)
    s.add_node(CircleNode(id=f"{p}_h", cx=0, cy=-50, r=86, style=st("#8A7FC0")), parent_id=p)
    s.add_node(EllipseNode(id=f"{p}_el", cx=-32, cy=-56, rx=14, ry=18, style=st(HONEY)), parent_id=p)
    s.add_node(EllipseNode(id=f"{p}_er", cx=32, cy=-56, rx=14, ry=18, style=st(HONEY)), parent_id=p)
    s.add_node(PathNode(id=f"{p}_nose", d="M -9,-24 L 9,-24 L 0,-14 Z", style=st(BLUSH)), parent_id=p)


def critter_owl(s: Scene, layer: str, p: str, x: float, y: float) -> None:
    s.add_node(GroupNode(id=p, transform=Transform2D.translate(x, y)), layer_id=layer)
    s.add_node(EllipseNode(id=f"{p}_b", cx=0, cy=0, rx=100, ry=130, style=st("#9A6B4F")), parent_id=p)
    s.add_node(EllipseNode(id=f"{p}_belly", cx=0, cy=40, rx=64, ry=78, style=st("#E3C39A")), parent_id=p)
    s.add_node(PathNode(id=f"{p}_tufts", d="M -90,-80 L -70,-150 L -30,-110 Z M 90,-80 L 70,-150 L 30,-110 Z", style=st("#9A6B4F")), parent_id=p)
    for side, sx in (("l", -1), ("r", 1)):
        s.add_node(CircleNode(id=f"{p}_ring_{side}", cx=sx * 40, cy=-50, r=36, style=st(CREAM)), parent_id=p)
        s.add_node(CircleNode(id=f"{p}_pupil_{side}", cx=sx * 40, cy=-50, r=16, style=st(INK)), parent_id=p)
    s.add_node(PathNode(id=f"{p}_beak", d="M -12,-24 L 12,-24 L 0,4 Z", style=st(HONEY)), parent_id=p)


def bubble(s: Scene, layer: str, p: str, x: float, y: float, icon: str) -> None:
    s.add_node(GroupNode(id=p, transform=Transform2D.translate(x, y)), layer_id=layer)
    s.add_node(RectNode(id=f"{p}_bg", x=-80, y=-70, width=160, height=130, rx=50, style=st(CREAM)), parent_id=p)
    s.add_node(PathNode(id=f"{p}_tail", d="M -20,56 L 0,96 L 20,56 Z", style=st(CREAM)), parent_id=p)
    if icon == "cookie":
        s.add_node(CircleNode(id=f"{p}_ic", cx=0, cy=-6, r=40, style=st("#D99A5B")), parent_id=p)
        for i, (cx, cy) in enumerate([(-14, -18), (12, -4), (-6, 14), (18, -24)]):
            s.add_node(CircleNode(id=f"{p}_chip{i}", cx=cx, cy=cy, r=6, style=st(ESPRESSO)), parent_id=p)
    elif icon == "heart":
        s.add_node(PathNode(id=f"{p}_ic", d="M 0,30 C -50,-4 -36,-44 -12,-40 C -4,-39 0,-30 0,-24 C 0,-30 4,-39 12,-40 C 36,-44 50,-4 0,30 Z",
                            style=st(BLUSH)), parent_id=p)
    else:
        s.add_node(RectNode(id=f"{p}_ic", x=-30, y=-36, width=60, height=60, rx=14, style=st(LATTE)), parent_id=p)
        s.add_node(EllipseNode(id=f"{p}_ic2", cx=0, cy=-34, rx=30, ry=8, style=st(ESPRESSO)), parent_id=p)


def shot_guests() -> Shot:
    d = 4.5
    s = new_scene(PLUM)
    add_defs(s)
    s.ensure_layer("bg")
    interior(s, "bg")
    s.ensure_layer("guests")
    critter_cat(s, "guests", "cat", 250, 1060)
    critter_owl(s, "guests", "owl", 820, 1040)
    ghost(s, "guests", "host", 540, 820, k=1.0)
    s.ensure_layer("fg")
    counter(s, "fg", 1180)
    cup(s, "fg", "serve_cup", 540, 1150, k=0.75)
    s.ensure_layer("ui")
    bubble(s, "ui", "bub_cat", 250, 760, "cookie")
    bubble(s, "ui", "bub_owl", 820, 720, "cup")
    bubble(s, "ui", "bub_love", 220, 760, "heart")
    caption_plate(s, "ui", "cap_g", 1440, 320)
    add_text(s, "ui", "g_1", 540, 1560, "Atiende a clientes", 76)
    add_text(s, "ui", "g_2", 540, 1665, "muy nocturnos", 76, fill=HONEY)

    tl = Timeline(duration=d, fps=24)
    ghost_life(tl, "host", d, bob=10)
    for nid, t0 in (("cat", 0.0), ("owl", 0.25)):
        tl.add_track(nid, "ty", kf((0, 500), (t0, 500), (t0 + 0.7, 0.0), easing="spring"))
    tl.add_track("owl_pupil_l", "tx", kf((0, 0), (1.6, 0), (1.9, -12), (3.0, -12), (3.3, 0)))
    tl.add_track("owl_pupil_r", "tx", kf((0, 0), (1.6, 0), (1.9, -12), (3.0, -12), (3.3, 0)))
    pop_in(tl, "bub_cat", 0.7)
    pop_in(tl, "bub_owl", 1.0)
    tl.add_track("bub_cat", "opacity", kf((0, 1), (2.4, 1), (2.6, 0)))
    tl.add_track("serve_cup", "tx", kf((0, 0), (1.5, 0), (2.3, -270), easing="ease_in_out"))
    tl.add_track("host", "tx", kf((0, 0), (1.5, 0), (2.3, -40), (3.4, -40), (4.0, 0), easing="ease_in_out"))
    pop_in(tl, "bub_love", 2.6)
    tl.add_track("cat", "scale_y", kf((0, 1), (2.4, 1), (2.6, 1.08), (2.9, 1.0), easing="ease_in_out"))
    tl.add_track("cap_g", "opacity", kf((0, 0), (0.3, 0), (0.6, 1)))
    text_in(tl, "g_1", 0.5)
    text_in(tl, "g_2", 0.9)
    tl.add_emitter(ParticleEmitter(id="love", kind="sparkle_twinkle", origin=(250, 760), start_t=2.7, duration=1.6,
                                   count=12, colors=[BLUSH, HONEY, CREAM], size=18, radius=200, seed=9))
    return Shot(id="guests", scene=s, timeline=tl, duration=d, narrative_role="gameplay_social",
                transition_out=TransitionSpec(id="tr4", kind="blob_wipe", duration=0.6, color=SAGE, accent_color=CREAM))


def shot_decor() -> Shot:
    d = 4.0
    s = new_scene("#3A2F63")
    add_defs(s)
    s.ensure_layer("room")
    s.add_node(RectNode(id="room_wall", x=0, y=0, width=W, height=1300, style=st("url(#wall)")), layer_id="room")
    s.add_node(RectNode(id="room_floor", x=0, y=1300, width=W, height=620, style=st("#5A3E57")), layer_id="room")
    s.ensure_layer("decor")
    # string lights
    s.add_node(PathNode(id="light_wire", d="M 0,260 Q 270,380 540,260 Q 810,380 1080,260", style=st("none")), layer_id="decor")
    bulbs = []
    for i in range(9):
        x = 60 + i * 120
        y = 300 + (60 if i % 4 in (1, 2) else 20)
        nid = f"bulb_{i}"
        s.add_node(CircleNode(id=nid, cx=x, cy=y, r=20, style=st((HONEY, BLUSH, SAGE)[i % 3])), layer_id="decor")
        bulbs.append(nid)
    s.add_node(EllipseNode(id="rug", cx=540, cy=1440, rx=440, ry=120, style=st(BLUSH)), layer_id="decor")
    s.add_node(EllipseNode(id="rug_in", cx=540, cy=1440, rx=330, ry=80, style=st("#FFC0CC")), layer_id="decor")
    s.add_node(GroupNode(id="plant"), layer_id="decor")
    s.add_node(RectNode(id="pot", x=90, y=1200, width=160, height=150, rx=30, style=st("#D9714E")), parent_id="plant")
    for i, (dx, rot) in enumerate([(-40, -30), (0, 0), (40, 30), (-20, -12), (25, 15)]):
        s.add_node(EllipseNode(id=f"leaf_{i}", cx=170 + dx, cy=1110, rx=34, ry=100,
                               transform=Transform2D.identity(), style=st(SAGE if i % 2 else SAGE_D)), parent_id="plant")
        s.find_node(f"leaf_{i}").metadata["pivot"] = [170 + dx, 1200]
    s.add_node(GroupNode(id="bookshelf"), layer_id="decor")
    s.add_node(RectNode(id="bs_frame", x=760, y=760, width=260, height=560, rx=20, style=st(WOOD)), parent_id="bookshelf")
    for r in range(3):
        for b in range(4):
            s.add_node(RectNode(id=f"book_{r}_{b}", x=785 + b * 56, y=800 + r * 170, width=44, height=130, rx=8,
                                style=st((HONEY, SAGE, BLUSH, CREAM)[(r + b) % 4])), parent_id="bookshelf")
    s.add_node(GroupNode(id="table"), layer_id="decor")
    s.add_node(EllipseNode(id="table_top", cx=470, cy=1260, rx=200, ry=46, style=st("#A9714C")), parent_id="table")
    s.add_node(RectNode(id="table_leg", x=455, y=1280, width=30, height=160, style=st(WOOD_D)), parent_id="table")
    cup(s, "table", "table_cup", 420, 1205, k=0.55)
    s.add_node(CircleNode(id="candle_glow", cx=560, cy=1180, r=120, style=st("url(#warm_glow)")), parent_id="table")
    s.add_node(RectNode(id="candle", x=545, y=1180, width=30, height=60, rx=8, style=st(CREAM)), parent_id="table")
    s.add_node(EllipseNode(id="flame", cx=560, cy=1166, rx=10, ry=18, style=st(AMBER)), parent_id="table")
    ghost(s, "decor", "deco_boo", 560, 760, k=0.95)
    s.ensure_layer("ui")
    caption_plate(s, "ui", "cap_d", 1560, 280)
    add_text(s, "ui", "d_1", 540, 1670, "Decora tu rincón", 76)
    add_text(s, "ui", "d_2", 540, 1770, "más acogedor", 64, fill=HONEY)
    s.add_node(RectNode(id="coin_chip", x=640, y=110, width=380, height=96, rx=48, style=st(NIGHT, fill_opacity=0.85)), layer_id="ui")
    add_text(s, "ui", "coin_t", 830, 175, "★ NIVEL 3", 44, fill=HONEY)

    tl = Timeline(duration=d, fps=24)
    ghost_life(tl, "deco_boo", d, bob=12)
    for i, nid in enumerate(bulbs):
        pop_in(tl, nid, 0.1 + i * 0.06, 0.35)
    for nid, t0 in (("rug", 0.5), ("rug_in", 0.55), ("plant", 0.8), ("bookshelf", 1.1), ("table", 1.4)):
        pop_in(tl, nid, t0, 0.55)
    for i in range(5):
        tl.add_track(f"leaf_{i}", "rotation_deg", [Keyframe(t, (4 if j % 2 else -4), "ease_in_out")
                                                   for j, t in enumerate([k_ * 0.7 for k_ in range(7)])])
    tl.add_track("flame", "scale_y", [Keyframe(t, 1.0 + (0.18 if j % 2 else 0.0), "ease_in_out") for j, t in enumerate([k_ * 0.25 for k_ in range(17)])])
    tl.add_track("coin_chip", "tx", kf((0, 520), (1.8, 520), (2.3, 0), easing="spring"))
    tl.add_track("coin_t", "tx", kf((0, 520), (1.8, 520), (2.3, 0), easing="spring"))
    tl.add_track("cap_d", "opacity", kf((0, 0), (0.3, 0), (0.6, 1)))
    text_in(tl, "d_1", 0.5)
    text_in(tl, "d_2", 0.9)
    tl.add_emitter(ParticleEmitter(id="lvl", kind="confetti_burst", origin=(830, 160), start_t=2.3, duration=1.4,
                                   count=18, colors=[HONEY, BLUSH, SAGE, CREAM], size=12, speed=380, gravity=520, seed=4))
    return Shot(id="decor", scene=s, timeline=tl, duration=d, narrative_role="progression",
                transition_out=TransitionSpec(id="tr5", kind="iris_wipe", duration=0.6, color=NIGHT, accent_color=HONEY,
                                              origin=(560, 760)))


def shot_cta() -> Shot:
    d = 3.5
    s = new_scene(NIGHT)
    add_defs(s)
    s.ensure_layer("sky")
    s.add_node(RectNode(id="cta_sky", x=0, y=0, width=W, height=H, style=st("url(#sky)")), layer_id="sky")
    st_ids = stars(s, "sky", n=30, seed=21, ymax=1700)
    s.add_node(CircleNode(id="cta_moon", cx=540, cy=640, r=300, style=st(MOON, opacity=0.95)), layer_id="sky")
    s.ensure_layer("hero")
    ghost(s, "hero", "logo_boo", 540, 640, k=1.5)
    cup(s, "hero", "logo_cup", 700, 800, k=0.7)
    s.ensure_layer("title")
    add_text(s, "title", "t_main", 540, 1130, "CAFÉ BOO", 150, fill=CREAM, weight=900, spacing=6)
    add_text(s, "title", "t_sub", 540, 1240, "TURNO DE NOCHE", 62, fill=HONEY, weight=800, spacing=10)
    add_text(s, "title", "t_tag", 540, 1360, "Un juego cozy de gestión", 46, fill=MOON, weight=600)
    s.add_node(RectNode(id="cta_btn", x=170, y=1480, width=740, height=130, rx=65, style=st(HONEY)), layer_id="title")
    add_text(s, "title", "cta_txt", 540, 1562, "AÑÁDELO A TU WISHLIST", 50, fill=NIGHT, weight=900)
    add_text(s, "title", "cta_soon", 540, 1730, "PRÓXIMAMENTE · PC Y CONSOLAS", 36, fill=MOON, weight=700, spacing=3)

    tl = Timeline(duration=d, fps=24)
    twinkle(tl, st_ids, d)
    tl.add_track("cta_moon", "scale_x", kf((0, 0.6), (0.7, 1.0), easing="ease_out"))
    tl.add_track("cta_moon", "scale_y", kf((0, 0.6), (0.7, 1.0), easing="ease_out"))
    pop_in(tl, "logo_boo", 0.15, 0.6)
    ghost_life(tl, "logo_boo", d, bob=10)
    pop_in(tl, "logo_cup", 0.5, 0.5)
    pop_in(tl, "t_main", 0.6, 0.55)
    text_in(tl, "t_sub", 0.9)
    text_in(tl, "t_tag", 1.2)
    pop_in(tl, "cta_btn", 1.5, 0.5)
    pop_in(tl, "cta_txt", 1.55, 0.5)
    tl.add_track("cta_btn", "opacity", kf((0, 1), (2.4, 1), (2.6, 0.85), (2.8, 1), (3.0, 0.85), (3.2, 1), easing="ease_in_out"))
    text_in(tl, "cta_soon", 1.9, dy=20)
    tl.add_emitter(ParticleEmitter(id="cta_spark", kind="sparkle_twinkle", origin=(540, 640), start_t=0.5, duration=3.0,
                                   count=16, colors=[HONEY, CREAM, BLUSH], size=18, radius=360, seed=12))
    return Shot(id="cta", scene=s, timeline=tl, duration=d, narrative_role="cta")


def preproduction() -> dict:
    brief = CreativeBrief(
        goal="Tráiler publicitario vertical 9:16 de 25 s para un videojuego cozy ficticio: CAFÉ BOO — Turno de Noche.",
        subject="Boo, un pequeño fantasma barista que administra una cafetería durante la noche.",
        audience="Jugadores de juegos cozy/gestión en redes verticales (Reels, Shorts, TikTok).",
        core_promise="Gestión tranquila y adorable: preparar cafés, atender clientes nocturnos y decorar.",
        hook_concept="La ciudad duerme; el letrero de neón CAFÉ BOO parpadea y un fantasmita se asoma por la ventana.",
        tone="Cálido, tierno, nocturno, relajado.",
        format_aspect="vertical_9_16",
        target_duration_sec=25.0,
        cta="AÑÁDELO A TU WISHLIST · Próximamente",
        anti_cliche_notes=["Fantasma tierno, nunca terrorífico: sin calaveras ni verdes tóxicos.",
                           "Noche índigo cálida con luz ámbar, no negro puro.",
                           "Arte plano sin contornos (lineless flat art)."],
    )
    style = StyleBible(
        name="Café Boo Moonlit Cozy",
        aesthetic_direction="Lineless flat art cozy: formas redondeadas, índigo nocturno + ámbar/miel + rosa rubor.",
        palette=[NIGHT, PLUM, MOON, AMBER, HONEY, CREAM, LATTE, WOOD, SAGE, BLUSH, GHOST],
        font_family=FONT,
        shape_language="soft_rounded",
        motion_personality="floaty_spring",
        fx_preset="clean-commercial",
    )
    return {"brief": brief.to_dict(), "style": style.to_dict()}


def build() -> Storyboard:
    sb = Storyboard(shots=[shot_hook(), shot_meet(), shot_brew(), shot_guests(), shot_decor(), shot_cta()],
                    width=W, height=H, fps=24, title="CAFÉ BOO — Turno de Noche (tráiler 25s)")
    return sb


if __name__ == "__main__":
    (OUT / "assets").mkdir(parents=True, exist_ok=True)
    (OUT / "assets" / "preproduction.json").write_text(json.dumps(preproduction(), indent=2, ensure_ascii=False), encoding="utf-8")
    sb = build()
    (OUT / "assets" / "storyboard.json").write_text(sb.to_json(indent=None), encoding="utf-8")
    hf = OUT / "hyperframes"
    hf.mkdir(exist_ok=True)
    compile_storyboard_to_hyperframes_html(sb, hf / "index.html", composition_id="main")
    print(json.dumps({"ok": True, "duration": sb.total_duration, "shots": [w["id"] for w in sb.shot_windows()]}))
