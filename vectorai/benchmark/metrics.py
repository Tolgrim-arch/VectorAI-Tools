"""Automated objective metrics, anti-reuse novelty guard, and independent visual/human rubric validation."""

from __future__ import annotations

import hashlib
import re
from pathlib import Path
from typing import Any
from xml.etree import ElementTree as ET

from vectorai.benchmark.tasks import VISUAL_RUBRIC_CRITERIA, BenchmarkTask
from vectorai.cli.examples import BUILTIN_EXAMPLES
from vectorai.export.compat import audit_export_compatibility
from vectorai.inspect.composition import critique_scene
from vectorai.inspect.diagnostics import inspect_scene
from vectorai.recipe.runner import run_recipe, run_recipe_file
from vectorai.svg.exporter import export_svg
from vectorai.svg.importer import import_svg_with_report

_WS_RE = re.compile(r"\s+")
_REPO_FINGERPRINTS_CACHE: dict[str, str] | None = None


def _normalize_svg_for_hash(svg_text: str) -> str:
    return _WS_RE.sub(" ", svg_text.strip())


def _svg_fingerprint(svg_text: str) -> str:
    return hashlib.sha256(_normalize_svg_for_hash(svg_text).encode("utf-8")).hexdigest()


def _repo_example_fingerprints() -> dict[str, str]:
    global _REPO_FINGERPRINTS_CACHE
    if _REPO_FINGERPRINTS_CACHE is not None:
        return _REPO_FINGERPRINTS_CACHE

    fps: dict[str, str] = {}
    for name, entry in BUILTIN_EXAMPLES.items():
        recipe = entry.get("recipe", {})
        if "ops" in recipe:
            try:
                sc = run_recipe(recipe).scene
                fps[_svg_fingerprint(export_svg(sc, pretty=False))] = f"builtin:{name}"
            except Exception:
                pass

    examples_dir = Path(__file__).resolve().parents[2] / "examples"
    if examples_dir.is_dir():
        for path in sorted(examples_dir.glob("*.recipe.json")):
            try:
                sc = run_recipe_file(path).scene
                fps[_svg_fingerprint(export_svg(sc, pretty=False))] = f"examples/{path.name}"
            except Exception:
                pass

    _REPO_FINGERPRINTS_CACHE = fps
    return fps


def verify_novelty_against_repo(svg_text: str) -> dict[str, Any]:
    """Verify the candidate SVG is not a direct copy/reuse of bundled repo examples."""
    fp = _svg_fingerprint(svg_text)
    known = _repo_example_fingerprints()
    matched = known.get(fp)
    return {
        "novelty_verified": matched is None,
        "fingerprint": fp,
        "matched_repo_asset": matched,
    }


def _compute_editability_score(root: ET.Element) -> dict[str, Any]:
    """Objective structural editability score (0..100) based on viewBox, semantic IDs, and group hierarchy."""
    drawable_tags = {"rect", "circle", "ellipse", "line", "polyline", "polygon", "path", "text", "use"}
    drawables = 0
    with_id = 0
    groups = 0
    has_viewbox = "viewBox" in root.attrib

    for el in root.iter():
        tag = el.tag.split("}", 1)[1] if "}" in el.tag else el.tag
        if tag == "g":
            groups += 1
        elif tag in drawable_tags:
            drawables += 1
            if el.attrib.get("id"):
                with_id += 1

    id_ratio = (with_id / drawables) if drawables > 0 else 0.0
    score = 0.0
    score += 20.0 if has_viewbox else 0.0
    score += 45.0 * id_ratio
    score += 25.0 if groups >= 2 else (12.0 if groups == 1 else 0.0)
    score += 10.0 if drawables >= 2 else 0.0
    return {
        "score": round(min(100.0, score), 2),
        "has_viewbox": has_viewbox,
        "group_count": groups,
        "drawable_count": drawables,
        "id_coverage_ratio": round(id_ratio, 4),
    }


def evaluate_svg_automated(
    svg_path: str | Path,
    task: BenchmarkTask,
    *,
    condition: str,
    model: str,
    tokens_in: int = 0,
    tokens_out: int = 0,
    iterations: int = 1,
    elapsed_ms: int = 0,
) -> dict[str, Any]:
    """Run all automated objective metrics on a candidate SVG without faking visual/human scores."""
    if condition not in ("A", "B"):
        raise ValueError(f"Condition must be 'A' (raw SVG) or 'B' (VectorAI-Tools), got {condition!r}")
    src = Path(svg_path).resolve()
    if not src.exists():
        raise FileNotFoundError(f"Candidate SVG not found: {src}")

    svg_text = src.read_text(encoding="utf-8-sig")
    svg_bytes = len(svg_text.encode("utf-8"))
    total_tokens = int(tokens_in) + int(tokens_out)
    budget = task.budget
    within_budget = (
        elapsed_ms <= budget.max_seconds * 1000
        and total_tokens <= budget.max_tokens
        and iterations <= budget.max_iterations
    )

    novelty = verify_novelty_against_repo(svg_text)
    failure_codes: list[str] = []
    if not novelty["novelty_verified"]:
        failure_codes.append("reused_repo_example")

    try:
        root = ET.fromstring(svg_text)
        xml_valid = True
    except ET.ParseError as exc:
        return {
            "task_id": task.id,
            "category": task.category,
            "tier": task.tier,
            "condition": condition,
            "model": model,
            "svg_path": str(src),
            "automated_metrics": {
                "svg_valid": False,
                "xml_error": str(exc),
                "editability_score": 0.0,
                "compatibility_score": 0.0,
                "geometric_precision_score": 0.0,
                "novelty": novelty,
                "performance": {"elapsed_ms": elapsed_ms, "svg_bytes": svg_bytes, "node_count": 0},
                "budget": {
                    "tokens_in": tokens_in,
                    "tokens_out": tokens_out,
                    "total_tokens": total_tokens,
                    "iterations": iterations,
                    "within_budget": within_budget,
                    "limits": budget.to_dict(),
                },
                "failure_codes": [*failure_codes, "invalid_xml"],
            },
            "visual_human_rubric": None,
            "status": "failed_invalid_svg",
        }

    editability = _compute_editability_score(root)
    scene, import_report = import_svg_with_report(svg_text)
    diag = inspect_scene(scene)
    compat = audit_export_compatibility(scene, svg_text, target_format="svg")
    comp = critique_scene(scene)

    diag_errors = int(diag["summary"]["errors"])
    diag_warnings = int(diag["summary"]["warnings"])
    geom_score = max(0.0, 100.0 - diag_errors * 25.0 - diag_warnings * 5.0)
    compat_score = max(0.0, 100.0 - len(compat["errors"]) * 35.0 - len(compat["warnings"]) * 10.0)

    has_animation = ("@keyframes" in svg_text) or any(
        (el.tag.split("}", 1)[1] if "}" in el.tag else el.tag) in ("animate", "animateTransform", "animateMotion")
        for el in root.iter()
    )
    if task.animated and not has_animation:
        failure_codes.append("missing_required_animation")

    for iss in diag["issues"]:
        if iss.get("severity") in ("error", "warning"):
            failure_codes.append(str(iss["code"]))
    for err in compat["errors"]:
        failure_codes.append(str(err["code"]))
    if not within_budget:
        failure_codes.append("budget_exceeded")

    svg_valid = xml_valid and diag["ok"] and compat["compatible"]
    status = "pass_technical" if (svg_valid and novelty["novelty_verified"] and (not task.animated or has_animation)) else "failed_technical"

    return {
        "task_id": task.id,
        "category": task.category,
        "tier": task.tier,
        "condition": condition,
        "model": model,
        "svg_path": str(src),
        "automated_metrics": {
            "svg_valid": svg_valid,
            "editability": editability,
            "editability_score": editability["score"],
            "compatibility_score": round(compat_score, 2),
            "compatibility_errors": compat["errors"],
            "compatibility_warnings": compat["warnings"],
            "geometric_precision_score": round(geom_score, 2),
            "diagnostic_summary": diag["summary"],
            "composition_telemetry": {
                "coverage_ratio": diag["bounds"]["coverage_ratio"],
                "color_count": len(diag["colors"]),
                "balance_style": comp["balance"]["style"],
                "balance_offset": comp["balance"]["normalized_offset"],
                "negative_space_ratio": comp["space"]["negative_space_ratio"],
                "value_spread": comp["color_perception"]["value_spread"],
                "objective_defect_count": len(comp["objective_defects"]),
            },
            "animated_detected": has_animation,
            "import_unsupported_count": len(import_report.get("unsupported", [])),
            "novelty": novelty,
            "performance": {
                "elapsed_ms": int(elapsed_ms),
                "svg_bytes": svg_bytes,
                "node_count": diag["scene"]["node_count"],
            },
            "budget": {
                "tokens_in": int(tokens_in),
                "tokens_out": int(tokens_out),
                "total_tokens": total_tokens,
                "iterations": int(iterations),
                "within_budget": within_budget,
                "limits": budget.to_dict(),
            },
            "failure_codes": sorted(set(failure_codes)),
        },
        # Explicitly None until evaluated independently by a human or multimodal visual judge.
        "visual_human_rubric": None,
        "status": status,
    }


def validate_visual_rubric(scores: dict[str, Any], task: BenchmarkTask) -> dict[str, Any]:
    """Validate an independent visual/human rubric score dictionary (1..5 per criterion)."""
    valid_keys = {c["key"] for c in VISUAL_RUBRIC_CRITERIA}
    cleaned: dict[str, float | None] = {}
    numeric_vals: list[float] = []

    for key in sorted(valid_keys):
        if key not in scores:
            if key == "anatomical_accuracy" and not task.organic_anatomy:
                cleaned[key] = None
                continue
            raise ValueError(f"Missing required visual rubric criterion {key!r} for task {task.id!r}")
        val = scores[key]
        if val is None:
            if key == "anatomical_accuracy" and not task.organic_anatomy:
                cleaned[key] = None
                continue
            raise ValueError(f"Criterion {key!r} cannot be null for task {task.id!r}")
        fval = float(val)
        if not (1.0 <= fval <= 5.0):
            raise ValueError(f"Criterion {key!r} must be in [1, 5], got {fval}")
        cleaned[key] = round(fval, 2)
        numeric_vals.append(fval)

    mean_score = round(sum(numeric_vals) / len(numeric_vals), 3) if numeric_vals else 0.0
    return {
        "scores": cleaned,
        "mean_score": mean_score,
        "scale": "1..5",
    }
