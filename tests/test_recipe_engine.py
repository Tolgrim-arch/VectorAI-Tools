"""Tests for the reproducible recipe engine, extends chaining, incremental edits, and linting."""

import json
from pathlib import Path

import pytest

from vectorai.model.nodes import CircleNode
from vectorai.recipe.runner import run_recipe, run_recipe_file


def test_recipe_creation_and_incremental_edits():
    recipe = {
        "schema_version": 1,
        "canvas": {"width": 400, "height": 400, "background": "$bg"},
        "palette": {"bg": "#000000", "fg": "#22c55e"},
        "ops": [
            {"op": "layer", "id": "base"},
            {"op": "circle", "id": "dot", "layer": "base", "cx": 100, "cy": 100, "r": 25, "fill": "$fg"},
            {"op": "update", "target": "dot", "set": {"r": 40, "cx": 150}},
            {"op": "restyle", "target": "dot", "stroke": "#ffffff", "stroke_width": 4},
            {"op": "transform", "target": "dot", "translate": [20, 10]},
            {"op": "clone", "target": "dot", "id": "dot_copy", "transform": {"translate": [80, 0]}},
            {"op": "reorder", "target": "dot", "position": "front"},
        ],
    }
    res = run_recipe(recipe)
    assert res.ops_executed == 7
    assert res.warnings == []

    dot = res.scene.find_node("dot")
    assert isinstance(dot, CircleNode)
    assert dot.r == 40.0
    assert dot.cx == 150.0
    assert dot.style.stroke == "#ffffff"
    assert res.scene.find_node("dot_copy") is not None

    layer = res.scene.get_layer("base")
    assert layer is not None
    assert [c.id for c in layer.children] == ["dot_copy", "dot"]


def test_recipe_extends_chain(tmp_path: Path):
    base_file = tmp_path / "base.recipe.json"
    patch_file = tmp_path / "patch.recipe.json"

    base_file.write_text(
        json.dumps(
            {
                "schema_version": 1,
                "canvas": {"width": 300, "height": 300},
                "palette": {"accent": "#38bdf8"},
                "ops": [{"op": "rect", "id": "box", "x": 10, "y": 10, "width": 80, "height": 80, "fill": "$accent"}],
            }
        ),
        encoding="utf-8",
    )
    patch_file.write_text(
        json.dumps(
            {
                "schema_version": 1,
                "extends": "base.recipe.json",
                "palette": {"accent": "#f43f5e"},
                "ops": [{"op": "remove", "target": "box"}, {"op": "star", "id": "s1", "cx": 150, "cy": 150, "outer_r": 60, "inner_r": 25, "fill": "$accent"}],
            }
        ),
        encoding="utf-8",
    )

    res = run_recipe_file(patch_file)
    assert res.scene.find_node("box") is None
    assert res.scene.find_node("s1") is not None
    assert res.scene.palette["accent"] == "#f43f5e"
    assert len(res.extends_chain) == 1


def test_fuzzy_field_linting_and_unknown_op():
    res = run_recipe(
        {
            "schema_version": 1,
            "palete": {},
            "ops": [
                {"op": "rect", "x": 0, "y": 0, "width": 10, "height": 10, "fil": "#fff"},
            ],
        }
    )
    assert any("palete" in w and "palette" in w for w in res.warnings)
    assert any("fil" in w and "fill" in w for w in res.warnings)

    with pytest.raises(ValueError, match="did you mean 'circle'"):
        run_recipe({"schema_version": 1, "ops": [{"op": "circl", "cx": 1, "cy": 1, "r": 2}]})


def test_example_recipes_run_cleanly():
    repo_root = Path(__file__).resolve().parent.parent
    base = run_recipe_file(repo_root / "examples" / "geometric_emblem.recipe.json")
    patch = run_recipe_file(repo_root / "examples" / "geometric_emblem_patch.recipe.json")
    assert base.warnings == []
    assert patch.warnings == []
    assert base.scene.content_hash() != patch.scene.content_hash()
    assert patch.scene.find_node("orbit_arc") is not None
