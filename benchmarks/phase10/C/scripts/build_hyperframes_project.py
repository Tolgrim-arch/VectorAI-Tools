"""Assemble the 45 s 1080x1920 HyperFrames project ("¿Qué es una API?").

Inlines the VectorAI-generated SVGs (ids namespaced per instance) into a single
HyperFrames composition driven by one paused GSAP timeline (window.__timelines).
GSAP is vendored locally (vendor/gsap.min.js) because the CDN is not reachable offline.
"""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SVG = ROOT / "assets" / "svg"
DUR = 45


def svg(name: str, prefix: str, cls: str = "", style: str = "") -> str:
    raw = (SVG / f"{name}.svg").read_text(encoding="utf-8")
    raw = re.sub(r"<\?xml[^>]*\?>\s*", "", raw)
    raw = re.sub(r'id="([^"]+)"', lambda m: f'id="{prefix}_{m.group(1)}"', raw)
    raw = re.sub(r"url\(#([^)]+)\)", lambda m: f"url(#{prefix}_{m.group(1)})", raw)
    raw = re.sub(r'href="#([^"]+)"', lambda m: f'href="#{prefix}_{m.group(1)}"', raw)
    raw = raw.replace(' data-layer="true"', "")
    return raw.replace("<svg ", f'<svg id="{prefix}" class="{cls}" style="{style}" ', 1)


CSS = """
* { box-sizing: border-box; margin: 0; padding: 0; }
#root { position:absolute; inset:0; overflow:hidden; background:#FFF6E9;
  font-family:'DejaVu Sans','Inter','Helvetica',sans-serif; color:#1F2A44; }
.scene { position:absolute; inset:0; opacity:0; }
.blob { position:absolute; border-radius:50%; }
.cap { position:absolute; left:80px; right:80px; text-align:center; font-weight:800;
  line-height:1.08; letter-spacing:-0.01em; }
.big { font-size:112px; }
.mid { font-size:72px; }
.small { font-size:46px; font-weight:700; line-height:1.2; }
.hl { color:#FF6B5B; }
.hl2 { color:#1FB5A8; }
.pill { position:absolute; padding:18px 38px; border-radius:60px; font-size:44px;
  font-weight:800; color:#fff; white-space:nowrap; }
.abs { position:absolute; display:block; }
.lbl { position:absolute; font-size:40px; font-weight:800; text-align:center; }
.dot { position:absolute; width:22px; height:22px; border-radius:50%; background:#1F2A44; opacity:.25; }
.rail { position:absolute; width:14px; border-radius:7px; background:#1F2A44; opacity:.12; }
.spoke { position:absolute; height:14px; border-radius:7px; background:#1F2A44; opacity:.14; transform-origin:0 50%; }
.progress { position:absolute; left:0; bottom:0; height:16px; width:1080px; background:#FF6B5B; transform-origin:0 50%; }
"""


def scenes() -> str:
    s1 = f"""
<div id="s1" class="scene">
  <div class="blob" id="s1_blob" style="left:140px;top:640px;width:800px;height:800px;background:#FFC53D;opacity:.35"></div>
  <div class="cap big" id="s1_t1" style="top:200px">¿Qué es<br/>una <span class="hl">API</span>?</div>
  {svg('phone','s1ph','abs','left:300px;top:700px;width:480px;height:853px')}
  <div class="cap small" id="s1_t2" style="top:1620px">Tus apps se hablan todo el rato…<br/>¿cómo?</div>
</div>"""
    s2 = f"""
<div id="s2" class="scene">
  <div class="cap mid" id="s2_t1" style="top:150px">Imagina un <span class="hl">restaurante</span></div>
  {svg('kitchen','s2k','abs','left:330px;top:360px;width:420px;height:508px')}
  <div class="lbl" id="s2_l1" style="left:330px;top:880px;width:420px">La cocina</div>
  {svg('customer','s2c','abs','left:120px;top:1100px;width:330px;height:462px')}
  <div class="lbl" id="s2_l2" style="left:120px;top:1570px;width:330px">Tú</div>
  <div class="cap small" id="s2_t2" style="top:1680px">Tú tienes hambre. La cocina sabe cocinar.</div>
  <div class="cap small" id="s2_t3" style="top:1680px;opacity:0">Pero tú <span class="hl">no puedes</span> entrar en la cocina.</div>
  <div class="pill" id="s2_no" style="left:560px;top:1250px;background:#FF6B5B">PROHIBIDO PASAR</div>
</div>"""
    s3 = f"""
<div id="s3" class="scene">
  <div class="cap mid" id="s3_t1" style="top:120px">El <span class="hl2">camarero</span> es la <span class="hl">API</span></div>
  {svg('kitchen','s3k','abs','left:60px;top:300px;width:300px;height:363px')}
  {svg('waiter','s3w','abs','left:380px;top:660px;width:370px;height:532px')}
  <div class="lbl" id="s3_api" style="left:490px;top:1056px;width:100px;height:40px;line-height:40px;font-size:32px">API</div>
  {svg('customer','s3c','abs','left:700px;top:1220px;width:280px;height:392px')}
  {svg('ticket','s3tk','abs','left:860px;top:1180px;width:110px;height:137px')}
  <div class="pill" id="s3_p1" style="left:380px;top:420px;background:#1FB5A8">PEDIDO →</div>
  <div class="pill" id="s3_p2" style="left:380px;top:420px;background:#FF6B5B;opacity:0">← RESPUESTA</div>
  <div class="cap small" id="s3_t2" style="top:1680px">Lleva tu <b>pedido</b> a la cocina…</div>
  <div class="cap small" id="s3_t3" style="top:1680px;opacity:0">…y te trae la <b>respuesta</b>. Sin que veas cómo se cocina.</div>
</div>"""
    s4 = f"""
<div id="s4" class="scene" style="background:#E8F7F5">
  <div class="cap mid" id="s4_t1" style="top:120px">Ejemplo real:<br/>tu app del <span class="hl2">tiempo</span></div>
  <div class="rail" style="left:533px;top:640px;height:560px"></div>
  {svg('weather','s4wx','abs','left:330px;top:340px;width:420px;height:385px')}
  <div class="lbl" id="s4_l1" style="left:240px;top:720px;width:600px;font-size:36px">Servicio meteorológico</div>
  {svg('phone','s4ph','abs','left:390px;top:1150px;width:300px;height:533px')}
  <div class="pill" id="s4_q" style="left:340px;top:1000px;background:#1F2A44">¿Tiempo en Madrid?</div>
  <div class="pill" id="s4_a" style="left:360px;top:860px;background:#FF6B5B;opacity:0">22 °C · Soleado</div>
  <div class="lbl" id="s4_on" style="left:390px;top:1330px;width:300px;font-size:96px;opacity:0">22°</div>
  <div class="cap small" id="s4_t2" style="top:1720px">La app <b>pregunta</b> por la API… y la API <b>responde</b>.</div>
</div>"""
    icons = [("icon_map", "Mapas", 140, 420), ("icon_pay", "Pagos", 700, 420),
             ("icon_login", "Iniciar sesión", 140, 1150), ("icon_chat", "Mensajes", 700, 1150)]
    parts = []
    for i, (n, label, x, y) in enumerate(icons):
        parts.append(svg(n, f"s5i{i}", "abs s5icon", f"left:{x}px;top:{y}px;width:240px;height:240px"))
        parts.append(f'<div class="lbl s5lbl" style="left:{x-60}px;top:{y+250}px;width:360px">{label}</div>')
    s5 = f"""
<div id="s5" class="scene">
  <div class="cap mid" id="s5_t1" style="top:150px">Hay APIs <span class="hl">por todas partes</span></div>
  <div class="spoke" style="left:540px;top:953px;width:330px;transform:rotate(-127deg)"></div>
  <div class="spoke" style="left:540px;top:953px;width:330px;transform:rotate(-53deg)"></div>
  <div class="spoke" style="left:540px;top:953px;width:330px;transform:rotate(127deg)"></div>
  <div class="spoke" style="left:540px;top:953px;width:330px;transform:rotate(53deg)"></div>
  <div id="s5_hub" style="position:absolute;left:420px;top:840px;width:240px;height:240px;border-radius:50%;background:#FF6B5B;color:#fff;font-size:72px;font-weight:900;display:flex;align-items:center;justify-content:center">API</div>
  {''.join(parts)}
  <div class="cap small" id="s5_t2" style="top:1700px">Pagar, ver un mapa, iniciar sesión…<br/>siempre hay un camarero.</div>
</div>"""
    s6 = f"""
<div id="s6" class="scene" style="background:#1F2A44;color:#FFF6E9">
  <div class="blob" id="s6_blob" style="left:190px;top:420px;width:700px;height:700px;background:#FFC53D;opacity:.9"></div>
  {svg('waiter','s6w','abs','left:330px;top:480px;width:430px;height:618px')}
  <div class="lbl" id="s6_api" style="left:461px;top:940px;width:110px;height:46px;line-height:46px;font-size:38px;color:#1F2A44">API</div>
  <div class="cap big" id="s6_t1" style="top:150px">API =<br/><span style="color:#FFC53D">el camarero</span></div>
  <div class="cap small" id="s6_t2" style="top:1240px">Tú <span style="color:#1FB5A8">pides</span>.<br/>Otra app <span style="color:#FF6B5B">responde</span>.<br/>Nadie entra en la cocina.</div>
</div>"""
    return s1 + s2 + s3 + s4 + s5 + s6


# Scene windows (start, end) in seconds
WIN = {"s1": (0, 6), "s2": (6, 14), "s3": (14, 24), "s4": (24, 33), "s5": (33, 40), "s6": (40, 45)}

JS = """
const tl = gsap.timeline({ paused: true });
const W = %WIN%;
for (const [id, [a, b]] of Object.entries(W)) {
  tl.set('#' + id, { opacity: 0 }, 0);
  tl.to('#' + id, { opacity: 1, duration: 0.35, ease: 'power1.out' }, a);
  if (b < 45) tl.to('#' + id, { opacity: 0, duration: 0.35, ease: 'power1.in' }, b - 0.35);
}
tl.fromTo('#progress', { scaleX: 0 }, { scaleX: 1, duration: 45, ease: 'none' }, 0);
// S1 hook
tl.from('#s1_t1', { y: -80, opacity: 0, duration: 0.7, ease: 'back.out(2)' }, 0.2);
tl.from('#s1ph', { y: 300, opacity: 0, duration: 0.8, ease: 'back.out(1.4)' }, 0.6);
tl.from('#s1_blob', { scale: 0, duration: 1, ease: 'power2.out' }, 0.4);
for (let i = 0; i < 9; i++) {
  tl.from('#s1ph_ph_app_' + i, { scale: 0, transformOrigin: '50% 50%', duration: 0.35, ease: 'back.out(3)' }, 1.3 + i * 0.08);
  tl.to('#s1ph_ph_app_' + i, { y: -14, duration: 0.25, yoyo: true, repeat: 3, ease: 'sine.inOut' }, 3.2 + (i % 3) * 0.15);
}
tl.from('#s1_t2', { y: 40, opacity: 0, duration: 0.5 }, 2.4);
// S2 restaurant
tl.from('#s2_t1', { y: -60, opacity: 0, duration: 0.6, ease: 'back.out(2)' }, 6.2);
tl.from('#s2k', { scale: 0.6, opacity: 0, transformOrigin: '50% 50%', duration: 0.7, ease: 'back.out(1.6)' }, 6.6);
tl.from('#s2_l1', { opacity: 0, duration: 0.4 }, 7.2);
tl.from('#s2c', { x: -300, opacity: 0, duration: 0.7, ease: 'power3.out' }, 7.6);
tl.from('#s2_l2', { opacity: 0, duration: 0.4 }, 8.2);
tl.from('#s2_t2', { opacity: 0, y: 30, duration: 0.5 }, 8.3);
tl.to('#s2c', { x: 120, duration: 0.5, ease: 'power2.in' }, 10.6);
tl.from('#s2_no', { scale: 0, rotation: -12, duration: 0.45, ease: 'back.out(3)' }, 11.0);
tl.to('#s2c', { x: 0, duration: 0.5, ease: 'power2.out' }, 11.2);
tl.to('#s2_t2', { opacity: 0, duration: 0.3 }, 10.8);
tl.to('#s2_t3', { opacity: 1, duration: 0.4 }, 11.1);
tl.to('#s2_no', { x: 8, duration: 0.06, yoyo: true, repeat: 7 }, 11.5);
// S3 waiter = API
tl.from('#s3_t1', { y: -60, opacity: 0, duration: 0.6, ease: 'back.out(2)' }, 14.2);
tl.from('#s3w, #s3_api', { y: 400, opacity: 0, duration: 0.8, ease: 'back.out(1.3)' }, 14.6);
tl.from('#s3_api', { scale: 0, duration: 0.4, ease: 'back.out(3)' }, 15.4);
tl.from('#s3_t2', { opacity: 0, y: 30, duration: 0.5 }, 15.8);
// ticket travels customer -> kitchen
tl.from('#s3_p1', { opacity: 0, x: -40, duration: 0.4 }, 16.4);
tl.to('#s3tk', { x: -500, y: -300, duration: 1.0, ease: 'power2.inOut' }, 16.6);
tl.to('#s3tk', { x: -700, y: -820, scale: 0.6, duration: 1.0, ease: 'power2.inOut' }, 17.7);
tl.to('#s3tk', { opacity: 0, duration: 0.3 }, 18.6);
tl.to('#s3k', { scale: 1.06, transformOrigin: '50% 50%', duration: 0.2, yoyo: true, repeat: 3 }, 18.8);
// dish returns kitchen -> customer
tl.to('#s3_p1', { opacity: 0, duration: 0.3 }, 19.6);
tl.to('#s3_p2', { opacity: 1, duration: 0.3 }, 19.8);
tl.to('#s3_t2', { opacity: 0, duration: 0.3 }, 19.8);
tl.to('#s3_t3', { opacity: 1, duration: 0.4 }, 20.0);
tl.to('#s3w, #s3_api', { x: 120, y: 60, duration: 1.2, ease: 'power2.inOut' }, 20.3);
tl.to('#s3c', { y: -20, duration: 0.2, yoyo: true, repeat: 5, ease: 'sine.inOut' }, 21.6);
// S4 weather example
tl.from('#s4_t1', { y: -60, opacity: 0, duration: 0.6, ease: 'back.out(2)' }, 24.2);
tl.from('#s4ph', { y: 400, duration: 0.7, ease: 'back.out(1.4)' }, 24.5);
tl.from('#s4wx, #s4_l1', { scale: 0.5, opacity: 0, duration: 0.7, ease: 'back.out(1.6)' }, 25.0);
tl.fromTo('#s4_q', { x: 0, y: 0, opacity: 0 }, { x: 0, y: 0, opacity: 1, duration: 0.3 }, 26.0);
tl.to('#s4_q', { y: -260, duration: 1.4, ease: 'power2.inOut' }, 26.3);
tl.to('#s4_q', { opacity: 0, duration: 0.3 }, 27.6);
tl.to('#s4wx_wx_sun', { rotation: 30, transformOrigin: '140px 150px', duration: 1.0, ease: 'power1.inOut' }, 27.6);
tl.fromTo('#s4_a', { x: 0, y: 0, opacity: 0 }, { x: 0, y: 0, opacity: 1, duration: 0.3 }, 28.4);
tl.to('#s4_a', { y: 300, duration: 1.4, ease: 'power2.inOut' }, 28.7);
tl.to('#s4_a', { opacity: 0, duration: 0.3 }, 30.0);
tl.to('#s4_on', { opacity: 1, scale: 1.2, duration: 0.4, ease: 'back.out(3)' }, 30.1);
tl.to('#s4ph_ph_screen', { fill: '#FFE7A8', duration: 0.4 }, 30.1);
for (let i = 0; i < 9; i++) tl.to('#s4ph_ph_app_' + i, { opacity: 0, duration: 0.25 }, 29.9);
tl.from('#s4_t2', { opacity: 0, y: 30, duration: 0.5 }, 26.0);
// S5 everywhere
tl.from('#s5_t1', { y: -60, opacity: 0, duration: 0.6, ease: 'back.out(2)' }, 33.2);
tl.from('#s5_hub', { scale: 0, duration: 0.6, ease: 'back.out(2)' }, 33.5);
tl.from('.spoke', { scaleX: 0, duration: 0.5, stagger: 0.15 }, 34.0);
tl.from('.s5icon', { scale: 0, transformOrigin: '50% 50%', duration: 0.5, stagger: 0.2, ease: 'back.out(2.5)' }, 34.2);
tl.from('.s5lbl', { opacity: 0, y: 20, duration: 0.4, stagger: 0.2 }, 34.4);
tl.to('#s5_hub', { scale: 1.1, duration: 0.3, yoyo: true, repeat: 7, ease: 'sine.inOut' }, 35.4);
tl.from('#s5_t2', { opacity: 0, y: 30, duration: 0.5 }, 35.6);
// S6 recap
tl.from('#s6_blob', { scale: 0, duration: 0.7, ease: 'back.out(1.5)' }, 40.2);
tl.from('#s6w, #s6_api', { y: 300, opacity: 0, duration: 0.7, ease: 'back.out(1.4)' }, 40.4);
tl.from('#s6_t1', { y: -60, opacity: 0, duration: 0.6, ease: 'back.out(2)' }, 40.6);
tl.from('#s6_t2', { opacity: 0, y: 40, duration: 0.6 }, 41.4);
tl.to('#s6w_w_tray', { y: -12, duration: 0.3, yoyo: true, repeat: 5, ease: 'sine.inOut' }, 42.2);
window.__timelines = window.__timelines || {};
window.__timelines['main'] = tl;
"""


def build() -> None:
    js = JS.replace("%WIN%", str({k: list(v) for k, v in WIN.items()}).replace("'", '"'))
    html = f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8" />
<title>¿Qué es una API? — Explicador vertical 45s</title>
<style>{CSS}</style>
</head>
<body>
<div id="root" data-composition-id="main" data-start="0" data-duration="{DUR}" data-width="1080" data-height="1920">
{scenes()}
<div class="progress" id="progress"></div>
</div>
<script src="vendor/gsap.min.js"></script>
<script>{js}</script>
</body>
</html>
"""
    (ROOT / "index.html").write_text(html, encoding="utf-8")
    print("wrote", ROOT / "index.html")


if __name__ == "__main__":
    build()
