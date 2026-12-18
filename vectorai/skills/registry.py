"""Automatic discovery, structured metadata parsing, and selective loading for artistic skills."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

REQUIRED_SECTIONS = (
    "1. Principios visuales fundamentales",
    "2. Descomposicion constructiva",
    "3. Operaciones de VectorAI-Tools",
    "4. Construccion progresiva",
    "5. Errores frecuentes de agentes IA",
    "6. Deteccion y correccion",
    "7. Criterios de calidad por estilo",
)


@dataclass(slots=True)
class SkillDocument:
    """Parsed artistic skill with structured metadata and lazily addressable sections."""

    name: str
    title: str
    category: str
    summary: str
    tags: list[str] = field(default_factory=list)
    recommended_ops: list[str] = field(default_factory=list)
    recommended_commands: list[str] = field(default_factory=list)
    related_skills: list[str] = field(default_factory=list)
    path: Path = field(default_factory=Path)
    body: str = ""
    sections: dict[str, str] = field(default_factory=dict)

    def metadata_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "title": self.title,
            "category": self.category,
            "summary": self.summary,
            "tags": list(self.tags),
            "recommended_ops": list(self.recommended_ops),
            "recommended_commands": list(self.recommended_commands),
            "related_skills": list(self.related_skills),
            "sections": list(self.sections.keys()),
        }


def _parse_frontmatter(text: str) -> tuple[dict[str, Any], str]:
    """Parse lightweight YAML frontmatter without external dependencies."""
    if not text.startswith("---\n"):
        return {}, text
    end = text.find("\n---\n", 4)
    if end == -1:
        return {}, text
    raw_fm = text[4:end]
    body = text[end + 5 :].strip()
    meta: dict[str, Any] = {}
    for line in raw_fm.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or ":" not in stripped:
            continue
        key, val = stripped.split(":", 1)
        key = key.strip()
        val = val.strip()
        if val.startswith("[") and val.endswith("]"):
            inner = val[1:-1].strip()
            if not inner:
                meta[key] = []
            else:
                meta[key] = [item.strip().strip('"').strip("'") for item in inner.split(",") if item.strip()]
        else:
            meta[key] = val.strip('"').strip("'")
    return meta, body


def _split_sections(body: str) -> dict[str, str]:
    """Split markdown body by `## ` headings for selective low-token section loading."""
    sections: dict[str, str] = {}
    current_heading: str | None = None
    buf: list[str] = []

    for line in body.splitlines():
        if line.startswith("## "):
            if current_heading is not None:
                sections[current_heading] = "\n".join(buf).strip()
            current_heading = line[3:].strip()
            buf = []
        elif current_heading is not None:
            buf.append(line)
    if current_heading is not None:
        sections[current_heading] = "\n".join(buf).strip()
    return sections


def default_skills_dir() -> Path:
    """Locate the repository/package skills directory deterministically."""
    repo_skills = Path(__file__).resolve().parent.parent.parent / "skills"
    if repo_skills.is_dir():
        return repo_skills
    cwd_skills = Path.cwd() / "skills"
    return cwd_skills


def discover_skills(skills_dir: str | Path | None = None) -> list[SkillDocument]:
    """Discover and parse all `skills/*/SKILL.md` files sorted deterministically by name."""
    root = Path(skills_dir) if skills_dir is not None else default_skills_dir()
    if not root.is_dir():
        return []
    docs: list[SkillDocument] = []
    for skill_file in sorted(root.glob("*/SKILL.md")):
        text = skill_file.read_text(encoding="utf-8-sig")
        meta, body = _parse_frontmatter(text)
        name = str(meta.get("name") or skill_file.parent.name)
        docs.append(
            SkillDocument(
                name=name,
                title=str(meta.get("title") or name),
                category=str(meta.get("category") or "general"),
                summary=str(meta.get("summary") or ""),
                tags=list(meta.get("tags", [])),
                recommended_ops=list(meta.get("recommended_ops", [])),
                recommended_commands=list(meta.get("recommended_commands", [])),
                related_skills=list(meta.get("related_skills", [])),
                path=skill_file,
                body=body,
                sections=_split_sections(body),
            )
        )
    docs.sort(key=lambda d: d.name)
    return docs


def get_skill(name: str, skills_dir: str | Path | None = None) -> SkillDocument:
    """Load a single skill by exact name."""
    for doc in discover_skills(skills_dir):
        if doc.name == name:
            return doc
    raise ValueError(f"Unknown skill {name!r}")


def get_skill_section(doc: SkillDocument, selector: str) -> tuple[str, str]:
    """Select a single section by number ('1'..'7') or case-insensitive heading substring."""
    sel = selector.strip().lower()
    for heading, content in doc.sections.items():
        h_low = heading.lower()
        if h_low == sel or h_low.startswith(f"{sel}.") or sel in h_low:
            return heading, content
    raise ValueError(
        f"Section {selector!r} not found in skill {doc.name!r}; available: {list(doc.sections.keys())}"
    )


def search_skills(
    query: str,
    *,
    category: str | None = None,
    limit: int = 8,
    skills_dir: str | Path | None = None,
) -> list[dict[str, Any]]:
    """Rank skills matching a free-text query or task description without loading full bodies."""
    tokens = [tok for tok in re.findall(r"[a-z0-9_áéíóúñ]+", query.lower()) if len(tok) >= 2]
    scored: list[tuple[int, SkillDocument]] = []

    for doc in discover_skills(skills_dir):
        if category is not None and doc.category.lower() != category.lower():
            continue
        hay_name = f"{doc.name} {doc.title}".lower()
        hay_tags = " ".join(doc.tags).lower()
        hay_ops = " ".join(doc.recommended_ops).lower()
        hay_sum = doc.summary.lower()
        score = 0
        for tok in tokens:
            if tok in hay_name:
                score += 6
            if tok in hay_tags:
                score += 4
            if tok in hay_ops:
                score += 3
            if tok in hay_sum:
                score += 2
        if score > 0 or not tokens:
            scored.append((score, doc))

    scored.sort(key=lambda item: (-item[0], item[1].name))
    out: list[dict[str, Any]] = []
    for score, doc in scored[: max(1, limit)]:
        entry = doc.metadata_dict()
        entry["score"] = score
        out.append(entry)
    return out
