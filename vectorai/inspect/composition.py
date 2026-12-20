"""Compositional, perceptual, tangent, and multi-size legibility analysis for vector scenes.

Strictly separates objective defects (e.g., accidental visual tangents, sub-pixel unreadable
micro-details) from stylistic observations (e.g., asymmetric balance, monochrome palettes,
high negative space) so the agent receives actionable facts without imposing a fixed aesthetic.
"""

from __future__ import annotations

import math
from collections import Counter
from typing import Any

from vectorai.color.harmonies import analyze_palette_contrast
from vectorai.color.spaces import contrast_ratio, parse_hex, rgb_to_oklch
from vectorai.model.geometry import BBox, Transform2D
from vectorai.model.nodes import GroupNode, TextNode, VectorNode
from vectorai.model.scene import Scene
from vectorai.model.style import resolve_paint


def _resolve_hex(raw: str | None, palette: dict[str, str]) -> str | None:
    if not raw or raw == "none":
        return None
    resolved = resolve_paint(raw, palette)
    if resolved and resolved.startswith("#") and len(resolved) in (4, 7):
        return resolved
    return None


def _collect_drawables(scene: Scene) -> list[tuple[VectorNode, BBox]]:
    out: list[tuple[VectorNode, BBox]] = []

    def _walk(node: VectorNode, parent_world: Transform2D, vis: bool) -> None:
        eff_vis = vis and node.visible
        if not eff_vis:
            return
        combined = parent_world.compose(node.transform)
        if isinstance(node, GroupNode):
            for child in node.children:
                _walk(child, combined, eff_vis)
            return
        bb = node.world_bbox(parent_world)
        if bb is not None and not bb.is_empty():
            out.append((node, bb))

    identity = Transform2D.identity()
    for layer in scene.layers:
        _walk(layer, identity, True)
    return out


def _collect_composition_objects(scene: Scene) -> list[tuple[VectorNode, BBox]]:
    """Top-level objects (children of layers): a group counts once with its union bbox.

    Tangents are a composition concern between objects; measuring every leaf part
    (pupils, straps) against every other leaf produced hundreds of false positives
    between parts hidden behind other parts.
    """
    out: list[tuple[VectorNode, BBox]] = []
    identity = Transform2D.identity()
    for layer in scene.layers:
        if not layer.visible:
            continue
        base = identity.compose(layer.transform)
        for child in layer.children:
            if not child.visible:
                continue
            bb = child.world_bbox(base)
            if bb is not None and not bb.is_empty():
                out.append((child, bb))
    return out


def detect_visual_tangents(
    drawables: list[tuple[VectorNode, BBox]],
    viewport: BBox,
    *,
    tolerance: float = 2.5,
) -> list[dict[str, Any]]:
    """Detect accidental near-kissing edges between non-overlapping elements or viewport borders."""
    tangents: list[dict[str, Any]] = []

    for node, bb in drawables:
        # Check near-kissing against viewport border (gap > 0 but <= tolerance)
        edges = [
            ("left_border", bb.min_x - viewport.min_x),
            ("right_border", viewport.max_x - bb.max_x),
            ("top_border", bb.min_y - viewport.min_y),
            ("bottom_border", viewport.max_y - bb.max_y),
        ]
        for edge_name, gap in edges:
            if 0.0 < gap <= tolerance:
                tangents.append(
                    {
                        "kind": "viewport_tangent",
                        "node_a": node.id,
                        "node_b": edge_name,
                        "gap": round(gap, 3),
                        "message": f"Node {node.id!r} nearly kisses {edge_name} (gap={gap:.2f}).",
                    }
                )

    for i in range(len(drawables)):
        na, ba = drawables[i]
        for j in range(i + 1, len(drawables)):
            nb, bb = drawables[j]
            if ba.intersects(bb):
                continue
            dx = max(0.0, bb.min_x - ba.max_x, ba.min_x - bb.max_x)
            dy = max(0.0, bb.min_y - ba.max_y, ba.min_y - bb.max_y)
            gap = math.hypot(dx, dy)
            if 0.0 <= gap <= tolerance:
                tangents.append(
                    {
                        "kind": "element_tangent",
                        "node_a": na.id,
                        "node_b": nb.id,
                        "gap": round(gap, 3),
                        "message": f"Nodes {na.id!r} and {nb.id!r} form a near-tangent (gap={gap:.2f}).",
                    }
                )
    return tangents


def analyze_legibility(
    scene: Scene,
    drawables: list[tuple[VectorNode, BBox]],
    *,
    target_sizes: tuple[int, ...] = (16, 32, 64, 128),
) -> dict[str, Any]:
    """Project stroke widths, feature sizes, and text sizes onto target pixel dimensions."""
    vp = scene.viewport_bbox
    max_dim = max(vp.width, vp.height, 1.0)
    per_size: dict[str, Any] = {}

    for px in target_sizes:
        scale = px / max_dim
        subpixel_strokes: list[str] = []
        tiny_shapes: list[str] = []
        tiny_text: list[str] = []

        for node, bb in drawables:
            if node.style.stroke and node.style.stroke != "none":
                sw = float(node.style.stroke_width if node.style.stroke_width is not None else 1.0)
                if sw * scale < 0.6:
                    subpixel_strokes.append(node.id)
            if max(bb.width, bb.height) * scale < 1.2:
                tiny_shapes.append(node.id)
            if isinstance(node, TextNode):
                fs = float(node.style.font_size or 16.0)
                if fs * scale < 5.0:
                    tiny_text.append(node.id)

        per_size[f"{px}px"] = {
            "scale_factor": round(scale, 4),
            "subpixel_strokes": subpixel_strokes,
            "tiny_shapes": tiny_shapes,
            "tiny_text": tiny_text,
            "readable_without_loss": not (subpixel_strokes or tiny_shapes or tiny_text),
        }
    return per_size


def critique_scene(
    scene: Scene,
    *,
    safe_margin_ratio: float = 0.05,
    tangent_tolerance: float = 2.5,
    target_sizes: tuple[int, ...] = (16, 32, 64, 128),
) -> dict[str, Any]:
    """Perform a comprehensive, non-prescriptive compositional & perceptual critique of a Scene."""
    vp = scene.viewport_bbox
    vp_area = max(1.0, vp.width * vp.height)
    bg_hex = _resolve_hex(scene.background, scene.palette) or "#ffffff"
    drawables = _collect_drawables(scene)

    # 1. Visual Hierarchy & Visual Weight
    weights: list[dict[str, Any]] = []
    quad_weights = {"top_left": 0.0, "top_right": 0.0, "bottom_left": 0.0, "bottom_right": 0.0}
    total_weight = 0.0
    weighted_x = 0.0
    weighted_y = 0.0
    sum_bbox_area = 0.0
    palette_hexes: list[str] = []
    if scene.background and _resolve_hex(scene.background, scene.palette):
        palette_hexes.append(_resolve_hex(scene.background, scene.palette))  # type: ignore[arg-type]

    for node, bb in drawables:
        area = bb.width * bb.height
        sum_bbox_area += area
        fill_hex = _resolve_hex(node.style.fill, scene.palette)
        stroke_hex = _resolve_hex(node.style.stroke, scene.palette)
        for hx in (fill_hex, stroke_hex):
            if hx:
                palette_hexes.append(hx)
        paint_hex = fill_hex or stroke_hex
        cr = contrast_ratio(paint_hex, bg_hex) if paint_hex else 2.0
        opacity = float(node.style.opacity if node.style.opacity is not None else 1.0)
        # Visual weight combines area, log-contrast against background, and opacity
        w = area * (0.4 + math.log2(max(1.0, cr))) * opacity
        total_weight += w
        weighted_x += bb.cx * w
        weighted_y += bb.cy * w

        q_v = "top" if bb.cy < vp.cy else "bottom"
        q_h = "left" if bb.cx < vp.cx else "right"
        quad_weights[f"{q_v}_{q_h}"] += w

        oklch_l = round(rgb_to_oklch(parse_hex(paint_hex))[0], 3) if paint_hex else None
        weights.append(
            {
                "id": node.id,
                "name": node.name,
                "kind": node.kind,
                "area_ratio": round(area / vp_area, 4),
                "contrast_vs_bg": cr,
                "oklch_L": oklch_l,
                "visual_weight": round(w, 2),
            }
        )

    weights.sort(key=lambda item: item["visual_weight"], reverse=True)

    # 2. Compositional Balance & Optical Alignment
    if total_weight > 1e-9:
        mass_cx = weighted_x / total_weight
        mass_cy = weighted_y / total_weight
        quad_norm = {k: round(v / total_weight, 3) for k, v in quad_weights.items()}
    else:
        mass_cx, mass_cy = vp.cx, vp.cy
        quad_norm = {k: 0.0 for k in quad_weights}

    offset_x = (mass_cx - vp.cx) / max(1.0, vp.width * 0.5)
    offset_y = (mass_cy - vp.cy) / max(1.0, vp.height * 0.5)
    balance_mag = math.hypot(offset_x, offset_y)
    if balance_mag <= 0.08:
        balance_style = "symmetric"
    elif balance_mag <= 0.25:
        balance_style = "gently_asymmetric"
    else:
        balance_style = "dynamic_asymmetric"

    content = scene.content_bbox()
    optical_shift = [
        round(vp.cx - mass_cx, 2),
        round(vp.cy - mass_cy, 2),
    ]

    # 3. Negative Space & Margins / Safe Area
    occupied_est = min(1.0, sum_bbox_area / vp_area)
    negative_space_ratio = round(1.0 - occupied_est, 4)
    safe_px = min(vp.width, vp.height) * max(0.0, safe_margin_ratio)
    margins = (
        {
            "left": round(content.min_x - vp.min_x, 2),
            "right": round(vp.max_x - content.max_x, 2),
            "top": round(content.min_y - vp.min_y, 2),
            "bottom": round(vp.max_y - content.max_y, 2),
            "safe_margin_threshold": round(safe_px, 2),
        }
        if content is not None
        else None
    )

    # 4. Relative Proportions & Rhythm / Repetition
    proportions: dict[str, Any] = {}
    if len(weights) >= 2 and weights[1]["visual_weight"] > 0:
        proportions["primary_to_secondary_weight_ratio"] = round(
            weights[0]["visual_weight"] / weights[1]["visual_weight"], 2
        )
    if content is not None and content.height > 0:
        proportions["content_aspect_ratio"] = round(content.width / content.height, 3)

    kind_counts = Counter(node.kind for node, _ in drawables)
    size_buckets = Counter((round(bb.width, -1), round(bb.height, -1)) for _, bb in drawables)
    repeated_sizes = sum(c for c in size_buckets.values() if c >= 2)
    rhythm = {
        "element_count": len(drawables),
        "kind_variety": len(kind_counts),
        "repeated_scale_elements": repeated_sizes,
        "repetition_ratio": round(repeated_sizes / max(1, len(drawables)), 3),
    }

    # 5. Accidental Tangents & Legibility
    objects = [(n, b) for n, b in _collect_composition_objects(scene) if b.width * b.height < 0.4 * vp_area]
    tangents = detect_visual_tangents(objects, vp, tolerance=tangent_tolerance)
    legibility = analyze_legibility(scene, drawables, target_sizes=target_sizes)
    color_report = analyze_palette_contrast(palette_hexes)

    # 6. Strictly separate Objective Defects vs Stylistic Observations
    objective_defects: list[dict[str, Any]] = []
    stylistic_observations: list[dict[str, Any]] = []

    for tg in tangents:
        objective_defects.append(
            {
                "code": tg["kind"],
                "classification": "objective_defect",
                "details": tg,
                "message": tg["message"],
            }
        )

    if margins is not None:
        for side in ("left", "right", "top", "bottom"):
            if 0.0 < margins[side] < safe_px:
                stylistic_observations.append(
                    {
                        "code": "tight_margin",
                        "classification": "stylistic_observation",
                        "side": side,
                        "margin": margins[side],
                        "message": f"Content comes within {margins[side]} units of {side} edge (safe threshold {safe_px:.1f}); intentional if full-bleed.",
                    }
                )

    if balance_style != "symmetric":
        stylistic_observations.append(
            {
                "code": "asymmetric_balance",
                "classification": "stylistic_observation",
                "balance_style": balance_style,
                "center_of_mass": [round(mass_cx, 2), round(mass_cy, 2)],
                "message": f"Visual mass is {balance_style} (offset [{offset_x:.2f}, {offset_y:.2f}]). Not an error if intentional.",
            }
        )

    if color_report["stylistic_traits"]["monochrome_or_tight_hue"] and color_report["color_count"] >= 2:
        stylistic_observations.append(
            {
                "code": "monochrome_palette",
                "classification": "stylistic_observation",
                "message": "Palette uses a monochrome or tight hue range; ensure tonal value separation carries readability.",
            }
        )

    if negative_space_ratio >= 0.7:
        stylistic_observations.append(
            {
                "code": "high_negative_space",
                "classification": "stylistic_observation",
                "negative_space_ratio": negative_space_ratio,
                "message": f"High negative space ({negative_space_ratio:.0%}); effective for minimalist compositions.",
            }
        )

    return {
        "schema_version": 1,
        "guidance_note": (
            "Metrics inform aesthetic decisions and never replace visual review. "
            "Stylistic observations are neutral descriptions, not errors."
        ),
        "hierarchy": {
            "primary_focal": weights[0]["id"] if weights else None,
            "top_elements": weights[:6],
        },
        "balance": {
            "style": balance_style,
            "visual_center_of_mass": [round(mass_cx, 2), round(mass_cy, 2)],
            "canvas_center": [round(vp.cx, 2), round(vp.cy, 2)],
            "normalized_offset": [round(offset_x, 3), round(offset_y, 3)],
            "quadrant_weights": quad_norm,
            "suggested_optical_center_shift": optical_shift,
        },
        "space": {
            "negative_space_ratio": negative_space_ratio,
            "margins": margins,
        },
        "proportions": proportions,
        "rhythm": rhythm,
        "color_perception": {
            "color_count": color_report["color_count"],
            "lightness_range": color_report["lightness_range"],
            "value_spread": color_report["value_spread"],
            "monochrome_or_tight_hue": color_report["stylistic_traits"]["monochrome_or_tight_hue"],
        },
        "legibility": legibility,
        "objective_defects": objective_defects,
        "stylistic_observations": stylistic_observations,
    }
