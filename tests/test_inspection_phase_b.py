"""Phase B tests: multi-frame per-shot audit, intentional exceptions, and real headless Chrome parity."""

from __future__ import annotations

from pathlib import Path

from vectorai.art.choreography import TransitionSpec
from vectorai.art.motion_engine import Keyframe, Timeline, Track
from vectorai.art.storyboard import Shot, Storyboard, compile_storyboard_to_hyperframes_html
from vectorai.inspect.art_direction import audit_art_direction, audit_storyboard_shots
from vectorai.model.nodes import CircleNode, LayerNode, RectNode, TextNode
from vectorai.model.scene import Scene
from vectorai.model.style import Style
from vectorai.preview.parity import compare_python_vs_hyperframes


def test_intentional_exceptions_suppress_heuristic_warnings_not_objective_errors() -> None:
    scene = Scene(
        width=540,
        height=960,
        background="#111827",
        layers=[
            LayerNode(
                id="main",
                children=[
                    TextNode(id="t1", text="CENTER", x=270, y=200, style=Style(fill="#ffffff", font_size=32, text_anchor="middle")),
                    RectNode(id="r1", x=220, y=300, width=100, height=100, style=Style(fill="#38bdf8")),
                    CircleNode(id="c1", cx=270, cy=500, r=45, style=Style(fill="#f43f5e")),
                    TextNode(id="t2", text="SUBTITLE", x=270, y=640, style=Style(fill="#ffffff", font_size=26, text_anchor="middle")),
                ],
            )
        ],
    )
    rep = audit_art_direction(scene, intentional_exceptions=["powerpoint_centered_stack", "flat_type_hierarchy"])
    assert rep["ok"] is True
    assert "powerpoint_centered_stack" in rep["suppressed_exceptions"]
    assert "flat_type_hierarchy" in rep["suppressed_exceptions"]
    assert len(rep["heuristic_warnings"]) == 0


def test_multi_frame_per_shot_audit_and_real_chrome_parity(tmp_path: Path) -> None:
    s1 = Scene(
        width=360,
        height=640,
        background="#111827",
        layers=[
            LayerNode(
                id="l1",
                children=[
                    RectNode(id="box1", x=40, y=180, width=280, height=180, rx=24, ry=24, style=Style(fill="#58cc02")),
                ],
            )
        ],
    )
    tl1 = Timeline(duration=1.0, fps=12, tracks=[Track(target="box1", prop="ty", keyframes=[Keyframe(0.0, 40.0, "ease_out"), Keyframe(0.5, 0.0, "spring")])])

    s2 = Scene(
        width=360,
        height=640,
        background="#faf7f0",
        layers=[
            LayerNode(
                id="l2",
                children=[
                    CircleNode(id="orb2", cx=180, cy=320, r=90, style=Style(fill="#ff4b4b")),
                ],
            )
        ],
    )
    tl2 = Timeline(duration=1.2, fps=12, tracks=[Track(target="orb2", prop="scale_x", keyframes=[Keyframe(0.0, 0.5, "ease_out"), Keyframe(0.6, 1.0, "spring")])])

    sb = Storyboard(
        width=360,
        height=640,
        fps=12,
        shots=[
            Shot(id="s1", scene=s1, timeline=tl1, duration=1.0, transition_out=TransitionSpec(id="w", kind="angled_wipe", duration=0.3, color="#ffc800")),
            Shot(id="s2", scene=s2, timeline=tl2, duration=1.2),
        ],
    )

    audit = audit_storyboard_shots(sb)
    assert audit["ok"] is True
    assert len(audit["shots"]) == 2
    assert len(audit["shots"][0]["samples"]) == 3  # entry, mid, exit
    assert audit["transition_checks"][0]["active_at_cut"] is True

    # Real headless Chrome vs Python visual parity verification!
    html = compile_storyboard_to_hyperframes_html(sb, tmp_path / "index.html")
    parity = compare_python_vs_hyperframes(sb, html, [0.5, 1.0, 1.7], tmp_path / "parity", tolerance_mae=0.06)
    assert parity["ok"] is True, parity
    for comp in parity["comparisons"]:
        assert comp["mae"] <= 0.06, comp
