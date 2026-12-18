"""Tests for deterministic standard SVG export."""

from xml.etree import ElementTree as ET

from vectorai.model.geometry import Transform2D
from vectorai.model.nodes import CircleNode, RectNode, TextNode
from vectorai.model.scene import Scene
from vectorai.model.style import ClipPathDef, GradientStop, LinearGradientDef, Style
from vectorai.svg.exporter import SVG_NS, export_svg


def test_export_svg_valid_xml_and_deterministic():
    scene = Scene(
        width=200,
        height=100,
        background="$bg",
        title="Test Graphic",
        palette={"bg": "#0f172a", "accent": "#38bdf8"},
    )
    scene.add_def(
        LinearGradientDef(
            id="grad1",
            stops=[GradientStop(0.0, "$accent"), GradientStop(1.0, "#1d4ed8")],
        )
    )
    scene.add_def(
        ClipPathDef(
            id="clip1",
            children=[{"kind": "rect", "x": 0, "y": 0, "width": 200, "height": 100}],
        )
    )
    scene.add_node(
        RectNode(
            id="r1",
            x=10,
            y=10,
            width=80,
            height=40,
            rx=6,
            style=Style(fill="url(#grad1)", clip_path="clip1"),
            transform=Transform2D.translate(5, 0),
        )
    )
    scene.add_node(CircleNode(id="hidden_c", cx=50, cy=50, r=10, visible=False))
    scene.add_node(TextNode(id="lbl", x=100, y=60, text="Hello", style=Style(font_size=18, fill="#fff")))

    svg1 = export_svg(scene)
    svg2 = export_svg(scene)
    assert svg1 == svg2

    root = ET.fromstring(svg1)
    assert root.tag == f"{{{SVG_NS}}}svg"
    assert root.attrib["viewBox"] == "0 0 200 100"
    # Hidden node omitted by default
    assert root.find(".//*[@id='hidden_c']") is None
    r1 = root.find(".//*[@id='r1']")
    assert r1 is not None
    assert r1.attrib["fill"] == "url(#grad1)"
    assert r1.attrib["clip-path"] == "url(#clip1)"
    assert r1.attrib["transform"] == "translate(5)"

    # Included with display="none" when include_hidden=True
    svg_with_hidden = export_svg(scene, include_hidden=True)
    root2 = ET.fromstring(svg_with_hidden)
    hidden_el = root2.find(".//*[@id='hidden_c']")
    assert hidden_el is not None
    assert hidden_el.attrib["display"] == "none"
