"""Phase 04 deterministic tests: semantic safe zones, full-bleed, framing, typography, aspect adaptation, and CLI discovery."""

from __future__ import annotations

import json
import subprocess
import sys

import vectorai as va


def test_safe_zone_profile_separates_full_bleed_from_essential_info() -> None:
    prof = va.safe_zone_profile("vertical_9_16")
    assert prof.canvas_box.width == 1080.0 and prof.canvas_box.height == 1920.0
    assert prof.info_safe_box.width < prof.canvas_box.width
    assert prof.spec_status == "guidance_preset"

    scene = va.Scene(width=1080, height=1920, background="#f6f1e7")
    scene.add_layer("art")
    scene.add_layer("typography")

    # Full-bleed background extending beyond canvas edges -> intentional_decisions, NOT error
    bg = va.RectNode(id="bg_bleed", x=-40, y=-40, width=1160, height=2000, style=va.Style(fill="#e8decb"))
    va.tag_composition_role(bg, "background")
    scene.add_node(bg, layer_id="art")

    # Deliberately cropped hero extending past right edge -> intentional_decisions, NOT error
    hero = va.CircleNode(id="hero_crop", cx=980, cy=1000, r=260, style=va.Style(fill="#d1495b"))
    va.tag_composition_role(hero, "hero", intentional_crop=True)
    scene.add_node(hero, layer_id="art")

    # Essential headline inside safe zone -> OK
    va.place_multiline_text(
        scene,
        "title_block",
        "ARTISAN MATCHA",
        region=(120, 260, 840, 220),
        font_size=72,
        role="headline",
        layer_id="typography",
    )

    audit = va.audit_composition_safe_zones(scene, profile=prof)
    assert audit["ok"] is True
    assert audit["objective_errors"] == []
    assert len(audit["intentional_decisions"]) >= 2


def test_audit_catches_essential_info_outside_safe_zone_and_untagged_crop() -> None:
    prof = va.safe_zone_profile("vertical_9_16")
    scene = va.Scene(width=1080, height=1920, background="#ffffff")
    scene.add_layer("main")

    # Essential CTA placed at y=10 (outside top safe margin) -> objective_error
    cta = va.RectNode(id="cta_bad", x=10, y=10, width=220, height=60, style=va.Style(fill="#1e242b"))
    va.tag_composition_role(cta, "cta")
    scene.add_node(cta, layer_id="main")

    # Untagged hero cropping past canvas edge -> heuristic_warning (not error, asks to tag if deliberate)
    hero = va.CircleNode(id="hero_untagged", cx=1050, cy=900, r=150, style=va.Style(fill="#2a9d8f"))
    va.tag_composition_role(hero, "hero", intentional_crop=False)
    scene.add_node(hero, layer_id="main")

    audit = va.audit_composition_safe_zones(scene, profile=prof)
    assert audit["ok"] is False
    assert any(e["code"] == "essential_info_outside_safe_zone" and e["node_id"] == "cta_bad" for e in audit["objective_errors"])
    assert any(w["code"] == "untagged_edge_crop" and w["node_id"] == "hero_untagged" for w in audit["heuristic_warnings"])


def test_multiline_text_overflow_detection_and_framing() -> None:
    scene = va.Scene(width=600, height=600, background="#faf7f2")
    scene.add_layer("art")
    scene.add_layer("typography")

    info = va.place_multiline_text(
        scene,
        "tight_block",
        "This headline is intentionally long enough to wrap and exceed a tiny vertical region",
        region=(40, 40, 220, 60),
        font_size=36,
        role="headline",
        layer_id="typography",
    )
    assert info["measurement_mode"] == "estimated_metrics"
    assert info["line_count"] >= 3
    assert info["overflow_y"] is True

    # Framing fit_node_to_region
    shape = va.RectNode(id="box_a", x=0, y=0, width=100, height=50, style=va.Style(fill="#3d6b7d"))
    scene.add_node(shape, layer_id="art")
    va.fit_node_to_region(scene, "box_a", (100, 200, 400, 200), mode="contain", anchor="center")
    bb = scene.visual_bbox("box_a")
    assert bb is not None
    assert abs(bb.width - 400.0) < 1.5
    assert abs(bb.cx - 300.0) < 1.5


def test_semantic_aspect_adaptation_reorganizes_roles() -> None:
    scene = va.Scene(width=1080, height=1920, background="#f6f1e7")
    scene.add_layer("main")
    hero = va.CircleNode(id="hero", cx=540, cy=1200, r=260, style=va.Style(fill="#84a975"))
    va.tag_composition_role(hero, "hero")
    scene.add_node(hero, layer_id="main")
    va.place_multiline_text(
        scene,
        "headline",
        "MATCHA",
        region=(100, 240, 880, 140),
        font_size=88,
        role="headline",
        layer_id="main",
    )

    adapted = va.adapt_composition_aspect(
        scene,
        1080,
        1080,
        role_regions={
            "headline": (80, 90, 920, 140),
            "hero": (240, 320, 600, 600),
        },
    )
    assert adapted.width == 1080.0 and adapted.height == 1080.0
    hero_bb = adapted.visual_bbox("hero")
    assert hero_bb is not None
    assert hero_bb.max_y <= 930.0
    assert va.audit_composition_safe_zones(adapted, profile=va.safe_zone_profile("square_1_1"))["ok"] is True


def test_cli_api_discovers_composition_category() -> None:
    proc = subprocess.run(
        [sys.executable, "-m", "vectorai", "api", "--category", "composition", "--json", "--compact"],
        capture_output=True,
        text=True,
        check=True,
    )
    payload = json.loads(proc.stdout)
    assert payload["ok"] is True
    symbols = {item["symbol"] for item in payload["categories"]["composition"]}
    assert {
        "SafeZoneProfile",
        "safe_zone_profile",
        "fit_node_to_region",
        "place_multiline_text",
        "adapt_composition_aspect",
        "audit_composition_safe_zones",
    } <= symbols
