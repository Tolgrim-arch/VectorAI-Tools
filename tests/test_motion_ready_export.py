"""Tests for motion-ready export profile, manifest, morph checks, and real-rendered HyperFrames demo."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from PIL import Image

from examples.hyperframes_motion_demo.build_demo import (
    build_hyperframes_character_demo,
    render_deterministic_frame_png,
)
from vectorai.export.motion_ready import (
    check_morph_compatibility,
    export_motion_ready,
    prefix_svg_ids,
    to_dom_inline_svg,
)
from vectorai.preview.rasterizer import detect_rasterizer
from vectorai.recipe.runner import run_recipe_file


def test_prefix_svg_ids_avoids_collisions_and_rewrites_refs() -> None:
    svg = '<svg><defs><clipPath id="c1"><rect id="r1"/></clipPath></defs><g id="body" clip-path="url(#c1)"><use href="#r1"/></g></svg>'
    prefixed = prefix_svg_ids(svg, "hero_")
    assert 'id="hero_c1"' in prefixed
    assert 'id="hero_body"' in prefixed
    assert 'clip-path="url(#hero_c1)"' in prefixed
    assert 'href="#hero_r1"' in prefixed


def test_morph_compatibility_checks_topology() -> None:
    a = "M 0 0 Q 10 10 20 0"
    b = "M 0 2 Q 10 18 20 2"
    c = "M 0 0 L 10 10 L 20 0 Z"
    assert check_morph_compatibility(a, b)["compatible"] is True
    assert check_morph_compatibility(a, c)["compatible"] is False


def test_export_motion_ready_manifest_groups_and_transparent_png(tmp_path: Path) -> None:
    if detect_rasterizer() is None:
        pytest.skip("requires an SVG rasterizer backend (vectorai-tools[preview])")
    scene = run_recipe_file("examples/characters/rubber_hose_teacup_mascot.json").scene
    # Remove opaque bg for transparent PNG check
    scene.layers[0].children = [c for c in scene.layers[0].children if c.id != "bg"]

    inline = to_dom_inline_svg(scene, id_prefix="m_")
    assert not inline.startswith("<?xml")
    assert 'id="m_arm_left"' in inline
    assert "data-pivot-x=" in inline
    assert "transform-origin:" in inline

    manifest = export_motion_ready(scene, tmp_path, id_prefix="m_", export_groups=True, render_png=True)
    assert Path(manifest["manifest_path"]).exists()
    assert Path(manifest["inline_svg_path"]).exists()
    assert manifest["preview_png_path"] is not None
    png_path = Path(manifest["preview_png_path"])
    assert png_path.exists()

    # Verify real transparent PNG rendered with alpha == 0 at corner
    with Image.open(png_path) as img:
        rgba = img.convert("RGBA")
        assert rgba.getpixel((0, 0))[3] == 0

    # Verify manifest structure for agent discovery
    data = json.loads(Path(manifest["manifest_path"]).read_text(encoding="utf-8"))
    assert len(data["layers"]) >= 1
    assert "arm_left" in data["joints"]
    assert "body_group" in data["exported_groups"]
    assert Path(data["exported_groups"]["body_group"]).exists()


def test_hyperframes_demo_build_and_real_frame_render_determinism(tmp_path: Path) -> None:
    demo = build_hyperframes_character_demo(tmp_path)
    html = Path(demo["html_path"]).read_text(encoding="utf-8")
    assert 'data-composition-id="teacup-mascot-demo"' in html
    assert "window.hyperframesSeek = seekTo" in html
    assert 'id="mascot_arm_left"' in html

    # Verify real frame rasterization at multiple timestamps
    f0_a = render_deterministic_frame_png(0.0, tmp_path / "f0_a.png")
    f0_b = render_deterministic_frame_png(0.0, tmp_path / "f0_b.png")
    f1 = render_deterministic_frame_png(0.85, tmp_path / "f1.png")
    f2 = render_deterministic_frame_png(1.75, tmp_path / "f2.png")

    # Deterministic seek: same timestamp produces byte-identical PNG
    assert f0_a.read_bytes() == f0_b.read_bytes()
    # Real visual motion: different timestamps produce distinct rendered frames
    assert f0_a.read_bytes() != f1.read_bytes()
    assert f1.read_bytes() != f2.read_bytes()
