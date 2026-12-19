"""Tests for commercial 2D motion engine: trim_path_d, morph_paths_d, Camera2D, Timeline, stagger & HyperFrames compiler."""

from __future__ import annotations

import re
import subprocess
import tempfile
from pathlib import Path

from vectorai.art.motion_engine import (
    CameraShake,
    Keyframe,
    Timeline,
    compile_timeline_to_hyperframes_html,
    evaluate_timeline_scene,
    morph_paths_d,
    stagger_tracks,
    trim_path_d,
)
from vectorai.geometry.path_ir import parse_svg_path
from vectorai.recipe.runner import run_recipe
from vectorai.svg.exporter import export_svg


def test_trim_path_d_progressive_stroke_draw() -> None:
    line = "M 0 0 L 100 0"
    half = trim_path_d(line, start_ratio=0.0, end_ratio=0.5)
    ep = parse_svg_path(half)
    end_pt = ep.subpaths[0].segments[-1].point_at(1.0)
    assert abs(end_pt.x - 50.0) < 0.05 and abs(end_pt.y) < 0.05
    assert trim_path_d(line, start_ratio=0.0, end_ratio=0.0) == ""


def test_morph_paths_d_interpolates_smoothly() -> None:
    a = "M 0 0 Q 50 0 100 0"
    b = "M 0 0 Q 50 60 100 0"
    mid = morph_paths_d(a, b, 0.5)
    ep = parse_svg_path(mid)
    seg = ep.subpaths[0].segments[0]
    assert abs(seg.p1.y - 30.0) < 0.05


def test_timeline_stagger_camera_and_scene_evaluation() -> None:
    recipe = {
        "schema_version": 1,
        "canvas": {"width": 400, "height": 300},
        "ops": [
            {"op": "rect", "id": "card_1", "x": 40, "y": 100, "width": 80, "height": 80, "fill": "#38bdf8"},
            {"op": "rect", "id": "card_2", "x": 160, "y": 100, "width": 80, "height": 80, "fill": "#f43f5e"},
            {"op": "path", "id": "underline", "d": "M 40 220 L 360 220", "fill": "none", "stroke": "#10b981", "stroke_width": 6},
        ],
    }
    scene = run_recipe(recipe).scene
    tl = Timeline(
        duration=2.0,
        fps=30,
        tracks=stagger_tracks(["card_1", "card_2"], "opacity", 0.0, 1.0, start=0.0, stagger=0.2, duration=0.4, easing="ease_out"),
        camera_shakes=[CameraShake(start_t=0.5, duration=0.2, intensity=10.0)],
    )
    tl.add_track("underline", "trim_end", [Keyframe(0.0, 0.0), Keyframe(1.0, 1.0, easing="ease_in_out")])
    tl.add_track("__camera__", "cam_zoom", [Keyframe(0.0, 1.0), Keyframe(1.0, 1.15, easing="ease_out")])

    s0 = evaluate_timeline_scene(scene, tl, 0.0)
    s_mid = evaluate_timeline_scene(scene, tl, 0.55)
    assert s0.find_node("card_1").style.opacity == 0.0
    assert s_mid.find_node("card_1").style.opacity == 1.0
    assert 0.0 < s_mid.find_node("card_2").style.opacity < 1.0
    assert s_mid.find_node("__camera_rig__") is not None
    assert export_svg(s0) != export_svg(s_mid)


def test_compile_timeline_to_hyperframes_html_valid_js(tmp_path: Path) -> None:
    recipe = {
        "schema_version": 1,
        "canvas": {"width": 320, "height": 320},
        "ops": [{"op": "circle", "id": "badge", "cx": 160, "cy": 160, "r": 40, "fill": "#ffd166"}],
    }
    scene = run_recipe(recipe).scene
    tl = Timeline(duration=1.5, fps=30)
    tl.add_track("badge", "scale_x", [Keyframe(0.0, 0.2), Keyframe(0.8, 1.0, easing="spring")])
    out_html = compile_timeline_to_hyperframes_html(scene, tl, tmp_path / "index.html", id_prefix="b_")
    html = out_html.read_text(encoding="utf-8")
    assert 'data-composition-id="vectorai-motion"' in html
    assert "window.hyperframesSeek = seekTo" in html

    # Verify compiled JS syntax with node --check
    m = re.search(r"<script>(.*)</script>", html, re.S)
    assert m is not None
    with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False) as tf:
        tf.write(m.group(1))
        js_tmp = Path(tf.name)
    res = subprocess.run(["node", "--check", str(js_tmp)], capture_output=True, text=True, check=False)
    js_tmp.unlink()
    assert res.returncode == 0, res.stderr
