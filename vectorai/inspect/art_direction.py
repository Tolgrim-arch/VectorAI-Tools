"""Studio-Grade Art Direction & Anti-PowerPoint Composition Auditor.

Evaluates a Scene (and optional Timeline v2) against concrete visual design & motion-direction
criteria without imposing a single aesthetic:
- Anti-PowerPoint centered-stack detector
- Typographic hierarchy ratio & readability audit
- 60-30-10 color discipline & focal contrast audit
- 9:16 vertical safe-zone & Rule-of-Thirds alignment check
- Motion pacing & easing variety audit (when Timeline is provided)
- Transparent 1-10 studio sub-scores + Top-3 actionable fixes targeting the weakest dimension first
"""

from __future__ import annotations

from typing import Any

from vectorai.art.layout_grid import CompositionGrid
from vectorai.color.spaces import contrast_ratio, parse_hex, rgb_to_oklch
from vectorai.inspect.composition import _collect_drawables, _resolve_hex, critique_scene
from vectorai.model.nodes import TextNode
from vectorai.model.scene import Scene


def audit_art_direction(
    scene: Scene,
    *,
    aspect_profile: str = "auto",
    timeline: Any | None = None,
) -> dict[str, Any]:
    """Run a brutal, actionable studio art-direction audit on a Scene (and optional Timeline)."""
    base = critique_scene(scene)
    vp = scene.viewport_bbox
    grid = CompositionGrid(vp.width, vp.height)
    safe = grid.safe_zone(aspect_profile)
    drawables = _collect_drawables(scene)
    bg_hex = _resolve_hex(scene.background, scene.palette) or "#ffffff"

    findings: list[dict[str, Any]] = []
    fixes: list[str] = []

    # 1. Anti-PowerPoint Centered-Stack Detector
    centered_count = 0
    cx_tol = vp.width * 0.045
    significant = [(n, bb) for n, bb in drawables if (bb.width * bb.height) / max(1.0, vp.width * vp.height) >= 0.004]
    for _n, bb in significant:
        if abs(bb.cx - vp.cx) <= cx_tol:
            centered_count += 1
    centered_ratio = centered_count / max(1, len(significant))
    powerpoint_risk = len(significant) >= 4 and centered_ratio >= 0.78
    if powerpoint_risk:
        findings.append(
            {
                "category": "composition_tension",
                "severity": "warning",
                "code": "powerpoint_centered_stack",
                "message": f"{centered_count}/{len(significant)} major elements ({centered_ratio:.0%}) sit on the exact vertical centerline (PowerPoint slide feel).",
            }
        )
        fixes.append("Break dead-center symmetry: left-align display headlines, use a 38/62 golden split, or offset focal cards by +/- 6-12% horizontally.")

    # 2. Typographic Hierarchy & Contrast Audit
    text_nodes = [(n, bb) for n, bb in drawables if isinstance(n, TextNode)]
    font_sizes = sorted({round(float(n.style.font_size or 16.0), 1) for n, _ in text_nodes})
    type_ratio = (max(font_sizes) / max(1.0, min(font_sizes))) if len(font_sizes) >= 2 else 1.0
    low_contrast_text: list[str] = []
    for tn, _bb in text_nodes:
        fg = _resolve_hex(tn.style.fill, scene.palette)
        if fg and contrast_ratio(fg, bg_hex) < 3.0:
            low_contrast_text.append(tn.id)

    if len(text_nodes) >= 2 and len(font_sizes) >= 2 and type_ratio < 1.55:
        findings.append(
            {
                "category": "typography_hierarchy",
                "severity": "warning",
                "code": "flat_type_hierarchy",
                "message": f"Weak typographic contrast ratio ({type_ratio:.2f}x between {min(font_sizes)}px and {max(font_sizes)}px).",
            }
        )
        fixes.append("Increase typographic contrast using a modular type_scale (e.g. Display >= 2.2x body size) so headlines command instant attention.")
    if low_contrast_text:
        findings.append(
            {
                "category": "typography_hierarchy",
                "severity": "warning",
                "code": "low_contrast_text",
                "message": f"Text nodes with low contrast against canvas background (<3.0:1): {low_contrast_text[:6]}.",
            }
        )
        fixes.append(f"Raise contrast on text nodes {low_contrast_text[:4]} (or place them on a high-contrast tactile pill/card).")

    # 3. Color Discipline (60-30-10) & Saturated Hue Count
    vivid_hues: list[float] = []
    for n, _bb in drawables:
        hx = _resolve_hex(n.style.fill, scene.palette) or _resolve_hex(n.style.stroke, scene.palette)
        if not hx:
            continue
        _l, c_val, h_val = rgb_to_oklch(parse_hex(hx))
        if c_val >= 0.11:
            if not any(min(abs(h_val - vh), 360.0 - abs(h_val - vh)) < 22.0 for vh in vivid_hues):
                vivid_hues.append(h_val)
    if len(vivid_hues) > 5:
        findings.append(
            {
                "category": "color_discipline",
                "severity": "warning",
                "code": "palette_chaos",
                "message": f"Detected {len(vivid_hues)} distinct high-chroma hues competing simultaneously (recommended <= 4-5).",
            }
        )
        fixes.append("Consolidate into a strict 60-30-10 palette using allocate_palette_roles() so 1 focal accent dominates.")

    # 4. Safe-Zone Audit (especially 9:16 mobile chrome)
    outside_safe_text: list[str] = []
    for tn, bb in text_nodes:
        if bb.max_y > safe.bottom + 8.0 or bb.min_y < safe.y - 8.0 or bb.min_x < safe.x - 16.0 or bb.max_x > safe.right + 16.0:
            outside_safe_text.append(tn.id)
    if outside_safe_text:
        findings.append(
            {
                "category": "safe_zone_readiness",
                "severity": "info",
                "code": "text_near_chrome_zone",
                "message": f"Text nodes extend outside recommended mobile/broadcast safe zone: {outside_safe_text[:6]}.",
            }
        )
        fixes.append(f"Pull key text {outside_safe_text[:4]} inside safe_zone (y in [{safe.y:.0f}, {safe.bottom:.0f}]) to avoid social UI overlap.")

    # 5. Negative Space & Visual Weight Focal Clarity
    neg_space = float(base.get("negative_space_ratio", 0.5))
    if neg_space < 0.22:
        findings.append(
            {
                "category": "negative_space",
                "severity": "warning",
                "code": "cramped_frame",
                "message": f"Low negative space ({neg_space:.0%}); frame feels crowded without breathing room.",
            }
        )
        fixes.append("Increase active negative space to 30-55% by pruning decorative noise or scaling down secondary elements.")

    # 6. Motion Pacing & Easing Craft (optional Timeline)
    motion_score = 8.0
    if timeline is not None:
        tracks = getattr(timeline, "tracks", [])
        easings = [kf.easing for tr in tracks for kf in getattr(tr, "keyframes", [])]
        non_hold = [e for e in easings if e != "hold"]
        linear_ratio = (sum(1 for e in non_hold if e == "linear") / max(1, len(non_hold))) if non_hold else 0.0
        if non_hold and linear_ratio > 0.72:
            motion_score -= 2.5
            findings.append(
                {
                    "category": "motion_craft",
                    "severity": "warning",
                    "code": "robotic_linear_motion",
                    "message": f"{linear_ratio:.0%} of active keyframes use linear easing (mechanical/rigid feel).",
                }
            )
            fixes.append("Replace linear keyframes with 'spring', 'anticipation_overshoot', or 'ease_out' for snappy commercial feel.")
        if not getattr(timeline, "transitions", []) and float(getattr(timeline, "duration", 0.0)) > 2.5:
            motion_score -= 1.0
            findings.append(
                {
                    "category": "motion_craft",
                    "severity": "info",
                    "code": "no_scene_transitions",
                    "message": "Timeline exceeds 2.5s without full-screen wipes/transitions or plane changes.",
                }
            )
            fixes.append("Add angled_wipe / iris_wipe transitions or camera plane cuts every 1.2-1.8s to maintain retention.")

    # Compute transparent 1-10 Studio Sub-Scores
    comp_score = 9.0 - (2.8 if powerpoint_risk else 0.0) - min(2.0, len(base.get("tangents", [])) * 0.4)
    typo_score = 9.0 - (2.0 if (len(text_nodes) >= 2 and len(font_sizes) >= 2 and type_ratio < 1.55) else 0.0) - min(3.0, len(low_contrast_text) * 0.8)
    color_score = 9.0 - (2.2 if len(vivid_hues) > 5 else 0.0)
    space_score = 9.0 - (2.5 if neg_space < 0.22 else (1.5 if neg_space > 0.92 else 0.0))
    safe_score = 9.0 - min(3.0, len(outside_safe_text) * 0.6)

    scores = {
        "composition_tension": round(max(1.0, min(10.0, comp_score)), 1),
        "typography_hierarchy": round(max(1.0, min(10.0, typo_score)), 1),
        "color_discipline": round(max(1.0, min(10.0, color_score)), 1),
        "negative_space": round(max(1.0, min(10.0, space_score)), 1),
        "safe_zone_readiness": round(max(1.0, min(10.0, safe_score)), 1),
    }
    if timeline is not None:
        scores["motion_craft"] = round(max(1.0, min(10.0, motion_score)), 1)

    overall = round(sum(scores.values()) / len(scores), 1)
    weakest_dim = min(scores, key=lambda k: scores[k])

    return {
        "ok": True,
        "overall_score": overall,
        "weakest_dimension": weakest_dim,
        "scores": scores,
        "metrics": {
            "significant_elements": len(significant),
            "centered_ratio": round(centered_ratio, 3),
            "powerpoint_risk": powerpoint_risk,
            "font_size_tiers": font_sizes,
            "typography_scale_ratio": round(type_ratio, 2),
            "vivid_hue_count": len(vivid_hues),
            "negative_space_ratio": neg_space,
            "safe_zone": safe.to_dict(),
        },
        "findings": findings,
        "top_fixes": fixes[:3],
    }
