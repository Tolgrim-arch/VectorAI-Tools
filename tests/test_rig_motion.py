"""Tests for bones/FK, 2-bone IK, silicone-rod limbs, pointing arms, flexible tails, walk cycle, and skill."""

from __future__ import annotations

import math

from vectorai.art.rig_motion import (
    Bone,
    SkeletonRig,
    evaluate_walk_cycle,
    flexible_tail_d,
    silicone_limb_d,
    solve_two_bone_ik,
)
from vectorai.recipe.runner import run_recipe
from vectorai.skills.registry import discover_skills
from vectorai.svg.exporter import export_svg


def test_skeleton_rig_forward_kinematics() -> None:
    rig = SkeletonRig(
        bones=[
            Bone(id="upper", length=50.0, angle_deg=0.0, origin=(10.0, 20.0)),
            Bone(id="lower", length=40.0, angle_deg=90.0, parent_id="upper"),
        ]
    )
    solved = rig.solve_fk()
    assert solved["upper"]["end"] == (60.0, 20.0)
    assert solved["lower"]["start"] == (60.0, 20.0)
    assert solved["lower"]["end"] == (60.0, 60.0)
    assert solved["lower"]["world_angle_deg"] == 90.0


def test_two_bone_ik_preserves_lengths_and_bend_direction() -> None:
    ik_pos = solve_two_bone_ik((0, 0), (60, 0), 50, 50, bend_dir=1)
    ik_neg = solve_two_bone_ik((0, 0), (60, 0), 50, 50, bend_dir=-1)
    jx, jy = ik_pos["joint"]
    ex, ey = ik_pos["effector"]
    assert abs(math.hypot(jx, jy) - 50.0) < 0.05
    assert abs(math.hypot(ex - jx, ey - jy) - 50.0) < 0.05
    assert jy > 0 and ik_neg["joint"][1] < 0


def test_silicone_limb_and_flexible_tail_determinism() -> None:
    d, info = silicone_limb_d((100, 100), (160, 160), rest_length=110, bend_dir=-1, roundness=0.9)
    assert d.startswith("M ") and "C " in d
    assert "end_tangent_deg" in info

    t0 = flexible_tail_d((100, 100), length=80, time_sec=0.0)
    t1 = flexible_tail_d((100, 100), length=80, time_sec=0.25)
    t0_b = flexible_tail_d((100, 100), length=80, time_sec=0.0)
    assert t0 == t0_b and t0 != t1


def test_walk_cycle_stance_flat_and_swing_lifted() -> None:
    stance = evaluate_walk_cycle(0.25, hip_y=170, ground_y=250, stride_length=60, step_height=24)
    swing = evaluate_walk_cycle(0.75, hip_y=170, ground_y=250, stride_length=60, step_height=24)

    assert stance["front_leg"]["in_stance"] is True
    assert abs(stance["front_leg"]["foot"][1] - 250.0) < 0.5
    assert stance["front_leg"]["foot_angle_deg"] == 0.0

    assert swing["front_leg"]["in_stance"] is False
    assert swing["front_leg"]["foot"][1] < 235.0  # lifted off the ground in swing arc

    # With thick round-capped limbs, ankle is lifted by limb_thickness/2 and foot_d is generated
    thick = evaluate_walk_cycle(0.25, hip_y=170, ground_y=250, limb_thickness=34.0)
    assert abs(thick["front_leg"]["ankle"][1] - (250.0 - 17.0)) < 0.5
    assert "foot_d" in thick["front_leg"] and "Q " in thick["front_leg"]["foot_d"]


def test_recipe_ops_and_skill_discovery() -> None:
    recipe = {
        "schema_version": 1,
        "canvas": {"width": 300, "height": 300},
        "ops": [
            {"op": "silicone_limb", "id": "leg_l", "root": [120, 160], "target": [150, 240], "rest_length": 95, "bend_dir": -1, "stroke": "#ffa000"},
            {"op": "pointing_arm", "id": "arm_chalkboard", "shoulder": [110, 140], "target": [240, 95], "arm_length": 155, "sleeve_color": "#3b82f6"},
            {"op": "flexible_tail", "id": "tail", "base": [95, 190], "length": 70, "time_sec": 0.3, "stroke": "#1e293b"},
        ],
    }
    scene = run_recipe(recipe).scene
    assert scene.find_node("leg_l") is not None
    assert scene.find_node("arm_chalkboard_index_finger") is not None
    assert scene.find_node("tail") is not None
    svg = export_svg(scene)
    assert "<svg " in svg

    names = {s.name for s in discover_skills()}
    assert "limb-rigging-and-natural-motion" in names
