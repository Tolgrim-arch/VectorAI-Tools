"""Generate KUMO & MAME (雲と豆) artisanal Japanese dessert SVG assets using VectorAI-Tools."""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

sys.path.insert(0, "/home/antigravity/Tolgrim-arch/VectorAI-Tools")

from vectorai.art.preproduction import CreativeBrief, StyleBible
from vectorai.model.geometry import Transform2D, Point2D
from vectorai.model.nodes import (
    CircleNode,
    EllipseNode,
    GroupNode,
    LayerNode,
    LineNode,
    PathNode,
    PolygonNode,
    RectNode,
    TextNode,
)
from vectorai.model.scene import Scene
from vectorai.model.style import GradientStop, LinearGradientDef, RadialGradientDef, Style
from vectorai.svg.exporter import export_svg


OUT_DIR = Path("/home/antigravity/kumo-mame-spot/assets/svg")
OUT_DIR.mkdir(parents=True, exist_ok=True)


def save_preproduction() -> None:
    brief = CreativeBrief(
        goal="Spot publicitario vertical 9:16 de 20s para KUMO & MAME (雲と豆), marca ficticia japonesa de postres artesanales.",
        subject="Matcha Cloud Daifuku, Ichigo Sakura Daifuku, Yuzu Tart, Sakura Mochi, mascota Kumo-chan y sello Hanko.",
        audience="Amantes de la gastronomía artesanal, cultura japonesa y repostería estética en redes verticales (TikTok/Reels/Shorts).",
        core_promise="Suavidad artesanal hecha a mano cada mañana en Kioto con ingredientes puros.",
        hook_concept="Primer fotograma irresistible: Nube de Matcha Uji espolvoreada con polvo ceremonial y batidor de bambú.",
        tone="Sensorial, editorial, cálido, artesanal y memorable.",
        format_aspect="vertical_9_16",
        target_duration_sec=20.0,
        cta="PRUÉBALO HOY · @kumomame.jp",
        anti_cliche_notes=[
            "Evitar fondos negros genéricos o neón; usar papel washi cálido (#FAF5EC) y tinta matcha profunda (#1B3022).",
            "Evitar formas rígidas sin volumen; usar gradientes radiales, reflejos especulares y sombras de contacto suaves.",
        ],
    )
    style = StyleBible(
        name="Kumo & Mame Editorial Wagashi",
        aesthetic_direction="Ilustración editorial japonesa contemporánea con volumen táctil, cel-shading cálido y acentos de sello Hanko.",
        palette=[
            "#FAF5EC",  # Washi Cream
            "#1B3022",  # Kuro-Cha Ink
            "#5C8D4E",  # Uji Matcha
            "#A8C686",  # Matcha Foam
            "#F2A7B5",  # Sakura Pink
            "#C83E37",  # Hanko / Ichigo Crimson
            "#E6B86A",  # Yuzu & Kinako Gold
            "#3D2314",  # Anko Chestnut
        ],
        font_family="Playfair Display, Noto Sans JP, Outfit, sans-serif",
        shape_language="soft_organic_cushion",
        motion_personality="elastic_cushion_spring",
        fx_preset="clean-commercial",
    )
    (OUT_DIR.parent / "preproduction.json").write_text(
        json.dumps({"brief": brief.to_dict(), "style": style.to_dict()}, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )


def _scene(w: int = 600, h: int = 600, bg: str | None = None) -> Scene:
    s = Scene(width=w, height=h, view_box=(0, 0, w, h))
    if bg:
        s.ensure_layer("bg_layer")
        s.add_node(RectNode(id="bg_rect", x=0, y=0, width=w, height=h, style=Style(fill=bg)), layer_id="bg_layer")
    return s


def build_matcha_cloud() -> Scene:
    """Hero 1: Uji Matcha Cloud Daifuku on handmade ceramic plate with bamboo whisk & dust."""
    s = _scene(600, 600)
    s.add_def(RadialGradientDef(
        id="ceramic_plate_grad", cx=0.45, cy=0.4, r=0.6,
        stops=[
            GradientStop(0.0, "#FDFBF7"),
            GradientStop(0.7, "#EDE5D5"),
            GradientStop(1.0, "#D3C6B0"),
        ],
    ))
    s.add_def(RadialGradientDef(
        id="matcha_mochi_grad", cx=0.38, cy=0.32, r=0.65,
        stops=[
            GradientStop(0.0, "#B7D994"),
            GradientStop(0.45, "#6FA15C"),
            GradientStop(0.85, "#46733A"),
            GradientStop(1.0, "#2D4F24"),
        ],
    ))
    s.add_def(RadialGradientDef(
        id="cream_cap_grad", cx=0.42, cy=0.35, r=0.6,
        stops=[
            GradientStop(0.0, "#FFFFFF"),
            GradientStop(0.65, "#F6EFE2"),
            GradientStop(1.0, "#DFD3BF"),
        ],
    ))
    s.add_def(LinearGradientDef(
        id="bamboo_grad", x1=0, y1=0, x2=1, y2=0,
        stops=[
            GradientStop(0.0, "#D9B36C"),
            GradientStop(0.5, "#F0D395"),
            GradientStop(1.0, "#B68D44"),
        ],
    ))

    s.ensure_layer("hero_matcha")

    # Ceramic plate
    plate = GroupNode(id="plate_group")
    s.add_node(plate, layer_id="hero_matcha")
    s.add_node(EllipseNode(id="plate_shadow", cx=300, cy=455, rx=225, ry=54, style=Style(fill="#1B3022", fill_opacity=0.14)), parent_id="plate_group")
    s.add_node(EllipseNode(id="plate_rim", cx=300, cy=432, rx=218, ry=52, style=Style(fill="url(#ceramic_plate_grad)", stroke="#8D7E68", stroke_width=2.5)), parent_id="plate_group")
    s.add_node(EllipseNode(id="plate_inner", cx=300, cy=428, rx=175, ry=38, style=Style(fill="#F4EDE0", stroke="#C6B9A3", stroke_width=1.5)), parent_id="plate_group")

    # Mochi body (plump organic cushion)
    mochi = GroupNode(id="mochi_body")
    s.add_node(mochi, layer_id="hero_matcha")
    s.add_node(EllipseNode(id="mochi_contact_shadow", cx=300, cy=426, rx=132, ry=24, style=Style(fill="#1B3022", fill_opacity=0.22)), parent_id="mochi_body")
    mochi_d = (
        "M 162,360 "
        "C 155,270 212,210 300,210 "
        "C 388,210 445,270 438,360 "
        "C 433,408 380,432 300,432 "
        "C 220,432 167,408 162,360 Z"
    )
    s.add_node(PathNode(id="mochi_cushion", d=mochi_d, style=Style(fill="url(#matcha_mochi_grad)", stroke="#1B3022", stroke_width=3)), parent_id="mochi_body")

    # Cream cloud crown
    cream_d = (
        "M 218,248 "
        "C 210,215 245,192 275,204 "
        "C 288,180 322,182 334,205 "
        "C 365,196 392,222 380,250 "
        "C 368,268 335,274 300,272 "
        "C 262,274 230,268 218,248 Z"
    )
    s.add_node(PathNode(id="cream_crown", d=cream_d, style=Style(fill="url(#cream_cap_grad)", stroke="#1B3022", stroke_width=2.5)), parent_id="mochi_body")

    # Specular glossy highlight on mochi
    s.add_node(PathNode(
        id="mochi_specular",
        d="M 192,315 C 194,275 215,252 242,248",
        style=Style(fill="none", stroke="#E8F5D8", stroke_width=7, stroke_linecap="round", opacity=0.65),
    ), parent_id="mochi_body")

    # Matcha leaf garnish on top
    leaf = GroupNode(id="matcha_leaf")
    s.add_node(leaf, parent_id="mochi_body")
    s.add_node(PathNode(
        id="leaf_blade",
        d="M 300,194 C 314,158 352,148 366,162 C 354,186 324,198 300,194 Z",
        style=Style(fill="#7AB85C", stroke="#1B3022", stroke_width=2.2),
    ), parent_id="matcha_leaf")
    s.add_node(PathNode(
        id="leaf_vein",
        d="M 304,190 Q 332,172 356,164",
        style=Style(fill="none", stroke="#1B3022", stroke_width=1.6, stroke_linecap="round"),
    ), parent_id="matcha_leaf")

    # Matcha powder dusting particles
    dust = GroupNode(id="matcha_dust")
    s.add_node(dust, layer_id="hero_matcha")
    dust_pts = [
        (248, 224, 4.5), (272, 212, 3.2), (305, 228, 5.0), (332, 216, 3.6),
        (352, 232, 4.2), (225, 240, 3.0), (288, 245, 2.8), (318, 248, 3.5),
        (190, 424, 4.0), (215, 434, 3.0), (392, 426, 4.2), (415, 432, 2.8),
        (258, 175, 2.6), (344, 172, 3.0), (382, 198, 2.5),
    ]
    for i, (dx, dy, dr) in enumerate(dust_pts):
        s.add_node(CircleNode(
            id=f"dust_{i}", cx=dx, cy=dy, r=dr,
            style=Style(fill="#4B7A3B" if i % 2 == 0 else "#81B663", opacity=0.85),
        ), parent_id="matcha_dust")

    # Bamboo Chasen (whisk) tilted on the upper right
    whisk = GroupNode(id="bamboo_whisk", transform=Transform2D.translate(455, 165).compose(Transform2D.rotate(24)))
    s.add_node(whisk, layer_id="hero_matcha")
    s.add_node(RectNode(id="whisk_handle", x=-16, y=-78, width=32, height=62, rx=8, style=Style(fill="url(#bamboo_grad)", stroke="#3D2314", stroke_width=2.2)), parent_id="bamboo_whisk")
    s.add_node(RectNode(id="whisk_ring", x=-18, y=-22, width=36, height=9, rx=3, style=Style(fill="#1B3022")), parent_id="bamboo_whisk")
    s.add_node(PathNode(
        id="whisk_tines_bg",
        d="M -16,-13 C -26,22 -28,55 -14,72 C -4,80 4,80 14,72 C 28,55 26,22 16,-13 Z",
        style=Style(fill="#F4DAA2", stroke="#3D2314", stroke_width=2.0),
    ), parent_id="bamboo_whisk")
    for idx, ox in enumerate([-10, -4, 4, 10]):
        s.add_node(PathNode(
            id=f"whisk_tine_{idx}",
            d=f"M {ox * 0.8},-12 Q {ox * 1.6},32 {ox * 0.7},73",
            style=Style(fill="none", stroke="#8C672A", stroke_width=1.4, stroke_linecap="round"),
        ), parent_id="bamboo_whisk")

    (OUT_DIR / "matcha_cloud.svg").write_text(export_svg(s), encoding="utf-8")
    return s


def build_ichigo_anatomy() -> Scene:
    """Hero 2: Exploded cross-section of Ichigo Sakura Daifuku (Mochi, Anko, Amaou Strawberry)."""
    s = _scene(600, 680)
    s.add_def(RadialGradientDef(
        id="sakura_mochi_shell", cx=0.4, cy=0.35, r=0.65,
        stops=[
            GradientStop(0.0, "#FFE4EA"),
            GradientStop(0.55, "#F6B8C6"),
            GradientStop(1.0, "#DE8298"),
        ],
    ))
    s.add_def(RadialGradientDef(
        id="anko_grad", cx=0.45, cy=0.4, r=0.6,
        stops=[
            GradientStop(0.0, "#6E4029"),
            GradientStop(0.65, "#4B2817"),
            GradientStop(1.0, "#2E160B"),
        ],
    ))
    s.add_def(RadialGradientDef(
        id="strawberry_grad", cx=0.38, cy=0.32, r=0.65,
        stops=[
            GradientStop(0.0, "#FF6B6B"),
            GradientStop(0.5, "#D9383A"),
            GradientStop(1.0, "#961B22"),
        ],
    ))

    s.ensure_layer("ichigo_anatomy")

    # Bottom Mochi Bowl
    bot = GroupNode(id="mochi_bottom_half")
    s.add_node(bot, layer_id="ichigo_anatomy")
    s.add_node(EllipseNode(id="bot_shadow", cx=300, cy=560, rx=155, ry=28, style=Style(fill="#1B3022", fill_opacity=0.16)), parent_id="mochi_bottom_half")
    s.add_node(PathNode(
        id="bot_shell",
        d="M 155,445 C 155,525 215,552 300,552 C 385,552 445,525 445,445 Z",
        style=Style(fill="url(#sakura_mochi_shell)", stroke="#3D2314", stroke_width=3),
    ), parent_id="mochi_bottom_half")
    s.add_node(EllipseNode(id="bot_rim", cx=300, cy=445, rx=145, ry=34, style=Style(fill="#FCE8ED", stroke="#3D2314", stroke_width=2.5)), parent_id="mochi_bottom_half")

    # Middle Anko (Red Bean Paste) Nest
    anko = GroupNode(id="anko_layer")
    s.add_node(anko, layer_id="ichigo_anatomy")
    s.add_node(PathNode(
        id="anko_cup",
        d="M 192,355 C 192,418 238,442 300,442 C 362,442 408,418 408,355 Z",
        style=Style(fill="url(#anko_grad)", stroke="#2E160B", stroke_width=2.5),
    ), parent_id="anko_layer")
    s.add_node(EllipseNode(id="anko_rim", cx=300, cy=355, rx=108, ry=26, style=Style(fill="#7A4830", stroke="#2E160B", stroke_width=2)), parent_id="anko_layer")

    # Center Amaou Strawberry
    berry = GroupNode(id="strawberry_core")
    s.add_node(berry, layer_id="ichigo_anatomy")
    berry_d = (
        "M 300,210 "
        "C 345,210 374,248 362,292 "
        "C 350,332 320,358 300,362 "
        "C 280,358 250,332 238,292 "
        "C 226,248 255,210 300,210 Z"
    )
    s.add_node(PathNode(id="berry_body", d=berry_d, style=Style(fill="url(#strawberry_grad)", stroke="#3D2314", stroke_width=2.8)), parent_id="strawberry_core")
    # Berry calyx leaves
    s.add_node(PathNode(
        id="berry_calyx",
        d="M 262,216 Q 282,202 300,212 Q 318,202 338,216 Q 316,228 300,222 Q 284,228 262,216 Z",
        style=Style(fill="#5C8D4E", stroke="#1B3022", stroke_width=2),
    ), parent_id="strawberry_core")
    # Berry seeds
    seeds = [(274, 255), (300, 248), (326, 255), (262, 285), (288, 282), (314, 282), (336, 285), (280, 315), (302, 322), (320, 315)]
    for i, (sx, sy) in enumerate(seeds):
        s.add_node(EllipseNode(id=f"seed_{i}", cx=sx, cy=sy, rx=2.2, ry=3.6, style=Style(fill="#FFE18D")), parent_id="strawberry_core")
    s.add_node(PathNode(id="berry_shine", d="M 254,252 C 252,272 258,288 266,298", style=Style(fill="none", stroke="#FFD2D2", stroke_width=4.5, stroke_linecap="round", opacity=0.75)), parent_id="strawberry_core")

    # Top Mochi Dome (floating above)
    top = GroupNode(id="mochi_top_half")
    s.add_node(top, layer_id="ichigo_anatomy")
    s.add_node(PathNode(
        id="top_dome",
        d="M 162,165 C 168,90 225,58 300,58 C 375,58 432,90 438,165 C 390,188 210,188 162,165 Z",
        style=Style(fill="url(#sakura_mochi_shell)", stroke="#3D2314", stroke_width=3),
    ), parent_id="mochi_top_half")
    s.add_node(PathNode(
        id="top_specular",
        d="M 196,132 C 206,96 238,80 268,76",
        style=Style(fill="none", stroke="#FFF5F7", stroke_width=6, stroke_linecap="round", opacity=0.75),
    ), parent_id="mochi_top_half")

    (OUT_DIR / "ichigo_anatomy.svg").write_text(export_svg(s), encoding="utf-8")
    return s


def build_yuzu_tart() -> Scene:
    """Hero 3: Artisanal Yuzu & Kinako Tartlet with Gold Leaf."""
    s = _scene(520, 520)
    s.add_def(LinearGradientDef(
        id="tart_crust_grad", x1=0, y1=0, x2=1, y2=0,
        stops=[
            GradientStop(0.0, "#C78E48"),
            GradientStop(0.45, "#E8B671"),
            GradientStop(1.0, "#9E6728"),
        ],
    ))
    s.add_def(RadialGradientDef(
        id="yuzu_curd_grad", cx=0.4, cy=0.35, r=0.65,
        stops=[
            GradientStop(0.0, "#FFF28E"),
            GradientStop(0.55, "#F2C94C"),
            GradientStop(1.0, "#D99B26"),
        ],
    ))
    s.ensure_layer("yuzu_tart")

    tart = GroupNode(id="tart_group")
    s.add_node(tart, layer_id="yuzu_tart")
    s.add_node(EllipseNode(id="tart_shadow", cx=260, cy=402, rx=168, ry=36, style=Style(fill="#1B3022", fill_opacity=0.18)), parent_id="tart_group")

    # Fluted tart crust
    s.add_node(PathNode(
        id="tart_base",
        d="M 110,275 L 136,378 C 145,402 375,402 384,378 L 410,275 Z",
        style=Style(fill="url(#tart_crust_grad)", stroke="#3D2314", stroke_width=3),
    ), parent_id="tart_group")
    # Fluted rim ribs
    for idx, rx in enumerate(range(135, 395, 32)):
        s.add_node(LineNode(id=f"rib_{idx}", x1=rx, y1=285, x2=rx + (260 - rx) * 0.14, y2=376, style=Style(stroke="#8F5B20", stroke_width=2, opacity=0.55)), parent_id="tart_group")

    # Yuzu curd top
    s.add_node(EllipseNode(id="yuzu_curd_rim", cx=260, cy=275, rx=150, ry=46, style=Style(fill="url(#yuzu_curd_grad)", stroke="#3D2314", stroke_width=2.8)), parent_id="tart_group")

    # Whipped meringue swirl
    s.add_node(PathNode(
        id="meringue_swirl",
        d="M 185,260 C 185,218 225,196 260,196 C 295,196 335,218 335,260 C 335,282 298,292 260,292 C 222,292 185,282 185,260 Z",
        style=Style(fill="#FFFDF7", stroke="#3D2314", stroke_width=2.4),
    ), parent_id="tart_group")
    s.add_node(PathNode(
        id="meringue_peak",
        d="M 225,242 C 232,210 255,172 262,158 C 272,180 292,208 295,242 C 278,254 242,254 225,242 Z",
        style=Style(fill="#FFFDF7", stroke="#3D2314", stroke_width=2.2),
    ), parent_id="tart_group")

    # Gold leaf flake & yuzu zest
    s.add_node(PolygonNode(
        id="gold_leaf",
        points=[Point2D(268, 178), Point2D(288, 168), Point2D(296, 186), Point2D(274, 194)],
        style=Style(fill="#FFD966", stroke="#B8860B", stroke_width=1.4),
    ), parent_id="tart_group")
    s.add_node(PathNode(
        id="yuzu_slice",
        d="M 328,248 A 36,36 0 1,1 372,212 Z",
        style=Style(fill="#F7D046", stroke="#3D2314", stroke_width=2.2),
    ), parent_id="tart_group")

    (OUT_DIR / "yuzu_tart.svg").write_text(export_svg(s), encoding="utf-8")
    return s


def build_sakura_mochi() -> Scene:
    """Hero 4: Sakura Mochi wrapped in salted cherry leaf with sakura blossom."""
    s = _scene(520, 520)
    s.add_def(RadialGradientDef(
        id="sakura_rice_grad", cx=0.4, cy=0.35, r=0.65,
        stops=[
            GradientStop(0.0, "#FFDCE4"),
            GradientStop(0.55, "#F29FB2"),
            GradientStop(1.0, "#D46E86"),
        ],
    ))
    s.add_def(LinearGradientDef(
        id="cherry_leaf_grad", x1=0, y1=0, x2=1, y2=1,
        stops=[
            GradientStop(0.0, "#6E9E56"),
            GradientStop(0.55, "#4E7D3A"),
            GradientStop(1.0, "#335724"),
        ],
    ))
    s.ensure_layer("sakura_mochi")

    g = GroupNode(id="sakura_group")
    s.add_node(g, layer_id="sakura_mochi")
    s.add_node(EllipseNode(id="sakura_shadow", cx=260, cy=388, rx=165, ry=34, style=Style(fill="#1B3022", fill_opacity=0.16)), parent_id="sakura_group")

    # Plump pink mochi body
    s.add_node(PathNode(
        id="sakura_body",
        d="M 118,305 C 118,225 182,190 260,190 C 338,190 402,225 402,305 C 402,358 345,380 260,380 C 175,380 118,358 118,305 Z",
        style=Style(fill="url(#sakura_rice_grad)", stroke="#3D2314", stroke_width=3),
    ), parent_id="sakura_group")

    # Salted cherry leaf wrap
    s.add_node(PathNode(
        id="cherry_leaf_wrap",
        d="M 122,316 C 175,355 345,355 398,316 C 408,352 355,388 260,388 C 165,388 112,352 122,316 Z",
        style=Style(fill="url(#cherry_leaf_grad)", stroke="#1B3022", stroke_width=2.6),
    ), parent_id="sakura_group")
    s.add_node(PathNode(
        id="cherry_leaf_vein",
        d="M 148,348 Q 260,375 375,346",
        style=Style(fill="none", stroke="#99C77E", stroke_width=2, stroke_linecap="round"),
    ), parent_id="sakura_group")

    # 5-petal Sakura flower on top
    flower = GroupNode(id="sakura_flower", transform=Transform2D.translate(260, 205))
    s.add_node(flower, parent_id="sakura_group")
    for i in range(5):
        ang = i * 72 - 90
        rad = math.radians(ang)
        px, py = math.cos(rad) * 26, math.sin(rad) * 26
        s.add_node(CircleNode(
            id=f"petal_{i}", cx=px, cy=py, r=18,
            style=Style(fill="#FFF0F3", stroke="#D46E86", stroke_width=1.8),
        ), parent_id="sakura_flower")
    s.add_node(CircleNode(id="flower_center", cx=0, cy=0, r=10, style=Style(fill="#F2C94C", stroke="#3D2314", stroke_width=1.5)), parent_id="sakura_flower")

    (OUT_DIR / "sakura_mochi.svg").write_text(export_svg(s), encoding="utf-8")
    return s


def build_kumo_mascot() -> Scene:
    """Hero 5: Kumo-chan cloud mochi mascot + cedarwood tray + mizuhiki gift box."""
    s = _scene(600, 600)
    s.add_def(RadialGradientDef(
        id="kumo_body_grad", cx=0.42, cy=0.32, r=0.65,
        stops=[
            GradientStop(0.0, "#FFFFFF"),
            GradientStop(0.65, "#F9F1E4"),
            GradientStop(1.0, "#E4D5BE"),
        ],
    ))
    s.add_def(LinearGradientDef(
        id="cedar_tray_grad", x1=0, y1=0, x2=1, y2=0,
        stops=[
            GradientStop(0.0, "#B87E48"),
            GradientStop(0.5, "#D9A066"),
            GradientStop(1.0, "#9E6633"),
        ],
    ))
    s.ensure_layer("kumo_mascot")

    # Cedarwood tray
    tray = GroupNode(id="cedar_tray")
    s.add_node(tray, layer_id="kumo_mascot")
    s.add_node(EllipseNode(id="tray_shadow", cx=300, cy=488, rx=220, ry=32, style=Style(fill="#1B3022", fill_opacity=0.18)), parent_id="cedar_tray")
    s.add_node(RectNode(id="tray_board", x=92, y=435, width=416, height=44, rx=14, style=Style(fill="url(#cedar_tray_grad)", stroke="#3D2314", stroke_width=3)), parent_id="cedar_tray")

    # Kumo-chan mascot
    kumo = GroupNode(id="kumo_character")
    s.add_node(kumo, layer_id="kumo_mascot")
    s.add_node(EllipseNode(id="kumo_contact", cx=300, cy=435, rx=120, ry=16, style=Style(fill="#3D2314", fill_opacity=0.22)), parent_id="kumo_character")
    kumo_d = (
        "M 170,350 "
        "C 162,272 205,212 248,202 "
        "C 262,174 338,174 352,202 "
        "C 395,212 438,272 430,350 "
        "C 424,412 372,434 300,434 "
        "C 228,434 176,412 170,350 Z"
    )
    s.add_node(PathNode(id="kumo_body", d=kumo_d, style=Style(fill="url(#kumo_body_grad)", stroke="#1B3022", stroke_width=3.2)), parent_id="kumo_character")

    # Matcha leaf sprout on head (iconic silhouette trait!)
    s.add_node(PathNode(id="kumo_stem", d="M 300,180 Q 302,152 316,136", style=Style(fill="none", stroke="#1B3022", stroke_width=3, stroke_linecap="round")), parent_id="kumo_character")
    s.add_node(PathNode(id="kumo_sprout_l", d="M 304,154 C 276,136 254,148 264,168 C 276,178 296,170 304,154 Z", style=Style(fill="#7AB85C", stroke="#1B3022", stroke_width=2.4)), parent_id="kumo_character")
    s.add_node(PathNode(id="kumo_sprout_r", d="M 308,148 C 334,126 360,136 350,158 C 338,170 318,162 308,148 Z", style=Style(fill="#5C8D4E", stroke="#1B3022", stroke_width=2.4)), parent_id="kumo_character")

    # Modular face (eyes, cheeks, happy mouth)
    face = GroupNode(id="kumo_face")
    s.add_node(face, parent_id="kumo_character")
    s.add_node(EllipseNode(id="eye_left", cx=258, cy=305, rx=10, ry=13, style=Style(fill="#1B3022")), parent_id="kumo_face")
    s.add_node(CircleNode(id="eye_left_glint", cx=254, cy=300, r=3.5, style=Style(fill="#FFFFFF")), parent_id="kumo_face")
    s.add_node(EllipseNode(id="eye_right", cx=342, cy=305, rx=10, ry=13, style=Style(fill="#1B3022")), parent_id="kumo_face")
    s.add_node(CircleNode(id="eye_right_glint", cx=338, cy=300, r=3.5, style=Style(fill="#FFFFFF")), parent_id="kumo_face")
    s.add_node(EllipseNode(id="cheek_left", cx=228, cy=325, rx=18, ry=10, style=Style(fill="#F2A7B5", opacity=0.85)), parent_id="kumo_face")
    s.add_node(EllipseNode(id="cheek_right", cx=372, cy=325, rx=18, ry=10, style=Style(fill="#F2A7B5", opacity=0.85)), parent_id="kumo_face")
    s.add_node(PathNode(id="kumo_mouth", d="M 284,322 Q 292,334 300,324 Q 308,334 316,322", style=Style(fill="none", stroke="#1B3022", stroke_width=3, stroke_linecap="round")), parent_id="kumo_face")

    # Tiny arms holding a red Hanko stamp
    s.add_node(PathNode(id="arm_right", d="M 418,335 C 446,328 456,352 432,366", style=Style(fill="#F9F1E4", stroke="#1B3022", stroke_width=2.8, stroke_linecap="round")), parent_id="kumo_character")
    s.add_node(RectNode(id="mini_hanko", x=436, y=318, width=22, height=44, rx=5, style=Style(fill="#C83E37", stroke="#3D2314", stroke_width=2.2)), parent_id="kumo_character")

    (OUT_DIR / "kumo_mascot.svg").write_text(export_svg(s), encoding="utf-8")
    return s


def build_hanko_seal() -> Scene:
    """Traditional Japanese red Hanko seal (雲豆) for brand identity."""
    s = _scene(220, 220)
    s.ensure_layer("hanko_seal")

    seal = GroupNode(id="hanko_stamp")
    s.add_node(seal, layer_id="hanko_seal")
    s.add_node(RectNode(id="seal_outer", x=16, y=16, width=188, height=188, rx=22, style=Style(fill="#C83E37", stroke="#A62B25", stroke_width=4)), parent_id="hanko_stamp")
    s.add_node(RectNode(id="seal_inner", x=28, y=28, width=164, height=164, rx=14, style=Style(fill="none", stroke="#FAF5EC", stroke_width=3)), parent_id="hanko_stamp")
    s.add_node(TextNode(
        id="seal_kanji_top", x=110, y=100, text="雲",
        style=Style(fill="#FAF5EC", font_family="Noto Sans JP, serif", font_size=62, font_weight="700", text_anchor="middle"),
    ), parent_id="hanko_stamp")
    s.add_node(TextNode(
        id="seal_kanji_bot", x=110, y=172, text="豆",
        style=Style(fill="#FAF5EC", font_family="Noto Sans JP, serif", font_size=62, font_weight="700", text_anchor="middle"),
    ), parent_id="hanko_stamp")

    (OUT_DIR / "hanko_seal.svg").write_text(export_svg(s), encoding="utf-8")
    return s


if __name__ == "__main__":
    save_preproduction()
    build_matcha_cloud()
    build_ichigo_anatomy()
    build_yuzu_tart()
    build_sakura_mochi()
    build_kumo_mascot()
    build_hanko_seal()
    print(f"Generated all 6 VectorAI SVG assets in {OUT_DIR}")
