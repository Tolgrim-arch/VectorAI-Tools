"""Tests for the specialized motion-graphics benchmark suite and 9:16 HyperFrames showcase."""

from __future__ import annotations

from pathlib import Path

from examples.hyperframes_vertical_showcase.build_showcase import build_and_render_vertical_showcase


def test_unseen_commissions_cover_all_categories() -> None:
    import vectorai.cli.main  # noqa: F401
    from vectorai.benchmark.motion_suite import get_unseen_motion_commissions

    comms = get_unseen_motion_commissions()
    cats = {c.category for c in comms}
    assert cats == {
        "cartoon_character",
        "mascot",
        "animal",
        "tech_object",
        "food",
        "icon",
        "visual_metaphor",
        "diagram",
        "cozy_element",
        "editorial_composition",
    }


def test_motion_graphics_benchmark_ab_and_limitations(tmp_path: Path) -> None:
    import vectorai.cli.main  # noqa: F401
    from vectorai.benchmark.motion_suite import run_motion_graphics_benchmark

    report = run_motion_graphics_benchmark(tmp_path)
    assert report["commission_count"] == 10
    assert report["all_temporal_stable"] is True
    assert report["all_manifests_generated"] is True
    assert len(report["known_limitations"]) >= 1
    assert (tmp_path / "benchmark_report.json").exists()

    for item in report["results"]:
        assert item["condition_a_raw_svg"]["animatable_pivots"] == 0
        assert item["condition_b_vectorai"]["animatable_parts"] >= 1
        assert item["condition_b_vectorai"]["has_manifest"] is True
        assert "immediate_recognizability" in item["artistic_review_required"]


def test_vertical_9x16_hyperframes_showcase_renders_real_frames(tmp_path: Path) -> None:
    res = build_and_render_vertical_showcase(tmp_path)
    html = Path(res["html_path"]).read_text(encoding="utf-8")
    assert 'data-width="1080" data-height="1920"' in html
    assert Path(res["mascot_manifest"]).exists()
    assert Path(res["diagram_manifest"]).exists()
    for frame in res["rendered_frames"]:
        assert Path(frame).exists() and Path(frame).stat().st_size > 0
