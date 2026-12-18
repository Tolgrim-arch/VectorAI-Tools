"""Tests for spatial composition, alignment, distribution, symmetry, and array ops."""

import pytest

from vectorai.recipe.runner import run_recipe


def test_align_and_distribute():
    recipe = {
        "schema_version": 1,
        "canvas": {"width": 400, "height": 200},
        "ops": [
            {"op": "rect", "id": "a", "x": 10, "y": 10, "width": 40, "height": 40, "fill": "#38bdf8"},
            {"op": "rect", "id": "b", "x": 30, "y": 80, "width": 40, "height": 40, "fill": "#818cf8"},
            {"op": "rect", "id": "c", "x": 350, "y": 120, "width": 40, "height": 40, "fill": "#f43f5e"},
            {"op": "align", "targets": ["a", "b", "c"], "vertical": "center", "relative_to": "canvas"},
            {"op": "distribute", "targets": ["a", "b", "c"], "axis": "x", "mode": "space_between"},
        ],
    }
    res = run_recipe(recipe)
    assert res.warnings == []

    a = res.scene.find_node("a").world_bbox()
    b = res.scene.find_node("b").world_bbox()
    c = res.scene.find_node("c").world_bbox()
    assert a is not None and b is not None and c is not None

    # All vertically centered at y=100
    assert a.cy == pytest.approx(100.0)
    assert b.cy == pytest.approx(100.0)
    assert c.cy == pytest.approx(100.0)
    # Equal horizontal gaps between a..b and b..c
    gap1 = b.min_x - a.max_x
    gap2 = c.min_x - b.max_x
    assert gap1 == pytest.approx(gap2, abs=1e-4)


def test_fit_to_viewbox():
    recipe = {
        "schema_version": 1,
        "canvas": {"width": 200, "height": 200},
        "ops": [
            {"op": "rect", "id": "r", "x": 10, "y": 20, "width": 50, "height": 25, "fill": "#22c55e"},
            {"op": "fit_to_viewbox", "target": "all", "padding": 20},
        ],
    }
    res = run_recipe(recipe)
    bbox = res.scene.content_bbox()
    assert bbox is not None
    assert bbox.width == pytest.approx(160.0, abs=1e-3)
    assert bbox.height == pytest.approx(80.0, abs=1e-3)
    assert bbox.cx == pytest.approx(100.0, abs=1e-3)
    assert bbox.cy == pytest.approx(100.0, abs=1e-3)


def test_mirror_and_arrays():
    recipe = {
        "schema_version": 1,
        "canvas": {"width": 400, "height": 400},
        "ops": [
            {"op": "rect", "id": "wing", "x": 80, "y": 150, "width": 40, "height": 100, "fill": "#38bdf8"},
            {"op": "mirror", "target": "wing", "axis": "x", "origin": "canvas_center", "id": "wing_r"},
            {"op": "circle", "id": "dot", "cx": 40, "cy": 40, "r": 8, "fill": "#facc15"},
            {"op": "linear_array", "target": "dot", "count": 4, "step": [30, 0], "id_prefix": "dot_l_"},
            {"op": "rect", "id": "cell", "x": 10, "y": 300, "width": 10, "height": 10, "fill": "#ec4899"},
            {"op": "grid_array", "target": "cell", "rows": 2, "cols": 3, "spacing": [20, 20], "id_prefix": "g_"},
            {"op": "rect", "id": "spoke", "x": 195, "y": 80, "width": 10, "height": 30, "fill": "#f8fafc"},
            {"op": "radial_array", "target": "spoke", "count": 6, "center": [200, 200], "id_prefix": "sp_"},
        ],
    }
    res = run_recipe(recipe)
    assert res.warnings == []

    wing_r = res.scene.find_node("wing_r")
    assert wing_r is not None
    wb = wing_r.world_bbox()
    assert wb is not None
    assert wb.min_x == pytest.approx(280.0)
    assert wb.max_x == pytest.approx(320.0)

    # Linear array created dot_l_1..3
    for i in (1, 2, 3):
        assert res.scene.find_node(f"dot_l_{i}") is not None
    # Grid array created 2*3 - 1 = 5 clones
    assert res.scene.find_node("g_1_2") is not None
    # Radial array created sp_1..5
    for i in range(1, 6):
        assert res.scene.find_node(f"sp_{i}") is not None
