"""Tests for deterministic artisanal FX, boil_fps quantization, and direct-seek vs sequential parity."""

from __future__ import annotations

import subprocess
from pathlib import Path

from vectorai.fx import (
    ArtisanalFXConfig,
    apply_artisanal_fx_to_scene,
    artisanal_web_runtime_path,
    quantize_time_step,
    render_scene_with_artisanal_fx,
)
from vectorai.recipe.runner import run_recipe


def _sample_scene():
    recipe = {
        "schema_version": 1,
        "canvas": {"width": 160, "height": 160},
        "ops": [
            {"op": "rect", "id": "bg", "x": 0, "y": 0, "width": 160, "height": 160, "fill": "#fdf8f0"},
            {"op": "organic_blob", "id": "hero_blob", "cx": 80, "cy": 80, "rx": 42, "ry": 36, "lobes": 5, "fill": "#e07a5f"},
            {"op": "circle", "id": "untouched_ui", "cx": 24, "cy": 24, "r": 10, "fill": "#3d405b"},
        ],
    }
    return run_recipe(recipe).scene


def test_boil_fps_quantization_independent_of_video_fps() -> None:
    # At 8 Hz, t=0.00 and t=0.10 share step 0; t=0.13 advances to step 1
    assert quantize_time_step(0.0, 8.0) == 0
    assert quantize_time_step(0.10, 8.0) == 0
    assert quantize_time_step(0.13, 8.0) == 1
    # At 6, 12, 15 Hz
    assert quantize_time_step(1.0, 6.0) == 6
    assert quantize_time_step(1.0, 12.0) == 12
    assert quantize_time_step(1.0, 15.0) == 15


def test_static_spatial_vs_temporal_line_boil_and_selective_targets() -> None:
    scene = _sample_scene()
    static_cfg = ArtisanalFXConfig(seed=11, hand_drawn_wobble=0.5, line_boil=0.0, organic_jitter=0.0)
    s_t0 = apply_artisanal_fx_to_scene(scene, static_cfg, target_ids={"hero_blob"}, time_sec=0.0)
    s_t1 = apply_artisanal_fx_to_scene(scene, static_cfg, target_ids={"hero_blob"}, time_sec=1.5)
    # Static spatial deformation is identical across time
    assert s_t0.find_node("hero_blob").d == s_t1.find_node("hero_blob").d
    # Non-selected UI element remains completely untouched
    assert s_t0.find_node("untouched_ui").transform == scene.find_node("untouched_ui").transform

    # Temporal line_boil changes across boil_fps steps while staying identical within same step
    boil_cfg = ArtisanalFXConfig(seed=11, boil_fps=8.0, line_boil=0.6, organic_jitter=0.4)
    b_t0 = apply_artisanal_fx_to_scene(scene, boil_cfg, target_ids={"hero_blob"}, time_sec=0.02)
    b_t0b = apply_artisanal_fx_to_scene(scene, boil_cfg, target_ids={"hero_blob"}, time_sec=0.09)
    b_t1 = apply_artisanal_fx_to_scene(scene, boil_cfg, target_ids={"hero_blob"}, time_sec=0.20)
    assert b_t0.find_node("hero_blob").d == b_t0b.find_node("hero_blob").d
    assert b_t0.find_node("hero_blob").d != b_t1.find_node("hero_blob").d


def test_direct_seek_matches_sequential_playback_byte_for_byte(tmp_path: Path) -> None:
    scene = _sample_scene()
    cfg = ArtisanalFXConfig(
        seed=77,
        boil_fps=8.0,
        hand_drawn_wobble=0.3,
        line_boil=0.5,
        organic_jitter=0.35,
        paper_cutout_shadow=0.5,
        paper_grain=0.3,
        risograph_grain=0.25,
        gouache_texture=0.25,
        ink_bleed=0.2,
        halftone=0.2,
        animate_grain=True,
    )

    # Sequential playback at 30fps up to t=0.5s (15 frames)
    seq_last = None
    for frame in range(16):
        t = frame / 30.0
        seq_last = render_scene_with_artisanal_fx(scene, cfg, target_ids={"hero_blob"}, time_sec=t)

    # Direct temporal seek to t=0.5s without prior frames
    direct = render_scene_with_artisanal_fx(
        scene,
        cfg,
        target_ids={"hero_blob"},
        time_sec=15 / 30.0,
        output_png=tmp_path / "direct_seek.png",
    )

    assert (tmp_path / "direct_seek.png").exists()
    assert seq_last is not None
    assert seq_last.tobytes() == direct.tobytes()


def test_web_artisanal_runtime_is_valid_and_has_no_nondeterministic_apis() -> None:
    js_path = artisanal_web_runtime_path()
    assert js_path.exists()
    src = js_path.read_text(encoding="utf-8")
    # Strip block comments before checking for forbidden runtime calls
    code_only = src.split("*/", 1)[-1]
    assert "Date.now" not in code_only
    assert "Math.random" not in code_only
    res = subprocess.run(["node", "--check", str(js_path)], capture_output=True, text=True, check=False)
    assert res.returncode == 0, res.stderr
