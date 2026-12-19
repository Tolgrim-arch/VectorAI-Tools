"""Tests for cartoon, mascot, and motion-graphics character rigging capabilities."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from vectorai.art.character_rig import (
    VALID_VISEMES,
    apply_squash_stretch,
    build_cartoon_eye_rig,
    build_expressive_brow,
    build_mouth_rig,
    build_rubber_hose_limb,
    export_character_variants,
    mouth_viseme_d,
)
from vectorai.recipe.runner import run_recipe, run_recipe_file
from vectorai.svg.exporter import export_svg


def test_rubber_hose_limb_has_anatomical_pivot_and_cap() -> None:
    limb = build_rubber_hose_limb("arm_l", [100, 150], [50, 110], bend=0.4, thickness=10, end_cap_radius=8)
    assert limb.id == "arm_l"
    assert limb.metadata["pivot"] == [100.0, 150.0]
    assert len(limb.children) == 2
    assert limb.children[0].id == "arm_l_path"
    assert limb.children[1].id == "arm_l_end"


def test_cartoon_eye_rig_gaze_and_blink() -> None:
    eye_open = build_cartoon_eye_rig("eye_l", 120, 100, 14, 16, gaze_x=0.6, gaze_y=-0.2, blink=0.0)
    eye_blink = build_cartoon_eye_rig("eye_l", 120, 100, 14, 16, gaze_x=0.0, blink=0.85)
    assert len(eye_open.children) == 2  # sclera + pupil group
    assert len(eye_blink.children) == 3  # sclera + pupil group + eyelid
    assert eye_blink.children[2].id == "eye_l_eyelid"
    assert eye_open.metadata["pivot"] == [120.0, 100.0]


@pytest.mark.parametrize("viseme", sorted(VALID_VISEMES))
def test_all_mouth_visemes_valid(viseme: str) -> None:
    d, is_open = mouth_viseme_d(150, 180, 28, 14, viseme=viseme)
    assert d.startswith("M ")
    rig = build_mouth_rig("mouth", 150, 180, 28, 14, viseme=viseme)
    assert rig.metadata["viseme"] == viseme
    if is_open and viseme in {"open_a", "open_e", "open_o"}:
        assert len(rig.children) == 2  # cavity + tongue


def test_expressive_brow_and_squash_stretch() -> None:
    brow = build_expressive_brow("brow_l", 130, 80, 24, arch=0.3, tilt_deg=-10)
    assert brow.metadata["pivot"] == [130.0, 80.0]

    recipe = {
        "schema_version": 1,
        "canvas": {"width": 200, "height": 200},
        "ops": [{"op": "rect", "id": "body", "x": 60, "y": 60, "width": 80, "height": 100, "fill": "#f4d35e"}],
    }
    scene = run_recipe(recipe).scene
    info = apply_squash_stretch(scene, "body", amount=0.25, axis="vertical", pivot="bottom")
    # Volume preservation: sx * sy == 1.0
    assert abs(info["sx"] * info["sy"] - 1.0) < 1e-3
    assert info["pivot"] == [100.0, 160.0]


def test_export_character_variants_lip_sync_and_expressions(tmp_path: Path) -> None:
    base_recipe = {
        "schema_version": 1,
        "canvas": {"width": 240, "height": 240},
        "ops": [
            {"op": "circle", "id": "head", "cx": 120, "cy": 120, "r": 60, "fill": "#fde68a"},
            {"op": "cartoon_eye_rig", "id": "eye_l", "cx": 100, "cy": 110, "rx": 10, "ry": 12},
            {"op": "cartoon_eye_rig", "id": "eye_r", "cx": 140, "cy": 110, "rx": 10, "ry": 12},
            {"op": "mouth_rig", "id": "mouth", "cx": 120, "cy": 145, "width": 24, "height": 12, "viseme": "neutral"},
        ],
    }
    variants = {
        "viseme_a": [{"op": "mouth_rig", "id": "mouth", "cx": 120, "cy": 145, "width": 26, "height": 16, "viseme": "open_a", "replace": True}],
        "viseme_o": [{"op": "mouth_rig", "id": "mouth", "cx": 120, "cy": 145, "width": 22, "height": 14, "viseme": "open_o", "replace": True}],
        "squashed_smile": [
            {"op": "mouth_rig", "id": "mouth", "cx": 120, "cy": 145, "width": 28, "height": 12, "viseme": "smile", "replace": True},
            {"op": "squash_stretch", "target": "head", "amount": -0.15, "axis": "vertical", "pivot": "bottom"},
        ],
    }
    out = export_character_variants(base_recipe, variants, output_dir=tmp_path)
    assert out["variant_count"] == 3
    assert (tmp_path / "viseme_a.svg").exists()
    assert (tmp_path / "viseme_o.svg").exists()
    assert (tmp_path / "squashed_smile.svg").exists()
    manifest = json.loads((tmp_path / "variants_manifest.json").read_text(encoding="utf-8"))
    assert "eye_l" in manifest["viseme_a"]["pivots"]
    assert "mouth" in manifest["viseme_a"]["pivots"]


@pytest.mark.parametrize(
    "example_name",
    [
        "rubber_hose_teacup_mascot.json",
        "editorial_owl_scholar.json",
        "cozy_lantern_spirit.json",
    ],
)
def test_diverse_character_examples_render_cleanly(example_name: str) -> None:
    example_path = Path("examples/characters") / example_name
    assert example_path.exists()
    res = run_recipe_file(example_path)
    svg = export_svg(res.scene)
    assert "<svg " in svg and "</svg>" in svg
    # Ensure semantic groups and pivots are preserved
    pivoted = [n.id for n in res.scene.iter_nodes() if "pivot" in n.metadata]
    assert len(pivoted) >= 3
