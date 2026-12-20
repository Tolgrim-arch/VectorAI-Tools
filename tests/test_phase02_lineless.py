"""Phase 02 tests: Lineless Flat Art profile, perceptual OKLCH palettes, flat shading, and coherence audit."""

from __future__ import annotations

import json
import subprocess
import sys

import pytest

import vectorai as va
from vectorai.model.style import GradientStop, LinearGradientDef


def test_default_lineless_propagation_in_style_bible_and_production() -> None:
    bible = va.StyleBible()
    assert bible.aesthetic_direction == "lineless_flat_art"

    prod = va.Production("phase02_demo", width=512, height=512, background="#faf7f2")
    assert prod.style_bible is not None
    assert prod.style_bible.aesthetic_direction == "lineless_flat_art"
    assert prod.style_bible.identity_profile is not None

    scene = prod.create_scene("hero")
    assert scene.metadata.get("art_direction") == "lineless_flat_art"
    assert "identity_profile" in scene.metadata

    # Explicit alternative style is still preserved
    custom_bible = va.StyleBible(name="ink_comic", aesthetic_direction="inked_cel_comic")
    custom_prod = va.Production("comic", style_bible=custom_bible)
    custom_scene = custom_prod.create_scene("panel1")
    assert custom_scene.metadata.get("art_direction") == "inked_cel_comic"


def test_perceptual_oklch_material_ramp_depth_planes_and_palette() -> None:
    ramp = va.build_material_ramp("#d96b43")
    assert set(ramp.keys()) >= {
        "base",
        "shadow_primary",
        "shadow_secondary",
        "highlight_flat",
        "rim_light",
        "contact_shadow",
        "detail_accent",
    }
    assert ramp["base"] == "#d96b43"
    assert ramp["shadow_primary"] != ramp["base"]
    assert ramp["highlight_flat"] != ramp["base"]

    planes = va.build_depth_plane_colors("#2b5853", atmosphere_hex="#f3eee5", planes=4)
    assert len(planes) == 4
    assert len(set(planes)) == 4

    pal = va.build_semantic_flat_palette(
        background="#faf7f2",
        primary="#d96b43",
        secondary="#2a9d8f",
        accent="#e9c46a",
    )
    assert pal["bg"] == "#faf7f2"
    assert "primary_shadow" in pal
    assert "secondary_light" in pal
    assert "contrast_ink" in pal


def test_build_flat_volume_and_lineless_audit_clean_scene() -> None:
    pytest.importorskip("shapely")
    profile = va.lineless_flat_profile("clean_test")
    scene = va.Scene(width=400, height=400, background="#faf7f2")
    scene.add_layer("subject")
    scene.add_node(
        va.PathNode(
            id="mochi_body",
            d=va.organic_blob_d(200, 210, 95, 78, lobes=6, seed=9),
            style=va.Style(fill="#8ab17d"),
        ),
        layer_id="subject",
    )
    va.build_flat_volume(scene, "mochi_body", include_contact_shadow=True, layer_id="subject")
    # Legitimate internal expressive stroke (must NOT be flagged as violation)
    scene.add_node(
        va.PathNode(
            id="mochi_smile",
            d=va.organic_curve_d([(182, 215), (200, 226), (218, 215)], closed=False),
            style=va.Style(fill="none", stroke="#264653", stroke_width=3.5, stroke_linecap="round"),
        ),
        layer_id="subject",
    )

    audit = va.audit_lineless_coherence(scene, profile=profile)
    assert audit["ok"] is True
    assert audit["objective_violations"] == []
    assert any(e["code"] == "internal_expressive_stroke" for e in audit["justified_exceptions"])


def test_lineless_audit_detects_gradients_systematic_outlines_and_respects_exceptions() -> None:
    scene = va.Scene(width=300, height=300, background="#ffffff")
    scene.add_def(
        LinearGradientDef(
            id="grad_bad",
            stops=[GradientStop(0.0, "#ff0000"), GradientStop(1.0, "#0000ff")],
        )
    )
    scene.add_layer("main")
    scene.add_node(
        va.CircleNode(id="body_a", cx=100, cy=150, r=40, style=va.Style(fill="url(#grad_bad)", stroke="#000000", stroke_width=3)),
        layer_id="main",
    )
    scene.add_node(
        va.CircleNode(id="body_b", cx=200, cy=150, r=40, style=va.Style(fill="#e76f51", stroke="#000000", stroke_width=3)),
        layer_id="main",
    )

    audit = va.audit_lineless_coherence(scene)
    assert audit["ok"] is False
    codes = {v["code"] for v in audit["objective_violations"]}
    assert "gradient_used" in codes
    assert "systematic_outer_outlines" in codes

    # Authorizing exceptions suppresses objective violations cleanly
    audit_exc = va.audit_lineless_coherence(scene, exceptions=["gradients", "outer_outlines"])
    assert audit_exc["ok"] is True
    assert len(audit_exc["justified_exceptions"]) >= 3


def test_cli_api_discovers_lineless_category() -> None:
    proc = subprocess.run(
        [sys.executable, "-m", "vectorai", "api", "--category", "lineless", "--json", "--compact"],
        capture_output=True,
        text=True,
        check=True,
    )
    payload = json.loads(proc.stdout)
    assert payload["ok"] is True
    symbols = {item["symbol"] for item in payload["categories"]["lineless"]}
    assert {"lineless_flat_profile", "build_material_ramp", "build_flat_volume", "audit_lineless_coherence"} <= symbols
