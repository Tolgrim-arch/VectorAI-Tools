"""Tests for rounded_polygon_d and soften_corners recipe operation."""

from __future__ import annotations

from vectorai.geometry.soft_corners import rounded_polygon_d
from vectorai.recipe.runner import run_recipe


def test_rounded_polygon_d_eliminates_sharp_tips() -> None:
    tri = [[10, 50], [30, 10], [50, 50]]
    d = rounded_polygon_d(tri, radius=5.0, closed=True)
    assert "Q " in d and d.endswith("Z")


def test_soften_corners_recipe_op() -> None:
    recipe = {
        "schema_version": 1,
        "canvas": {"width": 120, "height": 120},
        "ops": [
            {"op": "polygon", "id": "foot", "points": [[20, 80], [50, 60], [80, 80]], "fill": "#2b2b2b"},
            {"op": "soften_corners", "target": "foot", "radius": 4.5, "replace": True},
        ],
    }
    scene = run_recipe(recipe).scene
    node = scene.find_node("foot")
    assert node is not None and "Q " in node.d
