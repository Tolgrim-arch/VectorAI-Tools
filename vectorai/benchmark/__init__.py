"""Rigorous A/B benchmarking system for VectorAI-Tools."""

from vectorai.benchmark.metrics import (
    evaluate_svg_automated,
    validate_visual_rubric,
    verify_novelty_against_repo,
)
from vectorai.benchmark.study import (
    generate_benchmark_report,
    init_benchmark_study,
    record_automated_evaluation,
    record_visual_rubric_score,
    render_ab_comparison_sheet,
)
from vectorai.benchmark.tasks import (
    BENCHMARK_TASKS,
    TASKS_BY_ID,
    VISUAL_RUBRIC_CRITERIA,
    BenchmarkBudget,
    BenchmarkTask,
    get_benchmark_task,
    list_benchmark_tasks,
)

__all__ = [
    "BENCHMARK_TASKS",
    "TASKS_BY_ID",
    "VISUAL_RUBRIC_CRITERIA",
    "BenchmarkBudget",
    "BenchmarkTask",
    "evaluate_svg_automated",
    "generate_benchmark_report",
    "get_benchmark_task",
    "init_benchmark_study",
    "list_benchmark_tasks",
    "record_automated_evaluation",
    "record_visual_rubric_score",
    "render_ab_comparison_sheet",
    "validate_visual_rubric",
    "verify_novelty_against_repo",
]
