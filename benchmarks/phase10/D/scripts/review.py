"""Render Python-side key frames + contact sheet + objective audits for the storyboard."""

from __future__ import annotations

import io
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import resvg_py  # noqa: E402
from PIL import Image  # noqa: E402

from build_trailer import build  # noqa: E402
from vectorai.art.storyboard import evaluate_storyboard_scene  # noqa: E402
from vectorai.svg.exporter import export_svg  # noqa: E402

OUT = Path(__file__).resolve().parents[1] / "previews"
OUT.mkdir(exist_ok=True)

sb = build()
times = [float(a) for a in sys.argv[1:]] or [0.3, 2.5, 3.9, 6.0, 10.0, 11.8, 14.5, 16.5, 20.0, 22.6, 24.9]
thumbs = []
for t in times:
    svg = export_svg(evaluate_storyboard_scene(sb, t), precision=2, pretty=False)
    img = Image.open(io.BytesIO(resvg_py.svg_to_bytes(svg_string=svg, zoom=0.25))).convert("RGB")
    thumbs.append(img)
cols = 6
rows = (len(thumbs) + cols - 1) // cols
tw, th = thumbs[0].size
sheet = Image.new("RGB", (cols * tw, rows * th), "white")
for i, im in enumerate(thumbs):
    sheet.paste(im, ((i % cols) * tw, (i // cols) * th))
sheet.save(OUT / "python_contact_sheet.png")
report = {}
try:
    from vectorai.inspect.art_direction import audit_storyboard_shots
    report["audit_storyboard_shots"] = audit_storyboard_shots(sb)
except Exception as exc:  # noqa: BLE001
    report["audit_storyboard_shots_error"] = repr(exc)
try:
    from vectorai.inspect.lineless_audit import audit_storyboard_lineless_coherence
    report["lineless"] = audit_storyboard_lineless_coherence(sb)
except Exception as exc:  # noqa: BLE001
    report["lineless_error"] = repr(exc)
(OUT / "audit.json").write_text(json.dumps(report, indent=1, default=str, ensure_ascii=False), encoding="utf-8")
print("ok", times)
