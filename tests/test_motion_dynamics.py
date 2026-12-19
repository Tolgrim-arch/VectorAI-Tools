"""Tests for cinematic 2D motion dynamics (springs, anticipation/overshoot, arcs, smears, dust, blink, follow-through)."""

from __future__ import annotations

from vectorai.art.motion_dynamics import (
    anticipation_overshoot_ease,
    build_impact_dust_ops,
    build_smear_arc_d,
    deterministic_blink,
    idle_breathe,
    motion_arc_point,
    secondary_follow_through,
    spring_eval,
    step_hold_time,
)
from vectorai.skills.registry import discover_skills


def test_spring_and_anticipation_overshoot_curves() -> None:
    assert spring_eval(0.0) == 0.0
    # Underdamped spring overshoots 1.0 before settling near 1.0
    vals = [spring_eval(i * 0.05, stiffness=200.0, damping=10.0) for i in range(1, 25)]
    assert max(vals) > 1.02
    assert abs(spring_eval(3.0, stiffness=200.0, damping=10.0) - 1.0) < 0.02

    # Anticipation dips negative, overshoot exceeds 1.0, endpoints exact
    assert anticipation_overshoot_ease(0.0) == 0.0
    assert anticipation_overshoot_ease(0.11) < 0.0
    assert anticipation_overshoot_ease(0.78) > 1.0
    assert anticipation_overshoot_ease(1.0) == 1.0


def test_arcs_step_hold_and_secondary_follow_through() -> None:
    mid = motion_arc_point((0, 100), (100, 100), 0.5, arc_height=-40.0)
    assert mid[0] == 50.0 and mid[1] < 90.0

    # Quantized 'on twos' (12 fps)
    assert step_hold_time(0.01, hold_fps=12.0) == step_hold_time(0.06, hold_fps=12.0)
    assert step_hold_time(0.10, hold_fps=12.0) > step_hold_time(0.01, hold_fps=12.0)

    # Secondary trails primary with lag and damping
    val = secondary_follow_through(lambda t: t * 10.0, 0.5, lag=0.1, damping=0.8)
    assert abs(val - 3.2) < 1e-6


def test_blink_breathe_smear_dust_and_skill_discovery() -> None:
    # Deterministic blink produces rest_lid outside window and closes inside window
    assert deterministic_blink(0.2, interval=2.8, duration=0.14, rest_lid=0.1) == 0.1
    assert deterministic_blink(2.8 - 0.14 * 1.7, interval=2.8, duration=0.14, rest_lid=0.1) > 0.5

    br = idle_breathe(0.5)
    assert abs(br["sx"] * br["sy"] - 1.0) < 1e-3

    smear = build_smear_arc_d((100, 100), 60, -40, 20, thickness=16)
    assert smear.startswith("M ") and smear.endswith("Z")

    dust = build_impact_dust_ops("step1", (160, 250), 0.4, puff_count=4)
    assert len(dust) == 4 and all(op["op"] == "circle" for op in dust)

    names = {s.name for s in discover_skills()}
    assert "cinematic-motion-polish" in names
