"""PHASE 08: one entry point for the agent's adversarial self-review of a Scene.

The engine already had several independent audits (composition critique, art
direction, lineless coherence, layer coherence) with different report shapes.
`self_review` runs them and normalizes the output into:

- `objective_errors`: verifiable defects (fix before delivering),
- `heuristic_warnings`: contextual signals (may be justified by style; say why),
- `needs_visual_judgement`: questions only a rendered look can answer,
- `weakest_area`: the area with most objective errors, else most warnings.

It never produces a quality score (project rule: no invented artistic scores).
"""

from __future__ import annotations

from collections import Counter
from typing import Any

from vectorai.model.scene import Scene

__all__ = ["self_review", "VISUAL_JUDGEMENT_CHECKLIST"]

VISUAL_JUDGEMENT_CHECKLIST: tuple[str, ...] = (
    "Does the silhouette read at thumbnail size (render --view silhouette)?",
    "Is there one clear focal point, and does the eye land on it first?",
    "Do characters sit on the ground at a believable scale (contact shadows, perspective)?",
    "Do depth planes separate (value/saturation drop with distance) without gradients or outlines?",
    "Is anything accidentally cropped, tangent, or merged with a same-value neighbour?",
    "Does the palette stay within the brief's mood; any off-key colour?",
    "For motion: do beats read (anticipation -> action -> settle) and does the camera serve the subject?",
)


def _items(report: dict[str, Any], *keys: str) -> list[Any]:
    out: list[Any] = []
    for k in keys:
        v = report.get(k)
        if isinstance(v, list):
            out.extend(v)
    return out


def _normalize(area: str, item: Any) -> dict[str, Any]:
    if isinstance(item, dict):
        d = {"area": area, **item}
        d.setdefault("message", item.get("detail") or item.get("code") or str(item))
        return d
    return {"area": area, "message": str(item)}


def self_review(
    scene: Scene,
    *,
    intentional_exceptions: list[str] | None = None,
    include_raw: bool = False,
) -> dict[str, Any]:
    """Run every applicable static audit on `scene` and return one normalized report."""
    from vectorai.diagnostics.layer_coherence import audit_layer_coherence
    from vectorai.inspect.art_direction import audit_art_direction
    from vectorai.inspect.composition import critique_scene
    from vectorai.inspect.lineless_audit import audit_lineless_coherence

    exc = list(intentional_exceptions or [])
    raw: dict[str, dict[str, Any]] = {}
    errors: list[dict[str, Any]] = []
    warnings: list[dict[str, Any]] = []
    skipped: list[dict[str, str]] = []

    def run(area: str, fn, err_keys: tuple[str, ...], warn_keys: tuple[str, ...]) -> None:
        try:
            rep = fn()
        except Exception as exc_:  # an audit failing must be reported, not hidden
            skipped.append({"area": area, "reason": f"{type(exc_).__name__}: {exc_}"})
            return
        raw[area] = rep
        errors.extend(_normalize(area, i) for i in _items(rep, *err_keys))
        warnings.extend(_normalize(area, i) for i in _items(rep, *warn_keys))

    run("composition", lambda: critique_scene(scene), ("objective_defects",), ("stylistic_observations",))
    run("art_direction", lambda: audit_art_direction(scene, intentional_exceptions=exc), ("objective_errors",), ("heuristic_warnings",))
    run("lineless", lambda: audit_lineless_coherence(scene, exceptions=exc), ("objective_violations",), ("heuristic_warnings",))
    # z-order roles are inferred from node names -> heuristic; containment/disconnection are geometric -> objective
    run("layers", lambda: audit_layer_coherence(scene), ("containment_violations", "disconnections"), ("z_order_violations",))

    ids = Counter(n.id for n in scene.iter_nodes() if n.id)
    dups = sorted(i for i, c in ids.items() if c > 1)
    if dups:
        errors.append({"area": "structure", "code": "duplicate_node_ids", "message": f"{len(dups)} duplicated id(s), e.g. {dups[:5]}; use ground_node(namespace=...) / namespace_ids."})

    by_err = Counter(e["area"] for e in errors)
    by_warn = Counter(w["area"] for w in warnings)
    weakest = (by_err.most_common(1) or by_warn.most_common(1) or [(None, 0)])[0][0]
    out: dict[str, Any] = {
        "ok": not errors,
        "objective_errors": errors,
        "heuristic_warnings": warnings,
        "counts": {"objective_errors": dict(by_err), "heuristic_warnings": dict(by_warn)},
        "weakest_area": weakest,
        "audits_skipped": skipped,
        "needs_visual_judgement": list(VISUAL_JUDGEMENT_CHECKLIST),
        "note": "No quality score is computed. Render and look (preview --sheet / --view silhouette) before delivering.",
    }
    if include_raw:
        out["raw"] = raw
    return out
