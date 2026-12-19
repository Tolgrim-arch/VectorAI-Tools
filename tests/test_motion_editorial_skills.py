"""Tests for modular motion graphics & editorial illustration skills discovery and selective loading."""

from __future__ import annotations

from vectorai.skills.registry import discover_skills, get_skill, get_skill_section, search_skills

NEW_MOTION_SKILLS = {
    "visual-storytelling-editorial",
    "vertical-mobile-composition",
    "animation-principles-motion-design",
    "cozy-retro-artisanal-aesthetics",
}


def test_motion_editorial_skills_discovered() -> None:
    names = {s.name for s in discover_skills()}
    assert NEW_MOTION_SKILLS.issubset(names)


def test_motion_editorial_skills_selective_search_and_section_loading() -> None:
    # Agent queries only relevant topic instead of loading all skills
    anim_hits = {s["name"] for s in search_skills("squash")}
    assert "animation-principles-motion-design" in anim_hits

    mobile_hits = {s["name"] for s in search_skills("mobile")}
    assert "vertical-mobile-composition" in mobile_hits

    cozy_hits = {s["name"] for s in search_skills("risograph")}
    assert "cozy-retro-artisanal-aesthetics" in cozy_hits

    # Selective section loading works
    doc = get_skill("visual-storytelling-editorial")
    assert doc is not None
    heading, content = get_skill_section(doc, "1")
    assert "Principios" in heading and "1.5" in content
