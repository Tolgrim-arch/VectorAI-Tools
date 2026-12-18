"""Tests for boolean and offset geometry operations."""

import pytest

from vectorai.model.nodes import PathNode
from vectorai.recipe.runner import run_recipe

shapely = pytest.importorskip("shapely")


def test_boolean_difference_creates_hole_with_evenodd():
    recipe = {
        "schema_version": 1,
        "canvas": {"width": 200, "height": 200},
        "ops": [
            {"op": "circle", "id": "outer", "cx": 100, "cy": 100, "r": 70, "fill": "#38bdf8"},
            {"op": "circle", "id": "inner", "cx": 100, "cy": 100, "r": 30, "fill": "#000000"},
            {
                "op": "boolean",
                "mode": "difference",
                "targets": ["outer", "inner"],
                "id": "donut",
            },
        ],
    }
    res = run_recipe(recipe)
    assert res.warnings == []
    assert res.scene.find_node("outer") is None
    assert res.scene.find_node("inner") is None

    donut = res.scene.find_node("donut")
    assert isinstance(donut, PathNode)
    assert donut.style.fill == "#38bdf8"
    assert donut.style.fill_rule == "evenodd"
    assert donut.d.count("M ") == 2  # outer ring + inner hole


def test_boolean_union_and_offset():
    recipe = {
        "schema_version": 1,
        "canvas": {"width": 200, "height": 200},
        "ops": [
            {"op": "rect", "id": "a", "x": 40, "y": 60, "width": 60, "height": 80, "fill": "#22c55e"},
            {"op": "rect", "id": "b", "x": 80, "y": 60, "width": 60, "height": 80, "fill": "#22c55e"},
            {"op": "boolean", "mode": "union", "targets": ["a", "b"], "id": "merged"},
            {"op": "offset", "target": "merged", "distance": 10, "id": "halo", "fill": "none", "stroke": "#ffffff", "stroke_width": 2},
        ],
    }
    res = run_recipe(recipe)
    merged = res.scene.find_node("merged")
    halo = res.scene.find_node("halo")
    assert merged is not None and halo is not None

    mb = merged.world_bbox()
    hb = halo.world_bbox()
    assert mb is not None and hb is not None
    assert mb.width == pytest.approx(100.0, abs=0.5)
    assert hb.width == pytest.approx(120.0, abs=0.5)
    assert hb.height == pytest.approx(100.0, abs=0.5)
