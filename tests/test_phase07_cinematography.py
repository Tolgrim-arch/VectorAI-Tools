import pytest

import vectorai as va
from vectorai.inspect.art_direction import audit_storyboard_shots


def test_frame_subject_sizes_and_clamp():
    bb = (400, 200, 480, 500)
    wide = va.frame_subject(bb, "wide", 960, 540)
    close = va.frame_subject(bb, "close_up", 960, 540)
    assert wide["zoom"] == 1.0  # clamped: never zoom out past the scene
    assert close["zoom"] > va.frame_subject(bb, "medium", 960, 540)["zoom"] > 1
    half_w = 960 / close["zoom"] / 2
    assert half_w <= close["x"] <= 960 - half_w
    with pytest.raises(ValueError):
        va.frame_subject(bb, "dutch", 960, 540)


def test_frame_subject_thirds():
    bb = (400, 100, 480, 500)
    c = va.frame_subject(bb, "full", 960, 540, clamp=False)
    left = va.frame_subject(bb, "full", 960, 540, side="left", clamp=False)
    assert left["x"] > c["x"]  # subject sits on the left third -> camera shifts right


def test_camera_move_tracks():
    tr = va.camera_move({"x": 0, "y": 0, "zoom": 1}, {"x": 10, "y": 20, "zoom": 2}, 1.0, 2.0)
    tl = va.Timeline(duration=3, tracks=tr)
    assert tl.evaluate_camera(2.5, 100, 100)["zoom"] == 2
    assert tl.evaluate_camera(0.5, 100, 100)["x"] == 0
    with pytest.raises(ValueError):
        va.camera_move({"x": 0, "y": 0, "zoom": 1}, {"x": 0, "y": 0, "zoom": 1}, 2, 1)


@pytest.mark.parametrize("beat", va.ACTING_BEATS)
def test_acting_beats_return_to_rest(beat):
    tracks = va.acting_beat("hero", beat, 0.5, duration=1.0, cycles=2)
    assert tracks
    for tr in tracks:
        rest = 1.0 if tr.prop.startswith("scale") else 0.0
        if tr.prop == "squash" and beat == "bounce":
            continue  # bounce rests on a slight squash by design
        assert tr.evaluate(2.5) == pytest.approx(rest, abs=1e-6)


def test_merge_tracks_keeps_both_beats():
    a = va.acting_beat("hero", "hop", 0.0, duration=1.0)
    b = va.acting_beat("hero", "nod", 1.0, duration=1.0)
    merged = va.merge_tracks(a + b)
    ty = [t for t in merged if t.prop == "ty"]
    assert len(ty) == 1 and ty[0].evaluate(0.45) < -10 and ty[0].evaluate(1.55) > 0


def _two_char_scene(namespaced: bool) -> va.Scene:
    sc = va.Scene(width=200, height=200)
    sc.add_layer("l")
    for i, x in enumerate((50, 150)):
        g = va.GroupNode(id="body", children=[va.RectNode(id="part", x=0, y=0, width=10, height=10)])
        sc.add_node(va.ground_node(g, foot=(x, 150), anchor=(5, 10), scale=1.0, group_id=f"c{i}", namespace=f"c{i}" if namespaced else None), layer_id="l")
    return sc


def test_namespace_and_duplicate_id_audit():
    for ns, expect in ((False, 1), (True, 0)):
        sc = _two_char_scene(ns)
        sb = va.Storyboard(shots=[va.Shot(id="s", scene=sc, timeline=va.Timeline(duration=1.0))], width=200, height=200)
        errs = [e for e in audit_storyboard_shots(sb)["objective_errors"] if e.get("code") == "duplicate_node_ids"]
        assert len(errs) == expect
    assert va.namespace_ids(va.RectNode(id="r", x=0, y=0, width=1, height=1), "a").id == "a__r"


def test_hyperframes_compiler_contract(tmp_path):
    sc = _two_char_scene(True)
    rot = va.RectNode(id="tilted", x=0, y=0, width=5, height=5)
    rot.transform = va.Transform2D.rotate(20)
    sc.add_node(rot, layer_id="l")
    sc.get_layer("l").metadata["depth"] = 0.5
    tl = va.Timeline(duration=1.0, tracks=va.acting_beat("c0", "hop", 0.0) + va.camera_move({"x": 100, "y": 100, "zoom": 1}, {"x": 120, "y": 100, "zoom": 1.2}, 0, 1))
    sb = va.Storyboard(shots=[va.Shot(id="s", scene=sc, timeline=tl)], width=200, height=200)
    html = va.compile_storyboard_to_hyperframes_html(sb, tmp_path / "index.html", composition_id="t").read_text()
    assert 'window.__timelines["t"] = adapter' in html  # HyperFrames registry without GSAP
    assert 'data-layer="true"' not in html  # reserved by HyperFrames
    assert "querySelector(`" not in html  # template-literal selectors break the HF bundler
    assert "el.__vaiBase" in html  # animated nodes keep their base transform
    assert 'rig.querySelectorAll("[data-depth]")' in html  # storyboard parallax
    i = html.index('id="s0_tilted"')
    tilted = html[html.rindex("<", 0, i) : html.index(">", i)]
    assert "transform-origin" not in tilted  # would re-centre the SVG transform attribute
