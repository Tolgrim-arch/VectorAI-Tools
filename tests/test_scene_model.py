"""Tests for the Vector Scene graph model, serialization, and token resolution."""

import pytest

from vectorai.model.geometry import BBox, Transform2D
from vectorai.model.nodes import CircleNode, GroupNode, RectNode
from vectorai.model.scene import Scene
from vectorai.model.style import GradientStop, LinearGradientDef, Style, resolve_paint


def test_scene_roundtrip_and_deterministic_hash():
    scene = Scene(
        width=256,
        height=256,
        background="$bg",
        palette={"bg": "#111827", "fg": "#f9fafb"},
    )
    scene.add_def(
        LinearGradientDef(
            id="g1",
            stops=[GradientStop(0.0, "#ff0000"), GradientStop(1.0, "$fg")],
        )
    )
    grp = GroupNode(id="grp", transform=Transform2D.translate(10, 20))
    scene.add_node(grp, layer_id="main")
    scene.add_node(
        RectNode(id="box", x=0, y=0, width=40, height=30, style=Style(fill="url(#g1)")),
        parent_id="grp",
    )

    serialized = scene.to_json()
    restored = Scene.from_json(serialized)
    assert restored.content_hash() == scene.content_hash()
    assert restored.content_bbox() == BBox(10, 20, 50, 50)


def test_duplicate_id_rejected():
    scene = Scene()
    scene.add_node(CircleNode(id="c1", cx=10, cy=10, r=5))
    with pytest.raises(ValueError, match="Duplicate node id"):
        scene.add_node(CircleNode(id="c1", cx=20, cy=20, r=5))


def test_resolve_paint_tokens():
    palette = {"primary": "#38bdf8"}
    assert resolve_paint("$primary", palette) == "#38bdf8"
    assert resolve_paint("primary", palette) == "#38bdf8"
    assert resolve_paint("#ffffff", palette) == "#ffffff"
    with pytest.raises(ValueError, match="Unknown palette token"):
        resolve_paint("$missing", palette)
