"""Unit and CLI tests for Art Direction Layout Grids and Anti-PowerPoint Auditor."""

from __future__ import annotations

import json
from pathlib import Path

from vectorai.art.layout_grid import (
    CompositionGrid,
    allocate_palette_roles,
    spatial_blueprint,
    type_scale,
)
from vectorai.art.motion_engine import Keyframe, Timeline, Track
from vectorai.cli.main import main as cli_main
from vectorai.inspect.art_direction import audit_art_direction
from vectorai.model.nodes import CircleNode, LayerNode, RectNode, TextNode
from vectorai.model.scene import Scene
from vectorai.model.style import Style


def test_composition_grid_and_all_spatial_blueprints() -> None:
    grid = CompositionGrid(540, 960, columns=6, rows=12)
    safe = grid.safe_zone("vertical_9_16")
    assert safe.width < 540 and safe.height < 960
    assert len(grid.thirds_points()) == 4
    cell = grid.cell(0, 0, col_span=3, row_span=2)
    assert cell.width > 100 and cell.height > 80

    for arch in ("asymmetric_editorial", "rule_of_thirds_hero", "split_screen_tension", "diagonal_dynamic", "framing_depth"):
        bp = spatial_blueprint(arch, 540, 960)
        assert bp["archetype"] == arch
        assert "zones" in bp and "guidance" in bp


def test_type_scale_and_oklch_60_30_10_palette_roles() -> None:
    sc = type_scale(20.0, ratio="perfect_fourth")
    assert sc["display"]["font_size"] > sc["h1"]["font_size"] > sc["body"]["font_size"] > sc["caption"]["font_size"]

    roles = allocate_palette_roles(["#111827", "#faf7f0", "#58cc02", "#ff4b4b", "#ffc800"])
    assert roles["rule"] == "60-30-10"
    assert roles["dominant_ground_60"] in ("#111827", "#faf7f0")
    assert roles["ink_on_ground_contrast"] >= 4.5


def test_art_direction_auditor_detects_powerpoint_stack_and_linear_motion() -> None:
    # Deliberately bad PowerPoint-style centered stack with flat type hierarchy
    bad_scene = Scene(
        width=540,
        height=960,
        background="#111827",
        layers=[
            LayerNode(
                id="main",
                children=[
                    TextNode(id="t1", text="TITLE", x=270, y=200, style=Style(fill="#ffffff", font_size=32, text_anchor="middle")),
                    RectNode(id="r1", x=220, y=300, width=100, height=100, style=Style(fill="#38bdf8")),
                    CircleNode(id="c1", cx=270, cy=500, r=45, style=Style(fill="#f43f5e")),
                    TextNode(id="t2", text="Subtitle", x=270, y=640, style=Style(fill="#ffffff", font_size=26, text_anchor="middle")),
                ],
            )
        ],
    )
    linear_tl = Timeline(
        duration=4.0,
        tracks=[
            Track(target="r1", prop="tx", keyframes=[Keyframe(0.0, 0.0, "linear"), Keyframe(4.0, 100.0, "linear")]),
        ],
    )
    report = audit_art_direction(bad_scene, timeline=linear_tl)
    assert report["metrics"]["powerpoint_risk"] is True
    codes = {f["code"] for f in report["findings"]}
    assert "powerpoint_centered_stack" in codes
    assert "flat_type_hierarchy" in codes
    assert "robotic_linear_motion" in codes
    assert len(report["top_fixes"]) >= 1


def test_cli_art_direct_subcommands(tmp_path: Path) -> None:
    scene = Scene(
        width=540,
        height=960,
        background="#111827",
        layers=[
            LayerNode(
                id="main",
                children=[
                    TextNode(id="h1", text="BUILD.", x=44, y=240, style=Style(fill="#ffffff", font_size=84)),
                    TextNode(id="cap", text="Python & AI", x=44, y=320, style=Style(fill="#58cc02", font_size=22)),
                    RectNode(id="card", x=100, y=420, width=380, height=200, rx=24, ry=24, style=Style(fill="#faf7f0")),
                ],
            )
        ],
    )
    s_path = tmp_path / "scene.json"
    s_path.write_text(json.dumps(scene.to_dict()), encoding="utf-8")

    assert cli_main(["art-direct", "grid", "--archetype", "split_screen_tension", "--json"]) == 0
    assert cli_main(["art-direct", "type-scale", "--base", "20", "--ratio", "golden", "--json"]) == 0
    assert cli_main(["art-direct", "palette-roles", "#111827", "#faf7f0", "#58cc02", "#ff4b4b", "--json"]) == 0
    assert cli_main(["art-direct", "audit", "--scene", str(s_path), "--json"]) == 0
