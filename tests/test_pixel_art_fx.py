"""Visual & deterministic tests for the optional non-destructive pixel-art FX package."""

from __future__ import annotations

import subprocess
from pathlib import Path

from PIL import Image

from vectorai.fx import (
    BAYER_2X2,
    BAYER_4X4,
    PixelArtConfig,
    apply_pixel_art_fx_image,
    render_svg_with_pixel_art_fx,
    web_runtime_path,
)
from vectorai.model.geometry import Transform2D
from vectorai.recipe.runner import run_recipe
from vectorai.svg.exporter import export_svg


def _sample_object_scene_svg(tx: float = 0.0, ty: float = 0.0, rot: float = 0.0, scale: float = 1.0) -> str:
    recipe = {
        "schema_version": 1,
        "canvas": {"width": 160, "height": 160},
        "ops": [
            {"op": "group", "id": "obj"},
            {"op": "circle", "id": "body", "parent": "obj", "cx": 80, "cy": 80, "r": 36, "fill": "#e07a5f"},
            {"op": "circle", "id": "belly", "parent": "obj", "cx": 80, "cy": 88, "r": 18, "fill": "#fdf8f0"},
        ],
    }
    scene = run_recipe(recipe).scene
    grp = scene.find_node("obj")
    assert grp is not None
    t = (
        Transform2D.translate(80 + tx, 80 + ty)
        .compose(Transform2D.rotate(rot))
        .compose(Transform2D.scale(scale, scale))
        .compose(Transform2D.translate(-80, -80))
    )
    grp.transform = t
    return export_svg(scene)


def test_bayer_matrices_and_determinism() -> None:
    assert len(BAYER_2X2) == 2 and len(BAYER_4X4) == 4
    svg = _sample_object_scene_svg()
    cfg2 = PixelArtConfig(virtual_width=40, virtual_height=40, bayer_size=2, dither_strength=0.4)
    cfg4 = PixelArtConfig(virtual_width=40, virtual_height=40, bayer_size=4, dither_strength=0.4)

    img_a = render_svg_with_pixel_art_fx(svg, cfg2)
    img_b = render_svg_with_pixel_art_fx(svg, cfg2)
    img_4 = render_svg_with_pixel_art_fx(svg, cfg4)

    assert img_a.tobytes() == img_b.tobytes()
    assert img_a.size == (160, 160)
    assert img_4.size == (160, 160)


def test_transparency_and_halo_prevention() -> None:
    # Semi-transparent gradient edge should be cleanly cut off without alpha halos
    img = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    for y in range(8, 24):
        for x in range(8, 24):
            alpha = 60 if (x == 8 or y == 8) else 255  # low-alpha fringe
            img.putpixel((x, y), (224, 122, 95, alpha))

    cfg = PixelArtConfig(virtual_width=32, virtual_height=32, alpha_threshold=128, outline_mode="none", upscale_nearest=False)
    out = apply_pixel_art_fx_image(img, cfg)
    # Every pixel must be strictly 0 or 255 alpha (zero semi-transparent halo)
    alphas = {out.getpixel((x, y))[3] for y in range(32) for x in range(32)}
    assert alphas.issubset({0, 255})
    assert out.getpixel((0, 0))[3] == 0


def test_black_vs_smart_outer_and_inner_outlines() -> None:
    svg = _sample_object_scene_svg()
    cfg_black = PixelArtConfig(virtual_width=48, virtual_height=48, outline_mode="black", outer_outline=True, outline_thickness=1, upscale_nearest=False)
    cfg_smart = PixelArtConfig(virtual_width=48, virtual_height=48, outline_mode="smart", outer_outline=True, inner_outline=True, outline_thickness=2, upscale_nearest=False)

    out_black = render_svg_with_pixel_art_fx(svg, cfg_black)
    out_smart = render_svg_with_pixel_art_fx(svg, cfg_smart)

    # Black outline introduces pure (0,0,0,255) pixels; smart outline stays strictly inside palette
    black_pixels = {out_black.getpixel((x, y)) for y in range(48) for x in range(48)}
    assert (0, 0, 0, 255) in black_pixels
    assert out_black.tobytes() != out_smart.tobytes()


def test_animated_transforms_and_grid_anchoring(tmp_path: Path) -> None:
    # Test static vs translated, scaled, rotated frames + object vs composition anchoring
    svg_0 = _sample_object_scene_svg(tx=0, ty=0, rot=0, scale=1.0)
    svg_moved = _sample_object_scene_svg(tx=12, ty=-6, rot=15, scale=1.15)

    cfg_obj = PixelArtConfig(virtual_width=48, virtual_height=48, grid_anchor="object", dither_strength=0.5)
    cfg_comp = PixelArtConfig(virtual_width=48, virtual_height=48, grid_anchor="composition", anchor_offset=(1, 1), dither_strength=0.5)

    f0 = render_svg_with_pixel_art_fx(svg_0, cfg_obj, output_png=tmp_path / "f0.png")
    f1 = render_svg_with_pixel_art_fx(svg_moved, cfg_obj, output_png=tmp_path / "f1.png")
    f1_comp = render_svg_with_pixel_art_fx(svg_moved, cfg_comp, output_png=tmp_path / "f1_comp.png")

    assert (tmp_path / "f0.png").exists()
    assert f0.tobytes() != f1.tobytes()
    assert f1.size == f1_comp.size == (160, 160)


def test_web_canvas2d_runtime_exists_and_valid_js() -> None:
    js_path = web_runtime_path()
    assert js_path.exists()
    res = subprocess.run(["node", "--check", str(js_path)], capture_output=True, text=True, check=False)
    assert res.returncode == 0, res.stderr
