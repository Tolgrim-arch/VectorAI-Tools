from __future__ import annotations

import json

import pytest

import vectorai as va
from vectorai.art.birds import BIRD_SPECIES, flap_stroke
from vectorai.cli.main import main


def test_flap_stroke_extremes_and_asymmetry() -> None:
    assert flap_stroke(0.0) == pytest.approx(1.0)
    assert flap_stroke(0.45) == pytest.approx(-1.0)
    assert flap_stroke(1.0) == pytest.approx(flap_stroke(0.0))
    # downstroke is shorter than the upstroke
    assert flap_stroke(0.225) == pytest.approx(0.0, abs=1e-9)
    assert flap_stroke(0.725) == pytest.approx(0.0, abs=1e-9)


@pytest.mark.parametrize("species", sorted(BIRD_SPECIES))
def test_bird_rig_has_semantic_ids_and_pivots(species: str) -> None:
    rig = va.build_bird(species=species, id="b", x=100, y=100)
    ids: set[str] = set()
    stack = [rig]
    while stack:
        node = stack.pop()
        ids.add(node.id)
        stack.extend(getattr(node, "children", []))
    for part in ("b", "b_wing_near", "b_wing_near_hand", "b_wing_far", "b_wing_far_hand", "b_tail", "b_head", "b_body"):
        assert part in ids
    assert isinstance(rig.metadata["pivot"], list)


def test_flight_scene_loops_seamlessly_and_wings_cross_stroke_plane() -> None:
    scene, tl = va.build_bird_flight_scene(cycles=2, period=0.5)
    assert tl.duration == pytest.approx(1.0)
    sy = next(t for t in tl.tracks if t.target == "dove_wing_near" and t.prop == "scale_y")
    values = [k.value for k in sy.keyframes]
    assert max(values) > 0.9 and min(values) < -0.7  # up pose and underside-down pose
    for tr in tl.tracks:
        if tr.target.startswith("dove"):
            assert tr.evaluate(0.0) == pytest.approx(tr.evaluate(tl.duration), abs=1e-6)
    # evaluated frames are valid scenes that move the wing
    from vectorai.svg.exporter import export_svg

    a = export_svg(va.evaluate_timeline_scene(scene, tl, 0.0))
    b = export_svg(va.evaluate_timeline_scene(scene, tl, 0.2))
    assert a != b


def test_motion_bird_cli_writes_scene_timeline_and_html(tmp_path, capsys) -> None:
    rc = main(
        [
            "motion", "bird", "-o", str(tmp_path / "dove.gif"), "--no-render",
            "--scene-out", str(tmp_path / "dove.scene.json"),
            "--timeline-out", str(tmp_path / "dove.timeline.json"),
            "--html-out", str(tmp_path / "dove.html"), "--cycles", "2", "--json", "--compact",
        ]
    )
    assert rc == 0
    out = json.loads(capsys.readouterr().out)
    assert out["ok"] and out["loop"] and "dove_wing_near_hand" in out["rig_ids"]
    assert (tmp_path / "dove.html").exists()
    tl = va.Timeline.from_json((tmp_path / "dove.timeline.json").read_text(encoding="utf-8"))
    assert tl.duration == pytest.approx(1.2)


def test_motion_bird_cli_renders_gif(tmp_path, capsys) -> None:
    pytest.importorskip("resvg_py")
    pytest.importorskip("PIL")
    rc = main(["motion", "bird", "-o", str(tmp_path / "p.gif"), "--species", "pigeon", "--cycles", "1",
               "--width", "320", "--height", "200", "--bird-scale", "0.45", "--fps", "12", "--json"])
    assert rc == 0
    assert (tmp_path / "p.gif").stat().st_size > 0


def test_skill_is_discoverable_for_dove_requests(capsys) -> None:
    rc = main(["skills", "recommend", "paloma animada aleteando", "--json", "--compact"])
    assert rc == 0
    top = json.loads(capsys.readouterr().out)["skills"][0]
    assert top["name"] == "bird-flight-animation"
