"""Deterministic standard SVG serializer for VectorAI-Tools scenes."""

from __future__ import annotations

from pathlib import Path
from xml.etree import ElementTree as ET

from vectorai.model.geometry import fmt_num
from vectorai.model.nodes import (
    CircleNode,
    EllipseNode,
    GroupNode,
    LayerNode,
    LineNode,
    PathNode,
    PolygonNode,
    PolylineNode,
    RectNode,
    TextNode,
    UseNode,
    VectorNode,
    node_from_dict,
)
from vectorai.model.scene import Scene
from vectorai.model.style import (
    ClipPathDef,
    DefItem,
    FilterDef,
    LinearGradientDef,
    MaskDef,
    PatternDef,
    RadialGradientDef,
    resolve_paint,
)

SVG_NS = "http://www.w3.org/2000/svg"


def _apply_common_attrs(
    el: ET.Element,
    node: VectorNode,
    palette: dict[str, str],
    precision: int,
    *,
    include_hidden: bool,
) -> None:
    el.set("id", node.id)
    if node.name:
        el.set("data-name", node.name)
    if node.tags:
        el.set("data-tags", ",".join(node.tags))
    if not node.visible and include_hidden:
        el.set("display", "none")
    transform_svg = node.transform.to_svg(precision=precision + 1)
    if transform_svg:
        el.set("transform", transform_svg)
    for key, val in node.style.to_svg_attrs(palette, precision=precision).items():
        el.set(key, val)


def _build_node_element(
    node: VectorNode,
    palette: dict[str, str],
    precision: int,
    *,
    include_hidden: bool,
) -> ET.Element | None:
    if not node.visible and not include_hidden:
        return None

    if isinstance(node, LayerNode):
        el = ET.Element("g")
        _apply_common_attrs(el, node, palette, precision, include_hidden=include_hidden)
        el.set("data-layer", "true")
        for child in node.children:
            child_el = _build_node_element(child, palette, precision, include_hidden=include_hidden)
            if child_el is not None:
                el.append(child_el)
        return el

    if isinstance(node, GroupNode):
        el = ET.Element("g")
        _apply_common_attrs(el, node, palette, precision, include_hidden=include_hidden)
        for child in node.children:
            child_el = _build_node_element(child, palette, precision, include_hidden=include_hidden)
            if child_el is not None:
                el.append(child_el)
        return el

    if isinstance(node, RectNode):
        el = ET.Element("rect")
        _apply_common_attrs(el, node, palette, precision, include_hidden=include_hidden)
        el.set("x", fmt_num(node.x, precision))
        el.set("y", fmt_num(node.y, precision))
        el.set("width", fmt_num(node.width, precision))
        el.set("height", fmt_num(node.height, precision))
        if node.rx is not None:
            el.set("rx", fmt_num(node.rx, precision))
        if node.ry is not None:
            el.set("ry", fmt_num(node.ry, precision))
        return el

    if isinstance(node, CircleNode):
        el = ET.Element("circle")
        _apply_common_attrs(el, node, palette, precision, include_hidden=include_hidden)
        el.set("cx", fmt_num(node.cx, precision))
        el.set("cy", fmt_num(node.cy, precision))
        el.set("r", fmt_num(node.r, precision))
        return el

    if isinstance(node, EllipseNode):
        el = ET.Element("ellipse")
        _apply_common_attrs(el, node, palette, precision, include_hidden=include_hidden)
        el.set("cx", fmt_num(node.cx, precision))
        el.set("cy", fmt_num(node.cy, precision))
        el.set("rx", fmt_num(node.rx, precision))
        el.set("ry", fmt_num(node.ry, precision))
        return el

    if isinstance(node, LineNode):
        el = ET.Element("line")
        _apply_common_attrs(el, node, palette, precision, include_hidden=include_hidden)
        el.set("x1", fmt_num(node.x1, precision))
        el.set("y1", fmt_num(node.y1, precision))
        el.set("x2", fmt_num(node.x2, precision))
        el.set("y2", fmt_num(node.y2, precision))
        return el

    if isinstance(node, PolylineNode):
        el = ET.Element("polyline")
        _apply_common_attrs(el, node, palette, precision, include_hidden=include_hidden)
        pts = " ".join(f"{fmt_num(p.x, precision)},{fmt_num(p.y, precision)}" for p in node.points)
        el.set("points", pts)
        return el

    if isinstance(node, PolygonNode):
        el = ET.Element("polygon")
        _apply_common_attrs(el, node, palette, precision, include_hidden=include_hidden)
        pts = " ".join(f"{fmt_num(p.x, precision)},{fmt_num(p.y, precision)}" for p in node.points)
        el.set("points", pts)
        return el

    if isinstance(node, PathNode):
        el = ET.Element("path")
        _apply_common_attrs(el, node, palette, precision, include_hidden=include_hidden)
        el.set("d", node.d)
        return el

    if isinstance(node, TextNode):
        el = ET.Element("text")
        _apply_common_attrs(el, node, palette, precision, include_hidden=include_hidden)
        el.set("x", fmt_num(node.x, precision))
        el.set("y", fmt_num(node.y, precision))
        el.text = node.text
        return el

    if isinstance(node, UseNode):
        el = ET.Element("use")
        _apply_common_attrs(el, node, palette, precision, include_hidden=include_hidden)
        el.set("href", f"#{node.href}")
        if node.x != 0.0:
            el.set("x", fmt_num(node.x, precision))
        if node.y != 0.0:
            el.set("y", fmt_num(node.y, precision))
        return el

    raise ValueError(f"Unsupported node type for SVG export: {type(node).__name__}")


def _build_def_element(
    item: DefItem,
    palette: dict[str, str],
    precision: int,
) -> ET.Element:
    if isinstance(item, LinearGradientDef):
        el = ET.Element("linearGradient")
        el.set("id", item.id)
        el.set("x1", fmt_num(item.x1, precision))
        el.set("y1", fmt_num(item.y1, precision))
        el.set("x2", fmt_num(item.x2, precision))
        el.set("y2", fmt_num(item.y2, precision))
        el.set("gradientUnits", item.units)
        for stop in item.stops:
            s_el = ET.SubElement(el, "stop")
            s_el.set("offset", f"{fmt_num(stop.offset * 100.0, precision)}%")
            resolved = resolve_paint(stop.color, palette)
            s_el.set("stop-color", resolved if resolved is not None else "#000000")
            if stop.opacity is not None:
                s_el.set("stop-opacity", fmt_num(stop.opacity, precision))
        return el

    if isinstance(item, RadialGradientDef):
        el = ET.Element("radialGradient")
        el.set("id", item.id)
        el.set("cx", fmt_num(item.cx, precision))
        el.set("cy", fmt_num(item.cy, precision))
        el.set("r", fmt_num(item.r, precision))
        if item.fx is not None:
            el.set("fx", fmt_num(item.fx, precision))
        if item.fy is not None:
            el.set("fy", fmt_num(item.fy, precision))
        el.set("gradientUnits", item.units)
        for stop in item.stops:
            s_el = ET.SubElement(el, "stop")
            s_el.set("offset", f"{fmt_num(stop.offset * 100.0, precision)}%")
            resolved = resolve_paint(stop.color, palette)
            s_el.set("stop-color", resolved if resolved is not None else "#000000")
            if stop.opacity is not None:
                s_el.set("stop-opacity", fmt_num(stop.opacity, precision))
        return el

    if isinstance(item, ClipPathDef):
        el = ET.Element("clipPath")
        el.set("id", item.id)
        for idx, child_dict in enumerate(item.children):
            c_data = dict(child_dict)
            c_data.setdefault("id", f"{item.id}_clip_{idx}")
            child_node = node_from_dict(c_data)
            child_el = _build_node_element(child_node, palette, precision, include_hidden=False)
            if child_el is not None:
                el.append(child_el)
        return el

    if isinstance(item, PatternDef):
        el = ET.Element("pattern")
        el.set("id", item.id)
        el.set("x", fmt_num(item.x, precision))
        el.set("y", fmt_num(item.y, precision))
        el.set("width", fmt_num(item.width, precision))
        el.set("height", fmt_num(item.height, precision))
        el.set("patternUnits", item.units)
        for idx, child_dict in enumerate(item.children):
            c_data = dict(child_dict)
            c_data.setdefault("id", f"{item.id}_pat_{idx}")
            child_node = node_from_dict(c_data)
            child_el = _build_node_element(child_node, palette, precision, include_hidden=False)
            if child_el is not None:
                el.append(child_el)
        return el

    if isinstance(item, MaskDef):
        el = ET.Element("mask")
        el.set("id", item.id)
        for idx, child_dict in enumerate(item.children):
            c_data = dict(child_dict)
            c_data.setdefault("id", f"{item.id}_mask_{idx}")
            child_node = node_from_dict(c_data)
            child_el = _build_node_element(child_node, palette, precision, include_hidden=False)
            if child_el is not None:
                el.append(child_el)
        return el

    if isinstance(item, FilterDef):
        el = ET.Element("filter")
        el.set("id", item.id)
        if item.effect == "blur":
            blur = ET.SubElement(el, "feGaussianBlur")
            blur.set("stdDeviation", fmt_num(item.std_deviation, precision))
        elif item.effect in ("glow", "neon_glow"):
            el.set("x", "-35%")
            el.set("y", "-35%")
            el.set("width", "170%")
            el.set("height", "170%")
            b1 = ET.SubElement(el, "feGaussianBlur")
            b1.set("in", "SourceGraphic")
            b1.set("stdDeviation", fmt_num(item.std_deviation, precision))
            b1.set("result", "blur1")
            b2 = ET.SubElement(el, "feGaussianBlur")
            b2.set("in", "SourceGraphic")
            b2.set("stdDeviation", fmt_num(item.std_deviation * 2.2, precision))
            b2.set("result", "blur2")
            merge = ET.SubElement(el, "feMerge")
            for src in ("blur2", "blur1", "SourceGraphic"):
                mn = ET.SubElement(merge, "feMergeNode")
                mn.set("in", src)
        elif item.effect == "hard_shadow":
            el.set("x", "-25%")
            el.set("y", "-25%")
            el.set("width", "160%")
            el.set("height", "160%")
            off = ET.SubElement(el, "feOffset")
            off.set("in", "SourceAlpha")
            off.set("dx", fmt_num(item.dx, precision))
            off.set("dy", fmt_num(item.dy, precision))
            off.set("result", "off")
            fld = ET.SubElement(el, "feFlood")
            resolved_color = resolve_paint(item.flood_color, palette) or item.flood_color
            fld.set("flood-color", resolved_color)
            fld.set("flood-opacity", fmt_num(item.flood_opacity, precision))
            fld.set("result", "fld")
            comp = ET.SubElement(el, "feComposite")
            comp.set("in", "fld")
            comp.set("in2", "off")
            comp.set("operator", "in")
            comp.set("result", "sh")
            merge = ET.SubElement(el, "feMerge")
            for src in ("sh", "SourceGraphic"):
                mn = ET.SubElement(merge, "feMergeNode")
                mn.set("in", src)
        elif item.effect == "chromatic_split":
            el.set("x", "-20%")
            el.set("y", "-20%")
            el.set("width", "140%")
            el.set("height", "140%")
            shift = max(1.0, abs(item.dx) if item.dx != 0.0 else item.std_deviation)
            cm_r = ET.SubElement(el, "feColorMatrix")
            cm_r.set("in", "SourceGraphic")
            cm_r.set("type", "matrix")
            cm_r.set("values", "1 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 1 0")
            cm_r.set("result", "r_ch")
            off_r = ET.SubElement(el, "feOffset")
            off_r.set("in", "r_ch")
            off_r.set("dx", fmt_num(-shift, precision))
            off_r.set("dy", "0")
            off_r.set("result", "r_off")
            cm_g = ET.SubElement(el, "feColorMatrix")
            cm_g.set("in", "SourceGraphic")
            cm_g.set("type", "matrix")
            cm_g.set("values", "0 0 0 0 0  0 1 0 0 0  0 0 0 0 0  0 0 0 1 0")
            cm_g.set("result", "g_ch")
            cm_b = ET.SubElement(el, "feColorMatrix")
            cm_b.set("in", "SourceGraphic")
            cm_b.set("type", "matrix")
            cm_b.set("values", "0 0 0 0 0  0 0 0 0 0  0 0 1 0 0  0 0 0 1 0")
            cm_b.set("result", "b_ch")
            off_b = ET.SubElement(el, "feOffset")
            off_b.set("in", "b_ch")
            off_b.set("dx", fmt_num(shift, precision))
            off_b.set("dy", "0")
            off_b.set("result", "b_off")
            b1 = ET.SubElement(el, "feBlend")
            b1.set("in", "r_off")
            b1.set("in2", "g_ch")
            b1.set("mode", "screen")
            b1.set("result", "rg")
            b2 = ET.SubElement(el, "feBlend")
            b2.set("in", "rg")
            b2.set("in2", "b_off")
            b2.set("mode", "screen")
        else:
            ds = ET.SubElement(el, "feDropShadow")
            ds.set("dx", fmt_num(item.dx, precision))
            ds.set("dy", fmt_num(item.dy, precision))
            ds.set("stdDeviation", fmt_num(item.std_deviation, precision))
            resolved_color = resolve_paint(item.flood_color, palette) or item.flood_color
            ds.set("flood-color", resolved_color)
            ds.set("flood-opacity", fmt_num(item.flood_opacity, precision))
        return el

    raise ValueError(f"Unsupported def item: {type(item).__name__}")


def export_svg(
    scene: Scene,
    output_path: str | Path | None = None,
    *,
    precision: int = 3,
    pretty: bool = True,
    include_hidden: bool = False,
) -> str:
    """Serialize a Scene into deterministic, standards-compliant SVG markup.

    If ``output_path`` is provided, also writes the SVG file to disk (creating
    parent directories as needed) and returns the serialized SVG string.
    """
    if scene.view_box is None:
        raise ValueError("Scene view_box must be set before exporting SVG")
    vx, vy, vw, vh = scene.view_box
    root = ET.Element("svg")
    root.set("xmlns", SVG_NS)
    root.set("width", fmt_num(scene.width, precision))
    root.set("height", fmt_num(scene.height, precision))
    root.set(
        "viewBox",
        f"{fmt_num(vx, precision)} {fmt_num(vy, precision)} {fmt_num(vw, precision)} {fmt_num(vh, precision)}",
    )

    if scene.title:
        title_el = ET.SubElement(root, "title")
        title_el.text = scene.title
    if scene.description:
        desc_el = ET.SubElement(root, "desc")
        desc_el.text = scene.description

    if scene.defs:
        defs_el = ET.SubElement(root, "defs")
        for item in scene.defs:
            defs_el.append(_build_def_element(item, scene.palette, precision))

    if scene.background is not None:
        bg_paint = resolve_paint(scene.background, scene.palette)
        if bg_paint is not None:
            bg_el = ET.SubElement(root, "rect")
            bg_el.set("id", "__background__")
            bg_el.set("x", fmt_num(vx, precision))
            bg_el.set("y", fmt_num(vy, precision))
            bg_el.set("width", fmt_num(vw, precision))
            bg_el.set("height", fmt_num(vh, precision))
            bg_el.set("fill", bg_paint)

    for layer in scene.layers:
        layer_el = _build_node_element(layer, scene.palette, precision, include_hidden=include_hidden)
        if layer_el is not None:
            root.append(layer_el)

    if pretty:
        ET.indent(root, space="  ")

    xml_body = ET.tostring(root, encoding="unicode")
    svg_text = f'<?xml version="1.0" encoding="UTF-8"?>\n{xml_body}\n'
    if output_path is not None:
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(svg_text, encoding="utf-8")
    return svg_text


def write_svg(
    scene: Scene,
    output_path: str | Path,
    *,
    precision: int = 3,
    pretty: bool = True,
    include_hidden: bool = False,
) -> Path:
    """Export a Scene to an SVG file on disk."""
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    svg_text = export_svg(
        scene,
        precision=precision,
        pretty=pretty,
        include_hidden=include_hidden,
    )
    path.write_text(svg_text, encoding="utf-8")
    return path
