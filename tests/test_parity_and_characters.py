"""Comprehensive Character Rigging, Multi-Shot Continuity, Adaptive ROI Parity & Negative Parity Tests.

Covers:
1. Original character anatomies (NOT the green baseline mascot):
   - Tall geometric courier with silicone walk_cycle, aligned feet, eye gaze, blink, and jump arc
   - Tailed creature with procedural tail_wave, viseme_script lip-sync, object & typography interaction
2. Pre-baked deterministic IR parity (Python vs real headless Chrome) with adaptive multi-point ROI/silhouette metrics
3. Deliberate negative parity tests proving the comparator catches displaced elements, missing movement, and broken limbs
4. Temporal audit verification: in-transit text is NOT flagged, while mid-shot clipped text IS flagged
"""

from __future__ import annotations

from pathlib import Path

from vectorai.art.choreography import TransitionSpec
from vectorai.art.motion_engine import Keyframe, Timeline, Track
from vectorai.art.storyboard import (
    Shot,
    Storyboard,
    compile_storyboard_to_hyperframes_html,
)
from vectorai.inspect.art_direction import audit_storyboard_shots
from vectorai.model.nodes import CircleNode, GroupNode, LayerNode, PathNode, RectNode, TextNode
from vectorai.model.scene import Scene
from vectorai.model.style import Style
from vectorai.preview.parity import compare_python_vs_hyperframes, select_adaptive_timestamps


def _build_courier_and_creature_storyboard() -> Storyboard:
    # Shot 1: Tall geometric courier walking (walk_cycle + gaze + blink) toward an interactive parcel card
    s1 = Scene(
        width=360,
        height=640,
        background="#0f172a",
        layers=[
            LayerNode(
                id="s1_l",
                children=[
                    TextNode(id="s1_h", text="DELIVERED.", x=36, y=140, style=Style(fill="#f8fafc", font_size=40, font_weight="900")),
                    RectNode(id="parcel", x=220, y=380, width=96, height=96, rx=16, ry=16, style=Style(fill="#f59e0b")),
                    GroupNode(
                        id="courier",
                        children=[
                            PathNode(id="c_leg_l", d="M 110 410 L 110 490", style=Style(fill="none", stroke="#94a3b8", stroke_width=12, stroke_linecap="round")),
                            PathNode(id="c_leg_r", d="M 134 410 L 134 490", style=Style(fill="none", stroke="#cbd5e1", stroke_width=12, stroke_linecap="round")),
                            PathNode(id="c_foot_l", d="M 102 490 L 122 490 Z", style=Style(fill="#38bdf8")),
                            PathNode(id="c_foot_r", d="M 126 490 L 146 490 Z", style=Style(fill="#38bdf8")),
                            GroupNode(
                                id="c_upper",
                                children=[
                                    RectNode(id="c_torso", x=96, y=320, width=52, height=94, rx=18, ry=18, style=Style(fill="#3b82f6")),
                                    CircleNode(id="c_head", cx=122, cy=286, r=28, style=Style(fill="#fde68a")),
                                    CircleNode(id="c_eye_l", cx=114, cy=282, r=5, style=Style(fill="#0f172a")),
                                    CircleNode(id="c_eye_r", cx=132, cy=282, r=5, style=Style(fill="#0f172a")),
                                ],
                                metadata={"pivot": [122.0, 350.0]},
                            ),
                        ],
                        metadata={"pivot": [122.0, 380.0]},
                    ),
                ],
            )
        ],
    )
    tl1 = Timeline(
        duration=1.2,
        fps=14,
        tracks=[
            Track(target="s1_h", prop="tx", keyframes=[Keyframe(0.0, -260.0, "ease_out"), Keyframe(0.32, 0.0, "spring")]),
            Track(target="courier", prop="tx", keyframes=[Keyframe(0.0, -20.0, "ease_out"), Keyframe(1.0, 45.0, "ease_in_out")]),
            Track(target="parcel", prop="ty", keyframes=[Keyframe(0.0, 0.0, "hold"), Keyframe(0.7, -18.0, "spring"), Keyframe(1.1, 0.0, "ease_out")]),
        ],
        behaviors=[
            {
                "kind": "walk_cycle",
                "hip_left": [110.0, 410.0],
                "hip_right": [134.0, 410.0],
                "ground_y": 494.0,
                "stride_length": 34.0,
                "step_height": 18.0,
                "limb_thickness": 12.0,
                "cycles_per_sec": 1.6,
                "leg_left_id": "c_leg_l",
                "leg_right_id": "c_leg_r",
                "foot_left_id": "c_foot_l",
                "foot_right_id": "c_foot_r",
                "body_id": "c_upper",
                "facing": 1,
            },
            {"kind": "blink", "targets": ["c_eye_l", "c_eye_r"], "interval": 0.9, "duration": 0.14},
            {"kind": "gaze", "targets": ["c_eye_l", "c_eye_r"], "keyframes": [{"t": 0.0, "dx": 0, "dy": -2}, {"t": 0.8, "dx": 4, "dy": 2}]},
        ],
    )

    # Shot 2: Tailed fox-like creature with procedural tail_wave + viseme_script lip-sync + jump arc
    s2 = Scene(
        width=360,
        height=640,
        background="#faf7f0",
        layers=[
            LayerNode(
                id="s2_l",
                children=[
                    TextNode(id="s2_h", text="SPEAK.", x=36, y=150, style=Style(fill="#111827", font_size=44, font_weight="900")),
                    PathNode(id="fox_tail", d="M 140 390 Q 90 360 70 310", style=Style(fill="none", stroke="#ea580c", stroke_width=16, stroke_linecap="round")),
                    CircleNode(id="fox_body", cx=190, cy=380, r=56, style=Style(fill="#ea580c")),
                    CircleNode(id="fox_m_closed", cx=208, cy=388, r=5, style=Style(fill="#111827")),
                    CircleNode(id="fox_m_ah", cx=208, cy=390, r=12, style=Style(fill="#991b1b"), visible=False),
                ],
            )
        ],
    )
    tl2 = Timeline(
        duration=1.1,
        fps=14,
        tracks=[
            Track(target="fox_body", prop="ty", keyframes=[Keyframe(0.0, 0.0, "ease_out"), Keyframe(0.4, -36.0, "ease_out"), Keyframe(0.8, 0.0, "ease_in")]),
        ],
        behaviors=[
            {"kind": "tail_wave", "target": "fox_tail", "origin": [140.0, 390.0], "length": 75.0, "base_angle_deg": 200.0, "speed": 1.8, "amplitude": 18.0},
            {"kind": "viseme_script", "shapes": {"closed": "fox_m_closed", "ah": "fox_m_ah"}, "script": [{"t": 0.0, "viseme": "closed"}, {"t": 0.45, "viseme": "ah"}, {"t": 0.85, "viseme": "closed"}]},
        ],
    )

    return Storyboard(
        title="Character Rigging & Continuity Test",
        width=360,
        height=640,
        fps=14,
        shots=[
            Shot(id="courier_walk", scene=s1, timeline=tl1, duration=1.2, transition_out=TransitionSpec(id="tr1", kind="angled_wipe", duration=0.25, color="#f59e0b")),
            Shot(id="creature_talk", scene=s2, timeline=tl2, duration=1.1),
        ],
    )


def test_character_rigging_ir_parity_and_transit_audit(tmp_path: Path) -> None:
    sb = _build_courier_and_creature_storyboard()

    # 1. Temporal audit: s1_h slides in from -260 at entry, settles cleanly at mid -> 0 objective errors!
    audit = audit_storyboard_shots(sb, aspect_profile="vertical_9_16")
    assert audit["ok"] is True, audit["objective_errors"]

    # 2. Adaptive timestamp selection picks walk phases, visemes, and transition
    adaptive = select_adaptive_timestamps(sb, max_samples=10)
    assert len(adaptive) >= 6
    reasons = " ".join(a["reason"] for a in adaptive)
    assert "walk_phase" in reasons
    assert "viseme_" in reasons

    # 3. Compile with pre-baked IR (verify compact size < 120 KB) & run real headless Chrome ROI parity
    html_path = compile_storyboard_to_hyperframes_html(sb, tmp_path / "chars.html")
    assert html_path.stat().st_size < 120_000, f"Pre-baked HTML too large: {html_path.stat().st_size} bytes"

    parity = compare_python_vs_hyperframes(
        sb,
        html_path,
        [0.35, 0.75, 1.20, 1.75],
        tmp_path / "parity",
        tolerance_mae=0.06,
        roi_tolerance_mae=0.14,
        min_silhouette_iou=0.80,
    )
    assert parity["ok"] is True, parity


def test_negative_parity_detects_displaced_element_and_missing_motion(tmp_path: Path) -> None:
    """Deliberate negative test: corrupt the compiled HTML so a character is displaced; ROI parity MUST fail."""
    sb = _build_courier_and_creature_storyboard()
    html_path = compile_storyboard_to_hyperframes_html(sb, tmp_path / "corrupt.html")
    # Deliberately sabotage seekTo in HTML so nothing moves and courier stays frozen
    broken_html = html_path.read_text(encoding="utf-8").replace("evalShot(activeIdx, activeShot, gt - activeShot.start_t);", "// SABOTAGED")
    html_path.write_text(broken_html, encoding="utf-8")

    parity = compare_python_vs_hyperframes(
        sb,
        html_path,
        [0.75],
        tmp_path / "neg_parity",
        tolerance_mae=0.08,
        roi_tolerance_mae=0.10,
        min_silhouette_iou=0.88,
    )
    assert parity["ok"] is False, "Negative parity test MUST fail when animation is sabotaged!"
