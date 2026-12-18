"""Tests for perceptual color theory, composition critique, and visual evaluation sheets."""

import json
from pathlib import Path

import pytest

from vectorai.cli.main import main
from vectorai.color import (
    contrast_ratio,
    describe_color,
    gamut_map_oklch,
    generate_harmony,
    generate_lighting_ramp,
    generate_palette,
    parse_hex,
    perceptual_variations,
    plan_tonal_planes,
    rgb_to_hsl,
    rgb_to_hsv,
    rgb_to_oklab,
    rgb_to_oklch,
)
from vectorai.inspect.composition import critique_scene
from vectorai.model.nodes import CircleNode, RectNode, TextNode
from vectorai.model.scene import Scene
from vectorai.model.style import Style


def test_color_spaces_and_gamut_mapping():
    rgb = parse_hex("#38bdf8")
    hsl = rgb_to_hsl(rgb)
    hsv = rgb_to_hsv(rgb)
    lab = rgb_to_oklab(rgb)
    lch = rgb_to_oklch(rgb)
    assert 190.0 < hsl[0] < 210.0
    assert 190.0 < hsv[0] < 210.0
    assert 0.7 < lab[0] < 0.85
    assert lch[1] > 0.1

    # Extreme out-of-gamut chroma (C=0.45) must map smoothly into sRGB while preserving L and h
    mapped_rgb, mapped_lch, was_oog = gamut_map_oklch(0.7, 0.45, 145.0)
    assert was_oog is True
    assert all(0.0 <= c <= 1.0 for c in mapped_rgb)
    assert mapped_lch[0] == pytest.approx(0.7, abs=1e-4)
    assert mapped_lch[2] == pytest.approx(145.0, abs=1e-2)
    assert mapped_lch[1] < 0.45

    assert contrast_ratio("#000000", "#ffffff") == pytest.approx(21.0)
    desc = describe_color("#38bdf8")
    assert desc["hex"] == "#38bdf8"


def test_harmonies_palettes_ramps_planes_and_variations():
    tri = generate_harmony("#38bdf8", scheme="triadic")
    assert len(tri) == 3
    mono = generate_harmony("#38bdf8", scheme="monochromatic", steps=5)
    assert len(mono) == 5

    pal_lim = generate_palette("#38bdf8", mode="limited")
    pal_ext = generate_palette("#38bdf8", mode="extended", dark_mode=True)
    assert {"bg", "surface", "primary", "secondary", "accent", "ink"} <= set(pal_lim["roles"])
    assert "ramps" in pal_ext

    ramp = generate_lighting_ramp("#38bdf8", steps=5)
    assert len(ramp) == 5
    # Verify lightness increases monotonically from shadow to highlight
    l_vals = [rgb_to_oklch(parse_hex(c))[0] for c in ramp]
    assert l_vals == sorted(l_vals)

    planes = plan_tonal_planes("#38bdf8", planes=3, dark_background=True)
    assert [p["plane"] for p in planes] == ["background", "midground", "foreground"]
    assert planes[0]["oklch_L"] < planes[1]["oklch_L"] < planes[2]["oklch_L"]

    v1 = perceptual_variations("#38bdf8", count=4, seed=7)
    v2 = perceptual_variations("#38bdf8", count=4, seed=7)
    assert v1 == v2


def test_composition_critique_separates_objective_defects_from_stylistic_choices():
    # Intentionally asymmetric monochrome scene with an accidental 1px visual tangent and tiny text
    scene = Scene(width=400, height=400, background="#0f172a")
    scene.add_node(RectNode(id="hero", x=30, y=40, width=120, height=160, style=Style(fill="#1d4ed8")))
    # Nearly kisses 'hero' on x (150 vs 151 -> 1px accidental tangent!)
    scene.add_node(CircleNode(id="kissing_orb", cx=181, cy=120, r=30, style=Style(fill="#3b82f6")))
    scene.add_node(TextNode(id="micro_lbl", x=50, y=240, text="TINY", style=Style(fill="#93c5fd", font_size=12)))

    report = critique_scene(scene, tangent_tolerance=2.5, target_sizes=(16, 64))
    assert report["hierarchy"]["primary_focal"] == "hero"
    assert report["balance"]["style"] in ("gently_asymmetric", "dynamic_asymmetric")

    # Asymmetric balance and monochrome palette MUST be stylistic_observations, NOT objective_defects
    defect_codes = {d["code"] for d in report["objective_defects"]}
    obs_codes = {o["code"] for o in report["stylistic_observations"]}
    assert "element_tangent" in defect_codes
    assert "asymmetric_balance" in obs_codes
    assert "asymmetric_balance" not in defect_codes
    assert "monochrome_palette" in obs_codes
    assert "monochrome_palette" not in defect_codes

    # Multi-size legibility detects micro_lbl unreadable at 16px
    assert "micro_lbl" in report["legibility"]["16px"]["tiny_text"]


def test_cli_color_critique_and_preview_eval(tmp_path: Path, capsys):
    assert main(["color", "gamut", "0.7", "0.45", "145", "--json"]) == 0
    gam_out = json.loads(capsys.readouterr().out)
    assert gam_out["was_out_of_gamut"] is True

    assert main(["color", "ramp", "#38bdf8", "--steps", "5", "--json"]) == 0
    ramp_out = json.loads(capsys.readouterr().out)
    assert len(ramp_out["ramp"]) == 5

    repo_root = Path(__file__).resolve().parent.parent
    emblem = repo_root / "examples" / "geometric_emblem.recipe.json"

    assert main(["critique", str(emblem), "--json"]) == 0
    crit_out = json.loads(capsys.readouterr().out)
    assert crit_out["ok"] is True
    assert "objective_defects" in crit_out and "stylistic_observations" in crit_out

    pytest.importorskip("resvg_py")
    pytest.importorskip("PIL")
    eval_png = tmp_path / "eval_sheet.png"
    assert main(["preview", str(emblem), "-o", str(eval_png), "--eval", "--width", "160", "--json"]) == 0
    eval_out = json.loads(capsys.readouterr().out)
    assert eval_out["mode"] == "evaluation"
    assert eval_out["panels"] == ["LIGHT", "DARK", "GRAYSCALE (VALUES)", "SILHOUETTE"]
    assert eval_png.exists()
