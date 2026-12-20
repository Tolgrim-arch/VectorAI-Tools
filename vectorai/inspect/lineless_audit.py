"""Artistic coherence audit for the Lineless Flat Art profile.

Strictly separates:
- ``objective_violations``: direct breaches of the selected lineless profile
  (e.g. gradient fills, blur filters, systematic outer outlines across filled bodies).
- ``heuristic_warnings``: contextual observations requiring artistic judgment.
- ``justified_exceptions``: explicitly authorized exceptions and legitimate internal
  expressive/structural strokes (brows, mouths, veins, folds, symbols).

Never invents numeric artistic quality/beauty scores and never mutates the scene.
"""

from __future__ import annotations

from typing import Any

from vectorai.color.profiles import VisualIdentityProfile
from vectorai.model.nodes import GroupNode, LayerNode, LineNode, PolylineNode, TextNode, VectorNode
from vectorai.model.scene import Scene
from vectorai.model.style import FilterDef, LinearGradientDef, RadialGradientDef

_INTERNAL_STROKE_KEYWORDS = (
    "brow",
    "mouth",
    "smile",
    "eye",
    "lash",
    "vein",
    "fold",
    "crease",
    "whisker",
    "detail",
    "line",
    "accent",
    "stitch",
    "seam",
    "expression",
    "internal",
    "symbol",
)


def _is_legitimate_internal_stroke(node: VectorNode) -> bool:
    """Return True when a stroked node is an internal expressive/structural line rather than an outer outline."""
    if isinstance(node, (LineNode, PolylineNode)):
        return True
    fill = (node.style.fill or "").strip().lower()
    if fill in ("", "none"):
        return True
    tags = {t.lower() for t in node.tags}
    if tags & {"internal_detail", "expression", "structural_line", "symbolic_line"}:
        return True
    ident = f"{node.id} {node.name or ''}".lower()
    return any(k in ident for k in _INTERNAL_STROKE_KEYWORDS)


def audit_lineless_coherence(
    scene: Scene,
    *,
    profile: VisualIdentityProfile | None = None,
    exceptions: list[str] | None = None,
) -> dict[str, Any]:
    """Audit a Scene against the professional lineless flat art profile."""
    exc_set = {e.lower() for e in (exceptions or [])}
    if profile is not None:
        raw_exc = profile.constraints_and_exceptions.get("justified_exceptions", [])
        exc_set.update(str(e).lower() for e in raw_exc)
    if isinstance(scene.metadata.get("lineless_exceptions"), list):
        exc_set.update(str(e).lower() for e in scene.metadata["lineless_exceptions"])

    objective_violations: list[dict[str, Any]] = []
    heuristic_warnings: list[dict[str, Any]] = []
    justified_exceptions: list[dict[str, Any]] = []

    # 1. Check defs for gradients and blur filters
    gradient_ids: set[str] = set()
    blur_filter_ids: set[str] = set()
    for item in scene.defs:
        if isinstance(item, (LinearGradientDef, RadialGradientDef)):
            gradient_ids.add(item.id)
            if "gradients" in exc_set or item.id.lower() in exc_set:
                justified_exceptions.append(
                    {"code": "gradient_exception", "target": item.id, "reason": "Authorized by exceptions."}
                )
            else:
                objective_violations.append(
                    {
                        "code": "gradient_used",
                        "target": item.id,
                        "message": f"Gradient def {item.id!r} violates lineless flat solid-color policy.",
                        "hint": "Replace gradient with solid flat-color planes (e.g. build_flat_volume / build_material_ramp) or declare a justified exception.",
                    }
                )
        elif isinstance(item, FilterDef):
            raw_filter = str(item.to_dict())
            if "gaussianblur" in raw_filter.lower() or "dropshadow" in raw_filter.lower():
                blur_filter_ids.add(item.id)
                if "blur_shadows" in exc_set or item.id.lower() in exc_set:
                    justified_exceptions.append(
                        {"code": "blur_exception", "target": item.id, "reason": "Authorized by exceptions."}
                    )
                else:
                    objective_violations.append(
                        {
                            "code": "blurred_shadow_or_filter",
                            "target": item.id,
                            "message": f"Blur/drop-shadow filter {item.id!r} is incompatible with crisp flat shading.",
                            "hint": "Use solid flat shadow shapes (build_cast_shadow / build_contact_shadow) instead of blur filters.",
                        }
                    )

    # 2. Inspect drawable nodes for systematic outer outlines vs legitimate internal strokes
    filled_shapes = 0
    outlined_filled_shapes: list[str] = []
    for node in scene.iter_nodes():
        if isinstance(node, (LayerNode, GroupNode, TextNode)):
            continue
        fill = (node.style.fill or "").strip()
        stroke = (node.style.stroke or "").strip()
        stroke_w = node.style.stroke_width or 0.0

        has_fill = bool(fill) and fill.lower() != "none"
        has_stroke = bool(stroke) and stroke.lower() != "none" and stroke_w > 0

        if has_fill:
            filled_shapes += 1

        if has_stroke:
            if _is_legitimate_internal_stroke(node):
                justified_exceptions.append(
                    {
                        "code": "internal_expressive_stroke",
                        "target": node.id,
                        "reason": "Permitted internal expressive/structural stroke.",
                    }
                )
            elif "outer_outlines" in exc_set or node.id.lower() in exc_set:
                justified_exceptions.append(
                    {
                        "code": "outer_outline_exception",
                        "target": node.id,
                        "reason": "Authorized by exceptions.",
                    }
                )
            elif has_fill:
                outlined_filled_shapes.append(node.id)

    if filled_shapes > 0 and outlined_filled_shapes:
        ratio = len(outlined_filled_shapes) / filled_shapes
        if ratio >= 0.5 and len(outlined_filled_shapes) >= 2:
            objective_violations.append(
                {
                    "code": "systematic_outer_outlines",
                    "targets": outlined_filled_shapes,
                    "message": (
                        f"Systematic outer outlines detected on {len(outlined_filled_shapes)}/{filled_shapes} "
                        "filled shapes."
                    ),
                    "hint": "Remove outer strokes and separate forms via chromatic/value contrast, or tag legitimate internal details.",
                }
            )
        else:
            heuristic_warnings.append(
                {
                    "code": "occasional_filled_stroke",
                    "targets": outlined_filled_shapes,
                    "message": (
                        f"Stroke present on {len(outlined_filled_shapes)} filled shape(s): {outlined_filled_shapes}. "
                        "Verify whether these are intentional internal/structural accents."
                    ),
                }
            )

    return {
        "ok": len(objective_violations) == 0,
        "profile": profile.name if profile is not None else "lineless_flat_default",
        "art_direction": scene.metadata.get("art_direction", "lineless_flat_art"),
        "objective_violations": objective_violations,
        "heuristic_warnings": heuristic_warnings,
        "justified_exceptions": justified_exceptions,
        "summary": {
            "filled_shapes": filled_shapes,
            "outlined_filled_shapes": len(outlined_filled_shapes),
            "gradient_defs": len(gradient_ids),
            "blur_filter_defs": len(blur_filter_ids),
        },
    }


def audit_storyboard_lineless_coherence(
    storyboard: Any,
    *,
    profile: VisualIdentityProfile | None = None,
    exceptions: list[str] | None = None,
) -> dict[str, Any]:
    """Audit all shots of a Storyboard for lineless coherence and cross-shot consistency."""
    per_shot: list[dict[str, Any]] = []
    cross_shot_warnings: list[dict[str, Any]] = []
    directions_seen: set[str] = set()

    for shot in storyboard.shots:
        res = audit_lineless_coherence(shot.scene, profile=profile, exceptions=exceptions)
        directions_seen.add(res["art_direction"])
        per_shot.append({"shot_id": shot.id, **res})

    if len(directions_seen) > 1:
        cross_shot_warnings.append(
            {
                "code": "cross_shot_art_direction_drift",
                "message": f"Multiple art directions detected across shots: {sorted(directions_seen)}.",
            }
        )

    all_ok = all(s["ok"] for s in per_shot)
    return {
        "ok": all_ok,
        "shot_count": len(per_shot),
        "shots": per_shot,
        "cross_shot_warnings": cross_shot_warnings,
    }


__all__ = [
    "audit_lineless_coherence",
    "audit_storyboard_lineless_coherence",
]
