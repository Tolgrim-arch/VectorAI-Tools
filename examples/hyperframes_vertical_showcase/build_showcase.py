"""Build and actually render a 9:16 vertical HyperFrames showcase using multiple VectorAI-Tools assets."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from vectorai.export.motion_ready import export_motion_ready, to_dom_inline_svg
from vectorai.fx.artisanal import ArtisanalFXConfig, render_scene_with_artisanal_fx
from vectorai.fx.pixel_art import PixelArtConfig, render_svg_with_pixel_art_fx
from vectorai.recipe.runner import run_recipe
from vectorai.svg.exporter import export_svg


def build_and_render_vertical_showcase(output_dir: str | Path) -> dict[str, Any]:
    """Generate a 9:16 vertical HyperFrames composition with multiple assets, selective FX, and real PNG frames."""
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    # Asset 1: Cozy mascot character
    mascot_recipe = {
        "schema_version": 1,
        "canvas": {"width": 360, "height": 360},
        "ops": [
            {"op": "group", "id": "mascot"},
            {"op": "organic_blob", "id": "body", "parent": "mascot", "cx": 180, "cy": 190, "rx": 68, "ry": 74, "lobes": 5, "fill": "#ffd166"},
            {"op": "cartoon_eye_rig", "id": "eye_l", "parent": "mascot", "cx": 156, "cy": 175, "rx": 10, "ry": 12},
            {"op": "cartoon_eye_rig", "id": "eye_r", "parent": "mascot", "cx": 204, "cy": 175, "rx": 10, "ry": 12},
            {"op": "mouth_rig", "id": "mouth", "parent": "mascot", "cx": 180, "cy": 210, "width": 26, "height": 12, "viseme": "smile"},
            {"op": "set_pivot", "target": "mascot", "pivot": "bottom"},
        ],
    }
    # Asset 2: Tech explainer diagram
    diagram_recipe = {
        "schema_version": 1,
        "canvas": {"width": 360, "height": 180},
        "ops": [
            {"op": "data_flow_stream", "id": "flow", "points": [[30, 90], [180, 50], [330, 90]], "packet_count": 4, "packet_fill": "#e07a5f", "track_stroke": "#3d405b"},
        ],
    }

    mascot_scene = run_recipe(mascot_recipe).scene
    diagram_scene = run_recipe(diagram_recipe).scene

    m_manifest = export_motion_ready(mascot_scene, out / "assets" / "mascot", id_prefix="m_", render_png=True)
    d_manifest = export_motion_ready(diagram_scene, out / "assets" / "diagram", id_prefix="d_", render_png=True)

    # Save recipes & original SVGs
    (out / "mascot_recipe.json").write_text(json.dumps(mascot_recipe, indent=2), encoding="utf-8")
    (out / "diagram_recipe.json").write_text(json.dumps(diagram_recipe, indent=2), encoding="utf-8")

    # Selective FX: apply artisanal line boil to mascot, pixel-art FX to diagram
    art_cfg = ArtisanalFXConfig(seed=42, boil_fps=8.0, line_boil=0.25, paper_cutout_shadow=0.35)
    pix_cfg = PixelArtConfig(virtual_width=90, virtual_height=45, bayer_size=2, outline_mode="smart")

    frames_dir = out / "frames"
    frames_dir.mkdir(parents=True, exist_ok=True)
    for label, t in [("frame_00", 0.0), ("frame_mid", 0.75), ("frame_end", 1.5)]:
        render_scene_with_artisanal_fx(mascot_scene, art_cfg, time_sec=t, output_png=frames_dir / f"{label}_mascot.png")
    render_svg_with_pixel_art_fx(export_svg(diagram_scene), pix_cfg, output_png=frames_dir / "diagram_pixel_fx.png")

    html = f"""<!DOCTYPE html>
<html lang="en">
<head><meta charset="UTF-8"><title>VectorAI-Tools 9:16 Vertical HyperFrames Showcase</title></head>
<body style="margin:0;background:#fdf8f0;">
  <div id="stage" data-composition-id="vertical-showcase-9x16" data-start="0" data-duration="2.0" data-width="1080" data-height="1920" data-fps="30">
    <div id="mascot-layer" class="clip" data-start="0" data-duration="2.0" data-track-index="0">
      {to_dom_inline_svg(mascot_scene, id_prefix="m_")}
    </div>
    <div id="diagram-layer" class="clip" data-start="0" data-duration="2.0" data-track-index="1">
      {to_dom_inline_svg(diagram_scene, id_prefix="d_")}
    </div>
  </div>
  <script>
    function seekTo(t) {{
      const m = document.getElementById("m_mascot");
      if (m) m.style.transform = `translateY(${{(Math.sin(Number(t) * Math.PI * 2) * 12).toFixed(2)}}px)`;
    }}
    window.hyperframesSeek = seekTo;
    window.seekTo = seekTo;
    seekTo(0);
  </script>
</body>
</html>
"""
    html_path = out / "index.html"
    html_path.write_text(html, encoding="utf-8")

    return {
        "html_path": str(html_path),
        "mascot_manifest": m_manifest["manifest_path"],
        "diagram_manifest": d_manifest["manifest_path"],
        "rendered_frames": [
            str(frames_dir / "frame_00_mascot.png"),
            str(frames_dir / "frame_mid_mascot.png"),
            str(frames_dir / "frame_end_mascot.png"),
            str(frames_dir / "diagram_pixel_fx.png"),
        ],
    }


if __name__ == "__main__":
    print(json.dumps(build_and_render_vertical_showcase("examples/hyperframes_vertical_showcase"), indent=2))
