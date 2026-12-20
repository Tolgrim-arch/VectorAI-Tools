"""Tests for the professional illustration export system: profiles, outlines, PDF, animation, sprite sheets, variants, and compatibility."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from vectorai.cli.main import main
from vectorai.export import (
    EXPORT_PROFILES,
    audit_export_compatibility,
    convert_scene_text_to_paths,
    export_illustration,
    export_vector_pdf,
    probe_external_renderers,
)
from vectorai.model.nodes import CircleNode, GroupNode, PathNode, RectNode, TextNode
from vectorai.model.scene import Scene
from vectorai.model.style import GradientStop, LinearGradientDef, Style
from vectorai.preview.rasterizer import detect_rasterizer


def _build_demo_scene(*, with_gradient: bool = False) -> Scene:
    scene = Scene(
        width=200,
        height=200,
        palette={"bg": "#0f172a", "accent": "#38bdf8", "ink": "#f8fafc"},
    )
    if with_gradient:
        scene.defs.append(
            LinearGradientDef(
                id="grad1",
                stops=[GradientStop(offset=0.0, color="#2563eb"), GradientStop(offset=1.0, color="#06b6d4")],
            )
        )
    layer = scene.ensure_layer("main", name="Main Layer")
    badge = GroupNode(id="badge_grp", name="Badge Group")
    badge.children.append(
        RectNode(
            id="card",
            name="Card",
            x=20,
            y=20,
            width=160,
            height=160,
            rx=24,
            style=Style(fill="url(#grad1)" if with_gradient else "$bg"),
        )
    )
    badge.children.append(
        CircleNode(
            id="orb",
            name="Orb",
            cx=100,
            cy=88,
            r=34,
            style=Style(fill="$accent", stroke="$ink", stroke_width=3.0),
        )
    )
    badge.children.append(
        PathNode(
            id="arc_swoosh",
            d="M 65 92 Q 100 52 135 92",
            style=Style(fill="none", stroke="$ink", stroke_width=3.0, stroke_linecap="round"),
        )
    )
    layer.children.append(badge)
    layer.children.append(
        TextNode(
            id="title_txt",
            name="Title",
            x=100,
            y=154,
            text="DISEÑO 24",
            style=Style(fill="$ink", font_size=18, text_anchor="middle"),
        )
    )
    return scene


def test_export_profiles_list_and_editor_inkscape_labels(tmp_path: Path, capsys) -> None:
    rc = main(["export", "--list-profiles", "--json", "--compact"])
    assert rc == 0
    data = json.loads(capsys.readouterr().out)
    assert data["ok"] is True
    assert {"browser", "web-ui", "icon", "game", "print", "editor", "hyperframes"}.issubset(EXPORT_PROFILES)
    assert data["count"] >= 7

    scene = _build_demo_scene()
    ed_svg = tmp_path / "editable.svg"
    res = export_illustration(scene, ed_svg, profile="editor")
    assert res["ok"] is True
    text = ed_svg.read_text(encoding="utf-8")
    assert "inkscape:label=" in text
    assert 'inkscape:groupmode="layer"' in text
    assert 'id="badge_grp"' in text


def test_production_optimization_perceptual_equivalence(tmp_path: Path) -> None:
    if detect_rasterizer() is None:
        pytest.skip("requires an SVG rasterizer backend (vectorai-tools[preview])")
    scene = _build_demo_scene()
    out_svg = tmp_path / "prod.svg"
    res = export_illustration(
        scene,
        out_svg,
        profile="web-ui",
        optimize=True,
        verify_optimization=True,
    )
    assert res["ok"] is True
    assert res["optimized"] is True
    verif = res["optimization_verification"]
    assert verif["perceptually_equivalent"] is True
    assert verif["changed_pixel_ratio"] <= 0.002


def test_text_to_paths_conversion_eliminates_font_dependency(tmp_path: Path) -> None:
    scene = _build_demo_scene()
    outlined, count = convert_scene_text_to_paths(scene)
    assert count == 1
    assert outlined.find_node("title_txt") is not None
    assert outlined.find_node("title_txt_glyphs") is not None

    out_svg = tmp_path / "icon.svg"
    res = export_illustration(scene, out_svg, profile="icon")
    assert res["ok"] is True
    assert res["outlined_text_count"] == 1
    svg_text = out_svg.read_text(encoding="utf-8")
    assert "<text" not in svg_text
    assert 'id="title_txt_glyphs"' in svg_text


def test_native_vector_pdf_export_and_incompatibility_reporting(tmp_path: Path) -> None:
    # 1. Fully compatible vector scene (solid colors + outlined text + cubic/quad paths)
    scene_solid = _build_demo_scene(with_gradient=False)
    pdf_ok = tmp_path / "solid.pdf"
    res_ok = export_vector_pdf(scene_solid, pdf_ok, text_to_paths=True)
    assert pdf_ok.exists()
    raw = pdf_ok.read_bytes()
    assert raw.startswith(b"%PDF-1.4")
    assert raw.endswith(b"%%EOF\n")
    assert res_ok["drawn_paths"] >= 4
    assert res_ok["outlined_text_count"] == 1
    assert res_ok["incompatible_features"] == []

    # 2. Scene with gradient must honestly report partial PDF compatibility
    scene_grad = _build_demo_scene(with_gradient=True)
    pdf_grad = tmp_path / "grad.pdf"
    res_grad = export_vector_pdf(scene_grad, pdf_grad, text_to_paths=True)
    assert pdf_grad.exists()
    assert any("gradients" in feat for feat in res_grad["incompatible_features"])
    assert res_grad["warnings"]


def test_animated_svg_css_and_smil_plus_frames_and_spritesheet(tmp_path: Path, capsys) -> None:
    scene = _build_demo_scene()
    scene_path = tmp_path / "demo.scene.json"
    scene_path.write_text(json.dumps(scene.to_dict()), encoding="utf-8")

    anim_spec = {
        "duration": 1.0,
        "fps": 4,
        "iterations": "infinite",
        "tracks": [
            {"target": "orb", "property": "scale", "keyframes": [{"t": 0.0, "value": 0.9}, {"t": 0.5, "value": 1.15}, {"t": 1.0, "value": 0.9}]},
            {"target": "orb", "property": "opacity", "keyframes": [{"t": 0.0, "value": 0.6}, {"t": 1.0, "value": 1.0}]},
        ],
    }
    anim_path = tmp_path / "anim.json"
    anim_path.write_text(json.dumps(anim_spec), encoding="utf-8")

    # CSS animated SVG
    css_svg = tmp_path / "anim_css.svg"
    rc1 = main(
        ["export", str(scene_path), "-o", str(css_svg), "--profile", "browser", "--animation", str(anim_path), "--anim-mode", "css", "--json", "--compact"]
    )
    assert rc1 == 0
    css_text = css_svg.read_text(encoding="utf-8")
    assert "@keyframes va_anim_orb" in css_text
    assert "prefers-reduced-motion" in css_text
    capsys.readouterr()

    # SMIL animated SVG
    smil_svg = tmp_path / "anim_smil.svg"
    rc2 = main(
        ["export", str(scene_path), "-o", str(smil_svg), "--animation", str(anim_path), "--anim-mode", "smil", "--json", "--compact"]
    )
    assert rc2 == 0
    smil_text = smil_svg.read_text(encoding="utf-8")
    assert "<animateTransform" in smil_text
    assert "<animate" in smil_text
    capsys.readouterr()

    # PNG frame sequence
    frames_dir = tmp_path / "frames"
    rc3 = main(
        ["export", str(scene_path), "-o", str(frames_dir), "--format", "frames", "--animation", str(anim_path), "--frames", "4", "--width", "96", "--json", "--compact"]
    )
    assert rc3 == 0
    f_data = json.loads(capsys.readouterr().out)
    assert f_data["frame_count"] == 4
    assert len(f_data["files"]) == 4
    assert all(Path(p).exists() for p in f_data["files"])

    # Sprite sheet + JSON metadata
    sheet_png = tmp_path / "orb_sheet.png"
    rc4 = main(
        [
            "export",
            str(scene_path),
            "-o",
            str(sheet_png),
            "--format",
            "spritesheet",
            "--animation",
            str(anim_path),
            "--frames",
            "4",
            "--columns",
            "2",
            "--padding",
            "4",
            "--width",
            "64",
            "--json",
            "--compact",
        ]
    )
    assert rc4 == 0
    s_data = json.loads(capsys.readouterr().out)
    assert s_data["frame_count"] == 4
    assert s_data["columns"] == 2
    assert s_data["rows"] == 2
    assert Path(s_data["output"]).exists()
    meta_file = Path(s_data["metadata_output"])
    assert meta_file.exists()
    meta = json.loads(meta_file.read_text(encoding="utf-8"))
    assert len(meta["frames"]) == 4
    assert len(meta["frames"][0]["uv"]) == 4


def test_target_isolation_and_size_color_variants_cli(tmp_path: Path, capsys) -> None:
    scene = _build_demo_scene()
    scene_path = tmp_path / "demo.scene.json"
    scene_path.write_text(json.dumps(scene.to_dict()), encoding="utf-8")

    # Individual element export
    orb_svg = tmp_path / "orb_only.svg"
    rc_t = main(["export", str(scene_path), "-o", str(orb_svg), "--target", "orb", "--json", "--compact"])
    assert rc_t == 0
    t_data = json.loads(capsys.readouterr().out)
    assert t_data["target"] == "orb"
    orb_text = orb_svg.read_text(encoding="utf-8")
    assert 'id="orb"' in orb_text
    assert 'id="card"' not in orb_text

    # Batch size + color variants
    var_dir = tmp_path / "variants"
    rc_v = main(
        [
            "export",
            str(scene_path),
            "-o",
            str(var_dir),
            "--format",
            "png",
            "--sizes",
            "32,64",
            "--color-variant",
            "dark:bg=#020617,accent=#38bdf8",
            "--color-variant",
            "light:bg=#f8fafc,accent=#2563eb",
            "--json",
            "--compact",
        ]
    )
    assert rc_v == 0
    v_data = json.loads(capsys.readouterr().out)
    assert v_data["ok"] is True
    assert v_data["count"] == 4
    assert all(Path(a["output"]).exists() for a in v_data["artifacts"])


def test_audit_forbids_embedded_rasters_and_remote_urls_and_probes_external(tmp_path: Path) -> None:
    scene = _build_demo_scene()
    bad_svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100">'
        '<image id="img1" href="data:image/png;base64,AAAA" width="50" height="50"/>'
        '<use id="u1" href="https://example.com/remote.svg#foo"/>'
        "</svg>"
    )
    audit = audit_export_compatibility(scene, bad_svg)
    assert audit["compatible"] is False
    codes = {e["code"] for e in audit["errors"]}
    assert "embedded_raster_forbidden" in codes
    assert "external_remote_resource" in codes

    # External renderer compatibility probe (tests real Chrome when installed, honest status for Inkscape)
    good_svg = tmp_path / "compat_check.svg"
    export_illustration(scene, good_svg, profile="browser")
    probes = probe_external_renderers(good_svg)
    assert "inkscape" in probes
    assert "browser_chromium" in probes
    if probes["browser_chromium"]["installed"]:
        assert probes["browser_chromium"]["ok"] is True
