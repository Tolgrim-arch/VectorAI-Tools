"""Tests for the optional motion graphics, editorial, cozy game, and HyperFrames specialization."""

from __future__ import annotations

from pathlib import Path

from vectorai.export import (
    EXPORT_PROFILES,
    MOTION_SAFE_ZONES,
    build_hyperframes_scene_html,
    export_hyperframes_html,
    export_illustration,
    prefix_svg_ids,
)
from vectorai.model.nodes import CircleNode, GroupNode, RectNode
from vectorai.model.scene import Scene
from vectorai.model.style import Style
from vectorai.skills import discover_skills, get_skill, search_skills

NEW_SPECIALIZATION_SKILLS = {
    "geometric-cartoon",
    "cozy-game",
    "naive-art",
    "playful-doodles",
    "japanese-retro",
    "flat-editorial",
    "textured-editorial",
    "minimalist-mascot",
    "kawaii-illustration",
    "paper-cutout",
    "retro-print",
    "corporate-memphis",
    "motion-vertical-hyperframes",
}


def test_all_13_motion_editorial_cozy_skills_discoverable() -> None:
    docs = discover_skills()
    names = {d.name for d in docs}
    assert NEW_SPECIALIZATION_SKILLS.issubset(names)
    assert len(docs) >= 40

    for slug in sorted(NEW_SPECIALIZATION_SKILLS):
        doc = get_skill(slug)
        assert len(doc.sections) == 7, f"{slug} should have 7 standard sections"
        assert doc.summary
        assert doc.tags

    # Corporate Memphis must explicitly state explicit-request-only policy
    cm = get_skill("corporate-memphis")
    assert "unicamente" in cm.body.lower()

    # Search finds cozy/motion/editorial skills cleanly
    cozy_hits = [m["name"] for m in search_skills("cozy game pastel warm", limit=5)]
    assert "cozy-game" in cozy_hits
    hf_hits = [m["name"] for m in search_skills("vertical 9:16 hyperframes motion", limit=5)]
    assert "motion-vertical-hyperframes" in hf_hits


def test_optional_hyperframes_profile_and_vertical_safe_zones(tmp_path: Path) -> None:
    assert "hyperframes" in EXPORT_PROFILES
    assert "vertical_9_16" in MOTION_SAFE_ZONES
    v916 = MOTION_SAFE_ZONES["vertical_9_16"]
    assert v916["width"] == 1080
    assert v916["height"] == 1920
    assert v916["aspect_ratio"] == "9:16"

    scene = Scene(width=540, height=960, title="Vertical Cozy Mascot")
    layer = scene.ensure_layer("main")
    grp = GroupNode(id="mascot_head", name="Mascot Head")
    grp.children.append(CircleNode(id="face", cx=270, cy=420, r=90, style=Style(fill="#fde6d8")))
    grp.children.append(RectNode(id="hat", x=210, y=310, width=120, height=34, rx=12, style=Style(fill="#c4533c")))
    layer.children.append(grp)

    # 1. Profile exports standard standalone SVG preserving semantic IDs
    svg_out = tmp_path / "mascot.svg"
    res = export_illustration(scene, svg_out, profile="hyperframes")
    assert res["ok"] is True
    svg_text = svg_out.read_text(encoding="utf-8")
    assert 'id="mascot_head"' in svg_text
    assert 'id="face"' in svg_text

    # 2. Prefixing SVG IDs avoids collisions across multiple inline scenes
    prefixed = prefix_svg_ids(svg_text, "intro")
    assert 'id="intro-mascot_head"' in prefixed
    assert 'id="intro-face"' in prefixed

    # 3. Optional HyperFrames HTML export (standalone & <template> scene)
    hf_html = tmp_path / "scene.html"
    meta = export_hyperframes_html(scene, hf_html, composition_id="intro", duration=6.0, id_prefix="intro", standalone=True)
    assert meta["ok"] is True
    assert hf_html.exists()
    content = hf_html.read_text(encoding="utf-8")
    assert 'data-composition-id="intro"' in content
    assert 'data-duration="6.0"' in content
    assert 'id="intro-mascot_head"' in content

    tpl = build_hyperframes_scene_html(scene, composition_id="intro", standalone=False)
    assert "<template>" in tpl
    assert 'window.__timelines["intro"] = tl;' in tpl
