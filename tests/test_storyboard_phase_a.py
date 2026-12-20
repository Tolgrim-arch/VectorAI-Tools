"""Phase A unit & integration tests for multi-shot Storyboard, Shot, VisualIdentityProfile, and HyperFrames compiler."""

from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

from vectorai.art.choreography import TransitionSpec, macro_punch_in
from vectorai.art.motion_engine import Keyframe, Timeline, Track
from vectorai.art.particles import ParticleEmitter
from vectorai.art.storyboard import (
    HYPERFRAMES_PARITY_MATRIX,
    Shot,
    Storyboard,
    compile_storyboard_to_hyperframes_html,
    evaluate_storyboard_scene,
    render_storyboard_media,
)
from vectorai.color.profiles import VisualIdentityProfile
from vectorai.model.nodes import CircleNode, LayerNode, RectNode, TextNode
from vectorai.model.scene import Scene
from vectorai.model.style import Style


def _make_storyboard() -> Storyboard:
    s1 = Scene(
        width=360,
        height=640,
        background="#111827",
        layers=[
            LayerNode(
                id="l1",
                children=[
                    TextNode(id="h1", text="SHOT ONE", x=40, y=200, style=Style(fill="#faf7f0", font_size=48, font_weight="900")),
                    RectNode(id="card1", x=40, y=280, width=260, height=120, rx=20, ry=20, style=Style(fill="#58cc02")),
                ],
            )
        ],
    )
    tl1 = Timeline(duration=1.0, fps=12, tracks=macro_punch_in("card1", start=0.05, duration=0.35))

    s2 = Scene(
        width=360,
        height=640,
        background="#faf7f0",
        layers=[
            LayerNode(
                id="l2",
                children=[
                    TextNode(id="h2", text="SHOT TWO", x=40, y=220, style=Style(fill="#111827", font_size=48, font_weight="900")),
                    CircleNode(id="orb", cx=180, cy=400, r=60, style=Style(fill="#ff4b4b")),
                ],
            )
        ],
    )
    tl2 = Timeline(
        duration=1.2,
        fps=12,
        tracks=[Track(target="orb", prop="scale_x", keyframes=[Keyframe(0.0, 0.4, "ease_out"), Keyframe(0.5, 1.0, "spring")])],
        particle_emitters=[ParticleEmitter(id="pop", kind="pop_burst", origin=(180, 400), start_t=0.2, duration=0.6, count=8, radius=100)],
    )

    return Storyboard(
        title="Phase A Test Storyboard",
        width=360,
        height=640,
        fps=12,
        shots=[
            Shot(
                id="shot_1",
                scene=s1,
                timeline=tl1,
                duration=1.0,
                narrative_role="hook",
                archetype="asymmetric_editorial",
                transition_out=TransitionSpec(id="w1", kind="angled_wipe", duration=0.3, color="#ffc800", accent_color="#ff4b4b"),
            ),
            Shot(
                id="shot_2",
                scene=s2,
                timeline=tl2,
                duration=1.2,
                narrative_role="cta",
                archetype="rule_of_thirds_hero",
            ),
        ],
    )


def test_storyboard_roundtrip_and_shot_evaluation() -> None:
    sb = _make_storyboard()
    assert sb.total_duration == 2.2
    windows = sb.shot_windows()
    assert len(windows) == 2
    assert windows[0]["start_t"] == 0.0 and windows[0]["end_t"] == 1.0
    assert windows[1]["start_t"] == 1.0 and windows[1]["end_t"] == 2.2

    sb2 = Storyboard.from_json(sb.to_json())
    assert sb2.total_duration == sb.total_duration
    assert [s.id for s in sb2.shots] == ["shot_1", "shot_2"]

    ev1 = evaluate_storyboard_scene(sb2, 0.4)
    assert ev1.find_node("card1") is not None
    assert ev1.find_node("orb") is None

    # At cut boundary (t=1.0), transition overlay should be active
    ev_cut = evaluate_storyboard_scene(sb2, 1.0)
    assert ev_cut.find_node("__storyboard_transitions__") is not None

    ev2 = evaluate_storyboard_scene(sb2, 1.5)
    assert ev2.find_node("orb") is not None
    assert ev2.find_node("card1") is None


def test_storyboard_identity_profile_propagation() -> None:
    sb = _make_storyboard()
    prof = VisualIdentityProfile(
        name="test_brand",
        primary_palette=["#0f172a", "#38bdf8", "#f43f5e", "#facc15"],
    )
    styled = sb.apply_identity_profile(prof)
    assert styled.identity_profile is not None
    assert styled.identity_profile["name"] == "test_brand"
    assert len(styled.shots) == 2


def test_storyboard_render_and_hyperframes_compile(tmp_path: Path) -> None:
    sb = _make_storyboard()
    html_path = compile_storyboard_to_hyperframes_html(sb, tmp_path / "index.html")
    html = html_path.read_text(encoding="utf-8")
    assert 'data-shot-id="shot_1"' in html
    assert 'data-shot-id="shot_2"' in html
    assert "window.__vectoraiParityInfo" in html
    assert HYPERFRAMES_PARITY_MATRIX["transitions_all_4_kinds"] == "full"

    if shutil.which("node"):
        m = re.search(r"<script>(.*)</script>", html, flags=re.DOTALL)
        assert m is not None
        js = tmp_path / "sb.js"
        js.write_text(m.group(1), encoding="utf-8")
        proc = subprocess.run(["node", "--check", str(js)], capture_output=True, text=True, check=False)
        assert proc.returncode == 0, proc.stderr

    gif_res = render_storyboard_media(sb, tmp_path / "out.gif", fps=8, scale=0.5)
    assert gif_res["ok"] is True
    assert (tmp_path / "out.gif").exists()
