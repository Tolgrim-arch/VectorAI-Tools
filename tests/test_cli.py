"""End-to-end tests for the agent-optimized CLI and live command discovery."""

import io
import json
from pathlib import Path

import pytest

from vectorai.cli.main import main


def test_cli_commands_discovery_json(capsys):
    rc = main(["commands", "--recursive", "--json"])
    assert rc == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["ok"] is True
    assert payload["program"] == "vectorai"
    names = {c["name"] for c in payload["command"]["commands"]}
    assert {"init", "validate", "render", "edit", "inspect", "schema", "commands", "doctor"} <= names


def test_cli_invalid_arguments_json_envelope(capsys):
    with pytest.raises(SystemExit) as exc:
        main(["render", "--json"])
    assert exc.value.code == 2
    err = json.loads(capsys.readouterr().err)
    assert err["ok"] is False
    assert err["error_code"] == "invalid_arguments"
    assert err["exit_code"] == 2


def test_cli_schema_and_doctor(capsys):
    assert main(["schema", "star", "--json"]) == 0
    schema_out = json.loads(capsys.readouterr().out)
    assert schema_out["ok"] is True
    assert schema_out["op"] == "star"
    assert "outer_r" in schema_out["spec"]["required"]

    assert main(["doctor", "--json"]) == 0
    doc_out = json.loads(capsys.readouterr().out)
    assert doc_out["ok"] is True
    assert doc_out["core_dependencies"] == []


def test_cli_full_workflow_init_render_inspect_edit(tmp_path: Path, capsys):
    recipe_path = tmp_path / "start.recipe.json"
    svg_v1 = tmp_path / "v1.svg"
    scene_v1 = tmp_path / "v1.scene.json"
    svg_v2 = tmp_path / "v2.svg"
    scene_v2 = tmp_path / "v2.scene.json"
    patch_path = tmp_path / "patch.json"

    assert main(["init", str(recipe_path), "--width", "256", "--height", "256", "--json"]) == 0
    capsys.readouterr()

    # Add a shape to the initialized recipe
    recipe = json.loads(recipe_path.read_text(encoding="utf-8"))
    recipe["ops"].append(
        {"op": "circle", "id": "orb", "cx": 128, "cy": 128, "r": 48, "fill": "#38bdf8"}
    )
    recipe_path.write_text(json.dumps(recipe), encoding="utf-8")

    assert main(["validate", str(recipe_path), "--strict", "--json"]) == 0
    val_out = json.loads(capsys.readouterr().out)
    assert val_out["valid"] is True

    assert (
        main(
            [
                "render",
                str(recipe_path),
                "-o",
                str(svg_v1),
                "--scene-out",
                str(scene_v1),
                "--json",
            ]
        )
        == 0
    )
    ren_out = json.loads(capsys.readouterr().out)
    assert svg_v1.exists()
    assert scene_v1.exists()

    assert main(["inspect", str(scene_v1), "--nodes", "--json"]) == 0
    ins_out = json.loads(capsys.readouterr().out)
    assert ins_out["ok"] is True
    assert ins_out["scene"]["visible_drawable_count"] == 1

    # Incremental edit via ops array patch
    patch_path.write_text(
        json.dumps(
            [
                {"op": "update", "target": "orb", "set": {"r": 72}},
                {"op": "restyle", "target": "orb", "fill": "#f43f5e"},
            ]
        ),
        encoding="utf-8",
    )
    assert (
        main(
            [
                "edit",
                str(scene_v1),
                "--patch",
                str(patch_path),
                "-o",
                str(svg_v2),
                "--scene-out",
                str(scene_v2),
                "--json",
            ]
        )
        == 0
    )
    edit_out = json.loads(capsys.readouterr().out)
    assert edit_out["ok"] is True
    assert edit_out["content_hash"] != ren_out["content_hash"]
    assert "#f43f5e" in svg_v2.read_text(encoding="utf-8")


def test_cli_stdin_render(tmp_path: Path, monkeypatch, capsys):
    recipe_text = json.dumps(
        {
            "schema_version": 1,
            "canvas": {"width": 100, "height": 100},
            "ops": [{"op": "rect", "id": "r", "x": 10, "y": 10, "width": 80, "height": 80, "fill": "#22c55e"}],
        }
    )
    monkeypatch.setattr("sys.stdin", io.StringIO(recipe_text))
    out_svg = tmp_path / "stdin.svg"
    assert main(["render", "-", "-o", str(out_svg), "--json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["ok"] is True
    assert out_svg.exists()
