"""Standard SVG importer converting SVG markup into an editable VectorAI-Tools Scene."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any
from xml.etree import ElementTree as ET

from vectorai.model.geometry import Point2D, Transform2D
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
    VectorNode,
)
from vectorai.model.scene import Scene
from vectorai.model.style import (
    ClipPathDef,
    GradientStop,
    LinearGradientDef,
    RadialGradientDef,
    Style,
)

_NUM_RE = re.compile(r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?")


def _local_tag(tag: str) -> str:
    if "}" in tag:
        return tag.split("}", 1)[1]
    return tag


def _parse_float(value: str | None, default: float = 0.0) -> float:
    if value is None:
        return default
    m = _NUM_RE.search(value.strip())
    if not m:
        return default
    return float(m.group(0))


def _parse_offset(value: str | None) -> float:
    if value is None:
        return 0.0
    s = value.strip()
    if s.endswith("%"):
        return max(0.0, min(1.0, _parse_float(s[:-1]) / 100.0))
    return max(0.0, min(1.0, _parse_float(s)))


def _parse_inline_style(style_attr: str | None) -> dict[str, str]:
    out: dict[str, str] = {}
    if not style_attr:
        return out
    for part in style_attr.split(";"):
        if ":" not in part:
            continue
        k, v = part.split(":", 1)
        k, v = k.strip(), v.strip()
        if k and v:
            out[k] = v
    return out


def _extract_style(el: ET.Element) -> Style:
    merged: dict[str, str] = {}
    for attr in (
        "fill",
        "fill-opacity",
        "fill-rule",
        "stroke",
        "stroke-width",
        "stroke-opacity",
        "stroke-linecap",
        "stroke-linejoin",
        "stroke-dasharray",
        "opacity",
        "font-family",
        "font-size",
        "font-weight",
        "text-anchor",
        "clip-path",
    ):
        if attr in el.attrib:
            merged[attr] = el.attrib[attr].strip()
    merged.update(_parse_inline_style(el.attrib.get("style")))

    data: dict[str, Any] = {}
    if "fill" in merged:
        data["fill"] = merged["fill"]
    if "fill-opacity" in merged:
        data["fill_opacity"] = _parse_float(merged["fill-opacity"], 1.0)
    if "fill-rule" in merged and merged["fill-rule"] in ("nonzero", "evenodd"):
        data["fill_rule"] = merged["fill-rule"]
    if "stroke" in merged:
        data["stroke"] = merged["stroke"]
    if "stroke-width" in merged:
        data["stroke_width"] = max(0.0, _parse_float(merged["stroke-width"], 1.0))
    if "stroke-opacity" in merged:
        data["stroke_opacity"] = _parse_float(merged["stroke-opacity"], 1.0)
    if "stroke-linecap" in merged and merged["stroke-linecap"] in ("butt", "round", "square"):
        data["stroke_linecap"] = merged["stroke-linecap"]
    if "stroke-linejoin" in merged and merged["stroke-linejoin"] in ("miter", "round", "bevel"):
        data["stroke_linejoin"] = merged["stroke-linejoin"]
    if "stroke-dasharray" in merged and merged["stroke-dasharray"] != "none":
        data["stroke_dasharray"] = merged["stroke-dasharray"]
    if "opacity" in merged:
        data["opacity"] = _parse_float(merged["opacity"], 1.0)
    if "font-family" in merged:
        data["font_family"] = merged["font-family"]
    if "font-size" in merged:
        data["font_size"] = _parse_float(merged["font-size"], 16.0)
    if "font-weight" in merged:
        data["font_weight"] = merged["font-weight"]
    if "text-anchor" in merged and merged["text-anchor"] in ("start", "middle", "end"):
        data["text_anchor"] = merged["text-anchor"]
    if "clip-path" in merged and merged["clip-path"] != "none":
        data["clip_path"] = merged["clip-path"]
    return Style.from_dict(data)


def _parse_points(raw: str | None) -> list[Point2D]:
    if not raw:
        return []
    nums = [float(x) for x in _NUM_RE.findall(raw)]
    return [Point2D(nums[i], nums[i + 1]) for i in range(0, len(nums) - 1, 2)]


def _is_visible(el: ET.Element) -> bool:
    if el.attrib.get("display", "").strip().lower() == "none":
        return False
    if el.attrib.get("visibility", "").strip().lower() == "hidden":
        return False
    inline = _parse_inline_style(el.attrib.get("style"))
    if inline.get("display", "").lower() == "none" or inline.get("visibility", "").lower() == "hidden":
        return False
    return True


def _parse_stops(el: ET.Element) -> list[GradientStop]:
    stops: list[GradientStop] = []
    for child in el:
        if _local_tag(child.tag) != "stop":
            continue
        inline = _parse_inline_style(child.attrib.get("style"))
        color = inline.get("stop-color", child.attrib.get("stop-color", "#000000"))
        op_raw = inline.get("stop-opacity", child.attrib.get("stop-opacity"))
        opacity = _parse_float(op_raw, 1.0) if op_raw is not None else None
        stops.append(GradientStop(offset=_parse_offset(child.attrib.get("offset")), color=color, opacity=opacity))
    return stops


def _parse_defs(defs_el: ET.Element, scene: Scene, used_ids: set[str]) -> None:
    for child in defs_el:
        tag = _local_tag(child.tag)
        def_id = child.attrib.get("id")
        if not def_id:
            continue
        if tag == "linearGradient":
            scene.add_def(
                LinearGradientDef(
                    id=def_id,
                    x1=_parse_float(child.attrib.get("x1"), 0.0),
                    y1=_parse_float(child.attrib.get("y1"), 0.0),
                    x2=_parse_float(child.attrib.get("x2"), 1.0),
                    y2=_parse_float(child.attrib.get("y2"), 0.0),
                    units=child.attrib.get("gradientUnits", "objectBoundingBox"),
                    stops=_parse_stops(child),
                )
            )
        elif tag == "radialGradient":
            scene.add_def(
                RadialGradientDef(
                    id=def_id,
                    cx=_parse_float(child.attrib.get("cx"), 0.5),
                    cy=_parse_float(child.attrib.get("cy"), 0.5),
                    r=_parse_float(child.attrib.get("r"), 0.5),
                    fx=_parse_float(child.attrib["fx"]) if "fx" in child.attrib else None,
                    fy=_parse_float(child.attrib["fy"]) if "fy" in child.attrib else None,
                    units=child.attrib.get("gradientUnits", "objectBoundingBox"),
                    stops=_parse_stops(child),
                )
            )
        elif tag == "clipPath":
            clip_children: list[dict[str, Any]] = []
            for sub in child:
                node = _parse_element(sub, scene, used_ids, as_layer=False)
                if node is not None:
                    clip_children.append(node.to_dict())
            scene.add_def(ClipPathDef(id=def_id, children=clip_children))


def _alloc_id(el: ET.Element, prefix: str, scene: Scene, used_ids: set[str]) -> str:
    raw = el.attrib.get("id")
    if raw and raw not in used_ids:
        used_ids.add(raw)
        return raw
    while True:
        candidate = scene.next_id(prefix)
        if candidate not in used_ids:
            used_ids.add(candidate)
            return candidate


def _parse_element(
    el: ET.Element,
    scene: Scene,
    used_ids: set[str],
    *,
    as_layer: bool = False,
) -> VectorNode | None:
    tag = _local_tag(el.tag)
    if tag in ("defs", "title", "desc", "metadata", "style"):
        return None

    common = {
        "name": el.attrib.get("data-name"),
        "visible": _is_visible(el),
        "style": _extract_style(el),
        "transform": Transform2D.from_svg(el.attrib.get("transform")),
    }

    if tag == "g":
        node_id = _alloc_id(el, "layer" if as_layer else "group", scene, used_ids)
        children: list[VectorNode] = []
        for child in el:
            parsed = _parse_element(child, scene, used_ids, as_layer=False)
            if parsed is not None:
                children.append(parsed)
        if as_layer:
            return LayerNode(id=node_id, children=children, **common)
        return GroupNode(id=node_id, children=children, **common)

    if tag == "rect":
        return RectNode(
            id=_alloc_id(el, "rect", scene, used_ids),
            x=_parse_float(el.attrib.get("x"), 0.0),
            y=_parse_float(el.attrib.get("y"), 0.0),
            width=max(0.0, _parse_float(el.attrib.get("width"), 0.0)),
            height=max(0.0, _parse_float(el.attrib.get("height"), 0.0)),
            rx=_parse_float(el.attrib["rx"]) if "rx" in el.attrib else None,
            ry=_parse_float(el.attrib["ry"]) if "ry" in el.attrib else None,
            **common,
        )

    if tag == "circle":
        return CircleNode(
            id=_alloc_id(el, "circle", scene, used_ids),
            cx=_parse_float(el.attrib.get("cx"), 0.0),
            cy=_parse_float(el.attrib.get("cy"), 0.0),
            r=max(0.0, _parse_float(el.attrib.get("r"), 0.0)),
            **common,
        )

    if tag == "ellipse":
        return EllipseNode(
            id=_alloc_id(el, "ellipse", scene, used_ids),
            cx=_parse_float(el.attrib.get("cx"), 0.0),
            cy=_parse_float(el.attrib.get("cy"), 0.0),
            rx=max(0.0, _parse_float(el.attrib.get("rx"), 0.0)),
            ry=max(0.0, _parse_float(el.attrib.get("ry"), 0.0)),
            **common,
        )

    if tag == "line":
        return LineNode(
            id=_alloc_id(el, "line", scene, used_ids),
            x1=_parse_float(el.attrib.get("x1"), 0.0),
            y1=_parse_float(el.attrib.get("y1"), 0.0),
            x2=_parse_float(el.attrib.get("x2"), 0.0),
            y2=_parse_float(el.attrib.get("y2"), 0.0),
            **common,
        )

    if tag == "polyline":
        return PolylineNode(
            id=_alloc_id(el, "polyline", scene, used_ids),
            points=_parse_points(el.attrib.get("points")),
            **common,
        )

    if tag == "polygon":
        return PolygonNode(
            id=_alloc_id(el, "polygon", scene, used_ids),
            points=_parse_points(el.attrib.get("points")),
            **common,
        )

    if tag == "path":
        return PathNode(
            id=_alloc_id(el, "path", scene, used_ids),
            d=el.attrib.get("d", "").strip(),
            **common,
        )

    if tag == "text":
        full_text = "".join(el.itertext())
        return TextNode(
            id=_alloc_id(el, "text", scene, used_ids),
            x=_parse_float(el.attrib.get("x"), 0.0),
            y=_parse_float(el.attrib.get("y"), 0.0),
            text=full_text,
            **common,
        )

    return None


def import_svg(svg_text: str) -> Scene:
    """Parse standard SVG XML into an editable Scene model."""
    root = ET.fromstring(svg_text)
    if _local_tag(root.tag) != "svg":
        raise ValueError(f"Expected root <svg> element, got <{_local_tag(root.tag)}>")

    vb_raw = root.attrib.get("viewBox")
    view_box: tuple[float, float, float, float] | None = None
    if vb_raw:
        nums = [float(x) for x in _NUM_RE.findall(vb_raw)]
        if len(nums) == 4 and nums[2] > 0 and nums[3] > 0:
            view_box = (nums[0], nums[1], nums[2], nums[3])

    width = _parse_float(root.attrib.get("width"), view_box[2] if view_box else 512.0)
    height = _parse_float(root.attrib.get("height"), view_box[3] if view_box else 512.0)
    if width <= 0:
        width = view_box[2] if view_box else 512.0
    if height <= 0:
        height = view_box[3] if view_box else 512.0

    scene = Scene(width=width, height=height, view_box=view_box)
    used_ids: set[str] = set()
    loose_nodes: list[VectorNode] = []

    for child in root:
        tag = _local_tag(child.tag)
        if tag == "title" and child.text:
            scene.title = child.text.strip()
        elif tag == "desc" and child.text:
            scene.description = child.text.strip()
        elif tag == "defs":
            _parse_defs(child, scene, used_ids)
        elif tag == "rect" and child.attrib.get("id") == "__background__":
            scene.background = child.attrib.get("fill")
        elif tag == "g":
            layer = _parse_element(child, scene, used_ids, as_layer=True)
            if isinstance(layer, LayerNode):
                scene.layers.append(layer)
        else:
            node = _parse_element(child, scene, used_ids, as_layer=False)
            if node is not None:
                loose_nodes.append(node)

    if loose_nodes:
        main_layer = scene.ensure_layer("main")
        main_layer.children.extend(loose_nodes)

    return scene


def import_svg_file(path: str | Path) -> Scene:
    """Read and import an SVG file from disk into a Scene."""
    resolved = Path(path).resolve()
    if not resolved.exists():
        raise FileNotFoundError(f"SVG file not found: {resolved}")
    return import_svg(resolved.read_text(encoding="utf-8-sig"))
