"""Tests for autonomous agent CLI ergonomics: discovery, compact mode, examples, create, export, batch, and error codes."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from vectorai.cli.discovery import EXIT_CODES
from vectorai.cli.main import main
from vectorai.preview.rasterizer import detect_rasterizer


def test_commands_discovery_compact_and_contract(capsys) -> None:
    rc = main(["commands", "--json", "--compact"])
    assert rc == 0
    raw = capsys.readouterr().out.strip()
    # Compact mode must be single-line minified JSON
    assert "\n" not in raw
    payload = json.loads(raw)
    assert payload["ok"] is True
    assert payload["contract"]["interactive_prompts"] is False
    assert payload["contract"]["offline_capable"] is True
    assert payload["contract"]["exit_codes"] == EXIT_CODES

    cmd_names = {c["name"] for c in payload["command"]["commands"]}
    for required in (
        "commands",
        "schema",
        "examples",
        "skills",
        "create",
        "edit",
        "render",
        "inspect",
        "validate",
        "diff",
        "export",
        "batch",
        "doctor",
    ):
        assert required in cmd_names


def test_examples_list_read_and_copy(tmp_path: Path, capsys) -> None:
    rc = main(["examples", "--json", "--compact"])
    assert rc == 0
    out = capsys.readouterr().out.strip()
    assert "\n" not in out
    data = json.loads(out)
    assert data["ok"] is True
    assert data["count"] >= 4
    names = {e["name"] for e in data["examples"]}
    assert {"minimal-icon", "incremental-patch", "boolean-badge", "batch-pipeline"}.issubset(names)

    dest = tmp_path / "copied.recipe.json"
    rc2 = main(["examples", "minimal-icon", "--copy", str(dest), "--json", "--compact"])
    assert rc2 == 0
    data2 = json.loads(capsys.readouterr().out)
    assert data2["ok"] is True
    assert Path(data2["output"]).exists()
    assert data2["content"]["schema_version"] == 1


def test_skills_read_alias_and_doctor_metadata(capsys) -> None:
    rc = main(["skills", "read", "hands-feet", "--section", "1", "--json", "--compact"])
    assert rc == 0
    raw = capsys.readouterr().out.strip()
    assert "\n" not in raw
    data = json.loads(raw)
    assert data["ok"] is True
    assert data["skill"]["name"] == "hands-feet"
    assert data["content"]

    rc_doc = main(["doctor", "--json", "--compact"])
    assert rc_doc == 0
    doc = json.loads(capsys.readouterr().out)
    assert doc["ok"] is True
    assert doc["offline_ready"] is True
    assert doc["skills_count"] >= 27
    assert doc["examples_count"] >= 4
    assert doc["warnings"] == []
    assert doc["errors"] == []


def test_create_and_export_svg_png_and_scene(tmp_path: Path, capsys) -> None:
    if detect_rasterizer() is None:
        pytest.skip("requires an SVG rasterizer backend (vectorai-tools[preview])")
    recipe_path = tmp_path / "icon.recipe.json"
    rc = main(["create", str(recipe_path), "--from-example", "minimal-icon", "--json", "--compact"])
    assert rc == 0
    c_data = json.loads(capsys.readouterr().out)
    assert c_data["ok"] is True
    assert Path(c_data["output"]).exists()

    # Export to optimized SVG
    svg_out = tmp_path / "icon.svg"
    rc_svg = main(["export", str(recipe_path), "-o", str(svg_out), "--optimize", "--json", "--compact"])
    assert rc_svg == 0
    svg_data = json.loads(capsys.readouterr().out)
    assert svg_data["ok"] is True
    assert svg_data["format"] == "svg"
    assert svg_data["optimized"] is True
    assert svg_out.exists()

    # Export to PNG (auto-inferred from extension)
    png_out = tmp_path / "icon.png"
    rc_png = main(["export", str(recipe_path), "-o", str(png_out), "--width", "128", "--json", "--compact"])
    assert rc_png == 0
    png_data = json.loads(capsys.readouterr().out)
    assert png_data["ok"] is True
    assert png_data["format"] == "png"
    assert png_out.exists()

    # Export to canonical scene JSON
    scene_out = tmp_path / "icon.scene.json"
    rc_sc = main(["export", str(recipe_path), "-o", str(scene_out), "--json", "--compact"])
    assert rc_sc == 0
    sc_data = json.loads(capsys.readouterr().out)
    assert sc_data["ok"] is True
    assert sc_data["format"] == "scene"
    assert scene_out.exists()


def test_batch_pipeline_single_invocation_and_error_isolation(tmp_path: Path, capsys) -> None:
    recipe_file = tmp_path / "demo.recipe.json"
    svg_file = tmp_path / "demo.svg"
    scene_file = tmp_path / "demo.scene.json"
    manifest_file = tmp_path / "pipeline.json"

    manifest = {
        "schema_version": 1,
        "steps": [
            {"id": "step_create", "argv": ["create", str(recipe_file), "--from-example", "minimal-icon", "--force"]},
            {"id": "step_validate", "argv": ["validate", str(recipe_file)]},
            {"id": "step_render", "argv": ["render", str(recipe_file), "-o", str(svg_file), "--scene-out", str(scene_file)]},
            {"id": "step_inspect", "argv": ["inspect", str(scene_file)]},
        ],
    }
    manifest_file.write_text(json.dumps(manifest), encoding="utf-8")

    rc = main(["batch", str(manifest_file), "--json", "--compact"])
    assert rc == 0
    report = json.loads(capsys.readouterr().out)
    assert report["ok"] is True
    assert report["total_steps"] == 4
    assert report["succeeded"] == 4
    assert report["failed"] == 0
    assert report["errors"] == []
    assert len(report["results"]) == 4
    assert svg_file.exists()
    assert scene_file.exists()

    # Verify stop-on-error stops cleanly and reports structured error
    bad_manifest = tmp_path / "bad_pipeline.json"
    bad_manifest.write_text(
        json.dumps(
            {
                "steps": [
                    {"id": "missing_step", "argv": ["validate", str(tmp_path / "does_not_exist.json")]},
                    {"id": "skipped_step", "argv": ["doctor"]},
                ]
            }
        ),
        encoding="utf-8",
    )
    rc_bad = main(["batch", str(bad_manifest), "--json", "--compact"])
    assert rc_bad == 1
    bad_report = json.loads(capsys.readouterr().out)
    assert bad_report["ok"] is False
    assert bad_report["executed"] == 1
    assert bad_report["failed"] == 1
    assert bad_report["errors"][0]["step"] == "missing_step"
    assert bad_report["errors"][0]["exit_code"] == EXIT_CODES["file_not_found"]


def test_consistent_error_codes_and_actionable_hints(tmp_path: Path, capsys) -> None:
    # 1. FileNotFoundError -> exit code 3 (file_not_found)
    rc_nf = main(["validate", str(tmp_path / "missing.json"), "--json", "--compact"])
    assert rc_nf == EXIT_CODES["file_not_found"]
    err_nf = json.loads(capsys.readouterr().err)
    assert err_nf["ok"] is False
    assert err_nf["error_code"] == "file_not_found"
    assert err_nf["hint"]
    assert err_nf["errors"][0]["code"] == "file_not_found"

    # 2. FileExistsError -> exit code 4 (file_exists)
    existing = tmp_path / "exists.recipe.json"
    existing.write_text("{}", encoding="utf-8")
    rc_fe = main(["create", str(existing), "--json", "--compact"])
    assert rc_fe == EXIT_CODES["file_exists"]
    err_fe = json.loads(capsys.readouterr().err)
    assert err_fe["error_code"] == "file_exists"
    assert "--force" in err_fe["hint"]

    # 3. JSONDecodeError -> exit code 5 (invalid_json)
    broken = tmp_path / "broken.json"
    broken.write_text("{not valid json", encoding="utf-8")
    rc_ij = main(["validate", str(broken), "--json", "--compact"])
    assert rc_ij == EXIT_CODES["invalid_json"]
    err_ij = json.loads(capsys.readouterr().err)
    assert err_ij["error_code"] == "invalid_json"
    assert "line" in err_ij["hint"]

    # 4. ValueError -> exit code 6 (validation_error)
    rc_ve = main(["examples", "nonexistent-example", "--json", "--compact"])
    assert rc_ve == EXIT_CODES["validation_error"]
    err_ve = json.loads(capsys.readouterr().err)
    assert err_ve["error_code"] == "validation_error"
    assert err_ve["hint"]


def test_every_builtin_example_recipe_renders(tmp_path: Path, capsys) -> None:
    from vectorai.cli.examples import list_examples

    for entry in list_examples():
        name = entry["name"] if isinstance(entry, dict) else entry
        recipe_path = tmp_path / f"{name}.recipe.json"
        rc = main(["create", str(recipe_path), "--from-example", name, "--json", "--compact"])
        assert rc == 0, name
        data = json.loads(recipe_path.read_text(encoding="utf-8"))
        if "ops" not in data or "canvas" not in data:
            continue  # batch manifests / patches are not standalone recipes
        if any(op.get("op") == "boolean" for op in data["ops"]):
            pytest.importorskip("shapely")
        rc = main(["render", str(recipe_path), "-o", str(tmp_path / f"{name}.svg"), "--json", "--compact"])
        assert rc == 0, f"builtin example {name!r} failed to render: {capsys.readouterr().err}"
