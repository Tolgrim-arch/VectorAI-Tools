"""Tests for organic & handcrafted vector geometry engine and recipe operations."""

from __future__ import annotations

import pytest

from vectorai.art.organic import (
    VALID_HANDCRAFTED_MODES,
    deform_silhouette_local_d,
    handcrafted_contour_d,
    organic_blob_d,
    organic_curve_d,
    painterly_stroke_d,
    validate_organic_integrity,
)
from vectorai.geometry.path_ir import parse_svg_path
from vectorai.recipe.runner import run_recipe
from vectorai.svg.exporter import export_svg


def test_organic_curve_determinism_and_scale_adaptive() -> None:
    pts_small = [[0, 0], [10, 0], [10, 10], [0, 10]]
    pts_large = [[0, 0], [200, 0], [200, 200], [0, 200]]

    d1 = organic_curve_d(pts_small, closed=True, irregularity=0.4, frequency=2.0, seed=7)
    d2 = organic_curve_d(pts_small, closed=True, irregularity=0.4, frequency=2.0, seed=7)
    d3 = organic_curve_d(pts_small, closed=True, irregularity=0.4, frequency=2.0, seed=99)
    assert d1 == d2
    assert d1 != d3
    assert "C " in d1 and d1.endswith("Z")

    # Scale-adaptive amplitude scales proportionally with shape size
    d_large = organic_curve_d(pts_large, closed=True, irregularity=0.4, frequency=2.0, seed=7, scale_adaptive=True)
    assert validate_organic_integrity(d_large)["valid_organic"] is True


def test_organic_blob_and_integrity() -> None:
    d_a = organic_blob_d(100, 100, 50, 35, lobes=5, irregularity=0.25, asymmetry=0.18, rotation_deg=15, seed=11)
    d_b = organic_blob_d(100, 100, 50, 35, lobes=5, irregularity=0.25, asymmetry=0.18, rotation_deg=15, seed=11)
    d_c = organic_blob_d(100, 100, 50, 35, lobes=5, irregularity=0.25, asymmetry=0.18, rotation_deg=15, seed=22)

    assert d_a == d_b
    assert d_a != d_c
    report = validate_organic_integrity(d_a)
    assert report["valid_organic"] is True
    assert report["intentional_imperfection_safe"] is True
    assert report["defective_issues"] == []


@pytest.mark.parametrize("mode", sorted(VALID_HANDCRAFTED_MODES))
def test_handcrafted_contour_all_modes(mode: str) -> None:
    base_rect = "M 20 20 L 180 20 L 180 120 L 20 120 Z"
    d = handcrafted_contour_d(base_rect, mode=mode, intensity=0.35, frequency=3.0, seed=5)
    assert d != base_rect
    if mode == "cutout":
        assert "L " in d and "C " not in d
    else:
        assert "C " in d
    assert validate_organic_integrity(d)["valid_organic"] is True


def test_handcrafted_contour_invalid_mode_raises() -> None:
    with pytest.raises(ValueError, match="Unknown handcrafted mode"):
        handcrafted_contour_d("M 0 0 L 10 0 L 10 10 Z", mode="invalid_mode")


def test_deform_silhouette_local_leaves_distant_points_intact() -> None:
    rect = "M 0 0 L 200 0 L 200 200 L 0 200 Z"
    deformed = deform_silhouette_local_d(rect, focus_x=200, focus_y=100, radius=40, dx=25, dy=0, samples=32)
    ep = parse_svg_path(deformed)
    pts = [seg.point_at(1.0) for seg in ep.subpaths[0].segments]
    # Points near (200, 100) should be pushed past x=210
    assert any(p.x > 210 for p in pts)
    # Points on the far left edge (x=0) must remain unaffected
    left_pts = [p for p in pts if p.x < 5]
    assert left_pts and all(abs(p.x) < 0.05 for p in left_pts)


def test_painterly_stroke_round_and_pointed() -> None:
    spine = [[10, 50], [60, 40], [110, 55], [160, 45]]
    d_round = painterly_stroke_d(spine, base_width=10, cap_style="round", wobble=0.15, seed=3)
    d_pointed = painterly_stroke_d(spine, base_width=10, cap_style="pointed", wobble=0.15, seed=3)
    assert d_round != d_pointed
    assert d_round.endswith("Z") and d_pointed.endswith("Z")
    assert validate_organic_integrity(d_round)["valid_organic"] is True
    assert validate_organic_integrity(d_pointed)["valid_organic"] is True


def test_recipe_mixing_crisp_geometry_and_organic_elements() -> None:
    recipe = {
        "schema_version": 1,
        "canvas": {"width": 300, "height": 300},
        "ops": [
            {"op": "rect", "id": "crisp_frame", "x": 10, "y": 10, "width": 280, "height": 280, "rx": 12, "fill": "#fdf8f0"},
            {"op": "circle", "id": "plate_base", "cx": 150, "cy": 150, "r": 70, "fill": "#f4d35e"},
            {"op": "handcrafted_contour", "target": "plate_base", "mode": "painted", "intensity": 0.3, "seed": 7, "replace": True},
            {"op": "deform_local", "target": "plate_base", "focus_x": 220, "focus_y": 150, "radius": 35, "dx": 10, "dy": -5, "replace": True},
            {"op": "organic_blob", "id": "sauce_blob", "cx": 145, "cy": 148, "rx": 36, "ry": 26, "lobes": 6, "irregularity": 0.25, "fill": "#e07a5f"},
            {"op": "organic_curve", "id": "garland", "points": [[40, 240], [110, 225], [190, 245], [260, 230]], "closed": False, "irregularity": 0.2, "stroke": "#3d405b", "stroke_width": 3, "fill": "none"},
            {"op": "painterly_stroke", "id": "brush_accent", "points": [[60, 60], [150, 50], [240, 65]], "base_width": 9, "cap_style": "pointed", "fill": "#81b29a"},
        ],
    }
    res = run_recipe(recipe)
    scene = res.scene
    assert scene.find_node("crisp_frame") is not None
    assert scene.find_node("plate_base") is not None
    assert scene.find_node("sauce_blob") is not None
    assert scene.find_node("garland") is not None
    assert scene.find_node("brush_accent") is not None
    svg = export_svg(scene)
    assert "<rect " in svg and "<path " in svg
