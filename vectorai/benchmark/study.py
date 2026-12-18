"""A/B benchmark study management, blinded visual review sheets, honest reporting, and failure-to-improvement backlog."""

from __future__ import annotations

import hashlib
import io
import json
import random
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from vectorai.benchmark.metrics import evaluate_svg_automated, validate_visual_rubric
from vectorai.benchmark.tasks import BENCHMARK_TASKS, VISUAL_RUBRIC_CRITERIA, get_benchmark_task
from vectorai.preview.evaluation import _to_grayscale_rgba, _to_silhouette_rgba
from vectorai.preview.sheet import _make_backdrop, _rasterize_to_pil, _require_pillow

# Maps recurring automated failure codes to concrete engine/skill/diagnostic improvement actions.
_FAILURE_IMPROVEMENT_MAP: dict[str, dict[str, str]] = {
    "invalid_xml": {
        "area": "svg_exporter",
        "action": "Strengthen XML escaping and syntax validation before delivery.",
    },
    "embedded_raster_forbidden": {
        "area": "skills_and_policy",
        "action": "Reinforce pure-vector construction workflows and reject raster fallbacks.",
    },
    "external_remote_resource": {
        "area": "export_audit",
        "action": "Enforce offline self-contained assets in export compatibility gates.",
    },
    "broken_internal_ref": {
        "area": "diagnostics",
        "action": "Catch missing defs/use IDs before render via pre-export reference resolution.",
    },
    "missing_use_ref": {
        "area": "diagnostics",
        "action": "Validate <use> targets during recipe execution and suggest valid sibling IDs.",
    },
    "degenerate_path": {
        "area": "geometry_engine",
        "action": "Auto-sanitize zero-length segments and degenerate paths in geometry builders.",
    },
    "viewport_overflow": {
        "area": "composition_and_layout",
        "action": "Improve safe-margin framing and automatic viewBox fitting helpers.",
    },
    "unintentional_clip": {
        "area": "diagnostics",
        "action": "Highlight out-of-clip geometry early during inspect/preview passes.",
    },
    "excessive_complexity": {
        "area": "geometry_engine",
        "action": "Encourage 'simplify' / procedural curve fitting to cut bloated paths.",
    },
    "precision_loss": {
        "area": "geometry_engine",
        "action": "Normalize extreme coordinates and prune microscopic artifacts.",
    },
    "missing_required_animation": {
        "area": "animation_export",
        "action": "Provide clearer animation skill examples and default CSS @keyframes templates.",
    },
    "budget_exceeded": {
        "area": "cli_ergonomics",
        "action": "Reduce token/turn overhead using batch manifests, --compact, and targeted queries.",
    },
    "reused_repo_example": {
        "area": "benchmark_integrity",
        "action": "Disqualify copied repo assets and enforce novel construction from scratch.",
    },
}


def init_benchmark_study(
    run_dir: str | Path,
    *,
    model: str,
    task_ids: list[str] | None = None,
    seed: int = 42,
) -> dict[str, Any]:
    """Initialize a structured A/B benchmark study directory with randomized blind keys."""
    root = Path(run_dir)
    root.mkdir(parents=True, exist_ok=True)
    (root / "artifacts").mkdir(exist_ok=True)
    (root / "sheets").mkdir(exist_ok=True)

    tasks = [get_benchmark_task(tid) for tid in task_ids] if task_ids else list(BENCHMARK_TASKS)
    rng = random.Random(seed)
    blind_key: dict[str, dict[str, str]] = {}
    for t in tasks:
        if rng.random() < 0.5:
            blind_key[t.id] = {"X": "A", "Y": "B"}
        else:
            blind_key[t.id] = {"X": "B", "Y": "A"}

    manifest = {
        "schema_version": 1,
        "created_at": datetime.now(UTC).isoformat(),
        "model": model,
        "conditions": {
            "A": "Raw SVG written directly by the AI agent",
            "B": "Same AI agent using VectorAI-Tools",
        },
        "preserve_failures": True,
        "anti_cherry_picking": True,
        "seed": seed,
        "task_count": len(tasks),
        "tasks": [t.to_dict() for t in tasks],
        "visual_rubric_criteria": list(VISUAL_RUBRIC_CRITERIA),
    }
    (root / "study.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
    (root / "blind_key.json").write_text(json.dumps(blind_key, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
    if not (root / "evaluations.jsonl").exists():
        (root / "evaluations.jsonl").write_text("", encoding="utf-8")
    if not (root / "rubric_scores.jsonl").exists():
        (root / "rubric_scores.jsonl").write_text("", encoding="utf-8")

    return {
        "ok": True,
        "schema_version": 1,
        "run_dir": str(root.resolve()),
        "model": model,
        "task_count": len(tasks),
        "study_manifest": str((root / "study.json").resolve()),
        "blind_key": str((root / "blind_key.json").resolve()),
    }


def record_automated_evaluation(
    run_dir: str | Path,
    svg_path: str | Path,
    *,
    task_id: str,
    condition: str,
    model: str,
    tokens_in: int = 0,
    tokens_out: int = 0,
    iterations: int = 1,
    elapsed_ms: int = 0,
    notes: str | None = None,
) -> dict[str, Any]:
    """Evaluate a candidate SVG and append the result (including failures) to evaluations.jsonl."""
    task = get_benchmark_task(task_id)
    record = evaluate_svg_automated(
        svg_path,
        task,
        condition=condition,
        model=model,
        tokens_in=tokens_in,
        tokens_out=tokens_out,
        iterations=iterations,
        elapsed_ms=elapsed_ms,
    )
    record["recorded_at"] = datetime.now(UTC).isoformat()
    if notes:
        record["notes"] = notes

    root = Path(run_dir)
    root.mkdir(parents=True, exist_ok=True)
    log_path = root / "evaluations.jsonl"
    with log_path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, ensure_ascii=True) + "\n")
    return record


def record_visual_rubric_score(
    run_dir: str | Path,
    *,
    task_id: str,
    condition: str,
    scores: dict[str, Any],
    evaluator: str,
    blind_label: str | None = None,
    notes: str | None = None,
) -> dict[str, Any]:
    """Validate and append an independent human/VLM visual evaluation record."""
    if condition not in ("A", "B"):
        raise ValueError(f"Condition must be 'A' or 'B', got {condition!r}")
    task = get_benchmark_task(task_id)
    validated = validate_visual_rubric(scores, task)
    entry: dict[str, Any] = {
        "task_id": task.id,
        "category": task.category,
        "tier": task.tier,
        "condition": condition,
        "evaluator": evaluator,
        "blind_label": blind_label,
        "recorded_at": datetime.now(UTC).isoformat(),
        **validated,
    }
    if notes:
        entry["notes"] = notes

    root = Path(run_dir)
    root.mkdir(parents=True, exist_ok=True)
    with (root / "rubric_scores.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry, ensure_ascii=True) + "\n")
    return entry


def render_ab_comparison_sheet(
    svg_a_path: str | Path,
    svg_b_path: str | Path,
    output_png: str | Path,
    *,
    task_id: str,
    blind: bool = True,
    swap_order: bool = False,
    tile_size: int = 240,
) -> dict[str, Any]:
    """Render a side-by-side comparison sheet (Normal + Silhouette + Grayscale) for fair visual scoring."""
    Image, ImageDraw = _require_pillow()
    svg_a = Path(svg_a_path).read_text(encoding="utf-8-sig")
    svg_b = Path(svg_b_path).read_text(encoding="utf-8-sig")

    if blind:
        left = ("CONDITION X", svg_b if swap_order else svg_a)
        right = ("CONDITION Y", svg_a if swap_order else svg_b)
    else:
        left = ("CONDITION A (Raw SVG)", svg_a)
        right = ("CONDITION B (VectorAI-Tools)", svg_b)

    rows_data: list[tuple[str, list[tuple[str, Any]]]] = []
    backend = "resvg_py"
    for row_label, svg_text in (left, right):
        fg, backend = _rasterize_to_pil(svg_text, width=tile_size, height=tile_size)
        p_norm = _make_backdrop(fg.width, fg.height, "checker")
        p_norm.alpha_composite(fg)
        p_sil = _make_backdrop(fg.width, fg.height, "light")
        p_sil.alpha_composite(_to_silhouette_rgba(fg))
        p_gray = _to_grayscale_rgba(p_norm)
        rows_data.append((row_label, [("NORMAL", p_norm), ("SILHOUETTE", p_sil), ("GRAYSCALE", p_gray)]))

    pad = 16
    hdr_h = 26
    tw = tile_size
    th = tile_size
    sheet_w = pad + 3 * (tw + pad)
    sheet_h = pad + 2 * (hdr_h + th + pad) + 24

    sheet = Image.new("RGBA", (sheet_w, sheet_h), (15, 23, 42, 255))
    draw = ImageDraw.Draw(sheet)
    draw.text((pad, 8), f"BENCHMARK VISUAL REVIEW | task={task_id} | blind={blind}", fill=(226, 232, 240, 255))

    for r_idx, (r_label, panels) in enumerate(rows_data):
        y_hdr = 28 + pad + r_idx * (hdr_h + th + pad)
        y_img = y_hdr + hdr_h
        for c_idx, (p_label, img) in enumerate(panels):
            x = pad + c_idx * (tw + pad)
            draw.text((x + 2, y_hdr + 4), f"{r_label} — {p_label}", fill=(241, 245, 249, 255))
            sheet.paste(img, (x, y_img))
            draw.rectangle([x, y_img, x + img.width - 1, y_img + img.height - 1], outline=(71, 85, 105, 255), width=1)

    out = Path(output_png)
    out.parent.mkdir(parents=True, exist_ok=True)
    buf = io.BytesIO()
    sheet.save(buf, format="PNG")
    png_bytes = buf.getvalue()
    out.write_bytes(png_bytes)

    return {
        "ok": True,
        "output": str(out.resolve()),
        "task_id": task_id,
        "blind": blind,
        "width": sheet_w,
        "height": sheet_h,
        "backend": backend,
        "sha256": hashlib.sha256(png_bytes).hexdigest(),
    }


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    rows: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            rows.append(json.loads(line))
    return rows


def _mean(values: list[float]) -> float | None:
    return round(sum(values) / len(values), 3) if values else None


def generate_benchmark_report(run_dir: str | Path, *, markdown_out: str | Path | None = None) -> dict[str, Any]:
    """Aggregate ALL recorded A and B evaluations (preserving failures) and build an improvement backlog."""
    root = Path(run_dir)
    evals = _read_jsonl(root / "evaluations.jsonl")
    rubrics = _read_jsonl(root / "rubric_scores.jsonl")

    def _summarize_condition(cond: str) -> dict[str, Any]:
        c_evals = [e for e in evals if e.get("condition") == cond]
        c_rubrics = [r for r in rubrics if r.get("condition") == cond]
        valid_count = sum(1 for e in c_evals if e["automated_metrics"]["svg_valid"])
        within_budget = sum(1 for e in c_evals if e["automated_metrics"]["budget"]["within_budget"])
        novel_count = sum(1 for e in c_evals if e["automated_metrics"]["novelty"]["novelty_verified"])

        # Per-criterion visual rubric averages
        crit_means: dict[str, float | None] = {}
        for c in VISUAL_RUBRIC_CRITERIA:
            k = c["key"]
            vals = [float(r["scores"][k]) for r in c_rubrics if r["scores"].get(k) is not None]
            crit_means[k] = _mean(vals)

        return {
            "runs_total": len(c_evals),
            "svg_valid_count": valid_count,
            "svg_valid_rate": round(valid_count / len(c_evals), 4) if c_evals else None,
            "within_budget_rate": round(within_budget / len(c_evals), 4) if c_evals else None,
            "novelty_rate": round(novel_count / len(c_evals), 4) if c_evals else None,
            "automated_means": {
                "editability_score": _mean([float(e["automated_metrics"]["editability_score"]) for e in c_evals]),
                "compatibility_score": _mean([float(e["automated_metrics"]["compatibility_score"]) for e in c_evals]),
                "geometric_precision_score": _mean([float(e["automated_metrics"]["geometric_precision_score"]) for e in c_evals]),
                "total_tokens": _mean([float(e["automated_metrics"]["budget"]["total_tokens"]) for e in c_evals]),
                "iterations": _mean([float(e["automated_metrics"]["budget"]["iterations"]) for e in c_evals]),
                "elapsed_ms": _mean([float(e["automated_metrics"]["performance"]["elapsed_ms"]) for e in c_evals]),
            },
            "visual_human_evaluations": len(c_rubrics),
            "visual_human_mean": _mean([float(r["mean_score"]) for r in c_rubrics]),
            "visual_criteria_means": crit_means,
        }

    sum_a = _summarize_condition("A")
    sum_b = _summarize_condition("B")

    def _delta(va: float | None, vb: float | None) -> float | None:
        if va is None or vb is None:
            return None
        return round(vb - va, 3)

    deltas = {
        "editability_score": _delta(sum_a["automated_means"]["editability_score"], sum_b["automated_means"]["editability_score"]),
        "compatibility_score": _delta(sum_a["automated_means"]["compatibility_score"], sum_b["automated_means"]["compatibility_score"]),
        "geometric_precision_score": _delta(
            sum_a["automated_means"]["geometric_precision_score"], sum_b["automated_means"]["geometric_precision_score"]
        ),
        "visual_human_mean": _delta(sum_a["visual_human_mean"], sum_b["visual_human_mean"]),
        "total_tokens": _delta(sum_a["automated_means"]["total_tokens"], sum_b["automated_means"]["total_tokens"]),
        "iterations": _delta(sum_a["automated_means"]["iterations"], sum_b["automated_means"]["iterations"]),
    }

    # Preserve ALL poor/failed runs explicitly (anti-cherry-picking)
    failures_preserved: list[dict[str, Any]] = []
    failure_counter: Counter[str] = Counter()
    for e in evals:
        fcodes = e["automated_metrics"].get("failure_codes", [])
        if e.get("status") != "pass_technical" or fcodes:
            failures_preserved.append(
                {
                    "task_id": e["task_id"],
                    "condition": e["condition"],
                    "status": e["status"],
                    "failure_codes": fcodes,
                    "svg_path": e["svg_path"],
                }
            )
            for code in fcodes:
                failure_counter[code] += 1

    # Build recurring failure -> improvement backlog
    improvement_backlog: list[dict[str, Any]] = []
    for code, count in failure_counter.most_common():
        meta = _FAILURE_IMPROVEMENT_MAP.get(
            code,
            {"area": "general_engine", "action": f"Investigate recurring defect {code!r} and add regression tests."},
        )
        improvement_backlog.append({"failure_code": code, "occurrences": count, **meta})

    report: dict[str, Any] = {
        "ok": True,
        "schema_version": 1,
        "run_dir": str(root.resolve()),
        "generated_at": datetime.now(UTC).isoformat(),
        "conditions": {"A": sum_a, "B": sum_b},
        "deltas_B_minus_A": deltas,
        "failures_preserved_count": len(failures_preserved),
        "failures_preserved": failures_preserved,
        "improvement_backlog": improvement_backlog,
        "honesty_statement": (
            "All recorded runs (including technical failures, poor visual scores, and budget overruns) "
            "are included in aggregates. Automated metrics are strictly separated from independent "
            "human/multimodal visual evaluations."
        ),
    }

    if markdown_out:
        md_path = Path(markdown_out)
        md_path.parent.mkdir(parents=True, exist_ok=True)
        lines = [
            "# VectorAI-Tools A/B Benchmark Report",
            "",
            f"- **Run directory:** `{root}`",
            f"- **Condition A runs (Raw SVG):** {sum_a['runs_total']} | **Condition B runs (VectorAI-Tools):** {sum_b['runs_total']}",
            f"- **Preserved failures / defects:** {len(failures_preserved)}",
            "",
            "## 1. Automated Objective Metrics (A vs B)",
            "",
            "| Metric | Condition A (Raw SVG) | Condition B (VectorAI-Tools) | Delta (B - A) |",
            "| :--- | :---: | :---: | :---: |",
            f"| SVG Valid Rate | {sum_a['svg_valid_rate']} | {sum_b['svg_valid_rate']} | — |",
            f"| Editability (0..100) | {sum_a['automated_means']['editability_score']} | {sum_b['automated_means']['editability_score']} | {deltas['editability_score']} |",
            f"| Compatibility (0..100) | {sum_a['automated_means']['compatibility_score']} | {sum_b['automated_means']['compatibility_score']} | {deltas['compatibility_score']} |",
            f"| Geometric Precision (0..100) | {sum_a['automated_means']['geometric_precision_score']} | {sum_b['automated_means']['geometric_precision_score']} | {deltas['geometric_precision_score']} |",
            f"| Avg Total Tokens | {sum_a['automated_means']['total_tokens']} | {sum_b['automated_means']['total_tokens']} | {deltas['total_tokens']} |",
            f"| Avg Iterations | {sum_a['automated_means']['iterations']} | {sum_b['automated_means']['iterations']} | {deltas['iterations']} |",
            "",
            "## 2. Independent Visual / Human Rubric (1..5)",
            "",
            f"- **Condition A mean:** {sum_a['visual_human_mean']} (n={sum_a['visual_human_evaluations']})",
            f"- **Condition B mean:** {sum_b['visual_human_mean']} (n={sum_b['visual_human_evaluations']})",
            f"- **Delta (B - A):** {deltas['visual_human_mean']}",
            "",
            "## 3. Recurring Failures -> Improvement Backlog",
            "",
        ]
        if improvement_backlog:
            for item in improvement_backlog:
                lines.append(f"- `{item['failure_code']}` (x{item['occurrences']}) -> **{item['area']}**: {item['action']}")
        else:
            lines.append("- No recurring automated failures recorded in this study.")
        md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        report["markdown_output"] = str(md_path.resolve())

    return report
