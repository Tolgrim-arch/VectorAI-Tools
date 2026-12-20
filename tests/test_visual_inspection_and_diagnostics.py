"""Tests for advanced visual inspection views, diff maps, contact sheets, and extended diagnostics."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from vectorai.cli.main import main
from vectorai.inspect import inspect_scene
from vectorai.model.nodes import CircleNode, GroupNode, PathNode, RectNode, TextNode, UseNode
from vectorai.model.scene import Scene
from vectorai.model.style import ClipPathDef, Style
from vectorai.preview import (
    VALID_VIEW_MODES,
    build_nodes_and_handles_svg,
    build_wireframe_svg,
    crop_scene_region,
    isolate_scene_target,
    render_contact_sheet,
    render_diff_comparison_sheet,
    render_view_png,
)
from vectorai.recipe.runner import run_recipe_file

EXAMPLES_DIR = Path(__file__).resolve().parent.parent / "examples"


def _sample_scene() -> Scene:
    scene = Scene(width=200, height=200, background="#ffffff")
    layer = scene.ensure_layer("art")
    grp = GroupNode(id="badge_group")
    grp.children.append(
        CircleNode(
            id="core_circle",
            cx=100,
            cy=100,
            r=55,
            style=Style(fill="#2563eb", stroke="#1e293b", stroke_width=3.0),
        )
    )
    grp.children.append(
        PathNode(
            id="curve_wave",
            d="M 55 105 C 75 65 125 145 145 95",
            style=Style(fill="none", stroke="#f59e0b", stroke_width=4.0),
        )
    )
    layer.children.append(grp)
    layer.children.append(
        RectNode(
            id="corner_tag",
            x=150,
            y=150,
            width=36,
            height=30,
            rx=6,
            ry=6,
            style=Style(fill="#10b981"),
        )
    )
    return scene


def test_all_preview_view_modes_and_backdrops(tmp_path: Path) -> None:
    scene = _sample_scene()
    for view in sorted(VALID_VIEW_MODES):
        out = tmp_path / f"view_{view}.png"
        meta = render_view_png(scene, out, view=view, width=256, background="light")
        assert out.exists()
        assert out.stat().st_size > 200
        assert meta["view"] == view
        assert meta["width"] == 256
        assert meta["sha256"]

    for bg in ("light", "dark", "checker", "transparent"):
        out = tmp_path / f"bg_{bg}.png"
        meta = render_view_png(scene, out, view="normal", width=160, background=bg)
        assert out.exists()
        assert meta["background"] == bg


def test_wireframe_and_nodes_svg_generation() -> None:
    scene = _sample_scene()
    wf_svg = build_wireframe_svg(scene)
    assert 'fill="none"' in wf_svg
    assert 'stroke="#0284c7"' in wf_svg

    nodes_svg = build_nodes_and_handles_svg(scene)
    assert "__vectorai_nodes_overlay__" in nodes_svg
    # Cubic Bezier in curve_wave must generate dashed handle lines, blue handle dots, and red anchor squares
    assert "stroke-dasharray=" in nodes_svg
    assert 'fill="#0ea5e9"' in nodes_svg
    assert 'stroke="#e11d48"' in nodes_svg


def test_target_isolation_and_region_zoom(tmp_path: Path) -> None:
    scene = _sample_scene()
    isolated_el = isolate_scene_target(scene, "corner_tag", auto_crop=True, crop_pad=8.0)
    assert isolated_el.find_node("corner_tag") is not None
    assert isolated_el.find_node("core_circle") is None
    assert isolated_el.width < scene.width

    isolated_grp = isolate_scene_target(scene, "badge_group", auto_crop=True, crop_pad=10.0)
    assert isolated_grp.find_node("core_circle") is not None
    assert isolated_grp.find_node("curve_wave") is not None
    assert isolated_grp.find_node("corner_tag") is None

    cropped = crop_scene_region(scene, (40, 40, 120, 120))
    assert cropped.view_box == (40.0, 40.0, 120.0, 120.0)

    out_target = tmp_path / "target.png"
    meta_t = render_view_png(scene, out_target, view="nodes", target_id="badge_group", width=240)
    assert out_target.exists()
    assert meta_t["target"] == "badge_group"

    out_region = tmp_path / "region.png"
    meta_r = render_view_png(scene, out_region, view="wireframe", region=(40, 40, 120, 120), width=240)
    assert out_region.exists()
    assert meta_r["region"] == [40.0, 40.0, 120.0, 120.0]


def test_diff_map_comparison_changed_and_identical(tmp_path: Path) -> None:
    scene_a = _sample_scene()
    scene_b = Scene.from_dict(scene_a.to_dict())
    tag = scene_b.find_node("corner_tag")
    assert isinstance(tag, RectNode)
    tag.style.fill = "#ef4444"
    tag.x = 130.0

    diff_changed = tmp_path / "diff_changed.png"
    meta_changed = render_diff_comparison_sheet(scene_b, scene_a, diff_changed, width=256)
    assert diff_changed.exists()
    assert meta_changed["changed_pixels"] > 0
    assert meta_changed["changed_pixel_ratio"] > 0.0
    assert meta_changed["panels"] == ["BEFORE", "AFTER", "DIFF MAP", "ANNOTATED"]

    diff_same = tmp_path / "diff_same.png"
    meta_same = render_diff_comparison_sheet(scene_a, scene_a, diff_same, width=256)
    assert diff_same.exists()
    assert meta_same["changed_pixels"] == 0
    assert meta_same["changed_pixel_ratio"] == 0.0


def test_contact_sheet_api_and_cli(tmp_path: Path, capsys) -> None:
    pytest.importorskip("shapely")
    s1 = run_recipe_file(EXAMPLES_DIR / "geometric_emblem.recipe.json").scene
    s2 = run_recipe_file(EXAMPLES_DIR / "geometric_emblem_patch.recipe.json").scene
    s3 = run_recipe_file(EXAMPLES_DIR / "mechanical_gear.recipe.json").scene

    out_api = tmp_path / "contact_api.png"
    meta = render_contact_sheet(
        [("emblem_v1", s1), ("emblem_v2", s2), ("gear", s3)],
        out_api,
        tile_width=180,
        columns=3,
        background="light",
    )
    assert out_api.exists()
    assert meta["count"] == 3
    assert meta["columns"] == 3
    assert meta["rows"] == 1

    out_cli = tmp_path / "contact_cli.png"
    rc = main(
        [
            "contact-sheet",
            str(EXAMPLES_DIR / "geometric_emblem.recipe.json"),
            str(EXAMPLES_DIR / "geometric_emblem_patch.recipe.json"),
            str(EXAMPLES_DIR / "mechanical_gear.recipe.json"),
            "-o",
            str(out_cli),
            "--tile-width",
            "160",
            "--columns",
            "2",
            "--bg",
            "dark",
            "--json",
        ]
    )
    assert rc == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["ok"] is True
    assert payload["count"] == 3
    assert payload["rows"] == 2
    assert out_cli.exists()


def test_cli_preview_views_target_region_and_diff_map(tmp_path: Path, capsys) -> None:
    s1 = _sample_scene()
    s2 = Scene.from_dict(s1.to_dict())
    circle = s2.find_node("core_circle")
    assert isinstance(circle, CircleNode)
    circle.r = 70.0

    p1 = tmp_path / "v1.scene.json"
    p2 = tmp_path / "v2.scene.json"
    p1.write_text(json.dumps(s1.to_dict()), encoding="utf-8")
    p2.write_text(json.dumps(s2.to_dict()), encoding="utf-8")

    # Nodes view with target isolation
    out_nodes = tmp_path / "cli_nodes.png"
    rc = main(
        [
            "preview",
            str(p1),
            "-o",
            str(out_nodes),
            "--view",
            "nodes",
            "--target",
            "badge_group",
            "--width",
            "200",
            "--json",
        ]
    )
    assert rc == 0
    data = json.loads(capsys.readouterr().out)
    assert data["ok"] is True
    assert data["view"] == "nodes"
    assert data["target"] == "badge_group"
    assert out_nodes.exists()

    # Region zoom
    out_reg = tmp_path / "cli_region.png"
    rc = main(
        [
            "preview",
            str(p1),
            "-o",
            str(out_reg),
            "--region",
            "20,20,160,160",
            "--view",
            "wireframe",
            "--width",
            "200",
            "--json",
        ]
    )
    assert rc == 0
    data_r = json.loads(capsys.readouterr().out)
    assert data_r["ok"] is True
    assert data_r["region"] == [20.0, 20.0, 160.0, 160.0]

    # Diff map comparison
    out_diff = tmp_path / "cli_diff.png"
    rc = main(
        [
            "preview",
            str(p2),
            "--against",
            str(p1),
            "--diff-map",
            "-o",
            str(out_diff),
            "--width",
            "200",
            "--json",
        ]
    )
    assert rc == 0
    data_d = json.loads(capsys.readouterr().out)
    assert data_d["ok"] is True
    assert data_d["panels"] == ["BEFORE", "AFTER", "DIFF MAP", "ANNOTATED"]
    assert data_d["changed_pixels"] > 0
    assert out_diff.exists()


def test_extended_diagnostics_all_categories() -> None:
    scene = Scene(width=200, height=200)
    scene.defs.append(
        ClipPathDef(
            id="small_clip",
            children=[{"kind": "rect", "x": 0, "y": 0, "width": 40, "height": 40}],
        )
    )
    layer = scene.ensure_layer("main")

    # 1. missing_use_ref
    layer.children.append(UseNode(id="dangling_use", href="nonexistent_node", x=10, y=10))

    # 2. accidentally_invisible (opacity=0 and fill_opacity=0 with no stroke)
    layer.children.append(
        RectNode(id="ghost_opacity", x=10, y=10, width=20, height=20, style=Style(fill="#111", opacity=0.0))
    )
    layer.children.append(
        RectNode(id="ghost_fill", x=40, y=10, width=20, height=20, style=Style(fill="#111", fill_opacity=0.0))
    )

    # 3. unintentional_clip (outside small_clip [0..40, 0..40])
    layer.children.append(
        RectNode(
            id="clipped_out",
            x=120,
            y=120,
            width=30,
            height=30,
            style=Style(fill="#2563eb", clip_path="url(#small_clip)"),
        )
    )

    # 4. precision_loss (extreme coordinate + micro-dimension)
    layer.children.append(
        CircleNode(id="far_away", cx=250000, cy=10, r=5, style=Style(fill="#ef4444"))
    )
    layer.children.append(
        RectNode(id="micro_dot", x=10, y=60, width=0.01, height=0.01, style=Style(fill="#000"))
    )

    # 5. excessive_complexity (> 300 path segments)
    long_d = "M 10 10 " + " ".join(f"L {10 + (i % 50)} {10 + (i // 50)}" for i in range(1, 320))
    layer.children.append(PathNode(id="dense_path", d=long_d, style=Style(fill="none", stroke="#000", stroke_width=1)))

    # 6. problematic_overlap (identical bounds opaque sibling)
    layer.children.append(RectNode(id="box_bottom", x=60, y=60, width=40, height=40, style=Style(fill="#94a3b8")))
    layer.children.append(RectNode(id="box_top", x=60, y=60, width=40, height=40, style=Style(fill="#334155")))

    # 7. incoherent_strokes (> 6x ratio across siblings)
    layer.children.append(
        CircleNode(id="thin_stroke", cx=20, cy=150, r=10, style=Style(fill="none", stroke="#000", stroke_width=0.5))
    )
    layer.children.append(
        CircleNode(id="thick_stroke", cx=60, cy=150, r=10, style=Style(fill="none", stroke="#000", stroke_width=8.0))
    )

    report = inspect_scene(scene)
    issues = report["issues"]
    by_code: dict[str, list[dict]] = {}
    for iss in issues:
        by_code.setdefault(iss["code"], []).append(iss)

    assert "missing_use_ref" in by_code
    assert by_code["missing_use_ref"][0]["node_id"] == "dangling_use"
    assert by_code["missing_use_ref"][0]["severity"] == "error"
    assert by_code["missing_use_ref"][0].get("hint")

    invis_ids = {iss["node_id"] for iss in by_code.get("accidentally_invisible", [])}
    assert {"ghost_opacity", "ghost_fill"}.issubset(invis_ids)

    assert "unintentional_clip" in by_code
    assert by_code["unintentional_clip"][0]["node_id"] == "clipped_out"

    prec_ids = {iss["node_id"] for iss in by_code.get("precision_loss", [])}
    assert {"far_away", "micro_dot"}.issubset(prec_ids)

    assert "excessive_complexity" in by_code
    assert by_code["excessive_complexity"][0]["node_id"] == "dense_path"

    assert "problematic_overlap" in by_code
    assert by_code["problematic_overlap"][0]["node_id"] == "box_top"

    assert "incoherent_strokes" in by_code
    assert by_code["incoherent_strokes"][0]["node_id"] == "thick_stroke"


def test_export_error_diagnostic_catches_invalid_xml() -> None:
    scene = Scene(width=100, height=100)
    layer = scene.ensure_layer("main")
    # Control character \x00 is illegal in XML 1.0 and must trigger export_error
    layer.children.append(TextNode(id="bad_text", x=10, y=50, text="Hello\x00World", style=Style(fill="#000")))

    report = inspect_scene(scene)
    codes = {iss["code"] for iss in report["issues"]}
    assert "export_error" in codes
    assert report["ok"] is False
