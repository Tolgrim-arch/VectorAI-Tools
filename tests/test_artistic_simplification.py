"""Tests for artistic simplification, shape language, mass unification, proportion exaggeration, detail pruning, and hierarchy analysis."""

from __future__ import annotations

import pytest

from vectorai.art import (
    SHAPE_LANGUAGES,
    abstract_silhouette,
    analyze_shape_hierarchy,
    apply_shape_language,
    exaggerate_proportions,
    prune_irrelevant_details,
    unify_masses,
)
from vectorai.model.nodes import CircleNode, PathNode, RectNode
from vectorai.model.scene import Scene
from vectorai.model.style import Style
from vectorai.recipe.runner import run_recipe
from vectorai.skills import get_skill


def test_shape_languages_and_silhouette_abstraction() -> None:
    box_d = "M 40 40 L 160 40 L 160 160 L 40 160 Z"
    assert set(SHAPE_LANGUAGES) == {"round", "square", "triangular", "organic"}
    for lang in SHAPE_LANGUAGES:
        out_d = apply_shape_language(box_d, language=lang, strength=0.6)
        assert out_d.startswith("M ")
        assert len(out_d) > 10

    noisy_d = (
        "M 10 10 L 20 10.2 L 30 9.9 L 40 10.1 L 100 10 "
        "L 100 50 L 100.1 80 L 100 120 L 10 120 Z"
    )
    abstracted = abstract_silhouette(noisy_d, tolerance=2.5)
    assert len(abstracted) < len(noisy_d)


def test_unify_masses_exaggerate_proportions_and_prune_details() -> None:
    pytest.importorskip("shapely")
    scene = Scene(width=200, height=200)
    layer = scene.ensure_layer("main")
    layer.children.append(CircleNode(id="head", cx=100, cy=70, r=32, style=Style(fill="#c4533c")))
    layer.children.append(RectNode(id="torso", x=76, y=88, width=48, height=64, rx=14, style=Style(fill="#c4533c")))
    layer.children.append(CircleNode(id="micro_speck", cx=20, cy=20, r=1.0, style=Style(fill="#000000")))

    merged = unify_masses(scene, ["head", "torso"], "body_silhouette", remove_sources=True)
    assert isinstance(merged, PathNode)
    assert scene.find_node("body_silhouette") is not None
    assert scene.find_node("head") is None
    assert scene.find_node("torso") is None

    bb_before = scene.world_bbox("body_silhouette")
    assert bb_before is not None
    exaggerate_proportions(scene, "body_silhouette", scale_x=1.25, scale_y=1.1, pivot="bottom")
    bb_after = scene.world_bbox("body_silhouette")
    assert bb_after is not None
    assert bb_after.width > bb_before.width

    pruned = prune_irrelevant_details(scene, min_visual_ratio=0.001)
    assert pruned["pruned_count"] == 1
    assert scene.find_node("micro_speck") is None


def test_shape_hierarchy_detects_primitive_assembly_risk() -> None:
    # 7 raw circles/rects without any custom paths should flag primitive_assembly_risk
    scene = Scene(width=200, height=200)
    layer = scene.ensure_layer("main")
    layer.children.append(RectNode(id="body", x=60, y=70, width=80, height=90, style=Style(fill="#2563eb")))
    for i in range(6):
        layer.children.append(CircleNode(id=f"dot_{i}", cx=30 + i * 24, cy=40, r=6, style=Style(fill="#f59e0b")))

    report = analyze_shape_hierarchy(scene)
    assert report["total_drawables"] == 7
    assert report["primitive_assembly_risk"] is True
    assert report["counts"]["primary"] >= 1


def test_simplification_recipe_ops_and_skill_discovery() -> None:
    pytest.importorskip("shapely")
    recipe = {
        "schema_version": 1,
        "canvas": {"width": 200, "height": 200},
        "ops": [
            {"op": "layer", "id": "main"},
            {"op": "circle", "id": "c1", "cx": 90, "cy": 100, "r": 35, "style": {"fill": "#38bdf8"}},
            {"op": "circle", "id": "c2", "cx": 120, "cy": 100, "r": 35, "style": {"fill": "#38bdf8"}},
            {"op": "unify_masses", "id": "cloud", "targets": ["c1", "c2"], "remove_sources": True},
            {"op": "shape_language", "target": "cloud", "language": "organic", "strength": 0.4, "replace": True},
            {"op": "exaggerate_proportions", "target": "cloud", "scale_x": 1.15, "pivot": "center"},
            {"op": "circle", "id": "tiny", "cx": 10, "cy": 10, "r": 0.8, "style": {"fill": "#000"}},
            {"op": "prune_details", "min_visual_ratio": 0.001},
        ],
    }
    res = run_recipe(recipe)
    assert res.scene.find_node("cloud") is not None
    assert res.scene.find_node("tiny") is None

    skill = get_skill("artistic-simplification")
    assert len(skill.sections) == 7
    assert "simple profesional" in skill.body.lower()
