"""Build a deterministic, seekable HyperFrames character animation demo from VectorAI-Tools."""

from __future__ import annotations

import copy
import json
import math
from pathlib import Path
from typing import Any

from vectorai.art.character_rig import mouth_viseme_d
from vectorai.export.motion_ready import export_motion_ready, to_dom_inline_svg
from vectorai.model.geometry import Transform2D
from vectorai.recipe.runner import run_recipe


def build_hyperframes_character_demo(
    output_dir: str | Path,
    *,
    recipe_path: str | Path = "examples/characters/rubber_hose_teacup_mascot.json",
    id_prefix: str = "mascot_",
    duration: float = 3.0,
    fps: int = 30,
) -> dict[str, Any]:
    """Export motion-ready character assets, variants, manifest, and a seekable HyperFrames HTML composition."""
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    base_recipe = json.loads(Path(recipe_path).read_text(encoding="utf-8"))

    # Remove solid background rect so the exported character asset has transparent PNG preview
    transparent_recipe = copy.deepcopy(base_recipe)
    transparent_recipe["ops"] = [op for op in transparent_recipe["ops"] if op.get("id") != "bg"]

    base_scene = run_recipe(transparent_recipe).scene

    def _variant_scene(extra_ops: list[dict[str, Any]]) -> Any:
        r = copy.deepcopy(transparent_recipe)
        r["ops"].extend(extra_ops)
        return run_recipe(r).scene

    variants = {
        "talk_a": [
            {"op": "mouth_rig", "id": "mouth", "parent": "face_group", "cx": 160, "cy": 192, "width": 30, "height": 18, "viseme": "open_a", "replace": True}
        ],
        "surprised": [
            {"op": "mouth_rig", "id": "mouth", "parent": "face_group", "cx": 160, "cy": 192, "width": 22, "height": 18, "viseme": "surprised", "replace": True}
        ],
    }
    variant_scenes = {name: _variant_scene(ops) for name, ops in variants.items()}

    manifest = export_motion_ready(
        base_scene,
        out,
        id_prefix=id_prefix,
        variants=variant_scenes,
        export_groups=True,
        render_png=True,
    )

    inline_svg = Path(manifest["inline_svg_path"]).read_text(encoding="utf-8")
    d_smile, _ = mouth_viseme_d(160, 192, 28, 14, viseme="smile")
    d_open_a, _ = mouth_viseme_d(160, 192, 30, 18, viseme="open_a")
    d_surprised, _ = mouth_viseme_d(160, 192, 22, 18, viseme="surprised")

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <title>VectorAI-Tools × HyperFrames Motion-Ready Character Demo</title>
  <style>
    html, body {{ margin: 0; padding: 0; background: #fff8eb; overflow: hidden; }}
    #stage {{ position: relative; width: 320px; height: 320px; }}
    #stage svg {{ width: 320px; height: 320px; display: block; }}
  </style>
</head>
<body>
  <div id="stage" data-composition-id="teacup-mascot-demo" data-start="0" data-duration="{duration}" data-width="320" data-height="320" data-fps="{fps}">
    <div id="mascot-clip" class="clip" data-start="0" data-duration="{duration}" data-track-index="0">
      {inline_svg}
    </div>
  </div>
  <script>
    const MOUTH_PATHS = {{
      smile: {json.dumps(d_smile)},
      open_a: {json.dumps(d_open_a)},
      surprised: {json.dumps(d_surprised)}
    }};

    function seekTo(t) {{
      const time = Math.max(0, Math.min({duration}, Number(t) || 0));
      const body = document.getElementById("{id_prefix}body_group");
      const armL = document.getElementById("{id_prefix}arm_left");
      const armR = document.getElementById("{id_prefix}arm_right");
      const eyeL = document.getElementById("{id_prefix}eye_left");
      const eyeR = document.getElementById("{id_prefix}eye_right");
      const mouthShape = document.getElementById("{id_prefix}mouth_shape");

      // 1. Body bounce + subtle squash & stretch around bottom pivot
      const bounce = Math.sin(time * Math.PI * 2);
      const sy = 1 + 0.05 * bounce;
      const sx = 1 / sy;
      if (body) body.style.transform = `scale(${{sx.toFixed(4)}}, ${{sy.toFixed(4)}})`;

      // 2. Limb rotation around anatomical shoulder pivots
      const waveL = Math.sin(time * Math.PI * 2) * 18;
      const waveR = -Math.sin(time * Math.PI * 2) * 14;
      if (armL) armL.style.transform = `rotate(${{waveL.toFixed(2)}}deg)`;
      if (armR) armR.style.transform = `rotate(${{waveR.toFixed(2)}}deg)`;

      // 3. Deterministic blink windows
      const isBlinking = (time >= 0.8 && time <= 0.95) || (time >= 2.2 && time <= 2.35);
      const eyeScaleY = isBlinking ? 0.1 : 1.0;
      if (eyeL) eyeL.style.transform = `scaleY(${{eyeScaleY}})`;
      if (eyeR) eyeR.style.transform = `scaleY(${{eyeScaleY}})`;

      // 4. Expression changes over time
      if (mouthShape) {{
        if (time >= 0.6 && time < 1.5) {{
          mouthShape.setAttribute("d", MOUTH_PATHS.open_a);
          mouthShape.setAttribute("fill", "#7f1d1d");
        }} else if (time >= 1.5 && time < 2.2) {{
          mouthShape.setAttribute("d", MOUTH_PATHS.surprised);
          mouthShape.setAttribute("fill", "#7f1d1d");
        }} else {{
          mouthShape.setAttribute("d", MOUTH_PATHS.smile);
          mouthShape.setAttribute("fill", "none");
        }}
      }}
    }}

    window.hyperframesSeek = seekTo;
    window.__hfSeek = seekTo;
    window.seekTo = seekTo;
    if (window.__hf && typeof window.__hf.registerFrameAdapter === "function") {{
      window.__hf.registerFrameAdapter({{ seek: seekTo }});
    }}
    seekTo(0);
  </script>
</body>
</html>
"""
    html_path = out / "index.html"
    html_path.write_text(html, encoding="utf-8")

    return {
        "html_path": str(html_path),
        "manifest_path": manifest["manifest_path"],
        "inline_svg_path": manifest["inline_svg_path"],
        "preview_png_path": manifest["preview_png_path"],
    }


def render_deterministic_frame_png(
    t: float,
    output_png: str | Path,
    *,
    recipe_path: str | Path = "examples/characters/rubber_hose_teacup_mascot.json",
    id_prefix: str = "mascot_",
) -> Path:
    """Deterministically evaluate and rasterize a single character animation frame at time t (seconds)."""
    import resvg_py

    base_recipe = json.loads(Path(recipe_path).read_text(encoding="utf-8"))
    r = copy.deepcopy(base_recipe)
    time = max(0.0, float(t))

    # Expression state at time t
    if 0.6 <= time < 1.5:
        r["ops"].append({"op": "mouth_rig", "id": "mouth", "parent": "face_group", "cx": 160, "cy": 192, "width": 30, "height": 18, "viseme": "open_a", "replace": True})
    elif 1.5 <= time < 2.2:
        r["ops"].append({"op": "mouth_rig", "id": "mouth", "parent": "face_group", "cx": 160, "cy": 192, "width": 22, "height": 18, "viseme": "surprised", "replace": True})

    scene = run_recipe(r).scene

    # Apply deterministic body squash/stretch and limb rotations at time t
    bounce = math.sin(time * math.pi * 2.0)
    arm_l = scene.find_node("arm_left")
    if arm_l is not None:
        pv = arm_l.metadata.get("pivot", [105.0, 165.0])
        ang = math.sin(time * math.pi * 2.0) * 18.0
        arm_l.transform = arm_l.transform.compose(
            Transform2D.translate(pv[0], pv[1]).compose(Transform2D.rotate(ang)).compose(Transform2D.translate(-pv[0], -pv[1]))
        )
    body = scene.find_node("body_group")
    if body is not None:
        sy = 1.0 + 0.05 * bounce
        sx = 1.0 / sy
        pv = body.metadata.get("pivot", [160.0, 224.0])
        body.transform = body.transform.compose(
            Transform2D.translate(pv[0], pv[1]).compose(Transform2D.scale(sx, sy)).compose(Transform2D.translate(-pv[0], -pv[1]))
        )

    svg = to_dom_inline_svg(scene, id_prefix=id_prefix)
    out = Path(output_png)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(resvg_py.svg_to_bytes(svg_string=svg))
    return out


if __name__ == "__main__":
    info = build_hyperframes_character_demo("examples/hyperframes_motion_demo")
    print(json.dumps(info, indent=2))
