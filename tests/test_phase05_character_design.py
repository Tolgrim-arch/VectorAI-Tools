"""Phase 05 deterministic tests: CharacterIdentity, arbitrary hierarchies, poses, prop anchors, silhouettes, audit, and CLI discovery."""

from __future__ import annotations

import json
import subprocess
import sys

import pytest

import vectorai as va


def _sample_robot() -> va.CharacterModel:
    ident = va.CharacterIdentity(
        name="PipBot",
        archetype="commercial_robot_mascot",
        personality=["curious", "helpful"],
        shape_language="rounded_chassis_with_crisp_antenna",
        palette={"body": "#3d6b7d", "accent": "#f4a261", "visor": "#18222f"},
        invariant_parts=["torso", "head", "arm_r"],
    )
    model = va.CharacterModel(ident)
    model.add_part(
        "torso",
        va.RectNode(id="torso_mesh", x=206, y=240, width=100, height=110, rx=28, style=va.Style(fill="$body")),
        pivot=(256, 295),
        z_index=10,
    )
    model.add_part(
        "head",
        va.RectNode(id="head_mesh", x=212, y=156, width=88, height=74, rx=24, style=va.Style(fill="$body")),
        parent_id="torso",
        pivot=(256, 232),
        z_index=20,
    )
    model.add_part(
        "arm_r",
        va.PathNode(id="arm_r_mesh", d=va.axial_profile_d([(306, 268), (344, 294)], [12, 9]), style=va.Style(fill="$accent")),
        parent_id="torso",
        pivot=(306, 268),
        z_index=30,
    )
    model.add_anchor("hand_r", "arm_r", offset=(344, 294))
    return model


def test_character_model_hierarchy_poses_props_and_silhouette() -> None:
    model = _sample_robot()
    prop = va.CircleNode(id="parcel", cx=0, cy=0, r=18, style=va.Style(fill="#e76f51"))
    model.attach_prop(prop, "hand_r", layer_order="front")

    pose = va.CharacterPose(
        name="wave",
        part_rotations={"arm_r": -35.0, "head": 8.0},
        expression=va.EXPRESSION_PRESETS["joy"],
    )
    scene = model.to_scene(pose=pose)
    svg = scene.to_svg()
    assert "torso_mesh" in svg
    assert "parcel" in svg
    assert va.audit_lineless_coherence(scene)["ok"] is True

    sil = model.to_silhouette_scene(pose=pose, silhouette_color="#111111")
    sil_svg = sil.to_svg()
    assert "#111111" in sil_svg
    assert "#3d6b7d" not in sil_svg


def test_character_structural_audit_catches_cycles_missing_parents_and_invariants() -> None:
    ident = va.CharacterIdentity(name="Broken", invariant_parts=["core", "tail"])
    model = va.CharacterModel(ident)
    model.add_part("core", va.CircleNode(id="c", cx=0, cy=0, r=10), parent_id="ghost_parent")
    model.add_part("a", va.CircleNode(id="a", cx=0, cy=0, r=5), parent_id="b")
    model.add_part("b", va.CircleNode(id="b", cx=0, cy=0, r=5), parent_id="a")
    model.add_anchor("bad_anc", "nonexistent_part")

    audit = va.audit_character_structure(model, poses=[va.CharacterPose(name="p", part_rotations={"unknown": 10.0})])
    assert audit["ok"] is False
    codes = {e["code"] for e in audit["objective_errors"]}
    assert "missing_parent_part" in codes
    assert "cyclic_hierarchy" in codes
    assert "broken_anchor_reference" in codes
    assert "missing_invariant_part" in codes
    assert any(w["code"] == "pose_targets_unknown_part" for w in audit["heuristic_warnings"])


def test_attach_prop_unknown_anchor_raises_actionable_error() -> None:
    model = _sample_robot()
    with pytest.raises(ValueError, match="Available anchors"):
        model.attach_prop(va.CircleNode(id="x", cx=0, cy=0, r=5), "missing_anchor")


def test_cli_api_discovers_character_category() -> None:
    proc = subprocess.run(
        [sys.executable, "-m", "vectorai", "api", "--category", "character", "--json", "--compact"],
        capture_output=True,
        text=True,
        check=True,
    )
    payload = json.loads(proc.stdout)
    assert payload["ok"] is True
    symbols = {item["symbol"] for item in payload["categories"]["character"]}
    assert {"CharacterIdentity", "CharacterModel", "CharacterPose", "ExpressionSpec", "audit_character_structure"} <= symbols
