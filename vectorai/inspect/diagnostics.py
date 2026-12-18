"""Structured diagnostics and spatial inspection for vector scenes."""

from __future__ import annotations

import re
from collections import Counter
from typing import Any

from vectorai.model.geometry import Transform2D
from vectorai.model.nodes import (
    CircleNode,
    EllipseNode,
    GroupNode,
    LayerNode,
    PathNode,
    PolygonNode,
    PolylineNode,
    RectNode,
    TextNode,
    VectorNode,
)
from vectorai.model.scene import Scene
from vectorai.model.style import resolve_paint

_URL_REF_RE = re.compile(r"url\(#([^)]+)\)")
DIAGNOSTICS_SCHEMA_VERSION = 1


def _extract_def_refs(node: VectorNode, palette: dict[str, str]) -> set[str]:
    refs: set[str] = set()
    for raw in (node.style.fill, node.style.stroke):
        if raw:
            resolved = resolve_paint(raw, palette) or ""
            refs.update(_URL_REF_RE.findall(resolved))
    for ref_attr in (node.style.clip_path, node.style.mask, node.style.filter):
        if ref_attr:
            matches = _URL_REF_RE.findall(ref_attr)
            if matches:
                refs.update(matches)
            else:
                refs.add(ref_attr)
    return refs


def inspect_scene(scene: Scene, *, include_nodes: bool = False) -> dict[str, Any]:
    """Produce a deterministic, machine-readable diagnostic report for a Scene."""
    viewport = scene.viewport_bbox
    content = scene.content_bbox()

    issues: list[dict[str, Any]] = []
    kind_counts: Counter[str] = Counter()
    seen_ids: set[str] = set()
    used_defs: set[str] = set()
    defined_defs = {d.id for d in scene.defs}
    colors: set[str] = set()
    overflow_nodes: list[str] = []
    node_summaries: list[dict[str, Any]] = []

    if scene.background is not None:
        bg = resolve_paint(scene.background, scene.palette)
        if bg:
            colors.add(bg)
            used_defs.update(_URL_REF_RE.findall(bg))

    visible_drawable_count = 0
    total_nodes = 0

    def _walk(node: VectorNode, parent_transform: Transform2D, ancestor_visible: bool) -> None:
        nonlocal visible_drawable_count, total_nodes
        total_nodes += 1
        kind_counts[node.kind] += 1

        if node.id in seen_ids:
            issues.append(
                {
                    "code": "duplicate_id",
                    "severity": "error",
                    "node_id": node.id,
                    "message": f"Duplicate node id {node.id!r} found in scene.",
                }
            )
        seen_ids.add(node.id)

        effective_visible = ancestor_visible and node.visible
        if not node.visible:
            issues.append(
                {
                    "code": "invisible_node",
                    "severity": "info",
                    "node_id": node.id,
                    "message": f"Node {node.id!r} ({node.kind}) is hidden (visible=false).",
                }
            )

        refs = _extract_def_refs(node, scene.palette)
        used_defs.update(refs)
        for ref_id in sorted(refs):
            if ref_id not in defined_defs:
                issues.append(
                    {
                        "code": "missing_def_ref",
                        "severity": "error",
                        "node_id": node.id,
                        "message": f"Node {node.id!r} references undefined def #{ref_id}.",
                    }
                )

        for raw in (node.style.fill, node.style.stroke):
            if raw and raw != "none":
                resolved = resolve_paint(raw, scene.palette)
                if resolved and not resolved.startswith("url("):
                    colors.add(resolved)

        combined = parent_transform.compose(node.transform)
        bbox = node.world_bbox(parent_transform)

        if include_nodes:
            node_summaries.append(
                {
                    "id": node.id,
                    "kind": node.kind,
                    "visible": effective_visible,
                    "bbox": bbox.to_dict() if bbox is not None else None,
                }
            )

        if isinstance(node, GroupNode):
            for child in node.children:
                _walk(child, combined, effective_visible)
            return

        if effective_visible:
            visible_drawable_count += 1

        # Degenerate geometry checks
        if isinstance(node, RectNode) and (node.width == 0 or node.height == 0):
            issues.append(
                {
                    "code": "degenerate_geometry",
                    "severity": "warning",
                    "node_id": node.id,
                    "message": f"Rect {node.id!r} has zero width or height.",
                }
            )
        elif isinstance(node, CircleNode) and node.r == 0:
            issues.append(
                {
                    "code": "degenerate_geometry",
                    "severity": "warning",
                    "node_id": node.id,
                    "message": f"Circle {node.id!r} has radius 0.",
                }
            )
        elif isinstance(node, EllipseNode) and (node.rx == 0 or node.ry == 0):
            issues.append(
                {
                    "code": "degenerate_geometry",
                    "severity": "warning",
                    "node_id": node.id,
                    "message": f"Ellipse {node.id!r} has zero radius.",
                }
            )
        elif isinstance(node, PathNode) and not node.d.strip():
            issues.append(
                {
                    "code": "degenerate_geometry",
                    "severity": "warning",
                    "node_id": node.id,
                    "message": f"Path {node.id!r} has empty path data.",
                }
            )
        elif isinstance(node, (PolygonNode, PolylineNode)) and len(node.points) < 2:
            issues.append(
                {
                    "code": "degenerate_geometry",
                    "severity": "warning",
                    "node_id": node.id,
                    "message": f"{node.kind.capitalize()} {node.id!r} has fewer than 2 points.",
                }
            )
        elif isinstance(node, TextNode) and not node.text.strip():
            issues.append(
                {
                    "code": "degenerate_geometry",
                    "severity": "warning",
                    "node_id": node.id,
                    "message": f"Text {node.id!r} has empty content.",
                }
            )

        # Unpainted shape check
        if (
            effective_visible
            and node.style.fill == "none"
            and (node.style.stroke is None or node.style.stroke == "none")
        ):
            issues.append(
                {
                    "code": "unpainted_shape",
                    "severity": "warning",
                    "node_id": node.id,
                    "message": f"Node {node.id!r} has fill='none' and no stroke.",
                }
            )

        # Viewport overflow check
        if effective_visible and bbox is not None and not viewport.contains_bbox(bbox):
            overflow_nodes.append(node.id)
            issues.append(
                {
                    "code": "viewport_overflow",
                    "severity": "warning",
                    "node_id": node.id,
                    "message": (
                        f"Node {node.id!r} extends outside viewBox "
                        f"({bbox.min_x:.1f},{bbox.min_y:.1f}..{bbox.max_x:.1f},{bbox.max_y:.1f})."
                    ),
                }
            )

    identity = Transform2D.identity()
    for layer in scene.layers:
        _walk(layer, identity, True)

    if visible_drawable_count == 0:
        issues.append(
            {
                "code": "empty_scene",
                "severity": "warning",
                "node_id": None,
                "message": "Scene contains no visible drawable elements.",
            }
        )

    for def_item in scene.defs:
        if def_item.id not in used_defs:
            issues.append(
                {
                    "code": "unused_def",
                    "severity": "info",
                    "def_id": def_item.id,
                    "message": f"Definition {def_item.id!r} ({def_item.to_dict()['kind']}) is not referenced.",
                }
            )

    from vectorai.geometry.validation import validate_scene_geometry
    from vectorai.inspect.checks import run_extended_diagnostics

    issues.extend(validate_scene_geometry(scene))
    issues.extend(run_extended_diagnostics(scene))

    viewport_area = viewport.width * viewport.height
    coverage_ratio = (
        round((content.width * content.height) / viewport_area, 4)
        if content is not None and viewport_area > 0
        else 0.0
    )

    layers_report: list[dict[str, Any]] = []
    for layer in scene.layers:
        assert isinstance(layer, LayerNode)
        lb = layer.world_bbox(identity)
        layers_report.append(
            {
                "id": layer.id,
                "name": layer.name,
                "visible": layer.visible,
                "child_count": len(layer.children),
                "bbox": lb.to_dict() if lb is not None else None,
            }
        )

    error_count = sum(1 for item in issues if item["severity"] == "error")
    warning_count = sum(1 for item in issues if item["severity"] == "warning")

    report: dict[str, Any] = {
        "schema_version": DIAGNOSTICS_SCHEMA_VERSION,
        "ok": error_count == 0,
        "scene": {
            "width": scene.width,
            "height": scene.height,
            "view_box": list(scene.view_box) if scene.view_box is not None else None,
            "content_hash": scene.content_hash(),
            "layer_count": len(scene.layers),
            "node_count": total_nodes,
            "visible_drawable_count": visible_drawable_count,
            "def_count": len(scene.defs),
        },
        "kind_counts": dict(sorted(kind_counts.items())),
        "bounds": {
            "viewport": viewport.to_dict(),
            "content": content.to_dict() if content is not None else None,
            "coverage_ratio": coverage_ratio,
            "overflow_nodes": overflow_nodes,
        },
        "layers": layers_report,
        "colors": sorted(colors),
        "summary": {
            "errors": error_count,
            "warnings": warning_count,
            "total_issues": len(issues),
        },
        "issues": issues,
    }
    if include_nodes:
        report["nodes"] = node_summaries
    return report
