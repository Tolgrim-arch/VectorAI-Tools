from PIL import Image, ImageDraw

import vectorai as va
from vectorai.diagnostics.layer_coherence import audit_layer_coherence
from vectorai.inspect.composition import critique_scene
from vectorai.preview.animation_review import review_animation_frames


def _grad(off: int) -> Image.Image:
    im = Image.new("RGB", (80, 60))
    d = ImageDraw.Draw(im)
    for y in range(60):
        d.line([(0, y), (79, y)], fill=(y * 4, 100, 200))
    d.ellipse((30 + off, 20, 50 + off, 40), fill=(255, 0, 0))
    return im


def test_ki12_gradient_background_is_not_edge_clipping():
    rep = review_animation_frames([_grad(i) for i in range(5)])
    assert rep["edge_clipping_frames"] == [] and rep["edge_clipping_mode"] == "full_bleed_motion"


def test_ki12_object_crossing_edge_still_detected():
    assert review_animation_frames([_grad(i * 10) for i in range(5)])["edge_clipping_frames"]


def test_uniform_background_rule_unchanged():
    frames = [Image.new("RGB", (80, 60), "white") for _ in range(3)]
    ImageDraw.Draw(frames[2]).rectangle((70, 10, 85, 20), fill="black")
    rep = review_animation_frames(frames)
    assert rep["edge_clipping_frames"] == [2] and rep["edge_clipping_mode"] == "uniform_background"


def _figure(gid: str, x: float) -> va.GroupNode:
    return va.GroupNode(
        id=gid,
        children=[
            va.EllipseNode(id=f"{gid}_head", cx=x, cy=40, rx=20, ry=20),
            va.RectNode(id=f"{gid}_hair_back", x=x - 22, y=20, width=44, height=30),
        ],
    )


def test_layer_coherence_does_not_compare_different_figures():
    sc = va.Scene(width=200, height=100)
    sc.add_layer("a")
    sc.add_layer("b")
    sc.add_node(_figure("left", 90), layer_id="a")
    sc.add_node(va.GroupNode(id="right", children=[va.RectNode(id="right_hair_back", x=80, y=20, width=44, height=30)]), layer_id="b")
    inv = audit_layer_coherence(sc)["z_order_violations"]
    assert all(v["in_front_id"].startswith(v["behind_id"].split("_")[0]) for v in inv)
    assert not any(v["in_front_id"] == "right_hair_back" for v in inv)


def test_tangents_measured_between_objects_not_parts():
    sc = va.Scene(width=200, height=200)
    sc.add_layer("l")
    sc.add_node(va.RectNode(id="wall", x=0, y=0, width=200, height=100), layer_id="l")
    g = va.GroupNode(id="char", children=[va.RectNode(id="body", x=50, y=90, width=20, height=60), va.RectNode(id="pupil", x=55, y=101, width=2, height=2)])
    sc.add_node(g, layer_id="l")
    msgs = [d.get("message", "") for d in critique_scene(sc)["objective_defects"]]
    assert not any("pupil" in m for m in msgs)


def test_self_review_shape_and_no_score():
    sc = va.Scene(width=100, height=100)
    sc.add_layer("l")
    sc.add_node(va.RectNode(id="a", x=10, y=10, width=10, height=10), layer_id="l")
    # nested duplicates bypass add_node's check (as instanced characters did in PHASE 07)
    sc.add_node(va.GroupNode(id="g", children=[va.RectNode(id="a", x=60, y=60, width=10, height=10)]), layer_id="l")
    rep = va.self_review(sc)
    assert rep["ok"] is False
    assert any(e.get("code") == "duplicate_node_ids" for e in rep["objective_errors"])
    assert rep["needs_visual_judgement"] == list(va.VISUAL_JUDGEMENT_CHECKLIST)
    assert "score" not in rep and rep["audits_skipped"] == []
