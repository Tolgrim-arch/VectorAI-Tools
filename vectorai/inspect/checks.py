"""Extended technical diagnostics: invisible nodes, clips, overlaps, stroke coherence, complexity, precision, and export."""

from __future__ import annotations

from typing import Any
from xml.etree import ElementTree as ET

from vectorai.geometry.path_ir import parse_svg_path
from vectorai.model.geometry import BBox, Transform2D
from vectorai.model.nodes import GroupNode, PathNode, UseNode, VectorNode, node_from_dict
from vectorai.model.scene import Scene
from vectorai.model.style import ClipPathDef
from vectorai.svg.exporter import export_svg


def _clip_def_bbox(scene: Scene, clip_id: str) -> BBox | None:
    for item in scene.defs:
        if isinstance(item, ClipPathDef) and item.id == clip_id:
            acc: BBox | None = None
            for idx, child_dict in enumerate(item.children):
                cd = dict(child_dict)
                cd.setdefault("id", f"{clip_id}_c{idx}")
                node = node_from_dict(cd)
                bb = node.world_bbox(Transform2D.identity())
                if bb is not None:
                    acc = bb if acc is None else acc.union(bb)
            return acc
    return None


def run_extended_diagnostics(scene: Scene) -> list[dict[str, Any]]:
    """Detect references, accidental invisibility, clipping, overlaps, stroke incoherence, complexity, precision, and export errors."""
    issues: list[dict[str, Any]] = []
    all_ids = set(scene.all_ids())
    total_nodes = len(all_ids)

    if total_nodes > 1000:
        issues.append(
            {
                "code": "excessive_complexity",
                "severity": "warning",
                "node_id": None,
                "message": f"Scene contains {total_nodes} nodes (> 1000), which may bloat SVG output.",
                "hint": "Consolidate repeated geometry with <use>, patterns, or boolean unions.",
            }
        )

    def _check_container(container: GroupNode, parent_world: Transform2D, ancestor_visible: bool) -> None:
        c_world = parent_world.compose(container.transform)
        sibling_boxes: list[tuple[VectorNode, BBox]] = []
        stroke_widths: list[tuple[str, float]] = []

        for child in container.children:
            eff_vis = ancestor_visible and child.visible
            if not eff_vis:
                continue

            # 1. Missing <use href="#..."> reference
            if isinstance(child, UseNode) and child.href not in all_ids:
                issues.append(
                    {
                        "code": "missing_use_ref",
                        "severity": "error",
                        "node_id": child.id,
                        "message": f"UseNode {child.id!r} references missing node id #{child.href}.",
                        "hint": f"Ensure node {child.href!r} exists before referencing it via 'use'.",
                    }
                )

            # 2. Accidentally invisible (opacity == 0 or fill_opacity == 0 without stroke)
            if child.style.opacity is not None and child.style.opacity <= 0.0:
                issues.append(
                    {
                        "code": "accidentally_invisible",
                        "severity": "warning",
                        "node_id": child.id,
                        "message": f"Node {child.id!r} has opacity=0 and will not render.",
                        "hint": "Set opacity > 0 or remove the node if unused.",
                    }
                )
            elif (
                not isinstance(child, GroupNode)
                and child.style.fill_opacity is not None
                and child.style.fill_opacity <= 0.0
                and (not child.style.stroke or child.style.stroke == "none")
            ):
                issues.append(
                    {
                        "code": "accidentally_invisible",
                        "severity": "warning",
                        "node_id": child.id,
                        "message": f"Node {child.id!r} has fill_opacity=0 and no stroke.",
                        "hint": "Increase fill_opacity or add a visible stroke.",
                    }
                )

            bb = child.world_bbox(c_world)

            # 3. Unintentional full clip-out
            if child.style.clip_path and bb is not None and not bb.is_empty():
                cid = child.style.clip_path.removeprefix("url(#").removesuffix(")")
                clip_bb = _clip_def_bbox(scene, cid)
                if clip_bb is not None and not clip_bb.intersects(bb):
                    issues.append(
                        {
                            "code": "unintentional_clip",
                            "severity": "warning",
                            "node_id": child.id,
                            "message": f"Node {child.id!r} lies completely outside clipPath #{cid} and is clipped away.",
                            "hint": f"Reposition {child.id!r} inside clipPath #{cid} or remove clip_path.",
                        }
                    )

            # 4. Precision loss (extreme coordinates or micro-dimensions)
            if bb is not None and not isinstance(child, GroupNode):
                if max(abs(bb.min_x), abs(bb.min_y), abs(bb.max_x), abs(bb.max_y)) > 100000.0:
                    issues.append(
                        {
                            "code": "precision_loss",
                            "severity": "warning",
                            "node_id": child.id,
                            "message": f"Node {child.id!r} uses extreme coordinates (> 100000), risking precision loss.",
                            "hint": "Normalize coordinates closer to the scene viewBox.",
                        }
                    )
                if 0.0 < max(bb.width, bb.height) < 0.05:
                    issues.append(
                        {
                            "code": "precision_loss",
                            "severity": "warning",
                            "node_id": child.id,
                            "message": f"Node {child.id!r} has micro-dimensions (< 0.05 units).",
                            "hint": "Scale up or remove microscopic artifacts.",
                        }
                    )

            # 5. Excessive path complexity
            if isinstance(child, PathNode) and child.d.strip():
                try:
                    ep = parse_svg_path(child.d)
                    seg_count = sum(len(sp.segments) for sp in ep.subpaths)
                    if seg_count > 300:
                        issues.append(
                            {
                                "code": "excessive_complexity",
                                "severity": "warning",
                                "node_id": child.id,
                                "message": f"Path {child.id!r} has {seg_count} segments (> 300).",
                                "hint": "Run 'simplify' to reduce redundant segments while preserving silhouette.",
                            }
                        )
                except ValueError:
                    pass

            # 6. Collect sibling stroke widths and opaque boxes for overlap/coherence checks
            if not isinstance(child, GroupNode):
                if child.style.stroke and child.style.stroke != "none" and child.style.stroke_width:
                    if child.style.stroke_width > 0:
                        stroke_widths.append((child.id, float(child.style.stroke_width)))
                if bb is not None and not bb.is_empty():
                    # Check if this opaque node completely covers an earlier sibling of same kind
                    is_opaque = (
                        child.style.fill not in (None, "none")
                        and (child.style.opacity is None or child.style.opacity >= 0.99)
                        and (child.style.fill_opacity is None or child.style.fill_opacity >= 0.99)
                    )
                    if is_opaque:
                        for prev_node, prev_bb in sibling_boxes:
                            if (
                                prev_node.kind == child.kind
                                and bb.contains_bbox(prev_bb, tolerance=0.5)
                                and prev_bb.contains_bbox(bb, tolerance=0.5)
                            ):
                                issues.append(
                                    {
                                        "code": "problematic_overlap",
                                        "severity": "warning",
                                        "node_id": child.id,
                                        "message": f"Node {child.id!r} completely overlaps identical-bounds sibling {prev_node.id!r}.",
                                        "hint": f"Remove duplicate {prev_node.id!r} or offset {child.id!r}.",
                                    }
                                )
                    sibling_boxes.append((child, bb))
            else:
                _check_container(child, c_world, eff_vis)

        # 7. Incoherent stroke widths across sibling elements (> 6x ratio)
        if len(stroke_widths) >= 2:
            min_id, min_sw = min(stroke_widths, key=lambda x: x[1])
            max_id, max_sw = max(stroke_widths, key=lambda x: x[1])
            if min_sw > 0 and (max_sw / min_sw) > 6.0:
                issues.append(
                    {
                        "code": "incoherent_strokes",
                        "severity": "info",
                        "node_id": max_id,
                        "message": (
                            f"Container {container.id!r} has wide stroke-width disparity "
                            f"({min_id}={min_sw} vs {max_id}={max_sw}, ratio={max_sw / min_sw:.1f}x)."
                        ),
                        "hint": "Harmonize stroke widths unless the contrast is an intentional hierarchy choice.",
                    }
                )

    identity = Transform2D.identity()
    for layer in scene.layers:
        if layer.visible:
            _check_container(layer, identity, True)

    # 8. Export & XML validity gate
    try:
        svg_text = export_svg(scene, pretty=False)
        ET.fromstring(svg_text)
    except Exception as exc:
        issues.append(
            {
                "code": "export_error",
                "severity": "error",
                "node_id": None,
                "message": f"SVG export or XML validation failed: {exc}",
                "hint": "Fix invalid attributes, tokens, or XML characters before delivery.",
            }
        )

    return issues
