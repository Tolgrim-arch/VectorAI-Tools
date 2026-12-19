"""Tests for layer coherence auditor, anatomical Z-order enforcement, and skill discovery."""

from __future__ import annotations

from vectorai.diagnostics.layer_coherence import (
    audit_layer_coherence,
    enforce_anatomical_z_order,
)
from vectorai.recipe.runner import run_recipe
from vectorai.skills.registry import discover_skills


def test_detects_z_order_inversion_and_enforces_fix() -> None:
    # Bad order: sweater painted before hair_back (so hair_back covers sweater!)
    bad_recipe = {
        "schema_version": 1,
        "canvas": {"width": 200, "height": 200},
        "ops": [
            {"op": "rect", "id": "sweater", "x": 60, "y": 100, "width": 80, "height": 70, "fill": "#4b3869"},
            {"op": "rect", "id": "hair_back", "x": 50, "y": 50, "width": 100, "height": 90, "fill": "#a56eff"},
            {"op": "rect", "id": "head", "x": 70, "y": 40, "width": 60, "height": 65, "fill": "#ffd0c2"},
        ],
    }
    scene = run_recipe(bad_recipe).scene
    report = audit_layer_coherence(scene)
    assert report["ok"] is False
    assert any(v["in_front_id"] == "hair_back" and v["behind_id"] == "sweater" for v in report["z_order_violations"])

    # Auto-fix via enforce_anatomical_z_order
    enforce_anatomical_z_order(scene.layers[0])
    fixed_report = audit_layer_coherence(scene)
    assert fixed_report["ok"] is True


def test_detects_disconnected_parts_and_mouth_tongue_containment() -> None:
    recipe = {
        "schema_version": 1,
        "canvas": {"width": 200, "height": 200},
        "ops": [
            {"op": "rect", "id": "head", "x": 70, "y": 20, "width": 60, "height": 60, "fill": "#ffd0c2"},
            {"op": "rect", "id": "neck", "x": 85, "y": 110, "width": 30, "height": 20, "fill": "#4b3869"},
            {"op": "mouth_rig", "id": "mouth", "cx": 100, "cy": 60, "width": 20, "height": 10, "viseme": "open_e", "show_tongue": True},
        ],
    }
    scene = run_recipe(recipe).scene
    report = audit_layer_coherence(scene, connections=[("head", "neck")])
    # Tongue is now cleanly contained inside mouth_shape (0 containment violations)
    assert report["containment_violations"] == []
    # Head and neck have a 30px gap -> flagged as disconnected
    assert len(report["disconnections"]) == 1
    assert report["disconnections"][0]["code"] == "disconnected_parts"


def test_layer_coherence_skill_discovered() -> None:
    names = {s.name for s in discover_skills()}
    assert "layer-coherence-and-clipping" in names
