"""Tests for Phase 3 vector effects: filters, masks, patterns, calligraphic strokes, and SVG optimization."""

import json
from pathlib import Path
from xml.etree import ElementTree as ET

from vectorai.cli.main import main
from vectorai.inspect.diagnostics import inspect_scene
from vectorai.recipe.runner import run_recipe, run_recipe_file
from vectorai.svg.exporter import export_svg
from vectorai.svg.optimizer import optimize_svg


def test_filter_mask_pattern_and_diagnostics():
    recipe = {
        "schema_version": 1,
        "canvas": {"width": 256, "height": 256},
        "defs": [
            {
                "kind": "pattern",
                "id": "dots",
                "width": 16,
                "height": 16,
                "children": [{"kind": "circle", "cx": 8, "cy": 8, "r": 3, "fill": "#38bdf8"}],
            },
            {
                "kind": "mask",
                "id": "fade_mask",
                "children": [{"kind": "rect", "x": 0, "y": 0, "width": 256, "height": 256, "fill": "#ffffff"}],
            },
            {
                "kind": "filter",
                "id": "shadow",
                "effect": "drop_shadow",
                "dx": 0,
                "dy": 6,
                "std_deviation": 4,
                "flood_color": "#000000",
                "flood_opacity": 0.4,
            },
        ],
        "ops": [
            {
                "op": "rect",
                "id": "card",
                "x": 32,
                "y": 32,
                "width": 192,
                "height": 192,
                "rx": 16,
                "fill": "url(#dots)",
                "mask": "fade_mask",
                "filter": "shadow",
            },
            {
                "op": "calligraphic_stroke",
                "id": "brush",
                "points": [[48, 180], [128, 80], [208, 180]],
                "widths": [4, 20, 4],
                "fill": "#f43f5e",
            },
        ],
    }
    res = run_recipe(recipe)
    assert res.warnings == []

    diag = inspect_scene(res.scene)
    assert diag["ok"] is True
    assert diag["summary"]["errors"] == 0
    assert diag["summary"]["warnings"] == 0

    svg = export_svg(res.scene)
    root = ET.fromstring(svg)
    assert root.find(".//{http://www.w3.org/2000/svg}pattern[@id='dots']") is not None
    assert root.find(".//{http://www.w3.org/2000/svg}mask[@id='fade_mask']") is not None
    assert root.find(".//{http://www.w3.org/2000/svg}filter[@id='shadow']") is not None
    card = root.find(".//*[@id='card']")
    assert card is not None
    assert card.attrib["mask"] == "url(#fade_mask)"
    assert card.attrib["filter"] == "url(#shadow)"


def test_svg_optimizer_and_cli_optimize(tmp_path: Path, capsys):
    raw_svg = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100" viewBox="0 0 100 100">\n'
        '  <defs />\n'
        '  <g id="empty_layer" data-layer="true" />\n'
        '  <g id="main" data-name="Main" data-layer="true">\n'
        '    <rect id="r1" x="10" y="10" width="80" height="80" fill="#22c55e" />\n'
        '  </g>\n'
        '</svg>\n'
    )
    opt = optimize_svg(raw_svg)
    assert "empty_layer" not in opt
    assert "data-name" not in opt
    assert "data-layer" not in opt
    assert "<defs" not in opt
    assert len(opt) < len(raw_svg)

    in_file = tmp_path / "in.svg"
    out_file = tmp_path / "out.svg"
    in_file.write_text(raw_svg, encoding="utf-8")

    assert main(["optimize", str(in_file), "-o", str(out_file), "--json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["ok"] is True
    assert payload["after_bytes"] < payload["before_bytes"]
    assert out_file.exists()


def test_editorial_badge_example_runs_cleanly():
    repo_root = Path(__file__).resolve().parent.parent
    res = run_recipe_file(repo_root / "examples" / "editorial_badge.recipe.json")
    assert res.warnings == []
    diag = inspect_scene(res.scene)
    assert diag["ok"] is True
