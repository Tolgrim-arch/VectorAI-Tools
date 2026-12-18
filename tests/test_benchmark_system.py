"""Tests for the rigorous A (raw SVG) vs B (VectorAI-Tools) benchmarking system."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from vectorai.benchmark import (
    BENCHMARK_TASKS,
    VISUAL_RUBRIC_CRITERIA,
    evaluate_svg_automated,
    get_benchmark_task,
    validate_visual_rubric,
)
from vectorai.cli.main import main
from vectorai.recipe.runner import run_recipe_file
from vectorai.svg.exporter import export_svg

EXAMPLES_DIR = Path(__file__).resolve().parent.parent / "examples"


def test_benchmark_suite_covers_all_18_progressive_categories(capsys) -> None:
    assert len(BENCHMARK_TASKS) == 18
    assert len(VISUAL_RUBRIC_CRITERIA) == 11
    categories = {t.category for t in BENCHMARK_TASKS}
    expected = {
        "simple_icons",
        "gestural_symbols",
        "hands_poses",
        "expressive_faces",
        "full_characters",
        "animals",
        "fantastic_creatures",
        "vehicles",
        "buildings",
        "vegetation",
        "objects_materials",
        "original_logos",
        "ui_interfaces",
        "isometric",
        "complex_scenes",
        "perspective",
        "art_styles",
        "vector_animations",
    }
    assert categories == expected
    assert all(t.unseen for t in BENCHMARK_TASKS)
    assert {t.tier for t in BENCHMARK_TASKS} == {1, 2, 3, 4, 5}

    rc = main(["benchmark", "list", "--json", "--compact"])
    assert rc == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["ok"] is True
    assert payload["count"] == 18


def test_novelty_guard_flags_reused_repo_example(tmp_path: Path) -> None:
    sc = run_recipe_file(EXAMPLES_DIR / "geometric_emblem.recipe.json").scene
    reused_svg = tmp_path / "copied_emblem.svg"
    reused_svg.write_text(export_svg(sc, pretty=False), encoding="utf-8")

    task = get_benchmark_task("t01_simple_icon")
    rec = evaluate_svg_automated(reused_svg, task, condition="B", model="test-model")
    assert rec["automated_metrics"]["novelty"]["novelty_verified"] is False
    assert "reused_repo_example" in rec["automated_metrics"]["failure_codes"]
    assert rec["status"] == "failed_technical"


def test_visual_rubric_validation_enforces_scale_and_anatomy_rule() -> None:
    base_scores = {
        "prompt_fidelity": 4,
        "silhouette_quality": 4.5,
        "recognizability": 5,
        "anatomical_accuracy": None,
        "geometric_accuracy": 4,
        "composition": 4,
        "color_quality": 4,
        "lighting_quality": 3.5,
        "stylistic_coherence": 4,
        "originality": 4,
        "finish_level": 4,
    }
    # Non-organic task allows anatomical_accuracy=None
    icon_task = get_benchmark_task("t01_simple_icon")
    res = validate_visual_rubric(base_scores, icon_task)
    assert 4.0 <= res["mean_score"] <= 4.2

    # Organic task (hands) MUST reject null anatomical_accuracy
    hands_task = get_benchmark_task("t11_hands_poses")
    with pytest.raises(ValueError, match="cannot be null"):
        validate_visual_rubric(base_scores, hands_task)

    # Out-of-range score must fail
    bad = dict(base_scores, prompt_fidelity=6)
    with pytest.raises(ValueError, match="in \\[1, 5\\]"):
        validate_visual_rubric(bad, icon_task)


def test_full_ab_study_blind_sheet_failure_preservation_and_report(tmp_path: Path, capsys) -> None:
    run_dir = tmp_path / "study_01"
    rc_init = main(
        ["benchmark", "init-run", str(run_dir), "--model", "agent-x", "--tasks", "t01_simple_icon,t18_vector_animations", "--json", "--compact"]
    )
    assert rc_init == 0
    init_data = json.loads(capsys.readouterr().out)
    assert init_data["task_count"] == 2
    assert (run_dir / "blind_key.json").exists()

    # Condition A: raw SVG with missing IDs, broken ref, and over-budget tokens (preserved as failure!)
    svg_a = tmp_path / "cond_a.svg"
    svg_a.write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" width="256" height="256">'
        '<circle cx="128" cy="128" r="80" fill="url(#missing_grad)"/>'
        "</svg>",
        encoding="utf-8",
    )
    # Condition B: clean semantic hierarchical SVG within budget
    svg_b = tmp_path / "cond_b.svg"
    svg_b.write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" width="256" height="256" viewBox="0 0 256 256">'
        '<g id="compass_body"><circle id="bezel" cx="128" cy="128" r="96" fill="#0f172a" stroke="#38bdf8" stroke-width="6"/></g>'
        '<g id="compass_needle"><polygon id="north_ptr" points="128,48 144,128 112,128" fill="#ef4444"/>'
        '<polygon id="south_ptr" points="128,208 144,128 112,128" fill="#e2e8f0"/></g>'
        "</svg>",
        encoding="utf-8",
    )

    rc_ea = main(
        [
            "benchmark",
            "evaluate",
            str(svg_a),
            "--run-dir",
            str(run_dir),
            "--task",
            "t01_simple_icon",
            "--condition",
            "A",
            "--model",
            "agent-x",
            "--tokens-in",
            "3000",
            "--tokens-out",
            "4500",
            "--iterations",
            "4",
            "--elapsed-ms",
            "25000",
            "--json",
            "--compact",
        ]
    )
    assert rc_ea == 0
    eval_a = json.loads(capsys.readouterr().out)["evaluation"]
    assert eval_a["status"] == "failed_technical"
    assert eval_a["visual_human_rubric"] is None
    assert "budget_exceeded" in eval_a["automated_metrics"]["failure_codes"]

    rc_eb = main(
        [
            "benchmark",
            "evaluate",
            str(svg_b),
            "--run-dir",
            str(run_dir),
            "--task",
            "t01_simple_icon",
            "--condition",
            "B",
            "--model",
            "agent-x",
            "--tokens-in",
            "1400",
            "--tokens-out",
            "1800",
            "--iterations",
            "2",
            "--elapsed-ms",
            "14000",
            "--json",
            "--compact",
        ]
    )
    assert rc_eb == 0
    eval_b = json.loads(capsys.readouterr().out)["evaluation"]
    assert eval_b["status"] == "pass_technical"
    assert eval_b["automated_metrics"]["editability_score"] > eval_a["automated_metrics"]["editability_score"]

    # Blinded visual comparison sheet
    sheet_png = run_dir / "sheets" / "t01.png"
    rc_sh = main(
        [
            "benchmark",
            "sheet",
            str(run_dir),
            "--task",
            "t01_simple_icon",
            "--svg-a",
            str(svg_a),
            "--svg-b",
            str(svg_b),
            "-o",
            str(sheet_png),
            "--blind",
            "--tile-size",
            "160",
            "--json",
            "--compact",
        ]
    )
    assert rc_sh == 0
    sh_data = json.loads(capsys.readouterr().out)
    assert sh_data["blind"] is True
    assert sheet_png.exists()

    # Record independent visual rubric scores for A and B
    rubric_a = tmp_path / "rubric_a.json"
    rubric_b = tmp_path / "rubric_b.json"
    rubric_a.write_text(
        json.dumps(
            {
                "prompt_fidelity": 2,
                "silhouette_quality": 2,
                "recognizability": 2,
                "anatomical_accuracy": None,
                "geometric_accuracy": 2,
                "composition": 2.5,
                "color_quality": 2,
                "lighting_quality": 2,
                "stylistic_coherence": 2,
                "originality": 2,
                "finish_level": 2,
            }
        ),
        encoding="utf-8",
    )
    rubric_b.write_text(
        json.dumps(
            {
                "prompt_fidelity": 4.5,
                "silhouette_quality": 4.5,
                "recognizability": 5,
                "anatomical_accuracy": None,
                "geometric_accuracy": 4.5,
                "composition": 4.5,
                "color_quality": 4.5,
                "lighting_quality": 4,
                "stylistic_coherence": 4.5,
                "originality": 4,
                "finish_level": 4.5,
            }
        ),
        encoding="utf-8",
    )
    assert main(["benchmark", "score", str(run_dir), "--task", "t01_simple_icon", "--condition", "A", "--rubric", str(rubric_a), "--evaluator", "human-1", "--json"]) == 0
    capsys.readouterr()
    assert main(["benchmark", "score", str(run_dir), "--task", "t01_simple_icon", "--condition", "B", "--rubric", str(rubric_b), "--evaluator", "human-1", "--json"]) == 0
    capsys.readouterr()

    # Generate final honest aggregate report + Markdown
    md_out = run_dir / "report.md"
    rc_rep = main(["benchmark", "report", str(run_dir), "-o", str(md_out), "--json", "--compact"])
    assert rc_rep == 0
    rep = json.loads(capsys.readouterr().out)
    assert rep["ok"] is True
    assert rep["conditions"]["A"]["runs_total"] == 1
    assert rep["conditions"]["B"]["runs_total"] == 1
    assert rep["deltas_B_minus_A"]["visual_human_mean"] > 0
    assert rep["failures_preserved_count"] >= 1
    assert any(item["failure_code"] == "budget_exceeded" for item in rep["improvement_backlog"])
    assert md_out.exists()
