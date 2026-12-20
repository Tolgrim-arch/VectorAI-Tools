"""Build lineless flat-art SVG assets for the 45s vertical "¿Qué es una API?" explainer.

All geometry is authored with the VectorAI-Tools Python API (Scene + nodes) and
exported with vectorai.svg.exporter.export_svg. Deterministic, no randomness.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[4]))  # repository root

from vectorai.art.preproduction import CreativeBrief, StyleBible
from vectorai.model.geometry import Transform2D
from vectorai.model.nodes import CircleNode, EllipseNode, GroupNode, PathNode, RectNode
from vectorai.model.scene import Scene
from vectorai.model.style import Style
from vectorai.svg.exporter import export_svg

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "assets" / "svg"
OUT.mkdir(parents=True, exist_ok=True)

# Palette (StyleBible)
INK = "#1F2A44"
CREAM = "#FFF6E9"
CORAL = "#FF6B5B"
TEAL = "#1FB5A8"
SUN = "#FFC53D"
LILAC = "#8E7CF0"
SKIN = "#F4B58A"
SKIN_D = "#E09A6E"
WHITE = "#FFFFFF"
GREY = "#D9DEE8"


def F(color: str, op: float | None = None) -> Style:
    return Style(fill=color, fill_opacity=op) if op is not None else Style(fill=color)


def scene(w: int, h: int) -> Scene:
    return Scene(width=w, height=h, view_box=(0, 0, w, h))


def save(s: Scene, name: str) -> None:
    (OUT / f"{name}.svg").write_text(export_svg(s), encoding="utf-8")


def head(s: Scene, parent: str, cx: float, cy: float, hair: str, pid: str) -> None:
    s.add_node(CircleNode(id=f"{pid}_head", cx=cx, cy=cy, r=46, style=F(SKIN)), parent_id=parent)
    s.add_node(PathNode(id=f"{pid}_hair", d=f"M {cx-48},{cy-4} C {cx-50},{cy-60} {cx+50},{cy-62} {cx+48},{cy-6} C {cx+30},{cy-30} {cx-20},{cy-34} {cx-48},{cy-4} Z", style=F(hair)), parent_id=parent)
    s.add_node(CircleNode(id=f"{pid}_eye_l", cx=cx-16, cy=cy+6, r=5, style=F(INK)), parent_id=parent)
    s.add_node(CircleNode(id=f"{pid}_eye_r", cx=cx+16, cy=cy+6, r=5, style=F(INK)), parent_id=parent)
    s.add_node(PathNode(id=f"{pid}_smile", d=f"M {cx-12},{cy+20} Q {cx},{cy+32} {cx+12},{cy+20} Q {cx},{cy+26} {cx-12},{cy+20} Z", style=F(INK)), parent_id=parent)
    s.add_node(CircleNode(id=f"{pid}_cheek", cx=cx+28, cy=cy+18, r=7, style=F(CORAL, 0.35)), parent_id=parent)


def build_customer() -> None:
    s = scene(300, 420)
    s.ensure_layer("customer_layer")
    s.add_node(GroupNode(id="customer"), layer_id="customer_layer")
    s.add_node(EllipseNode(id="cust_shadow", cx=150, cy=405, rx=90, ry=12, style=F(INK, 0.12)), parent_id="customer")
    s.add_node(PathNode(id="cust_body", d="M 70,400 C 70,250 100,210 150,210 C 200,210 230,250 230,400 Z", style=F(TEAL)), parent_id="customer")
    s.add_node(PathNode(id="cust_arm", d="M 200,250 C 250,230 262,190 250,160 L 268,152 C 286,196 264,252 210,280 Z", style=F(TEAL)), parent_id="customer")
    s.add_node(CircleNode(id="cust_hand", cx=258, cy=150, r=16, style=F(SKIN)), parent_id="customer")
    s.add_node(RectNode(id="cust_neck", x=136, y=186, width=28, height=30, style=F(SKIN_D)), parent_id="customer")
    head(s, "customer", 150, 150, INK, "cust")
    save(s, "customer")


def build_waiter() -> None:
    s = scene(370, 460)
    s.ensure_layer("waiter_layer")
    s.add_node(GroupNode(id="waiter"), layer_id="waiter_layer")
    s.add_node(EllipseNode(id="w_shadow", cx=160, cy=445, rx=95, ry=12, style=F(INK, 0.12)), parent_id="waiter")
    s.add_node(PathNode(id="w_body", d="M 80,440 C 80,280 110,240 160,240 C 210,240 240,280 240,440 Z", style=F(INK)), parent_id="waiter")
    s.add_node(PathNode(id="w_shirt", d="M 140,242 L 180,242 L 172,330 L 148,330 Z", style=F(WHITE)), parent_id="waiter")
    s.add_node(PathNode(id="w_bowtie", d="M 140,248 L 160,258 L 180,248 L 180,270 L 160,260 L 140,270 Z", style=F(CORAL)), parent_id="waiter")
    s.add_node(RectNode(id="w_apron", x=104, y=340, width=112, height=96, rx=10, style=F(WHITE)), parent_id="waiter")
    s.add_node(PathNode(id="w_arm", d="M 230,280 C 270,270 290,240 292,214 L 310,214 C 310,256 284,296 236,310 Z", style=F(INK)), parent_id="waiter")
    s.add_node(CircleNode(id="w_hand", cx=300, cy=206, r=15, style=F(SKIN)), parent_id="waiter")
    tray = GroupNode(id="w_tray")
    s.add_node(tray, parent_id="waiter")
    s.add_node(EllipseNode(id="w_tray_plate", cx=290, cy=192, rx=56, ry=10, style=F(GREY)), parent_id="w_tray")
    s.add_node(PathNode(id="w_cloche", d="M 252,186 C 252,150 328,150 328,186 Z", style=F(SUN)), parent_id="w_tray")
    s.add_node(CircleNode(id="w_cloche_knob", cx=290, cy=152, r=6, style=F(SUN)), parent_id="w_tray")
    s.add_node(RectNode(id="w_neck", x=146, y=214, width=28, height=30, style=F(SKIN_D)), parent_id="waiter")
    head(s, "waiter", 160, 176, "#5A3A2E", "w")
    # "API" badge on the apron
    s.add_node(RectNode(id="w_badge", x=122, y=360, width=76, height=40, rx=12, style=F(SUN)), parent_id="waiter")
    save(s, "waiter")


def build_kitchen() -> None:
    s = scene(380, 460)
    s.ensure_layer("kitchen_layer")
    s.add_node(GroupNode(id="kitchen"), layer_id="kitchen_layer")
    s.add_node(RectNode(id="k_wall", x=20, y=60, width=340, height=380, rx=36, style=F(LILAC)), parent_id="kitchen")
    s.add_node(RectNode(id="k_counter", x=20, y=330, width=340, height=110, rx=24, style=F("#6A58D6")), parent_id="kitchen")
    # server rack lights (kitchen = server)
    for i in range(3):
        y = 84 + i * 54
        s.add_node(RectNode(id=f"k_rack_{i}", x=210, y=y, width=120, height=42, rx=10, style=F("#5E4CC8")), parent_id="kitchen")
        s.add_node(CircleNode(id=f"k_led_{i}", cx=232, cy=y + 21, r=7, style=F(TEAL if i != 1 else SUN)), parent_id="kitchen")
    # chef
    s.add_node(PathNode(id="chef_body", d="M 60,330 C 60,240 80,220 120,220 C 160,220 180,240 180,330 Z", style=F(WHITE)), parent_id="kitchen")
    head(s, "kitchen", 120, 180, INK, "chef")
    s.add_node(PathNode(id="chef_hat", d="M 82,140 C 60,110 90,80 110,96 C 118,70 150,76 150,100 C 176,92 184,128 158,140 Z", style=F(WHITE)), parent_id="kitchen")
    # pot with steam
    s.add_node(RectNode(id="k_pot", x=230, y=290, width=100, height=48, rx=14, style=F(CORAL)), parent_id="kitchen")
    for i, x in enumerate((252, 280, 308)):
        s.add_node(PathNode(id=f"k_steam_{i}", d=f"M {x},284 C {x-8},272 {x+8},264 {x},252 C {x+7},264 {x-3},272 {x+5},284 Z", style=F(WHITE, 0.7)), parent_id="kitchen")
    save(s, "kitchen")


def build_phone() -> None:
    s = scene(360, 640)
    s.ensure_layer("phone_layer")
    s.add_node(GroupNode(id="phone"), layer_id="phone_layer")
    s.add_node(RectNode(id="ph_body", x=20, y=20, width=320, height=600, rx=48, style=F(INK)), parent_id="phone")
    s.add_node(RectNode(id="ph_screen", x=38, y=46, width=284, height=548, rx=34, style=F(CREAM)), parent_id="phone")
    s.add_node(RectNode(id="ph_notch", x=140, y=54, width=80, height=16, rx=8, style=F(INK)), parent_id="phone")
    colors = [CORAL, TEAL, SUN, LILAC, TEAL, CORAL, LILAC, SUN, CORAL]
    for i, c in enumerate(colors):
        x = 70 + (i % 3) * 82
        y = 110 + (i // 3) * 92
        s.add_node(RectNode(id=f"ph_app_{i}", x=x, y=y, width=62, height=62, rx=18, style=F(c)), parent_id="phone")
    save(s, "phone")


def build_weather() -> None:
    s = scene(360, 330)
    s.ensure_layer("weather_layer")
    s.add_node(GroupNode(id="weather"), layer_id="weather_layer")
    sun = GroupNode(id="wx_sun")
    s.add_node(sun, parent_id="weather")
    for i in range(10):
        ray = RectNode(id=f"wx_ray_{i}", x=-8, y=-118, width=16, height=34, rx=8, style=F(SUN),
                       transform=Transform2D.translate(140, 150).compose(Transform2D.rotate(i * 36)))
        s.add_node(ray, parent_id="wx_sun")
    s.add_node(CircleNode(id="wx_sun_core", cx=140, cy=150, r=72, style=F(SUN)), parent_id="wx_sun")
    s.add_node(PathNode(id="wx_cloud", d="M 150,300 C 110,300 104,246 146,242 C 150,200 214,190 230,230 C 262,210 310,230 300,268 C 330,272 330,300 300,300 Z", style=F(WHITE)), parent_id="weather")
    save(s, "weather")


def build_icons() -> None:
    # map pin
    s = scene(200, 200)
    s.ensure_layer("pin_layer")
    s.add_node(PathNode(id="pin", d="M 100,186 C 60,130 44,104 44,80 C 44,46 70,22 100,22 C 130,22 156,46 156,80 C 156,104 140,130 100,186 Z", style=F(CORAL)), layer_id="pin_layer")
    s.add_node(CircleNode(id="pin_hole", cx=100, cy=80, r=24, style=F(CREAM)), layer_id="pin_layer")
    save(s, "icon_map")
    # card
    s = scene(200, 200)
    s.ensure_layer("card_layer")
    s.add_node(RectNode(id="card", x=20, y=50, width=160, height=104, rx=16, style=F(TEAL)), layer_id="card_layer")
    s.add_node(RectNode(id="card_band", x=20, y=72, width=160, height=20, style=F(INK)), layer_id="card_layer")
    s.add_node(RectNode(id="card_chip", x=38, y=108, width=34, height=26, rx=6, style=F(SUN)), layer_id="card_layer")
    save(s, "icon_pay")
    # lock (login)
    s = scene(200, 200)
    s.ensure_layer("lock_layer")
    s.add_node(PathNode(id="lock_shackle", d="M 62,96 L 62,70 C 62,22 138,22 138,70 L 138,96 L 116,96 L 116,70 C 116,48 84,48 84,70 L 84,96 Z", style=F(INK)), layer_id="lock_layer")
    s.add_node(RectNode(id="lock_body", x=42, y=90, width=116, height=90, rx=18, style=F(LILAC)), layer_id="lock_layer")
    s.add_node(CircleNode(id="lock_key", cx=100, cy=128, r=12, style=F(INK)), layer_id="lock_layer")
    save(s, "icon_login")
    # chat bubble (messages)
    s = scene(200, 200)
    s.ensure_layer("chat_layer")
    s.add_node(PathNode(id="chat", d="M 40,40 L 160,40 C 176,40 184,48 184,64 L 184,124 C 184,140 176,148 160,148 L 92,148 L 52,178 L 60,148 L 40,148 C 24,148 16,140 16,124 L 16,64 C 16,48 24,40 40,40 Z", style=F(SUN)), layer_id="chat_layer")
    for i, x in enumerate((64, 100, 136)):
        s.add_node(CircleNode(id=f"chat_dot_{i}", cx=x, cy=94, r=10, style=F(INK)), layer_id="chat_layer")
    save(s, "icon_chat")
    # order ticket
    s = scene(160, 200)
    s.ensure_layer("ticket_layer")
    s.add_node(PathNode(id="ticket", d="M 20,10 L 140,10 L 140,180 L 120,192 L 100,180 L 80,192 L 60,180 L 40,192 L 20,180 Z", style=F(WHITE)), layer_id="ticket_layer")
    for i in range(4):
        s.add_node(RectNode(id=f"ticket_line_{i}", x=38, y=40 + i * 30, width=84 - (i % 2) * 24, height=12, rx=6, style=F(GREY if i else CORAL)), layer_id="ticket_layer")
    save(s, "ticket")


def save_preproduction() -> None:
    brief = CreativeBrief(
        goal="Explicar qué es una API en un vídeo vertical 9:16 de 45 s, entretenido, para personas que no programan.",
        subject="Analogía del restaurante: cliente (tú/app), camarero (API), cocina (servidor); ejemplo del tiempo; APIs cotidianas.",
        audience="Público general sin conocimientos de programación, consumo móvil (Reels/Shorts/TikTok).",
        core_promise="Una API es el camarero que lleva tu pedido a otra app y te trae la respuesta, sin que entres en la cocina.",
        hook_concept="Pregunta directa '¿Qué es una API?' sobre un móvil lleno de apps que 'hablan' entre sí.",
        tone="Cercano, divertido, claro.",
        format_aspect="vertical_9_16",
        target_duration_sec=45.0,
        cta="La próxima vez que una app 'sepa' algo… piensa en el camarero.",
        anti_cliche_notes=["Nada de código ni pantallas de terminal", "Arte plano sin contornos (lineless flat)"],
    )
    style = StyleBible(
        name="API Camarero Flat",
        aesthetic_direction="Flat art profesional sin líneas, formas redondeadas, paleta cálida de alto contraste.",
        palette=[CREAM, INK, CORAL, TEAL, SUN, LILAC],
    )
    data = {}
    for key, obj in (("brief", brief), ("style_bible", style)):
        data[key] = obj.to_dict() if hasattr(obj, "to_dict") else obj.__dict__
    (ROOT / "assets" / "preproduction.json").write_text(json.dumps(data, ensure_ascii=False, indent=2, default=str), encoding="utf-8")


if __name__ == "__main__":
    save_preproduction()
    build_customer()
    build_waiter()
    build_kitchen()
    build_phone()
    build_weather()
    build_icons()
    print("ok", sorted(p.name for p in OUT.glob("*.svg")))
