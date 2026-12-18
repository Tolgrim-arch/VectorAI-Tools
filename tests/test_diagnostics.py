"""Tests for structured scene diagnostics."""

from vectorai.inspect.diagnostics import inspect_scene
from vectorai.model.nodes import CircleNode, RectNode
from vectorai.model.scene import Scene
from vectorai.model.style import GradientStop, LinearGradientDef, Style


def test_diagnostics_detects_overflow_degenerate_and_def_issues():
    scene = Scene(width=100, height=100)
    scene.add_def(LinearGradientDef(id="unused_grad", stops=[GradientStop(0, "#000"), GradientStop(1, "#fff")]))
    scene.add_node(RectNode(id="outside", x=90, y=10, width=30, height=20, style=Style(fill="#ff0000")))
    scene.add_node(CircleNode(id="zero_r", cx=50, cy=50, r=0, style=Style(fill="url(#missing_grad)")))
    scene.add_node(RectNode(id="unpainted", x=10, y=10, width=20, height=20, style=Style(fill="none")))

    report = inspect_scene(scene, include_nodes=True)
    codes = {issue["code"] for issue in report["issues"]}
    assert "viewport_overflow" in codes
    assert "degenerate_geometry" in codes
    assert "missing_def_ref" in codes
    assert "unused_def" in codes
    assert "unpainted_shape" in codes
    assert report["ok"] is False
    assert "outside" in report["bounds"]["overflow_nodes"]
    assert len(report["nodes"]) >= 3


def test_diagnostics_clean_scene():
    scene = Scene(width=100, height=100)
    scene.add_node(RectNode(id="ok", x=10, y=10, width=80, height=80, style=Style(fill="#10b981")))
    report = inspect_scene(scene)
    assert report["ok"] is True
    assert report["summary"]["errors"] == 0
    assert report["summary"]["warnings"] == 0
    assert report["bounds"]["coverage_ratio"] == 0.64
