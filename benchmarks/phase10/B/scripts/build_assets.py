"""Build lineless flat SVG assets for TSUKI USAGI (月うさぎ) with VectorAI-Tools.

Fictional Japanese artisanal dessert brand. All shapes are fill-only (no outlines),
per docs/ART_DIRECTION.md. Every animatable part has a stable semantic id so the
HyperFrames composition can rig it with GSAP.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))

from vectorai.art.preproduction import CreativeBrief, StyleBible  # noqa: E402
from vectorai.model.nodes import CircleNode, EllipseNode, GroupNode, PathNode, RectNode  # noqa: E402
from vectorai.model.scene import Scene  # noqa: E402
from vectorai.model.style import Style  # noqa: E402
from vectorai.svg.exporter import export_svg  # noqa: E402

BASE = Path(__file__).resolve().parents[1]
OUT = BASE / "assets" / "svg"
OUT.mkdir(parents=True, exist_ok=True)

# ---- Palette (StyleBible) ----
NIGHT = "#1D2550"      # ai-iro indigo night
NIGHT_D = "#141A3D"
MOON = "#FFF0CF"       # moon cream
MOON_S = "#F6DDA8"     # moon shade
SAKURA = "#FF9FB7"
SAKURA_S = "#F27A9A"
SAKURA_L = "#FFD0DC"
MOCHI = "#FFFBF2"
MOCHI_S = "#EDE2CF"
MATCHA = "#7FB24E"
MATCHA_S = "#5E9137"
ANKO = "#5A2E2A"
ANKO_S = "#43201E"
ICHIGO = "#F0384B"
ICHIGO_S = "#C9223A"
KAKI = "#FF7A3D"       # persimmon accent
BAMBOO = "#E9C27A"
BAMBOO_S = "#C99A4E"


def F(c: str, o: float | None = None) -> Style:
    return Style(fill=c, fill_opacity=o) if o is not None else Style(fill=c)


def scene(w: int, h: int) -> Scene:
    s = Scene(width=w, height=h, view_box=(0, 0, w, h))
    s.ensure_layer("art")
    return s


def g(s: Scene, gid: str, parent: str | None = None) -> str:
    if parent:
        s.add_node(GroupNode(id=gid), parent_id=parent)
    else:
        s.add_node(GroupNode(id=gid), layer_id="art")
    return gid


def save(s: Scene, name: str) -> None:
    (OUT / f"{name}.svg").write_text(export_svg(s), encoding="utf-8")
    (OUT / f"{name}.scene.json").write_text(json.dumps(s.to_dict(), indent=1), encoding="utf-8")


def preproduction() -> None:
    brief = CreativeBrief(
        goal="Spot vertical 9:16 de 20s para TSUKI USAGI (月うさぎ), wagashi artesanal ficticio de Kioto.",
        subject="Hanami dango, ichigo daifuku cortado, kakigori de matcha y la mascota usagi-manju.",
        audience="Público de Reels/TikTok/Shorts amante del postre japonés y la estética kawaii adulta.",
        core_promise="Dulces hechos a mano bajo la luna: suaves, frescos y de temporada.",
        hook_concept="La luna llena sale y le crecen orejas de conejo: el logo ES la luna.",
        tone="Juguetón, apetitoso, gráfico, nocturno-cálido.",
        format_aspect="vertical_9_16",
        target_duration_sec=20.0,
        cta="月うさぎ · TSUKI USAGI — Kyoto · @tsukiusagi.wagashi",
        anti_cliche_notes=[
            "Nada de contornos: plano sin líneas, volumen con formas de sombra planas.",
            "Fondo índigo nocturno en vez de crema genérico: los postres claros saltan por contraste.",
            "El círculo lunar es el dispositivo gráfico recurrente (ventana, transición y logo).",
        ],
    )
    style = StyleBible(
        name="Tsuki Usagi Moon-Window Flat",
        aesthetic_direction="Flat lineless editorial, geometría redonda, un único dispositivo: el círculo lunar.",
        palette=[NIGHT, MOON, SAKURA, MOCHI, MATCHA, ANKO, ICHIGO, KAKI],
        font_family="Inter Display Black, IPAGothic",
        shape_language="round_soft_geometric",
        motion_personality="squash_and_stretch_mochi_bounce",
        fx_preset="clean-commercial",
    )
    (BASE / "assets" / "preproduction.json").write_text(
        json.dumps({"brief": brief.to_dict(), "style": style.to_dict()}, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )


# ---------------------------------------------------------------- logo
def logo() -> None:
    s = scene(600, 640)
    root = g(s, "logo")
    ears = g(s, "logo_ears", root)
    for side, dx in (("l", -70), ("r", 70)):
        eg = g(s, f"ear_{side}", ears)
        cx = 300 + dx
        s.add_node(PathNode(id=f"ear_{side}_outer", d=f"M {cx-48},330 C {cx-60},200 {cx-40},90 {cx},70 C {cx+40},90 {cx+60},200 {cx+48},330 Z",
                            style=F(MOON)), parent_id=eg)
        s.add_node(PathNode(id=f"ear_{side}_inner", d=f"M {cx-24},300 C {cx-30},210 {cx-20},130 {cx},115 C {cx+20},130 {cx+30},210 {cx+24},300 Z",
                            style=F(SAKURA)), parent_id=eg)
    moon = g(s, "logo_moon", root)
    s.add_node(CircleNode(id="moon_shade", cx=300, cy=420, r=200, style=F(MOON_S)), parent_id=moon)
    s.add_node(CircleNode(id="moon_disc", cx=286, cy=404, r=186, style=F(MOON)), parent_id=moon)
    for i, (x, y, r) in enumerate(((210, 360, 26), (380, 470, 18), (330, 330, 12))):
        s.add_node(CircleNode(id=f"crater_{i}", cx=x, cy=y, r=r, style=F(MOON_S)), parent_id=moon)
    s.add_node(CircleNode(id="logo_dot", cx=520, cy=250, r=24, style=F(KAKI)), parent_id=root)
    save(s, "logo_moon_rabbit")


# ---------------------------------------------------------------- dango
def dango() -> None:
    s = scene(400, 1000)
    root = g(s, "dango")
    s.add_node(RectNode(id="skewer", x=192, y=60, width=16, height=900, rx=8, style=F(BAMBOO)), parent_id=root)
    s.add_node(RectNode(id="skewer_shade", x=200, y=60, width=8, height=900, rx=4, style=F(BAMBOO_S)), parent_id=root)
    balls = ((SAKURA, SAKURA_S, SAKURA_L, 230), (MOCHI, MOCHI_S, "#FFFFFF", 450), (MATCHA, MATCHA_S, "#B5DB86", 670))
    for i, (c, cs, cl, cy) in enumerate(balls):
        bg = g(s, f"dango_{i}", root)
        s.add_node(CircleNode(id=f"dango_{i}_body", cx=200, cy=cy, r=120, style=F(c)), parent_id=bg)
        s.add_node(PathNode(id=f"dango_{i}_shade",
                            d=f"M 80,{cy} A 120,120 0 0 0 320,{cy} C 300,{cy+60} 240,{cy+95} 170,{cy+88} C 120,{cy+80} 90,{cy+40} 80,{cy} Z",
                            style=F(cs)), parent_id=bg)
        s.add_node(EllipseNode(id=f"dango_{i}_hi", cx=150, cy=cy - 55, rx=34, ry=20, style=F(cl, 0.9)), parent_id=bg)
    save(s, "dango")


# ---------------------------------------------------------------- ichigo daifuku (two halves)
def daifuku() -> None:
    s = scene(800, 600)
    root = g(s, "daifuku")
    # left half: cut face facing right
    for side, sign in (("l", -1), ("r", 1)):
        hg = g(s, f"half_{side}", root)
        cx = 400
        # outer mochi dome as half-circle face
        s.add_node(PathNode(id=f"half_{side}_mochi",
                            d=f"M {cx},80 A 240,240 0 0 {0 if sign < 0 else 1} {cx},560 Z".replace(
                                "A 240,240", "A 240,240"), style=F(MOCHI)), parent_id=hg)
        s.add_node(PathNode(id=f"half_{side}_anko",
                            d=f"M {cx},140 A 180,180 0 0 {0 if sign < 0 else 1} {cx},520 Z", style=F(ANKO)), parent_id=hg)
        s.add_node(PathNode(id=f"half_{side}_berry",
                            d=f"M {cx},170 C {cx+sign*60},170 {cx+sign*150},250 {cx+sign*140},350 C {cx+sign*130},430 {cx+sign*60},480 {cx},490 Z",
                            style=F(ICHIGO)), parent_id=hg)
        s.add_node(PathNode(id=f"half_{side}_berry_core",
                            d=f"M {cx},220 C {cx+sign*40},230 {cx+sign*80},290 {cx+sign*70},350 C {cx+sign*60},400 {cx+sign*30},430 {cx},440 Z",
                            style=F("#FF8A8F")), parent_id=hg)
        s.add_node(PathNode(id=f"half_{side}_leaf",
                            d=f"M {cx},170 C {cx+sign*30},150 {cx+sign*50},158 {cx+sign*58},176 C {cx+sign*35},182 {cx+sign*15},180 {cx},178 Z",
                            style=F(MATCHA)), parent_id=hg)
        for k, (dx, dy) in enumerate(((60, 280), (95, 340), (70, 400), (110, 280))):
            s.add_node(EllipseNode(id=f"half_{side}_seed{k}", cx=cx + sign * dx, cy=dy, rx=5, ry=8, style=F("#FFE38A")), parent_id=hg)
    save(s, "ichigo_daifuku")


# ---------------------------------------------------------------- whole daifuku (pre-cut) + usagi mascot
def usagi() -> None:
    s = scene(600, 600)
    root = g(s, "usagi")
    s.add_node(EllipseNode(id="usagi_shadow", cx=300, cy=520, rx=200, ry=26, style=F(NIGHT_D, 0.55)), parent_id=root)
    body = g(s, "usagi_body", root)
    for side, x in (("l", 230), ("r", 370)):
        eg = g(s, f"usagi_ear_{side}", body)
        s.add_node(PathNode(id=f"usagi_ear_{side}_o", d=f"M {x-34},300 C {x-50},200 {x-30},110 {x},100 C {x+30},110 {x+50},200 {x+34},300 Z",
                            style=F(MOCHI)), parent_id=eg)
        s.add_node(PathNode(id=f"usagi_ear_{side}_i", d=f"M {x-15},280 C {x-22},210 {x-12},150 {x},140 C {x+12},150 {x+22},210 {x+15},280 Z",
                            style=F(SAKURA)), parent_id=eg)
    s.add_node(PathNode(id="usagi_dome", d="M 90,500 C 90,330 190,250 300,250 C 410,250 510,330 510,500 Z", style=F(MOCHI)), parent_id=body)
    s.add_node(PathNode(id="usagi_dome_shade", d="M 510,500 C 510,380 450,290 370,258 C 440,320 470,400 462,500 Z", style=F(MOCHI_S)), parent_id=body)
    face = g(s, "usagi_face", body)
    for side, x in (("l", 245), ("r", 355)):
        s.add_node(EllipseNode(id=f"usagi_eye_{side}", cx=x, cy=385, rx=13, ry=16, style=F(ICHIGO)), parent_id=face)
        s.add_node(EllipseNode(id=f"usagi_blush_{side}", cx=x + (-25 if side == "l" else 25), cy=425, rx=24, ry=12, style=F(SAKURA, 0.7)), parent_id=face)
    s.add_node(PathNode(id="usagi_mouth", d="M 286,412 Q 300,426 314,412 Q 300,420 286,412 Z", style=F(ANKO)), parent_id=face)
    s.add_node(EllipseNode(id="usagi_hi", cx=200, cy=320, rx=40, ry=18, style=F("#FFFFFF", 0.9)), parent_id=body)
    save(s, "usagi_manju")


# ---------------------------------------------------------------- kakigori
def kakigori() -> None:
    s = scene(700, 1000)
    root = g(s, "kakigori")
    s.add_node(PathNode(id="bowl", d="M 120,640 L 580,640 C 570,780 480,840 350,840 C 220,840 130,780 120,640 Z", style=F("#9FD7E8")), parent_id=root)
    s.add_node(PathNode(id="bowl_shade", d="M 350,840 C 480,840 570,780 580,640 L 540,640 C 520,760 450,810 350,815 Z", style=F("#73B9D0")), parent_id=root)
    s.add_node(RectNode(id="bowl_foot", x=270, y=830, width=160, height=50, rx=14, style=F("#73B9D0")), parent_id=root)
    s.add_node(RectNode(id="bowl_rim", x=105, y=620, width=490, height=36, rx=18, style=F("#C6ECF5")), parent_id=root)
    ice = g(s, "ice", root)
    s.add_node(PathNode(id="ice_mound", d="M 130,630 C 140,470 230,300 350,270 C 470,300 560,470 570,630 Z", style=F("#FFFFFF")), parent_id=ice)
    s.add_node(PathNode(id="ice_shade", d="M 350,270 C 470,300 560,470 570,630 L 470,630 C 470,500 430,360 350,270 Z", style=F("#E3ECF6")), parent_id=ice)
    syrup = g(s, "syrup", ice)
    s.add_node(PathNode(id="syrup_cap",
                        d="M 220,420 C 260,320 300,282 350,272 C 400,282 450,330 480,420 C 470,470 450,430 440,480 C 430,520 410,450 395,470 "
                          "C 380,540 360,460 345,500 C 330,560 315,450 300,480 C 285,510 270,440 255,470 C 240,500 230,450 220,420 Z",
                        style=F(MATCHA)), parent_id=syrup)
    s.add_node(PathNode(id="syrup_shade", d="M 350,272 C 400,282 450,330 480,420 C 470,470 450,430 440,480 C 430,430 420,340 350,272 Z",
                        style=F(MATCHA_S)), parent_id=syrup)
    top = g(s, "kaki_top", root)
    for i, (x, y) in enumerate(((330, 262), (372, 258), (352, 236))):
        s.add_node(CircleNode(id=f"anko_ball_{i}", cx=x, cy=y, r=24, style=F(ANKO)), parent_id=top)
    for i, (x, y) in enumerate(((250, 585), (300, 600))):
        s.add_node(CircleNode(id=f"shiratama_{i}", cx=x, cy=y, r=30, style=F(SAKURA)), parent_id=root)
        s.add_node(CircleNode(id=f"shiratama_{i}_hi", cx=x - 10, cy=y - 10, r=8, style=F("#FFFFFF")), parent_id=root)
    save(s, "kakigori")


if __name__ == "__main__":
    preproduction()
    logo()
    dango()
    daifuku()
    usagi()
    kakigori()
    print(json.dumps(sorted(p.name for p in OUT.glob("*.svg"))))
