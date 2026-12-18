"""Hardened pure-Python SVG XML parser protecting against XXE, entity bombs, DoS, and active XSS content."""

from __future__ import annotations

import re
from typing import Any
from xml.etree import ElementTree as ET

_DTD_OR_ENTITY_RE = re.compile(r"<!\s*(?:DOCTYPE|ENTITY)\b", re.IGNORECASE)
_DANGEROUS_URI_RE = re.compile(r"^\s*(?:javascript|vbscript|data\s*:\s*text/html)\s*:", re.IGNORECASE)
_EVENT_HANDLER_RE = re.compile(r"^on[a-z]+$", re.IGNORECASE)
_DANGEROUS_TAGS = frozenset({"script", "foreignObject"})

DEFAULT_MAX_SVG_BYTES = 10 * 1024 * 1024  # 10 MiB
DEFAULT_MAX_ELEMENTS = 25_000
DEFAULT_MAX_DEPTH = 64


def _local_tag(tag: str) -> str:
    return tag.split("}", 1)[1] if "}" in tag else tag


def safe_parse_svg_xml(
    svg_text: str,
    *,
    max_bytes: int = DEFAULT_MAX_SVG_BYTES,
    max_elements: int = DEFAULT_MAX_ELEMENTS,
    max_depth: int = DEFAULT_MAX_DEPTH,
    sanitize: bool = True,
) -> tuple[ET.Element, list[dict[str, Any]]]:
    """Parse untrusted SVG markup safely with DTD/entity blocking, DoS limits, and active-content sanitization."""
    if not isinstance(svg_text, str):
        raise ValueError("SVG input must be a string")
    raw_bytes = len(svg_text.encode("utf-8"))
    if raw_bytes > max_bytes:
        raise ValueError(f"SVG input exceeds maximum allowed size ({raw_bytes} > {max_bytes} bytes)")
    if _DTD_OR_ENTITY_RE.search(svg_text):
        raise ValueError("Untrusted SVG contains forbidden <!DOCTYPE> or <!ENTITY> declaration (XXE/entity-bomb protection)")

    root = ET.fromstring(svg_text)
    findings: list[dict[str, Any]] = []
    element_count = 0

    def _walk(el: ET.Element, depth: int) -> None:
        nonlocal element_count
        if depth > max_depth:
            raise ValueError(f"SVG XML nesting depth exceeds limit ({max_depth})")
        element_count += 1
        if element_count > max_elements:
            raise ValueError(f"SVG element count exceeds limit ({max_elements})")

        # Inspect & sanitize attributes (event handlers, javascript: URIs)
        for attr_k in list(el.attrib.keys()):
            local_k = _local_tag(attr_k)
            val = el.attrib[attr_k]
            if _EVENT_HANDLER_RE.match(local_k):
                findings.append(
                    {
                        "code": "stripped_event_handler",
                        "element_id": el.attrib.get("id"),
                        "detail": f"Removed event handler attribute {local_k!r}.",
                    }
                )
                if sanitize:
                    el.attrib.pop(attr_k, None)
            elif _DANGEROUS_URI_RE.search(val):
                findings.append(
                    {
                        "code": "stripped_dangerous_uri",
                        "element_id": el.attrib.get("id"),
                        "detail": f"Removed dangerous URI in attribute {local_k!r}.",
                    }
                )
                if sanitize:
                    el.attrib.pop(attr_k, None)

        kept_children: list[ET.Element] = []
        for child in list(el):
            tag = _local_tag(child.tag)
            if tag in _DANGEROUS_TAGS:
                findings.append(
                    {
                        "code": f"stripped_{tag.lower()}",
                        "element_id": child.attrib.get("id"),
                        "detail": f"Removed active/untrusted <{tag}> element.",
                    }
                )
                if not sanitize:
                    kept_children.append(child)
                continue
            _walk(child, depth + 1)
            kept_children.append(child)
        if sanitize:
            el[:] = kept_children

    _walk(root, 0)
    return root, findings
