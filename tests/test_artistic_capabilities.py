"""Comprehensive tests for artistic vector craft capabilities."""

from xml.etree import ElementTree as ET

import pytest

from vectorai.art.textures import VALID_MATERIALS
from vectorai.recipe.runner import run_recipe
from vectorai.svg.exporter import export_svg


def test_silhouettes_skeleton_and_brush_pressure():
    recipe = {
        "schema_version": 1,
        "canvas": {"width": 512, "height": 512},
        "ops": [
            {
                "op": "skeleton_volume",
                "id": "limb",
                "spine": [[100, 120, 22], [170, 160, 16], [250, 140, 10]],
                "fill": "#f5d0a9",
            },
            {
                "op": "expressive_silhouette",
                "id": "asym_shape",
                "points": [[300, 100], [420, 100], [420, 220], [300, 220]],
                "asymmetry": 0.18,
                "seed": 11,
                "fill": "#6366f1",
            },
            {
                "op": "spline",
                "id": "guide_curve",
                "points": [[60, 340], [180, 260], [320, 380], [440, 300]],
                "fill": "none",
                "stroke": "none",
            },
            {
                "op": "brush_stroke",
                "id": "ink_brush",
                "target": "guide_curve",
                "profile": "calligraphic",
                "min_width": 1.5,
                "max_width": 12.0,
                "nib_angle": 40,
                "cap": "pointed",
                "keep_source": False,
                "fill": "#0f172a",
            },
        ],
    }
    res = run_recipe(recipe)
    assert res.warnings == []
    assert res.scene.find_node("limb") is not None
    assert res.scene.find_node("asym_shape") is not None
    assert res.scene.find_node("ink_brush") is not None
    assert res.scene.find_node("guide_curve") is None


def test_directional_lighting_shading_shadows_ao_and_specular():
    recipe = {
        "schema_version": 1,
        "canvas": {"width": 400, "height": 400},
        "ops": [
            {"op": "circle", "id": "sphere", "cx": 200, "cy": 180, "r": 70, "fill": "#38bdf8"},
            {"op": "contact_shadow", "id": "c_sh", "target": "sphere", "ground_y": 255},
            {"op": "cast_shadow", "id": "cast_sh", "target": "sphere", "light_angle": -135, "ground_y": 255},
            {"op": "cel_shade", "id": "cel", "target": "sphere", "light_angle": -135, "bands": 3},
            {"op": "rim_light", "id": "rim", "target": "sphere", "light_angle": -135, "thickness": 6},
            {"op": "ambient_occlusion", "id": "ao", "target": "sphere", "radius": 8},
            {"op": "specular_highlight", "id": "spec", "target": "sphere", "light_angle": -135, "style_kind": "crescent"},
        ],
    }
    res = run_recipe(recipe)
    assert res.warnings == []
    svg = export_svg(res.scene)
    root = ET.fromstring(svg)
    # Strictly pure vector: zero embedded raster images
    assert root.find(".//{http://www.w3.org/2000/svg}image") is None
    for nid in ("c_sh", "cast_sh", "cel", "rim", "ao", "spec"):
        assert res.scene.find_node(nid) is not None


@pytest.mark.parametrize("material", sorted(VALID_MATERIALS))
def test_all_nine_composable_materials_are_pure_vector_and_toggleable(material: str):
    recipe = {
        "schema_version": 1,
        "canvas": {"width": 256, "height": 256},
        "ops": [
            {"op": "circle", "id": "orb", "cx": 128, "cy": 128, "r": 64, "fill": "#64748b"},
            {
                "op": "material_finish",
                "id": "mat_grp",
                "target": "orb",
                "material": material,
                "light_angle": -135,
                "intensity": 1.0,
                "detail": 1.0,
                "seed": 7,
            },
        ],
    }
    res1 = run_recipe(recipe)
    res2 = run_recipe(recipe)
    assert res1.warnings == []
    assert res1.scene.content_hash() == res2.scene.content_hash()
    svg = export_svg(res1.scene)
    assert "<image" not in svg


def test_hatching_stippling_patterns_3d_projection_foreshorten_and_variations():
    recipe = {
        "schema_version": 1,
        "canvas": {"width": 600, "height": 600},
        "ops": [
            {"op": "rect", "id": "box1", "x": 40, "y": 40, "width": 120, "height": 120, "fill": "#e2e8f0"},
            {"op": "hatching", "id": "h1", "target": "box1", "angle": 45, "spacing": 8, "cross": True},
            {"op": "stippling", "id": "st1", "target": "box1", "count": 40, "light_angle": -135, "shadow_bias": 0.6},
            {"op": "procedural_pattern", "id": "scales_pat", "kind": "scales", "scale": 16, "color": "#0284c7"},
            {"op": "project_3d", "id": "iso_box", "mode": "isometric", "solid": "box", "size": [90, 70, 90], "origin": [350, 150], "base_color": "#38bdf8"},
            {"op": "project_3d", "id": "conic_pyr", "mode": "conic", "solid": "pyramid", "size": [90, 110, 90], "origin": [480, 180], "yaw": 25, "pitch": 15, "base_color": "#f59e0b"},
            {"op": "project_3d", "id": "ortho_prism", "mode": "orthographic", "solid": "prism", "size": [70, 90, 70], "origin": [150, 350], "yaw": 15, "pitch": 20, "base_color": "#22c55e"},
            {"op": "rect", "id": "road", "x": 280, "y": 320, "width": 120, "height": 140, "fill": "#475569"},
            {"op": "foreshorten", "target": "road", "top_scale": 0.4, "bottom_scale": 1.3},
            {"op": "circle", "id": "pebble", "cx": 80, "cy": 520, "r": 18, "fill": "#94a3b8"},
            {"op": "procedural_variation", "target": "pebble", "count": 4, "spacing": [65, 0], "seed": 9},
        ],
    }
    res = run_recipe(recipe)
    assert res.warnings == []
    assert res.scene.find_node("iso_box") is not None
    assert res.scene.find_node("conic_pyr") is not None
    assert res.scene.find_node("ortho_prism") is not None
    assert res.scene.find_node("pebble_var_4") is not None
