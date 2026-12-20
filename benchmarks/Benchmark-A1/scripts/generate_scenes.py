#!/usr/bin/env python3
"""Generate the 6 HyperFrames sub-compositions using the validated BEZ mascot SVG."""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SVG_PATH = ROOT / "assets" / "svg" / "bez_mascot.svg"
COMP_DIR = ROOT / "compositions"


def load_prefixed_mascot_svg(prefix: str, extra_class: str = "") -> str:
    raw = SVG_PATH.read_text(encoding="utf-8")
    m = re.search(r"<svg[^>]*>(.*)</svg>", raw, flags=re.DOTALL)
    if not m:
        raise ValueError("Could not parse bez_mascot.svg")
    inner = m.group(1)
    inner = inner.replace(' data-layer="true"', "")

    ids = re.findall(r'id="([^"]+)"', inner)
    for oid in set(ids):
        inner = inner.replace(f'id="{oid}"', f'id="{prefix}_{oid}"')
        inner = inner.replace(f"url(#{oid})", f"url(#{prefix}_{oid})")

    pivots = {
        f"{prefix}_bez_head": "250px 235px",
        f"{prefix}_bez_ear_l": "168px 152px",
        f"{prefix}_bez_ear_r": "332px 152px",
        f"{prefix}_bez_arm_l": "170px 344px",
        f"{prefix}_bez_arm_r": "330px 344px",
        f"{prefix}_bez_leg_l": "210px 452px",
        f"{prefix}_bez_leg_r": "290px 452px",
        f"{prefix}_bez_tail": "300px 420px",
        f"{prefix}_bez_eyes": "250px 229px",
        f"{prefix}_bez_body": "250px 385px",
        f"{prefix}_bez_shadow": "250px 524px",
    }
    for gid, origin in pivots.items():
        inner = inner.replace(
            f'id="{gid}"',
            f'id="{gid}" style="transform-box: view-box; transform-origin: {origin};"',
        )

    cls = f' class="{extra_class}"' if extra_class else ""
    return f'<svg{cls} style="overflow:visible;" viewBox="0 0 500 560" width="100%" height="100%" xmlns="http://www.w3.org/2000/svg">{inner}</svg>'


def write_scene(name: str, html: str) -> None:
    COMP_DIR.mkdir(parents=True, exist_ok=True)
    out = COMP_DIR / f"{name}.html"
    out.write_text(html, encoding="utf-8")
    print(f"Wrote {out}")


def build_scene_1_hook() -> str:
    mascot = load_prefixed_mascot_svg("s1")
    return f"""<template>
  <style>
    #root {{
      position: absolute;
      inset: 0;
      background: #0b101e;
      overflow: hidden;
      font-family: "Outfit", "Inter", sans-serif;
    }}
    .s1-grid {{
      position: absolute;
      inset: 0;
      background-image:
        linear-gradient(to right, rgba(56, 189, 248, 0.06) 1px, transparent 1px),
        linear-gradient(to bottom, rgba(56, 189, 248, 0.06) 1px, transparent 1px);
      background-size: 60px 60px;
    }}
    .s1-glow {{
      position: absolute;
      left: 160px;
      top: 520px;
      width: 620px;
      height: 620px;
      border-radius: 50%;
      background: radial-gradient(circle, rgba(255, 75, 75, 0.22) 0%, rgba(11, 16, 30, 0) 70%);
    }}
    #s1-hook-wrap {{
      position: absolute;
      left: 132px;
      top: 300px;
      width: 636px;
    }}
    .s1-kicker {{
      font-family: "JetBrains Mono", monospace;
      font-size: 30px;
      font-weight: 700;
      color: #ff4b4b;
      letter-spacing: 0.06em;
      text-transform: uppercase;
      margin-bottom: 12px;
    }}
    .s1-title {{
      font-size: 86px;
      font-weight: 900;
      line-height: 0.96;
      color: #faf7f0;
      letter-spacing: -0.03em;
    }}
    .s1-title span {{
      color: #ff4b4b;
    }}
    #s1-sub-wrap {{
      position: absolute;
      left: 132px;
      top: 515px;
      width: 636px;
    }}
    .s1-sub {{
      font-size: 40px;
      font-weight: 700;
      color: #94a3b8;
      line-height: 1.2;
    }}
    .s1-sub strong {{
      color: #58cc02;
    }}
    #s1-spaghetti-wrap {{
      position: absolute;
      left: 132px;
      top: 635px;
      width: 636px;
      height: 170px;
    }}
    .s1-code-pill {{
      position: absolute;
      background: rgba(19, 27, 46, 0.92);
      border: 2px solid #ff4b4b;
      border-radius: 16px;
      padding: 14px 20px;
      font-family: "JetBrains Mono", monospace;
      font-size: 30px;
      font-weight: 600;
      color: #fca5a5;
      white-space: nowrap;
    }}
    #s1-pill-1 {{ left: 0px; top: 8px; }}
    #s1-pill-2 {{ left: 56px; top: 88px; border-color: #f59e0b; color: #fde68a; }}
    #s1-mascot-wrap {{
      position: absolute;
      left: 265px;
      top: 800px;
      width: 370px;
      height: 414px;
    }}
    #s1-cta-chip {{
      position: absolute;
      left: 150px;
      top: 1140px;
      width: 600px;
    }}
    .s1-chip-inner {{
      background: #58cc02;
      color: #0b101e;
      border-radius: 24px;
      padding: 20px 30px;
      font-family: "JetBrains Mono", monospace;
      font-size: 34px;
      font-weight: 800;
      text-align: center;
      box-shadow: 0 18px 40px rgba(88, 204, 2, 0.35);
    }}
  </style>
  <div id="root" data-composition-id="scene-hook" data-width="1080" data-height="1920">
    <div class="s1-grid"></div>
    <div class="s1-glow"></div>

    <div id="s1-hook-wrap" class="clip" data-start="0" data-duration="4.5" data-track-index="1">
      <div id="s1-hook-inner">
        <div class="s1-kicker">DEV ALERT // RAW SVG</div>
        <h1 class="s1-title">¿SVG <span>a mano</span>?</h1>
      </div>
    </div>

    <div id="s1-sub-wrap" class="clip" data-start="1.1" data-duration="3.4" data-track-index="2">
      <div id="s1-sub-inner">
        <p class="s1-sub">Coordenadas rotas.<br /><strong>¡Basta de sufrir!</strong></p>
      </div>
    </div>

    <div id="s1-spaghetti-wrap" class="clip" data-start="0" data-duration="3.1" data-track-index="3">
      <div id="s1-spaghetti-inner">
        <div id="s1-pill-1" class="s1-code-pill">&lt;path d="M14.2 88.9 C..."/&gt;</div>
        <div id="s1-pill-2" class="s1-code-pill">ERR: viewBox mismatch</div>
      </div>
    </div>

    <div id="s1-mascot-wrap" class="clip" data-start="0" data-duration="4.5" data-track-index="4" data-layout-allow-overflow>
      <div id="s1-mascot-inner" style="width:100%;height:100%;">
        {mascot}
      </div>
    </div>

    <div id="s1-cta-chip" class="clip" data-start="2.7" data-duration="1.8" data-track-index="5">
      <div id="s1-cta-chip-inner" class="s1-chip-inner">$ vectorai create</div>
    </div>
  </div>
  <script>
    window.__timelines = window.__timelines || {{}};
    const tl = gsap.timeline({{ paused: true }});

    tl.fromTo("#s1-hook-inner", {{ opacity: 1, y: 0 }}, {{ opacity: 1, y: 0, duration: 0.4 }}, 0);
    tl.fromTo("#s1-sub-inner", {{ opacity: 0, filter: "blur(8px)", y: 16 }}, {{ opacity: 1, filter: "blur(0px)", y: 0, duration: 0.35, ease: "power3.out" }}, 1.15);

    tl.fromTo("#s1_bez_head", {{ rotation: -6, y: 4, svgOrigin: "250 235" }}, {{ rotation: 6, y: -2, svgOrigin: "250 235", duration: 0.45, ease: "power1.inOut" }}, 0.1);
    tl.to("#s1_bez_head", {{ rotation: -5, y: 3, svgOrigin: "250 235", duration: 0.45, ease: "power1.inOut" }}, 0.55);
    tl.to("#s1_bez_head", {{ rotation: 0, y: 0, svgOrigin: "250 235", duration: 0.35, ease: "back.out(1.6)" }}, 1.0);

    tl.fromTo("#s1_bez_eyes", {{ scaleY: 1, svgOrigin: "250 229" }}, {{ scaleY: 0.1, svgOrigin: "250 229", duration: 0.08 }}, 0.9);
    tl.to("#s1_bez_eyes", {{ scaleY: 1, svgOrigin: "250 229", duration: 0.1 }}, 0.98);

    tl.fromTo("#s1_bez_ear_l", {{ rotation: -12, svgOrigin: "168 152" }}, {{ rotation: -16, svgOrigin: "168 152", duration: 0.5 }}, 0.1);
    tl.fromTo("#s1_bez_ear_r", {{ rotation: 12, svgOrigin: "332 152" }}, {{ rotation: 16, svgOrigin: "332 152", duration: 0.5 }}, 0.1);
    tl.to("#s1_bez_ear_l", {{ rotation: 4, svgOrigin: "168 152", duration: 0.35, ease: "back.out(1.8)" }}, 2.65);
    tl.to("#s1_bez_ear_r", {{ rotation: -4, svgOrigin: "332 152", duration: 0.35, ease: "back.out(1.8)" }}, 2.7);

    tl.fromTo("#s1-pill-1", {{ x: 0, rotation: -2 }}, {{ x: -420, opacity: 0, rotation: -14, duration: 0.35, ease: "power3.in" }}, 2.45);
    tl.fromTo("#s1-pill-2", {{ x: 0, rotation: 2 }}, {{ x: 420, opacity: 0, rotation: 14, duration: 0.35, ease: "power3.in" }}, 2.52);

    tl.fromTo("#s1_bez_arm_l", {{ rotation: 0, svgOrigin: "170 344" }}, {{ rotation: 38, svgOrigin: "170 344", duration: 0.4, ease: "back.out(1.6)" }}, 2.6);
    tl.fromTo("#s1_bez_arm_r", {{ rotation: 0, svgOrigin: "330 344" }}, {{ rotation: -38, svgOrigin: "330 344", duration: 0.4, ease: "back.out(1.6)" }}, 2.64);
    tl.fromTo("#s1-cta-chip-inner", {{ scale: 0.72, opacity: 0 }}, {{ scale: 1, opacity: 1, duration: 0.38, ease: "back.out(1.5)" }}, 2.72);

    tl.to("#s1-cta-chip-inner", {{ scale: 1.15, opacity: 0, duration: 0.28, ease: "power3.in" }}, 4.15);
    tl.to("#s1-mascot-inner", {{ y: -40, opacity: 0, duration: 0.28, ease: "power3.in" }}, 4.15);
    tl.to("#s1-hook-inner", {{ opacity: 0, filter: "blur(8px)", duration: 0.25 }}, 4.15);

    window.__timelines["scene-hook"] = tl;
    tl.seek(0);
  </script>
</template>
"""


def build_scene_2_cli() -> str:
    mascot = load_prefixed_mascot_svg("s2")
    return f"""<template>
  <style>
    #root {{
      position: absolute;
      inset: 0;
      background: #0b101e;
      overflow: hidden;
      font-family: "Outfit", "Inter", sans-serif;
    }}
    .s2-bg-accent {{
      position: absolute;
      left: 180px;
      top: 380px;
      width: 600px;
      height: 600px;
      border-radius: 50%;
      background: radial-gradient(circle, rgba(88, 204, 2, 0.2) 0%, rgba(11, 16, 30, 0) 70%);
    }}
    #s2-title-wrap {{
      position: absolute;
      left: 132px;
      top: 300px;
      width: 636px;
    }}
    .s2-title {{
      font-size: 72px;
      font-weight: 900;
      line-height: 1.02;
      color: #faf7f0;
      letter-spacing: -0.025em;
    }}
    .s2-title span {{
      color: #58cc02;
    }}
    #s2-term-wrap {{
      position: absolute;
      left: 132px;
      top: 485px;
      width: 636px;
    }}
    .s2-term {{
      background: #131b2e;
      border: 2px solid #24324d;
      border-radius: 24px;
      padding: 24px 28px;
      box-shadow: 0 24px 60px rgba(0, 0, 0, 0.45);
    }}
    .s2-dots {{
      display: flex;
      gap: 10px;
      margin-bottom: 18px;
    }}
    .s2-dot {{ width: 14px; height: 14px; border-radius: 50%; }}
    .s2-line {{
      font-family: "JetBrains Mono", monospace;
      font-size: 30px;
      font-weight: 600;
      line-height: 1.42;
      color: #e2e8f0;
      margin-bottom: 8px;
    }}
    .s2-cmd {{ color: #58cc02; }}
    .s2-ok {{ color: #38bdf8; font-weight: 700; }}
    #s2-badge-wrap {{
      position: absolute;
      left: 132px;
      top: 765px;
      width: 340px;
    }}
    .s2-badge {{
      display: inline-block;
      background: #1e293b;
      border: 2px solid #38bdf8;
      border-radius: 16px;
      padding: 14px 22px;
      font-family: "JetBrains Mono", monospace;
      font-size: 30px;
      font-weight: 700;
      color: #38bdf8;
      white-space: nowrap;
    }}
    #s2-mascot-wrap {{
      position: absolute;
      left: 425px;
      top: 840px;
      width: 345px;
      height: 386px;
    }}
  </style>
  <div id="root" data-composition-id="scene-cli" data-width="1080" data-height="1920">
    <div class="s2-bg-accent"></div>

    <div id="s2-title-wrap" class="clip" data-start="0" data-duration="5" data-track-index="1">
      <div id="s2-title-inner">
        <h2 class="s2-title">CLI <span>determinista</span>.<br />Cero APIs.</h2>
      </div>
    </div>

    <div id="s2-term-wrap" class="clip" data-start="0.2" data-duration="4.8" data-track-index="2">
      <div id="s2-term-inner" class="s2-term">
        <div class="s2-dots">
          <div class="s2-dot" style="background:#ff4b4b;"></div>
          <div class="s2-dot" style="background:#ffc800;"></div>
          <div class="s2-dot" style="background:#58cc02;"></div>
        </div>
        <div id="s2-l1" class="s2-line"><span class="s2-cmd">$</span> vectorai create</div>
        <div id="s2-l2" class="s2-line"><span class="s2-cmd">$</span> vectorai render --json</div>
        <div id="s2-l3" class="s2-line s2-ok">✓ 0 errores · Python stdlib</div>
      </div>
    </div>

    <div id="s2-badge-wrap" class="clip" data-start="2.4" data-duration="2.6" data-track-index="3">
      <div id="s2-badge-inner" class="s2-badge">offline · 0 deps</div>
    </div>

    <div id="s2-mascot-wrap" class="clip" data-start="0.1" data-duration="4.9" data-track-index="4" data-layout-allow-overflow>
      <div id="s2-mascot-inner" style="width:100%;height:100%;">
        {mascot}
      </div>
    </div>
  </div>
  <script>
    window.__timelines = window.__timelines || {{}};
    const tl = gsap.timeline({{ paused: true }});

    tl.fromTo("#s2-title-inner", {{ opacity: 0, filter: "blur(8px)", y: 20 }}, {{ opacity: 1, filter: "blur(0px)", y: 0, duration: 0.35, ease: "power4.out" }}, 0.05);
    tl.fromTo("#s2-term-inner", {{ scale: 0.9, opacity: 0, y: 24 }}, {{ scale: 1, opacity: 1, y: 0, duration: 0.4, ease: "power3.out" }}, 0.25);

    tl.fromTo("#s2-l1", {{ opacity: 0, x: -16 }}, {{ opacity: 1, x: 0, duration: 0.25, ease: "power2.out" }}, 0.65);
    tl.fromTo("#s2-l2", {{ opacity: 0, x: -16 }}, {{ opacity: 1, x: 0, duration: 0.25, ease: "power2.out" }}, 1.4);
    tl.fromTo("#s2-l3", {{ opacity: 0, scale: 0.92 }}, {{ opacity: 1, scale: 1, duration: 0.3, ease: "back.out(1.6)" }}, 2.15);

    tl.fromTo("#s2-badge-inner", {{ opacity: 0, y: 18 }}, {{ opacity: 1, y: 0, duration: 0.32, ease: "back.out(1.4)" }}, 2.45);

    tl.fromTo("#s2-mascot-inner", {{ x: 260, opacity: 0, rotation: 8 }}, {{ x: 0, opacity: 1, rotation: 0, duration: 0.5, ease: "back.out(1.3)" }}, 0.15);
    tl.fromTo("#s2_bez_arm_l", {{ rotation: 0, svgOrigin: "170 344" }}, {{ rotation: 34, svgOrigin: "170 344", duration: 0.35, ease: "power2.out" }}, 1.4);
    tl.fromTo("#s2_bez_tail", {{ rotation: -6, svgOrigin: "300 420" }}, {{ rotation: 10, svgOrigin: "300 420", duration: 0.4, ease: "power1.inOut" }}, 2.15);
    tl.to("#s2_bez_tail", {{ rotation: -4, svgOrigin: "300 420", duration: 0.4, ease: "power1.inOut" }}, 2.55);

    tl.to(["#s2-title-inner", "#s2-term-inner", "#s2-badge-inner", "#s2-mascot-inner"], {{ opacity: 0, y: -24, duration: 0.28, ease: "power3.in" }}, 4.65);

    window.__timelines["scene-cli"] = tl;
    tl.seek(0);
  </script>
</template>
"""


def build_scene_3_craft() -> str:
    mascot = load_prefixed_mascot_svg("s3")
    return f"""<template>
  <style>
    #root {{
      position: absolute;
      inset: 0;
      background: #faf7f0;
      overflow: hidden;
      font-family: "Outfit", "Inter", sans-serif;
    }}
    .s3-dots-bg {{
      position: absolute;
      inset: 0;
      background-image: radial-gradient(rgba(15, 23, 42, 0.08) 2px, transparent 2px);
      background-size: 36px 36px;
    }}
    #s3-title-wrap {{
      position: absolute;
      left: 132px;
      top: 298px;
      width: 636px;
    }}
    .s3-kicker {{
      font-family: "JetBrains Mono", monospace;
      font-size: 30px;
      font-weight: 800;
      color: #0284c7;
      margin-bottom: 8px;
    }}
    .s3-title {{
      font-size: 74px;
      font-weight: 900;
      line-height: 1.0;
      color: #0b101e;
      letter-spacing: -0.03em;
    }}
    #s3-stage-wrap {{
      position: absolute;
      left: 132px;
      top: 495px;
      width: 375px;
      height: 375px;
    }}
    .s3-card {{
      position: relative;
      width: 375px;
      height: 375px;
      border-radius: 32px;
      background: #0b101e;
      box-shadow: 0 24px 50px rgba(11, 16, 30, 0.22);
      overflow: hidden;
    }}
    .s3-layer {{
      position: absolute;
      inset: 20px;
    }}
    .s3-layer img {{
      width: 100%;
      height: 100%;
      object-fit: contain;
    }}
    #s3-mode-pill {{
      position: absolute;
      left: 132px;
      top: 895px;
      width: 320px;
    }}
    .s3-pill {{
      background: #0b101e;
      color: #58cc02;
      border-radius: 16px;
      padding: 14px 18px;
      font-family: "JetBrains Mono", monospace;
      font-size: 30px;
      font-weight: 700;
      text-align: center;
    }}
    #s3-mascot-wrap {{
      position: absolute;
      left: 465px;
      top: 825px;
      width: 315px;
      height: 353px;
    }}
  </style>
  <div id="root" data-composition-id="scene-craft" data-width="1080" data-height="1920">
    <div class="s3-dots-bg"></div>

    <div id="s3-title-wrap" class="clip" data-start="0" data-duration="5.5" data-track-index="1">
      <div id="s3-title-inner">
        <div class="s3-kicker">VECTORAI PREVIEW</div>
        <h2 class="s3-title">Geometría exacta.<br />Estilo lineless.</h2>
      </div>
    </div>

    <div id="s3-stage-wrap" class="clip" data-start="0.1" data-duration="5.4" data-track-index="2">
      <div id="s3-card-inner" class="s3-card">
        <div id="s3-wire-layer" class="s3-layer">
          <img src="assets/previews/showcase_wireframe.png" alt="VectorAI Wireframe" />
        </div>
        <div id="s3-final-layer" class="s3-layer">
          <img src="assets/svg/showcase_emblem.svg" alt="VectorAI Showcase Emblem" />
        </div>
      </div>
    </div>

    <div id="s3-mode-pill" class="clip" data-start="0.4" data-duration="5.1" data-track-index="3">
      <div id="s3-pill-inner" class="s3-pill">--view wireframe</div>
    </div>

    <div id="s3-mascot-wrap" class="clip" data-start="0.15" data-duration="5.35" data-track-index="4" data-layout-allow-overflow>
      <div id="s3-mascot-inner" style="width:100%;height:100%;">
        {mascot}
      </div>
    </div>
  </div>
  <script>
    window.__timelines = window.__timelines || {{}};
    const tl = gsap.timeline({{ paused: true }});

    tl.fromTo("#s3-title-inner", {{ opacity: 0, y: 20 }}, {{ opacity: 1, y: 0, duration: 0.35, ease: "power4.out" }}, 0.05);
    tl.fromTo("#s3-card-inner", {{ scale: 0.85, opacity: 0 }}, {{ scale: 1, opacity: 1, duration: 0.45, ease: "back.out(1.4)" }}, 0.15);
    tl.fromTo("#s3-pill-inner", {{ opacity: 0, y: 14 }}, {{ opacity: 1, y: 0, duration: 0.3 }}, 0.45);

    tl.fromTo("#s3-final-layer", {{ clipPath: "inset(0 100% 0 0)" }}, {{ clipPath: "inset(0 0% 0 0)", duration: 1.4, ease: "power2.inOut" }}, 1.6);

    tl.fromTo("#s3-mascot-inner", {{ x: 140, opacity: 0 }}, {{ x: 0, opacity: 1, duration: 0.45, ease: "power3.out" }}, 0.2);
    tl.fromTo("#s3_bez_head", {{ rotation: -5, svgOrigin: "250 235" }}, {{ rotation: 6, svgOrigin: "250 235", duration: 0.6, ease: "power1.inOut" }}, 1.5);
    tl.fromTo("#s3_bez_arm_l", {{ rotation: 0, svgOrigin: "170 344" }}, {{ rotation: 46, svgOrigin: "170 344", duration: 0.45, ease: "back.out(1.5)" }}, 2.9);

    tl.to(["#s3-title-inner", "#s3-card-inner", "#s3-pill-inner", "#s3-mascot-inner"], {{ opacity: 0, scale: 0.94, duration: 0.3, ease: "power3.in" }}, 5.15);

    window.__timelines["scene-craft"] = tl;
    tl.seek(0);
  </script>
</template>
"""


def build_scene_4_agents() -> str:
    mascot = load_prefixed_mascot_svg("s4")
    return f"""<template>
  <style>
    #root {{
      position: absolute;
      inset: 0;
      background: #0b101e;
      overflow: hidden;
      font-family: "Outfit", "Inter", sans-serif;
    }}
    .s4-ring {{
      position: absolute;
      left: 160px;
      top: 420px;
      width: 600px;
      height: 600px;
      border-radius: 50%;
      border: 2px dashed rgba(56, 189, 248, 0.2);
    }}
    #s4-title-wrap {{
      position: absolute;
      left: 132px;
      top: 300px;
      width: 636px;
    }}
    .s4-title {{
      font-size: 70px;
      font-weight: 900;
      line-height: 1.04;
      color: #faf7f0;
      letter-spacing: -0.025em;
    }}
    .s4-title span {{
      color: #ffc800;
    }}
    #s4-cards-wrap {{
      position: absolute;
      left: 132px;
      top: 495px;
      width: 636px;
      display: flex;
      flex-direction: column;
      gap: 20px;
    }}
    .s4-card {{
      background: #131b2e;
      border: 2px solid #24324d;
      border-radius: 22px;
      padding: 20px 26px;
      display: flex;
      align-items: center;
      justify-content: space-between;
    }}
    .s4-card-title {{
      font-size: 36px;
      font-weight: 800;
      color: #faf7f0;
    }}
    .s4-card-tag {{
      font-family: "JetBrains Mono", monospace;
      font-size: 30px;
      font-weight: 700;
      color: #58cc02;
    }}
    #s4-mascot-wrap {{
      position: absolute;
      left: 280px;
      top: 855px;
      width: 340px;
      height: 381px;
    }}
  </style>
  <div id="root" data-composition-id="scene-agents" data-width="1080" data-height="1920">
    <div class="s4-ring"></div>

    <div id="s4-title-wrap" class="clip" data-start="0" data-duration="5.5" data-track-index="1">
      <div id="s4-title-inner">
        <h2 class="s4-title">Hecho para<br /><span>Agentes IA</span>.</h2>
      </div>
    </div>

    <div id="s4-cards-wrap" class="clip" data-start="0.2" data-duration="5.3" data-track-index="2">
      <div id="s4-c1" class="s4-card">
        <span class="s4-card-title">Claude · Codex · Agy</span>
        <span class="s4-card-tag">--json</span>
      </div>
      <div id="s4-c2" class="s4-card">
        <span class="s4-card-title">54 Skills artísticas</span>
        <span class="s4-card-tag" style="color:#38bdf8;">on-demand</span>
      </div>
      <div id="s4-c3" class="s4-card">
        <span class="s4-card-title">Crítica + Preview PNG</span>
        <span class="s4-card-tag" style="color:#ffc800;">auto-fix</span>
      </div>
    </div>

    <div id="s4-mascot-wrap" class="clip" data-start="0.1" data-duration="5.4" data-track-index="3" data-layout-allow-overflow>
      <div id="s4-mascot-inner" style="width:100%;height:100%;">
        {mascot}
      </div>
    </div>
  </div>
  <script>
    window.__timelines = window.__timelines || {{}};
    const tl = gsap.timeline({{ paused: true }});

    tl.fromTo("#s4-title-inner", {{ opacity: 0, filter: "blur(8px)", y: 18 }}, {{ opacity: 1, filter: "blur(0px)", y: 0, duration: 0.35, ease: "power4.out" }}, 0.05);

    tl.fromTo("#s4-c1", {{ x: -60, opacity: 0 }}, {{ x: 0, opacity: 1, duration: 0.35, ease: "power3.out" }}, 0.35);
    tl.fromTo("#s4-c2", {{ x: -60, opacity: 0 }}, {{ x: 0, opacity: 1, duration: 0.35, ease: "power3.out" }}, 1.15);
    tl.fromTo("#s4-c3", {{ x: -60, opacity: 0 }}, {{ x: 0, opacity: 1, duration: 0.35, ease: "power3.out" }}, 1.95);

    tl.fromTo("#s4-mascot-inner", {{ y: 80, opacity: 0 }}, {{ y: 0, opacity: 1, duration: 0.45, ease: "back.out(1.4)" }}, 0.15);
    tl.fromTo("#s4_bez_ear_l", {{ rotation: 0, svgOrigin: "168 152" }}, {{ rotation: -10, svgOrigin: "168 152", duration: 0.25 }}, 1.15);
    tl.to("#s4_bez_ear_l", {{ rotation: 0, svgOrigin: "168 152", duration: 0.25 }}, 1.45);
    tl.fromTo("#s4_bez_ear_r", {{ rotation: 0, svgOrigin: "332 152" }}, {{ rotation: 10, svgOrigin: "332 152", duration: 0.25 }}, 1.95);
    tl.to("#s4_bez_ear_r", {{ rotation: 0, svgOrigin: "332 152", duration: 0.25 }}, 2.25);

    tl.to(["#s4-title-inner", "#s4-c1", "#s4-c2", "#s4-c3", "#s4-mascot-inner"], {{ opacity: 0, y: -20, duration: 0.28, ease: "power3.in" }}, 5.15);

    window.__timelines["scene-agents"] = tl;
    tl.seek(0);
  </script>
</template>
"""


def build_scene_5_motion() -> str:
    mascot = load_prefixed_mascot_svg("s5")
    return f"""<template>
  <style>
    #root {{
      position: absolute;
      inset: 0;
      background: #0b101e;
      overflow: hidden;
      font-family: "Outfit", "Inter", sans-serif;
    }}
    .s5-top-band {{
      position: absolute;
      left: 0;
      top: 0;
      width: 1080px;
      height: 620px;
      background: #58cc02;
    }}
    #s5-title-wrap {{
      position: absolute;
      left: 132px;
      top: 300px;
      width: 636px;
    }}
    .s5-title {{
      font-size: 74px;
      font-weight: 900;
      line-height: 0.98;
      color: #0b101e;
      letter-spacing: -0.03em;
    }}
    #s5-formats-wrap {{
      position: absolute;
      left: 132px;
      top: 540px;
      width: 636px;
      display: flex;
      gap: 16px;
      flex-wrap: wrap;
    }}
    .s5-pill {{
      background: #0b101e;
      color: #faf7f0;
      border: 3px solid #faf7f0;
      border-radius: 18px;
      padding: 14px 24px;
      font-family: "JetBrains Mono", monospace;
      font-size: 32px;
      font-weight: 800;
    }}
    #s5-track-wrap {{
      position: absolute;
      left: 132px;
      top: 705px;
      width: 636px;
    }}
    .s5-track {{
      background: #131b2e;
      border: 2px solid #38bdf8;
      border-radius: 20px;
      padding: 20px 24px;
    }}
    .s5-track-label {{
      font-family: "JetBrains Mono", monospace;
      font-size: 30px;
      font-weight: 700;
      color: #38bdf8;
      margin-bottom: 14px;
    }}
    .s5-bar-bg {{
      width: 100%;
      height: 18px;
      border-radius: 9px;
      background: #1e293b;
      overflow: hidden;
    }}
    #s5-bar-fill {{
      width: 100%;
      height: 100%;
      background: linear-gradient(90deg, #58cc02, #ffc800);
      transform-origin: left center;
    }}
    #s5-mascot-wrap {{
      position: absolute;
      left: 270px;
      top: 845px;
      width: 350px;
      height: 392px;
    }}
  </style>
  <div id="root" data-composition-id="scene-motion" data-width="1080" data-height="1920">
    <div class="s5-top-band"></div>

    <div id="s5-title-wrap" class="clip" data-start="0" data-duration="5" data-track-index="1">
      <div id="s5-title-inner">
        <h2 class="s5-title">De código a video<br />con HyperFrames.</h2>
      </div>
    </div>

    <div id="s5-formats-wrap" class="clip" data-start="0.3" data-duration="4.7" data-track-index="2">
      <div id="s5-f1" class="s5-pill">SVG</div>
      <div id="s5-f2" class="s5-pill">PNG</div>
      <div id="s5-f3" class="s5-pill">GIF</div>
      <div id="s5-f4" class="s5-pill" style="background:#ffc800;color:#0b101e;border-color:#0b101e;">MP4</div>
    </div>

    <div id="s5-track-wrap" class="clip" data-start="0.6" data-duration="4.4" data-track-index="3">
      <div id="s5-track-inner" class="s5-track">
        <div class="s5-track-label">FRAME-BY-FRAME SEEKABLE</div>
        <div class="s5-bar-bg"><div id="s5-bar-fill"></div></div>
      </div>
    </div>

    <div id="s5-mascot-wrap" class="clip" data-start="0.1" data-duration="4.9" data-track-index="4" data-layout-allow-overflow>
      <div id="s5-mascot-inner" style="width:100%;height:100%;">
        {mascot}
      </div>
    </div>
  </div>
  <script>
    window.__timelines = window.__timelines || {{}};
    const tl = gsap.timeline({{ paused: true }});

    tl.fromTo("#s5-title-inner", {{ opacity: 0, y: 20 }}, {{ opacity: 1, y: 0, duration: 0.35, ease: "power4.out" }}, 0.05);

    tl.fromTo("#s5-f1", {{ scale: 0.6, opacity: 0 }}, {{ scale: 1, opacity: 1, duration: 0.25, ease: "back.out(1.7)" }}, 0.35);
    tl.fromTo("#s5-f2", {{ scale: 0.6, opacity: 0 }}, {{ scale: 1, opacity: 1, duration: 0.25, ease: "back.out(1.7)" }}, 0.52);
    tl.fromTo("#s5-f3", {{ scale: 0.6, opacity: 0 }}, {{ scale: 1, opacity: 1, duration: 0.25, ease: "back.out(1.7)" }}, 0.69);
    tl.fromTo("#s5-f4", {{ scale: 0.6, opacity: 0 }}, {{ scale: 1, opacity: 1, duration: 0.28, ease: "back.out(1.9)" }}, 0.86);

    tl.fromTo("#s5-track-inner", {{ opacity: 0, y: 18 }}, {{ opacity: 1, y: 0, duration: 0.3 }}, 0.65);
    tl.fromTo("#s5-bar-fill", {{ scaleX: 0.05 }}, {{ scaleX: 1, duration: 2.8, ease: "power1.inOut" }}, 0.9);

    tl.fromTo("#s5-mascot-inner", {{ y: 40, opacity: 0 }}, {{ y: 0, opacity: 1, duration: 0.4, ease: "back.out(1.5)" }}, 0.15);
    tl.to("#s5-mascot-inner", {{ y: -32, duration: 0.32, ease: "power2.out" }}, 1.8);
    tl.to("#s5-mascot-inner", {{ y: 0, duration: 0.35, ease: "bounce.out" }}, 2.12);
    tl.fromTo("#s5_bez_arm_r", {{ rotation: 0, svgOrigin: "330 344" }}, {{ rotation: -45, svgOrigin: "330 344", duration: 0.35, ease: "back.out(1.5)" }}, 1.8);

    tl.to(["#s5-title-inner", "#s5-f1", "#s5-f2", "#s5-f3", "#s5-f4", "#s5-track-inner", "#s5-mascot-inner"], {{ opacity: 0, y: -24, duration: 0.28, ease: "power3.in" }}, 4.65);

    window.__timelines["scene-motion"] = tl;
    tl.seek(0);
  </script>
</template>
"""


def build_scene_6_cta() -> str:
    mascot = load_prefixed_mascot_svg("s6")
    return f"""<template>
  <style>
    #root {{
      position: absolute;
      inset: 0;
      background: #0b101e;
      overflow: hidden;
      font-family: "Outfit", "Inter", sans-serif;
    }}
    .s6-aura {{
      position: absolute;
      left: 140px;
      top: 320px;
      width: 640px;
      height: 640px;
      border-radius: 50%;
      background: radial-gradient(circle, rgba(88, 204, 2, 0.26) 0%, rgba(255, 200, 0, 0.10) 45%, rgba(11, 16, 30, 0) 72%);
    }}
    #s6-mascot-wrap {{
      position: absolute;
      left: 265px;
      top: 295px;
      width: 370px;
      height: 414px;
    }}
    #s6-brand-wrap {{
      position: absolute;
      left: 132px;
      top: 725px;
      width: 636px;
      text-align: center;
    }}
    .s6-brand {{
      font-size: 72px;
      font-weight: 900;
      color: #58cc02;
      letter-spacing: -0.03em;
      line-height: 1.02;
    }}
    #s6-repo-wrap {{
      position: absolute;
      left: 132px;
      top: 830px;
      width: 636px;
    }}
    .s6-repo-card {{
      background: #131b2e;
      border: 3px solid #58cc02;
      border-radius: 24px;
      padding: 24px 22px;
      text-align: center;
      box-shadow: 0 20px 50px rgba(88, 204, 2, 0.22);
    }}
    .s6-repo-url {{
      font-family: "JetBrains Mono", monospace;
      font-size: 30px;
      font-weight: 700;
      color: #38bdf8;
      word-break: break-word;
      margin-bottom: 14px;
    }}
    .s6-star-cta {{
      display: inline-block;
      background: #ffc800;
      color: #0b101e;
      border-radius: 16px;
      padding: 14px 28px;
      font-size: 34px;
      font-weight: 900;
    }}
    #s6-pip-wrap {{
      position: absolute;
      left: 132px;
      top: 1095px;
      width: 636px;
      text-align: center;
    }}
    .s6-pip {{
      font-family: "JetBrains Mono", monospace;
      font-size: 30px;
      font-weight: 700;
      color: #94a3b8;
    }}
  </style>
  <div id="root" data-composition-id="scene-cta" data-width="1080" data-height="1920">
    <div class="s6-aura"></div>

    <div id="s6-mascot-wrap" class="clip" data-start="0" data-duration="4.5" data-track-index="1" data-layout-allow-overflow>
      <div id="s6-mascot-inner" style="width:100%;height:100%;">
        {mascot}
      </div>
    </div>

    <div id="s6-brand-wrap" class="clip" data-start="0.25" data-duration="4.25" data-track-index="2">
      <div id="s6-brand-inner">
        <h2 class="s6-brand" data-var-text="brand">VectorAI-Tools</h2>
      </div>
    </div>

    <div id="s6-repo-wrap" class="clip" data-start="0.55" data-duration="3.95" data-track-index="3">
      <div id="s6-repo-inner" class="s6-repo-card">
        <div class="s6-repo-url" data-var-text="repo">github.com/Tolgrim-arch/VectorAI-Tools</div>
        <div class="s6-star-cta">★ Dale Star en GitHub</div>
      </div>
    </div>

    <div id="s6-pip-wrap" class="clip" data-start="1.0" data-duration="3.5" data-track-index="4">
      <div id="s6-pip-inner" class="s6-pip">MIT · pip install -e .</div>
    </div>
  </div>
  <script>
    window.__timelines = window.__timelines || {{}};
    const tl = gsap.timeline({{ paused: true }});

    tl.fromTo("#s6-mascot-inner", {{ scale: 0.7, y: 40, opacity: 0 }}, {{ scale: 1, y: 0, opacity: 1, duration: 0.45, ease: "back.out(1.6)" }}, 0.05);
    tl.fromTo("#s6-brand-inner", {{ opacity: 0, filter: "blur(8px)", y: 16 }}, {{ opacity: 1, filter: "blur(0px)", y: 0, duration: 0.35, ease: "power4.out" }}, 0.25);
    tl.fromTo("#s6-repo-inner", {{ scale: 0.88, opacity: 0 }}, {{ scale: 1, opacity: 1, duration: 0.4, ease: "back.out(1.4)" }}, 0.55);
    tl.fromTo("#s6-pip-inner", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.3 }}, 1.0);

    tl.fromTo("#s6_bez_arm_r", {{ rotation: -20, svgOrigin: "330 344" }}, {{ rotation: -55, svgOrigin: "330 344", duration: 0.32, ease: "power1.inOut" }}, 0.6);
    tl.to("#s6_bez_arm_r", {{ rotation: -25, svgOrigin: "330 344", duration: 0.32, ease: "power1.inOut" }}, 0.92);
    tl.to("#s6_bez_arm_r", {{ rotation: -55, svgOrigin: "330 344", duration: 0.32, ease: "power1.inOut" }}, 1.24);
    tl.to("#s6_bez_arm_r", {{ rotation: -35, svgOrigin: "330 344", duration: 0.32, ease: "power1.out" }}, 1.56);

    window.__timelines["scene-cta"] = tl;
    tl.seek(0);
  </script>
</template>
"""


def main() -> None:
    write_scene("scene-hook", build_scene_1_hook())
    write_scene("scene-cli", build_scene_2_cli())
    write_scene("scene-craft", build_scene_3_craft())
    write_scene("scene-agents", build_scene_4_agents())
    write_scene("scene-motion", build_scene_5_motion())
    write_scene("scene-cta", build_scene_6_cta())


if __name__ == "__main__":
    main()
