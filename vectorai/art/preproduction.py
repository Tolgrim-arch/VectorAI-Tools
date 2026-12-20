"""Internal Agent Preproduction Working Artifacts: CreativeBrief & StyleBible.

These are lightweight, JSON-serializable internal working models for autonomous AI agents—
NOT human-facing forms or approval gates. They help an agent infer audience, hook, visual
system, and justified heuristic exceptions before writing coordinates.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any


@dataclass
class CreativeBrief:
    """Internal working brief inferred autonomously from a natural-language user goal."""

    goal: str
    subject: str
    audience: str = "general"
    core_promise: str = ""
    hook_concept: str = ""
    tone: str = "confident"
    format_aspect: str = "vertical_9_16"
    target_duration_sec: float = 6.0
    cta: str = ""
    anti_cliche_notes: list[str] = field(default_factory=list)
    assumptions: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "goal": self.goal,
            "subject": self.subject,
            "audience": self.audience,
            "core_promise": self.core_promise,
            "hook_concept": self.hook_concept,
            "tone": self.tone,
            "format_aspect": self.format_aspect,
            "target_duration_sec": float(self.target_duration_sec),
            "cta": self.cta,
            "anti_cliche_notes": list(self.anti_cliche_notes),
            "assumptions": list(self.assumptions),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> CreativeBrief:
        return cls(
            goal=str(data.get("goal", "")),
            subject=str(data.get("subject", "")),
            audience=str(data.get("audience", "general")),
            core_promise=str(data.get("core_promise", "")),
            hook_concept=str(data.get("hook_concept", "")),
            tone=str(data.get("tone", "confident")),
            format_aspect=str(data.get("format_aspect", "vertical_9_16")),
            target_duration_sec=float(data.get("target_duration_sec", 6.0)),
            cta=str(data.get("cta", "")),
            anti_cliche_notes=list(data.get("anti_cliche_notes", [])),
            assumptions=list(data.get("assumptions", [])),
        )

    def to_json(self, *, indent: int | None = 2) -> str:
        return json.dumps(self.to_dict(), indent=indent)


@dataclass
class StyleBible:
    """Internal visual-direction contract governing palette, typography, shape language, and motion feel."""

    name: str = "lineless_flat_default"
    aesthetic_direction: str = "lineless_flat_art"
    palette: list[str] = field(default_factory=list)
    font_family: str = "DejaVu Sans, Inter, sans-serif"
    type_scale_ratio: str = "perfect_fourth"
    shape_language: str = "organic_bezier_lineless"
    corner_radius_policy: str = "slightly_rounded_tips"
    motion_personality: str = "snappy_spring"
    fx_preset: str | None = None
    intentional_exceptions: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    identity_profile: dict[str, Any] | None = None

    @classmethod
    def lineless_flat(
        cls,
        name: str = "lineless_flat_default",
        *,
        palette: list[str] | None = None,
        intentional_exceptions: list[str] | None = None,
        notes: list[str] | None = None,
    ) -> StyleBible:
        """Create a StyleBible preconfigured for professional lineless flat art."""
        from vectorai.color.lineless import lineless_flat_profile

        profile = lineless_flat_profile(
            name=name,
            primary_palette=palette,
            exceptions=intentional_exceptions,
        )
        return cls(
            name=name,
            aesthetic_direction="lineless_flat_art",
            palette=list(palette or []),
            shape_language="organic_bezier_lineless",
            intentional_exceptions=list(intentional_exceptions or []),
            notes=list(notes or []),
            identity_profile=profile.to_dict(),
        )

    def to_dict(self) -> dict[str, Any]:
        out: dict[str, Any] = {
            "name": self.name,
            "aesthetic_direction": self.aesthetic_direction,
            "palette": list(self.palette),
            "font_family": self.font_family,
            "type_scale_ratio": self.type_scale_ratio,
            "shape_language": self.shape_language,
            "corner_radius_policy": self.corner_radius_policy,
            "motion_personality": self.motion_personality,
            "fx_preset": self.fx_preset,
            "intentional_exceptions": list(self.intentional_exceptions),
            "notes": list(self.notes),
        }
        if self.identity_profile is not None:
            out["identity_profile"] = dict(self.identity_profile)
        return out

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> StyleBible:
        return cls(
            name=str(data.get("name", "lineless_flat_default")),
            aesthetic_direction=str(data.get("aesthetic_direction", "lineless_flat_art")),
            palette=list(data.get("palette", [])),
            font_family=str(data.get("font_family", "DejaVu Sans, Inter, sans-serif")),
            type_scale_ratio=str(data.get("type_scale_ratio", "perfect_fourth")),
            shape_language=str(data.get("shape_language", "organic_bezier_lineless")),
            corner_radius_policy=str(data.get("corner_radius_policy", "slightly_rounded_tips")),
            motion_personality=str(data.get("motion_personality", "snappy_spring")),
            fx_preset=data.get("fx_preset"),
            intentional_exceptions=list(data.get("intentional_exceptions", [])),
            notes=list(data.get("notes", [])),
            identity_profile=data.get("identity_profile"),
        )

    def to_json(self, *, indent: int | None = 2) -> str:
        return json.dumps(self.to_dict(), indent=indent)
