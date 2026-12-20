"""Assemble the TSUKI USAGI 20s vertical spot as a single-file HyperFrames composition.

Inlines the VectorAI-generated SVGs (so GSAP can rig inner ids) and writes index.html
with one deterministic, paused GSAP timeline registered as window.__timelines["main"].
"""

from __future__ import annotations

import random
import re
import shutil
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
SVG = BASE / "assets" / "svg"
GSAP_SRC = next(Path.home().glob(".npm/_npx/*/node_modules/hyperframes/dist/vendor/npm/gsap@3.15.0/dist/gsap.min.js"))
shutil.copy(GSAP_SRC, BASE / "assets" / "gsap.min.js")

NIGHT, MOON, SAKURA, MATCHA, KAKI, ANKO = "#1D2550", "#FFF0CF", "#FF9FB7", "#7FB24E", "#FF7A3D", "#5A2E2A"


def svg(name: str, prefix: str, css_id: str) -> str:
    text = (SVG / f"{name}.svg").read_text(encoding="utf-8")
    text = re.sub(r"<\?xml[^>]*>\s*", "", text)
    text = text.replace(' data-layer="true"', "")
    # namespace ids so the same asset can be inlined twice without collisions
    text = re.sub(r'id="([^"]+)"', lambda m: f'id="{prefix}{m.group(1)}"', text)
    text = re.sub(r"url\(#([^)]+)\)", lambda m: f"url(#{prefix}{m.group(1)})", text)
    return text.replace("<svg", f'<svg id="{css_id}" class="art"', 1)


rng = random.Random(20261220)
stars = "".join(
    f'<i class="star" style="left:{rng.randint(20, 1060)}px;top:{rng.randint(20, 1900)}px;'
    f'width:{s}px;height:{s}px"></i>'
    for s in (rng.choice((6, 8, 10, 14)) for _ in range(46))
)
petals = "".join(
    f'<i class="petal" style="left:{rng.randint(0, 1040)}px;top:{rng.randint(-300, -40)}px;'
    f'transform:rotate({rng.randint(0, 360)}deg)"></i>'
    for _ in range(22)
)
flakes = "".join(
    f'<i class="flake" style="left:{rng.randint(80, 1000)}px;top:{rng.randint(-200, 900)}px"></i>' for _ in range(40)
)

HTML = f"""<!doctype html>
<html lang="ja">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=1080, height=1920" />
<title>TSUKI USAGI 月うさぎ — 20s vertical spot</title>
<script src="assets/gsap.min.js"></script>
<style>
  @font-face {{ font-family:"TU Display"; src:url("assets/fonts/InterDisplay-Black.otf"); font-weight:900; }}
  @font-face {{ font-family:"TU Sans"; src:url("assets/fonts/Inter-ExtraBold.otf"); font-weight:800; }}
  @font-face {{ font-family:"TU JP"; src:url("assets/fonts/ipag.ttf"); }}
  * {{ margin:0; padding:0; box-sizing:border-box; }}
  html, body {{ width:1080px; height:1920px; overflow:hidden; background:{NIGHT}; }}
  #root {{ position:relative; width:1080px; height:1920px; overflow:hidden; background:{NIGHT};
          font-family:"TU Sans",sans-serif; }}
  .layer {{ position:absolute; inset:0; }}
  .art {{ position:absolute; overflow:visible; }}
  .iris {{ position:absolute; left:540px; top:960px; width:200px; height:200px; margin:-100px 0 0 -100px;
           border-radius:50%; transform:scale(0); }}
  .star {{ position:absolute; border-radius:50%; background:{MOON}; opacity:.55; }}
  .petal {{ position:absolute; width:34px; height:22px; background:{SAKURA}; border-radius:70% 0 70% 0; }}
  .flake {{ position:absolute; width:12px; height:12px; background:#fff; border-radius:3px; opacity:.85; }}
  .h-en {{ position:absolute; left:0; width:1080px; text-align:center; font-weight:900; letter-spacing:-2px;
           line-height:.9; font-family:"TU Display",sans-serif; }}
  .h-jp {{ position:absolute; left:0; width:1080px; text-align:center; font-family:"TU JP",sans-serif; }}
  .chip {{ position:absolute; left:50%; transform:translateX(-50%); padding:22px 46px; border-radius:999px;
           font-weight:800; font-size:44px; white-space:nowrap; font-family:"TU Sans",sans-serif; }}
  .line {{ display:block; overflow:hidden; }}
  .line > span {{ display:inline-block; }}
</style>
</head>
<body>
<div id="root" data-composition-id="main" data-start="0" data-duration="20" data-width="1080" data-height="1920" data-fps="30">

  <!-- persistent sky -->
  <div id="sky" class="layer">{stars}</div>

  <!-- S1 HOOK: moon rises, grows rabbit ears -->
  <div id="s1" class="layer">
    {svg("logo_moon_rabbit", "a_", "moon1").replace('class="art"', 'class="art" style="left:160px;top:440px;width:760px;height:810px"')}
    <div id="s1_kicker" class="h-jp" style="top:300px;font-size:64px;color:{MOON};letter-spacing:18px">今夜の、おやつ。</div>
    <div id="s1_en" class="h-en" style="top:1380px;font-size:96px;color:{MOON}"><span class="line"><span>TONIGHT'S</span></span><span class="line"><span>SWEET RITUAL</span></span></div>
  </div>
  <div id="iris1" class="iris" style="background:{MOON}"></div>

  <!-- S2 DANGO on moon-cream -->
  <div id="s2" class="layer" style="background:{MOON};opacity:0">
    <div id="s2_disc" style="position:absolute;left:140px;top:420px;width:800px;height:800px;border-radius:50%;background:{SAKURA};opacity:.35"></div>
    {svg("dango", "d_", "dango").replace('class="art"', 'class="art" style="left:340px;top:330px;width:400px;height:1000px"')}
    <div id="s2_jp" class="h-jp" style="top:150px;font-size:120px;color:{NIGHT};font-weight:bold">花見だんご</div>
    <div id="s2_en" class="h-en" style="top:1400px;font-size:132px;color:{NIGHT}"><span class="line"><span>HANAMI</span></span><span class="line"><span>DANGO</span></span></div>
    <div id="s2_chip" class="chip" style="top:1680px;background:{NIGHT};color:{MOON}">rolled by hand at dawn</div>
    <div id="petals" class="layer">{petals}</div>
  </div>
  <div id="iris2" class="iris" style="background:{NIGHT}"></div>

  <!-- S3 ICHIGO DAIFUKU cut reveal on night -->
  <div id="s3" class="layer" style="opacity:0">
    <div id="s3_glow" style="position:absolute;left:190px;top:560px;width:700px;height:700px;border-radius:50%;background:{MOON}"></div>
    {svg("ichigo_daifuku", "f_", "daifuku").replace('class="art"', 'class="art" style="left:140px;top:610px;width:800px;height:600px"')}
    <div id="s3_slash" style="position:absolute;left:536px;top:520px;width:8px;height:0;background:#fff;border-radius:4px"></div>
    <div id="s3_jp" class="h-jp" style="top:200px;font-size:120px;color:{SAKURA};font-weight:bold">苺大福</div>
    <div id="s3_en" class="h-en" style="top:1360px;font-size:132px;color:{MOON}"><span class="line"><span>ICHIGO</span></span><span class="line"><span>DAIFUKU</span></span></div>
    <div id="s3_chip" class="chip" style="top:1650px;background:{SAKURA};color:{NIGHT}">one whole strawberry inside</div>
  </div>
  <div id="iris3" class="iris" style="background:{MATCHA}"></div>

  <!-- S4 MATCHA KAKIGORI on matcha -->
  <div id="s4" class="layer" style="background:{MATCHA};opacity:0">
    <div id="s4_disc" style="position:absolute;left:115px;top:430px;width:850px;height:850px;border-radius:50%;background:{MOON}"></div>
    {svg("kakigori", "k_", "kakigori").replace('class="art"', 'class="art" style="left:190px;top:330px;width:700px;height:1000px"')}
    <div id="flakes" class="layer">{flakes}</div>
    <div id="s4_jp" class="h-jp" style="top:160px;font-size:120px;color:{NIGHT};font-weight:bold">抹茶かき氷</div>
    <div id="s4_en" class="h-en" style="top:1400px;font-size:132px;color:{NIGHT}"><span class="line"><span>MATCHA</span></span><span class="line"><span>KAKIGORI</span></span></div>
    <div id="s4_chip" class="chip" style="top:1680px;background:{NIGHT};color:{MOON}">Uji matcha · hand-shaved ice</div>
  </div>
  <div id="iris4" class="iris" style="background:{NIGHT}"></div>

  <!-- S5 END CARD -->
  <div id="s5" class="layer" style="opacity:0">
    {svg("logo_moon_rabbit", "b_", "moon5").replace('class="art"', 'class="art" style="left:240px;top:250px;width:600px;height:640px"')}
    {svg("usagi_manju", "u_", "usagi").replace('class="art"', 'class="art" style="left:390px;top:700px;width:300px;height:300px"')}
    <div id="s5_name" class="h-en" style="top:1050px;font-size:150px;color:{MOON};letter-spacing:-4px">TSUKI USAGI</div>
    <div id="s5_jp" class="h-jp" style="top:1220px;font-size:92px;color:{SAKURA};letter-spacing:24px;font-weight:bold">月うさぎ</div>
    <div id="s5_tag" class="h-en" style="top:1390px;font-size:56px;color:{MOON};font-weight:600;letter-spacing:0">Wagashi made under the moon.</div>
    <div id="s5_sub" class="h-en" style="top:1470px;font-size:40px;color:{MOON};opacity:.7;font-weight:500;letter-spacing:6px">KYOTO · SINCE TONIGHT</div>
    <div id="s5_chip" class="chip" style="top:1620px;background:{KAKI};color:{NIGHT}">@tsukiusagi.wagashi</div>
  </div>
</div>

<script>
window.__timelines = window.__timelines || {{}};
const tl = gsap.timeline({{ paused: true, defaults: {{ ease: "power3.out" }} }});
const S = (sel) => document.querySelectorAll(sel);

// sky twinkle (deterministic stagger)
tl.fromTo(".star", {{ scale: 0 }}, {{ scale: 1, duration: 0.6, stagger: {{ each: 0.03, from: "center" }}, ease: "back.out(3)" }}, 0);
tl.to(".star", {{ opacity: 0.2, duration: 1.2, yoyo: true, repeat: 15, stagger: {{ each: 0.07 }}, ease: "sine.inOut" }}, 0.6);

// ---- S1 HOOK 0 - 3.2
tl.from("#moon1", {{ y: 1200, duration: 1.1, ease: "power4.out" }}, 0.05);
tl.fromTo("#a_ear_l, #a_ear_r", {{ scaleY: 0, transformOrigin: "50% 100%" }}, {{ scaleY: 1, duration: 0.55, ease: "back.out(3)", stagger: 0.12 }}, 1.0);
tl.fromTo("#a_ear_l", {{ rotation: 0, svgOrigin: "230 330" }}, {{ rotation: -10, duration: 0.25, yoyo: true, repeat: 3, ease: "sine.inOut" }}, 1.7);
tl.fromTo("#a_ear_r", {{ rotation: 0, svgOrigin: "370 330" }}, {{ rotation: 10, duration: 0.25, yoyo: true, repeat: 3, ease: "sine.inOut" }}, 1.75);
tl.fromTo("#a_logo_dot", {{ scale: 0, transformOrigin: "50% 50%" }}, {{ scale: 1, duration: 0.4, ease: "back.out(4)" }}, 1.35);
tl.from("#s1_kicker", {{ opacity: 0, y: -40, duration: 0.6 }}, 0.4);
tl.from("#s1_en .line > span", {{ yPercent: 110, duration: 0.6, stagger: 0.12 }}, 1.3);
tl.to("#iris1", {{ scale: 22, duration: 0.7, ease: "power2.in" }}, 2.55);
tl.set("#s1", {{ opacity: 0 }}, 3.25);
tl.set("#s2", {{ opacity: 1 }}, 3.25);
tl.set("#iris1", {{ opacity: 0 }}, 3.25);

// ---- S2 DANGO 3.25 - 7.5
tl.from("#s2_disc", {{ scale: 0.2, duration: 0.8, ease: "back.out(1.6)" }}, 3.25);
tl.from("#d_skewer, #d_skewer_shade", {{ scaleY: 0, transformOrigin: "50% 100%", duration: 0.5 }}, 3.3);
["#d_dango_2", "#d_dango_1", "#d_dango_0"].forEach((id, i) => {{
  const t = 3.55 + i * 0.42;
  tl.from(id, {{ y: -1400, duration: 0.42, ease: "power2.in" }}, t);
  tl.fromTo(id, {{ scaleX: 1.25, scaleY: 0.78, transformOrigin: "50% 100%" }}, {{ scaleX: 1, scaleY: 1, duration: 0.5, ease: "elastic.out(1.1,0.35)" }}, t + 0.42);
}});
tl.from("#s2_jp", {{ opacity: 0, y: 60, duration: 0.6 }}, 3.6);
tl.from("#s2_en .line > span", {{ yPercent: 110, duration: 0.55, stagger: 0.1 }}, 4.6);
tl.from("#s2_chip", {{ scale: 0, duration: 0.45, ease: "back.out(2.5)" }}, 5.3);
tl.to(".petal", {{ y: 2300, rotation: "+=420", duration: 3.6, stagger: {{ each: 0.09 }}, ease: "none" }}, 3.5);
tl.to("#dango", {{ rotation: 6, transformOrigin: "50% 100%", duration: 0.6, yoyo: true, repeat: 3, ease: "sine.inOut" }}, 5.0);
tl.to("#iris2", {{ scale: 22, duration: 0.65, ease: "power2.in" }}, 7.0);
tl.set("#s2", {{ opacity: 0 }}, 7.65);
tl.set("#s3", {{ opacity: 1 }}, 7.65);
tl.set("#iris2", {{ opacity: 0 }}, 7.65);

// ---- S3 DAIFUKU 7.65 - 11.9
tl.from("#s3_glow", {{ scale: 0, duration: 0.7, ease: "back.out(1.4)" }}, 7.65);
tl.from("#daifuku", {{ scale: 0.4, opacity: 0, duration: 0.6, ease: "back.out(2)" }}, 7.8);
tl.fromTo("#s3_slash", {{ height: 0 }}, {{ height: 880, duration: 0.28, ease: "power4.in" }}, 8.6);
tl.to("#s3_slash", {{ opacity: 0, duration: 0.2 }}, 8.95);
tl.fromTo("#f_half_l", {{ x: 0 }}, {{ x: -110, rotation: -8, svgOrigin: "400 560", duration: 0.7, ease: "back.out(2)" }}, 8.92);
tl.fromTo("#f_half_r", {{ x: 0 }}, {{ x: 110, rotation: 8, svgOrigin: "400 560", duration: 0.7, ease: "back.out(2)" }}, 8.92);
tl.from("#s3_jp", {{ opacity: 0, scale: 1.4, duration: 0.5 }}, 9.1);
tl.from("#s3_en .line > span", {{ yPercent: 110, duration: 0.55, stagger: 0.1 }}, 9.3);
tl.from("#s3_chip", {{ scale: 0, duration: 0.45, ease: "back.out(2.5)" }}, 9.9);
tl.to("#daifuku", {{ y: -18, duration: 0.7, yoyo: true, repeat: 2, ease: "sine.inOut" }}, 9.7);
tl.to("#iris3", {{ scale: 22, duration: 0.65, ease: "power2.in" }}, 11.25);
tl.set("#s3", {{ opacity: 0 }}, 11.9);
tl.set("#s4", {{ opacity: 1 }}, 11.9);
tl.set("#iris3", {{ opacity: 0 }}, 11.9);

// ---- S4 KAKIGORI 11.9 - 15.7
tl.from("#s4_disc", {{ scale: 0, duration: 0.7, ease: "back.out(1.4)" }}, 11.9);
tl.from("#k_bowl, #k_bowl_shade, #k_bowl_foot, #k_bowl_rim", {{ y: 700, duration: 0.6, ease: "back.out(1.5)" }}, 12.0);
tl.from("#k_ice", {{ scaleY: 0, transformOrigin: "50% 100%", duration: 0.8, ease: "elastic.out(1,0.5)" }}, 12.45);
tl.fromTo(".flake", {{ y: -300, opacity: 0 }}, {{ y: 700, opacity: 0.9, duration: 1.6, stagger: {{ each: 0.025 }}, ease: "none" }}, 12.2);
tl.to(".flake", {{ opacity: 0, duration: 0.3 }}, 14.1);
tl.from("#k_syrup", {{ scaleY: 0, transformOrigin: "50% 0%", duration: 0.9, ease: "power2.out" }}, 13.2);
tl.from("#k_anko_ball_0, #k_anko_ball_1, #k_anko_ball_2", {{ y: -900, duration: 0.45, stagger: 0.12, ease: "bounce.out" }}, 13.9);
tl.from("#k_shiratama_0, #k_shiratama_0_hi, #k_shiratama_1, #k_shiratama_1_hi", {{ scale: 0, transformOrigin: "50% 50%", duration: 0.4, stagger: 0.06, ease: "back.out(3)" }}, 14.3);
tl.from("#s4_jp", {{ opacity: 0, y: 60, duration: 0.6 }}, 12.3);
tl.from("#s4_en .line > span", {{ yPercent: 110, duration: 0.55, stagger: 0.1 }}, 13.0);
tl.from("#s4_chip", {{ scale: 0, duration: 0.45, ease: "back.out(2.5)" }}, 13.7);
tl.to("#iris4", {{ scale: 22, duration: 0.45, ease: "power2.in" }}, 15.05);
tl.set("#s4", {{ opacity: 0 }}, 15.5);
tl.set("#s5", {{ opacity: 1 }}, 15.5);
tl.set("#iris4", {{ opacity: 0 }}, 15.5);

// ---- S5 END CARD 15.7 - 20
tl.from("#moon5", {{ scale: 0.3, opacity: 0, transformOrigin: "50% 65%", duration: 0.8, ease: "back.out(1.8)" }}, 15.5);
tl.fromTo("#b_ear_l, #b_ear_r", {{ scaleY: 0, transformOrigin: "50% 100%" }}, {{ scaleY: 1, duration: 0.5, ease: "back.out(3)", stagger: 0.1 }}, 16.2);
tl.fromTo("#b_logo_dot", {{ scale: 0, transformOrigin: "50% 50%" }}, {{ scale: 1, duration: 0.4, ease: "back.out(4)" }}, 16.5);
tl.from("#usagi", {{ y: 500, opacity: 0, duration: 0.5, ease: "power2.out" }}, 16.4);
tl.fromTo("#u_usagi_body", {{ scaleX: 1.2, scaleY: 0.8, transformOrigin: "50% 100%" }}, {{ scaleX: 1, scaleY: 1, duration: 0.6, ease: "elastic.out(1.2,0.35)" }}, 16.9);
tl.to("#u_usagi_body", {{ y: -40, duration: 0.28, yoyo: true, repeat: 5, ease: "power1.out" }}, 17.8);
tl.to("#u_usagi_eye_l, #u_usagi_eye_r", {{ scaleY: 0.1, transformOrigin: "50% 50%", duration: 0.08, yoyo: true, repeat: 1 }}, 18.0);
tl.to("#u_usagi_eye_l, #u_usagi_eye_r", {{ scaleY: 0.1, transformOrigin: "50% 50%", duration: 0.08, yoyo: true, repeat: 1 }}, 19.2);
tl.from("#s5_name", {{ opacity: 0, y: 80, duration: 0.6 }}, 16.6);
tl.from("#s5_jp", {{ opacity: 0, scale: 1.25, duration: 0.7 }}, 16.9);
tl.from("#s5_tag", {{ opacity: 0, y: 30, duration: 0.5 }}, 17.4);
tl.from("#s5_sub", {{ opacity: 0, duration: 0.5 }}, 17.7);
tl.from("#s5_chip", {{ scale: 0, duration: 0.5, ease: "back.out(2.5)" }}, 18.0);
tl.to("#s5_chip", {{ scale: 1.06, duration: 0.35, yoyo: true, repeat: 3, ease: "sine.inOut" }}, 18.6);
tl.to({{}}, {{ duration: 0.01 }}, 19.99);

window.__timelines["main"] = tl;
</script>
</body>
</html>
"""

(BASE / "index.html").write_text(HTML, encoding="utf-8")
(BASE / "hyperframes.json").write_text(
    '{\n  "paths": {"blocks": "compositions", "components": "compositions/components", "assets": "assets"}\n}\n',
    encoding="utf-8",
)
print("wrote", BASE / "index.html")
