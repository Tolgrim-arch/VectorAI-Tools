"""Non-Prescriptive Art Direction, Multi-Frame Per-Shot, and Composition Auditor.

Strictly separates:
1. `objective_errors`: verifiable technical/layout defects (accidental invisibility,
   unintended text viewport clipping, text-on-text collisions).
2. `heuristic_warnings`: contextual design heuristics (centered stack, flat type scale,
   low contrast, high vivid-hue count, linear-only easing, monotonous shot durations),
   all overridable via `intentional_exceptions` so stylistic choices are never penalized.
3. `subjective_observations`: neutral factual measurements without fake artistic scores.
"""

from __future__ import annotations

from typing import Any

from vectorai.art.layout_grid import CompositionGrid
from vectorai.color.spaces import contrast_ratio, parse_hex, rgb_to_oklch
from vectorai.inspect.composition import _collect_drawables, _resolve_hex, critique_scene
from vectorai.model.nodes import TextNode
from vectorai.model.scene import Scene


def _is_intentional_bleed(node: Any) -> bool:
    if node.metadata.get("intentional_bleed") is True:
        return True
    bleed_tags = {"bleed", "marquee", "ticker", "background_text"}
    return any(t in bleed_tags for t in getattr(node, "tags", []))


def audit_art_direction(
    scene: Scene,
    *,
    aspect_profile: str = "auto",
    timeline: Any | None = None,
    intentional_exceptions: list[str] | set[str] | None = None,
    in_transit_ids: set[str] | None = None,
) -> dict[str, Any]:
    """Audit a Scene (and optional Timeline) separating objective errors, heuristic warnings, and observations."""
    exc = {e.strip().lower() for e in (intentional_exceptions or [])}
    transit = in_transit_ids or set()
    base = critique_scene(scene)
    vp = scene.viewport_bbox
    grid = CompositionGrid(vp.width, vp.height)
    safe = grid.safe_zone(aspect_profile)
    # Ignore hidden or decorative near-transparent nodes (opacity <= 0.08)
    raw_drawables = _collect_drawables(scene)
    drawables = [
        (n, bb)
        for n, bb in raw_drawables
        if (n.style.opacity is None or float(n.style.opacity) > 0.08)
    ]
    bg_hex = _resolve_hex(scene.background, scene.palette) or "#ffffff"

    objective_errors: list[dict[str, Any]] = []
    heuristic_warnings: list[dict[str, Any]] = []
    suppressed_exceptions: list[str] = []
    in_transit_notes: list[str] = []
    top_fixes: list[str] = []

    def _warn(code: str, category: str, message: str, fix: str) -> None:
        if code in exc or category in exc:
            suppressed_exceptions.append(code)
            return
        heuristic_warnings.append({"code": code, "category": category, "message": message})
        top_fixes.append(fix)

    # 0. Objective Error: accidental invisibility (empty visible frame)
    if not drawables:
        objective_errors.append(
            {
                "code": "accidental_invisibility",
                "category": "visibility",
                "message": "No visible drawable nodes (opacity > 0.08) present in this frame.",
            }
        )

    # 1. Objective Errors: text clipping outside viewport & text-on-text collisions
    text_nodes = [(n, bb) for n, bb in drawables if isinstance(n, TextNode)]
    for tn, bb in text_nodes:
        if _is_intentional_bleed(tn):
            continue
        clips = bb.min_x < -4.0 or bb.max_x > vp.width + 4.0 or bb.min_y < -4.0 or bb.max_y > vp.height + 4.0
        if clips and bb.width < vp.width * 1.15:
            if tn.id in transit:
                in_transit_notes.append(tn.id)
            else:
                objective_errors.append(
                    {
                        "code": "text_viewport_clipping",
                        "category": "clipping",
                        "node_id": tn.id,
                        "message": f"TextNode {tn.id!r} clips outside viewport bounds during its reading interval.",
                    }
                )

    for i in range(len(text_nodes)):
        na, ba = text_nodes[i]
        for j in range(i + 1, len(text_nodes)):
            nb, bb = text_nodes[j]
            # Ignore adjacent glyphs of the same kinetic text group (share prefix)
            if na.id.rsplit("_", 1)[0] == nb.id.rsplit("_", 1)[0]:
                continue
            if ba.intersects(bb):
                objective_errors.append(
                    {
                        "code": "text_overlap_collision",
                        "category": "collision",
                        "nodes": [na.id, nb.id],
                        "message": f"TextNodes {na.id!r} and {nb.id!r} overlap.",
                    }
                )

    # 2. Heuristic: centered stack (non-prescriptive, overridable via intentional_exceptions=["powerpoint_centered_stack"])
    centered_count = 0
    cx_tol = vp.width * 0.045
    significant = [(n, bb) for n, bb in drawables if (bb.width * bb.height) / max(1.0, vp.width * vp.height) >= 0.004]
    for _n, bb in significant:
        if abs(bb.cx - vp.cx) <= cx_tol:
            centered_count += 1
    centered_ratio = centered_count / max(1, len(significant))
    powerpoint_risk = len(significant) >= 4 and centered_ratio >= 0.78
    if powerpoint_risk:
        _warn(
            "powerpoint_centered_stack",
            "composition_tension",
            f"{centered_count}/{len(significant)} major elements ({centered_ratio:.0%}) sit on the vertical centerline.",
            "Consider breaking dead-center symmetry (unless intentional) via left-aligned headlines or a 38/62 split.",
        )

    # 3. Heuristic: typographic hierarchy & contrast
    font_sizes = sorted({round(float(n.style.font_size or 16.0), 1) for n, _ in text_nodes})
    type_ratio = (max(font_sizes) / max(1.0, min(font_sizes))) if len(font_sizes) >= 2 else 1.0
    low_contrast_text: list[str] = []
    for tn, _bb in text_nodes:
        fg = _resolve_hex(tn.style.fill, scene.palette)
        if fg and contrast_ratio(fg, bg_hex) < 3.0:
            low_contrast_text.append(tn.id)

    if len(text_nodes) >= 2 and len(font_sizes) >= 2 and type_ratio < 1.55:
        _warn(
            "flat_type_hierarchy",
            "typography_hierarchy",
            f"Low typographic scale ratio ({type_ratio:.2f}x between {min(font_sizes)}px and {max(font_sizes)}px).",
            "Increase display-to-body size contrast if stronger hierarchy is desired.",
        )
    if low_contrast_text:
        _warn(
            "low_contrast_text",
            "typography_hierarchy",
            f"Text nodes with <3.0:1 contrast vs canvas background (verify if placed on a contrasting card): {low_contrast_text[:6]}.",
            f"Verify contrast on text nodes {low_contrast_text[:4]} against their immediate backing surface.",
        )

    # 4. Heuristic: vivid hue count (contextual, not a hard 60-30-10 ban)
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
        _warn(
            "palette_chaos",
            "color_discipline",
            f"Detected {len(vivid_hues)} distinct high-chroma hues competing simultaneously.",
            "Consider consolidating hues unless a maximalist/rainbow palette is intentional.",
        )

    # 5. Heuristic: negative space
    neg_space = float(base.get("negative_space_ratio", 0.5))
    if neg_space < 0.20:
        _warn(
            "cramped_frame",
            "negative_space",
            f"Low negative space ({neg_space:.0%}); frame may feel dense.",
            "Increase breathing room if mobile scannability is a priority.",
        )

    # 6. Heuristic: motion easing craft (optional Timeline)
    if timeline is not None:
        tracks = getattr(timeline, "tracks", [])
        easings = [kf.easing for tr in tracks for kf in getattr(tr, "keyframes", [])]
        non_hold = [e for e in easings if e != "hold"]
        linear_ratio = (sum(1 for e in non_hold if e == "linear") / max(1, len(non_hold))) if non_hold else 0.0
        if non_hold and linear_ratio > 0.72:
            _warn(
                "robotic_linear_motion",
                "motion_craft",
                f"{linear_ratio:.0%} of active keyframes use linear easing.",
                "Use 'spring', 'anticipation_overshoot', or 'ease_out' unless mechanical motion is intentional.",
            )

    return {
        "ok": len(objective_errors) == 0,
        "objective_errors": objective_errors,
        "heuristic_warnings": heuristic_warnings,
        "suppressed_exceptions": suppressed_exceptions,
        "subjective_observations": {
            "significant_elements": len(significant),
            "centered_ratio": round(centered_ratio, 3),
            "powerpoint_risk": powerpoint_risk,
            "font_size_tiers": font_sizes,
            "typography_scale_ratio": round(type_ratio, 2),
            "vivid_hue_count": len(vivid_hues),
            "negative_space_ratio": neg_space,
            "safe_zone": safe.to_dict(),
        },
        "top_fixes": top_fixes[:3],
        # Backward-compatible aliases for existing callers/tests
        "findings": objective_errors + heuristic_warnings,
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
    }


def audit_storyboard_shots(
    storyboard: Any,
    *,
    aspect_profile: str = "auto",
    intentional_exceptions: list[str] | set[str] | None = None,
) -> dict[str, Any]:
    """Multi-frame temporal audit across every Shot (entry, mid, exit) and inter-shot transitions."""
    from vectorai.art.storyboard import evaluate_storyboard_scene

    exc = {e.strip().lower() for e in (intentional_exceptions or [])}
    windows = storyboard.shot_windows()
    per_shot: list[dict[str, Any]] = []
    all_objective_errors: list[dict[str, Any]] = []
    sequence_warnings: list[dict[str, Any]] = []

    durations = [w["duration"] for w in windows]
    if len(durations) >= 4 and (max(durations) - min(durations)) <= 0.05 and "monotonous_shot_durations" not in exc:
        sequence_warnings.append(
            {
                "code": "monotonous_shot_durations",
                "category": "rhythm",
                "message": f"All {len(durations)} shots have nearly identical duration ({durations[0]:.2f}s).",
            }
        )

    for idx, win in enumerate(windows):
        sh = storyboard.shots[idx]
        d = win["duration"]
        # Duplicate ids are an objective error: DOM exporters (HyperFrames) resolve them differently from Python.
        seen: set[str] = set()
        dups: set[str] = set()
        for n in sh.scene.iter_nodes():
            if n.id in seen:
                dups.add(n.id)
            seen.add(n.id)
        if dups:
            all_objective_errors.append(
                {
                    "code": "duplicate_node_ids",
                    "shot": sh.id,
                    "message": f"Shot {sh.id!r} has {len(dups)} duplicated node id(s) (e.g. {sorted(dups)[:5]}); namespace instanced characters (ground_node(namespace=...)).",
                }
            )
        sample_points = [
            ("entry", round(win["start_t"] + d * 0.12, 4)),
            ("mid", round(win["start_t"] + d * 0.50, 4)),
            ("exit", round(win["start_t"] + d * 0.88, 4)),
        ]
        samples_out: list[dict[str, Any]] = []
        # Identify nodes actively translating via tx/ty tracks at a given local time
        def _active_transit_ids(local_t: float, tracks: list[Any]) -> set[str]:
            moving: set[str] = set()
            for tr in tracks:
                if tr.prop not in ("tx", "ty") or len(tr.keyframes) < 2:
                    continue
                kfs = sorted(tr.keyframes, key=lambda k: k.t)
                if kfs[0].t <= local_t < kfs[-1].t:
                    v_now = tr.evaluate(local_t)
                    v_end = kfs[-1].value
                    if abs(v_now - v_end) > 4.0:
                        moving.add(tr.target)
            return moving

        for label, t in sample_points:
            ev = evaluate_storyboard_scene(storyboard, t)
            local_t = t - win["start_t"]
            # Only allow in-transit exemption on entry/exit; mid is the reading window!
            transit_ids = _active_transit_ids(local_t, sh.timeline.tracks) if label in ("entry", "exit") else set()
            rep = audit_art_direction(
                ev,
                aspect_profile=aspect_profile,
                timeline=sh.timeline if label == "mid" else None,
                intentional_exceptions=intentional_exceptions,
                in_transit_ids=transit_ids,
            )
            for err in rep["objective_errors"]:
                all_objective_errors.append({"shot_id": sh.id, "sample": label, "t": t, **err})
            samples_out.append(
                {
                    "sample": label,
                    "t": t,
                    "objective_error_count": len(rep["objective_errors"]),
                    "heuristic_warning_count": len(rep["heuristic_warnings"]),
                    "objective_errors": rep["objective_errors"],
                    "heuristic_warnings": rep["heuristic_warnings"],
                    "observations": rep["subjective_observations"],
                }
            )
        per_shot.append(
            {
                "shot_id": sh.id,
                "narrative_role": sh.narrative_role,
                "archetype": sh.archetype,
                "window": win,
                "samples": samples_out,
            }
        )

    # Check transition boundaries
    transition_checks: list[dict[str, Any]] = []
    for idx, sh in enumerate(storyboard.shots):
        if sh.transition_out is not None:
            cut_t = windows[idx]["end_t"]
            ev = evaluate_storyboard_scene(storyboard, cut_t)
            has_tr = ev.find_node("__storyboard_transitions__") is not None
            transition_checks.append({"shot_id": sh.id, "cut_t": cut_t, "transition_kind": sh.transition_out.kind, "active_at_cut": has_tr})

    return {
        "ok": len(all_objective_errors) == 0,
        "shot_count": len(storyboard.shots),
        "total_duration": storyboard.total_duration,
        "objective_errors": all_objective_errors,
        "sequence_warnings": sequence_warnings,
        "transition_checks": transition_checks,
        "shots": per_shot,
    }
