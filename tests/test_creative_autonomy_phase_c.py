"""Phase C tests: contextual skill discovery metadata, CreativeBrief, and StyleBible."""

from __future__ import annotations

from vectorai.art.preproduction import CreativeBrief, StyleBible
from vectorai.skills.registry import get_skill, search_skills


def test_preproduction_brief_and_style_bible_roundtrip() -> None:
    brief = CreativeBrief(
        goal="6-second vertical brand reveal for artisanal coffee roastery",
        subject="Kuro Roasters",
        audience="specialty coffee lovers",
        core_promise="Small-batch Japanese pour-over roasted to order",
        hook_concept="Single drop ripples into roasted bean geometry",
        cta="Order your first roast",
        anti_cliche_notes=["avoid generic steaming mug clip-art"],
    )
    assert CreativeBrief.from_dict(brief.to_dict()).to_dict() == brief.to_dict()

    bible = StyleBible(
        name="kuro_roasters",
        aesthetic_direction="Warm Japanese editorial print",
        palette=["#1c1917", "#f5efe6", "#c2410c", "#d97706"],
        intentional_exceptions=["powerpoint_centered_stack"],
    )
    assert StyleBible.from_dict(bible.to_dict()).to_dict() == bible.to_dict()


def test_contextual_skill_discovery_without_reading_all_53_skills() -> None:
    sk = get_skill("creative-brief-and-marketing-hooks")
    assert "marketing" in sk.disciplines
    assert "commercial_spot" in sk.request_types
    assert "storyboarding-and-audiovisual-rhythm" in sk.complementary_skills

    hits = search_skills("commercial_spot storyboard hook marketing rhythm", limit=5)
    names = [h["name"] for h in hits]
    assert "creative-brief-and-marketing-hooks" in names
    assert "storyboarding-and-audiovisual-rhythm" in names
