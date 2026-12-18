"""Deterministic, lossless SVG optimizer for VectorAI-Tools."""

from __future__ import annotations

from xml.etree import ElementTree as ET

from vectorai.svg.exporter import SVG_NS


def _local_tag(tag: str) -> str:
    return tag.split("}", 1)[1] if "}" in tag else tag


def _prune_empty_containers(el: ET.Element) -> None:
    kept: list[ET.Element] = []
    for child in list(el):
        _prune_empty_containers(child)
        tag = _local_tag(child.tag)
        if tag in ("g", "defs") and len(child) == 0 and not (child.text and child.text.strip()):
            continue
        kept.append(child)
    el[:] = kept


def _strip_editor_attrs(el: ET.Element) -> None:
    for attr in ("data-name", "data-layer"):
        el.attrib.pop(attr, None)
    for child in el:
        _strip_editor_attrs(child)


def optimize_svg(
    svg_text: str,
    *,
    strip_metadata: bool = True,
    compact: bool = True,
) -> str:
    """Deterministically clean and compact standard SVG markup without altering visual output."""
    from vectorai.svg.security import safe_parse_svg_xml

    ET.register_namespace("", SVG_NS)
    root, _ = safe_parse_svg_xml(svg_text, sanitize=True)
    _prune_empty_containers(root)
    if strip_metadata:
        _strip_editor_attrs(root)
    if not compact:
        ET.indent(root, space="  ")
    body = ET.tostring(root, encoding="unicode")
    if compact:
        return f'<?xml version="1.0" encoding="UTF-8"?>{body}\n'
    return f'<?xml version="1.0" encoding="UTF-8"?>\n{body}\n'
