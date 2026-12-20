"""Tests for automatic skill discovery, 7-section compliance across all 27 skills, and selective CLI loading."""

import json

from vectorai.cli.main import main
from vectorai.skills import (
    REQUIRED_SECTIONS,
    discover_skills,
    get_skill,
    get_skill_section,
    search_skills,
)

EXPECTED_SKILLS = {
    "vector-fundamentals",
    "human-anatomy",
    "faces-expressions",
    "hands-feet",
    "hair-clothing",
    "animal-anatomy",
    "fantasy-creatures",
    "character-design",
    "anime-manga",
    "cartoon-chibi",
    "realistic-semirealistic",
    "professional-iconography",
    "logos-brand-identity",
    "ui-components",
    "game-assets",
    "weapons-armor-gear",
    "vehicles-machinery",
    "architecture",
    "nature-vegetation",
    "isometric-illustration",
    "geometric-abstract",
    "typography-lettering",
    "infographics-diagrams",
    "visual-effects",
    "vector-animation",
    "color-lighting-materials",
    "artistic-evaluation-correction",
}


def test_all_27_skills_discovered_and_follow_7_section_contract():
    docs = discover_skills()
    names = {d.name for d in docs}
    assert EXPECTED_SKILLS.issubset(names)
    assert len(docs) >= 27

    for doc in docs:
        assert doc.title
        assert doc.category
        assert doc.summary
        assert len(doc.tags) >= 3
        assert len(doc.recommended_ops) >= 3
        assert len(doc.recommended_commands) >= 2
        for idx in range(1, len(REQUIRED_SECTIONS) + 1):
            heading, body = get_skill_section(doc, str(idx))
            assert heading.startswith(f"{idx}."), f"Skill {doc.name!r} missing section {idx}"
            assert len(body.strip()) > 30, f"Skill {doc.name!r} section {heading!r} too short"


def test_selective_section_loading_and_recommendation():
    hands = get_skill("hands-feet")
    heading, content = get_skill_section(hands, "5")
    assert "Errores frecuentes" in heading
    assert "Dedos adicionales" in content

    rec = search_skills("manos dedos falanges anatomia", limit=3)
    assert rec[0]["name"] == "hands-feet"


def test_cli_skills_list_recommend_and_show_section(capsys):
    assert main(["skills", "list", "--json"]) == 0
    list_out = json.loads(capsys.readouterr().out)
    assert list_out["ok"] is True
    assert list_out["count"] >= 27
    # Low-token check: list returns metadata only, never full body text
    assert "content" not in list_out["skills"][0]

    assert main(["skills", "recommend", "anime", "espada", "metal", "--limit", "3", "--json"]) == 0
    rec_out = json.loads(capsys.readouterr().out)
    assert rec_out["ok"] is True
    rec_names = {s["name"] for s in rec_out["skills"]}
    assert {"anime-manga", "weapons-armor-gear"} <= rec_names

    assert main(["skills", "show", "hands-feet", "--section", "5", "--json"]) == 0
    show_out = json.loads(capsys.readouterr().out)
    assert show_out["ok"] is True
    assert show_out["skill"]["name"] == "hands-feet"
    assert "5." in show_out["section"]
