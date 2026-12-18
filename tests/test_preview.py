"""Tests for PNG preview rasterization and multi-panel visual review sheets."""

import json
from pathlib import Path

import pytest

from vectorai.cli.main import main

pytest.importorskip("resvg_py")
PIL = pytest.importorskip("PIL")


def test_cli_preview_single_and_review_sheet(tmp_path: Path, capsys):
    repo_root = Path(__file__).resolve().parent.parent
    base_recipe = repo_root / "examples" / "geometric_emblem.recipe.json"
    patch_recipe = repo_root / "examples" / "geometric_emblem_patch.recipe.json"

    single_png = tmp_path / "single.png"
    rc = main(
        [
            "preview",
            str(base_recipe),
            "-o",
            str(single_png),
            "--width",
            "256",
            "--bg",
            "checker",
            "--grid",
            "64",
            "--bboxes",
            "--ids",
            "--json",
        ]
    )
    assert rc == 0
    single_out = json.loads(capsys.readouterr().out)
    assert single_out["ok"] is True
    assert single_out["mode"] == "single"
    assert single_out["width"] == 256
    assert single_png.exists()

    # 3-panel review sheet with --against comparison
    sheet_png = tmp_path / "review_sheet.png"
    rc2 = main(
        [
            "preview",
            str(patch_recipe),
            "--against",
            str(base_recipe),
            "-o",
            str(sheet_png),
            "--width",
            "256",
            "--json",
        ]
    )
    assert rc2 == 0
    sheet_out = json.loads(capsys.readouterr().out)
    assert sheet_out["ok"] is True
    assert sheet_out["mode"] == "review_sheet"
    assert sheet_out["panels"] == ["BEFORE", "AFTER", "ANNOTATED"]
    assert sheet_out["changed_pixel_ratio"] > 0.0
    assert sheet_png.exists()
