"""Tests for standard SVG import into the editable Scene model."""

import json
from pathlib import Path

from vectorai.cli.main import main
from vectorai.model.nodes import CircleNode, RectNode
from vectorai.recipe.runner import run_recipe_file
from vectorai.svg.exporter import export_svg
from vectorai.svg.importer import import_svg

RAW_SVG = """<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="320" height="240" viewBox="0 0 320 240">
  <title>Imported Sample</title>
  <defs>
    <linearGradient id="g1" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#38bdf8" />
      <stop offset="100%" stop-color="#6366f1" />
    </linearGradient>
  </defs>
  <g id="hero" transform="translate(10 20)">
    <rect id="card" x="0" y="0" width="120" height="80" rx="8" style="fill: url(#g1); stroke: #ffffff; stroke-width: 2" />
    <circle id="dot" cx="60" cy="40" r="16" fill="#facc15" />
  </g>
</svg>
"""


def test_import_svg_preserves_structure_styles_and_transforms():
    scene = import_svg(RAW_SVG)
    assert scene.width == 320.0
    assert scene.height == 240.0
    assert scene.title == "Imported Sample"
    assert len(scene.defs) == 1
    assert scene.defs[0].id == "g1"

    card = scene.find_node("card")
    dot = scene.find_node("dot")
    assert isinstance(card, RectNode)
    assert isinstance(dot, CircleNode)
    assert card.style.fill == "url(#g1)"
    assert card.style.stroke == "#ffffff"
    assert card.style.stroke_width == 2.0
    assert dot.r == 16.0

    # Layer transform preserved in world bbox
    bbox = scene.content_bbox()
    assert bbox is not None
    assert bbox.min_x == 10.0
    assert bbox.min_y == 20.0


def test_export_import_roundtrip_and_cli_import(tmp_path: Path, capsys):
    repo_root = Path(__file__).resolve().parent.parent
    res = run_recipe_file(repo_root / "examples" / "geometric_emblem.recipe.json")
    svg_path = tmp_path / "emblem.svg"
    svg_path.write_text(export_svg(res.scene), encoding="utf-8")

    scene_out = tmp_path / "imported.scene.json"
    assert main(["import", str(svg_path), "-o", str(scene_out), "--json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["ok"] is True
    assert scene_out.exists()

    # Imported scene can immediately be edited incrementally
    patch = tmp_path / "patch.json"
    patch.write_text(
        json.dumps([{"op": "restyle", "target": "center_star", "fill": "#22c55e"}]),
        encoding="utf-8",
    )
    edited_svg = tmp_path / "edited.svg"
    assert main(["edit", str(scene_out), "--patch", str(patch), "-o", str(edited_svg), "--json"]) == 0
    assert "#22c55e" in edited_svg.read_text(encoding="utf-8")
