"""Optional, modular high-level production workflow connecting VectorAI-Tools subsystems.

Connects CreativeBrief, StyleBible, Scene, Storyboard, Shot, Timeline,
BehaviorTracks, SVG export, and optional HyperFrames compilation without
imposing rigid artistic templates or hiding low-level scene access.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from vectorai.art.choreography import TransitionSpec
from vectorai.art.motion_engine import Timeline
from vectorai.art.preproduction import CreativeBrief, StyleBible
from vectorai.art.storyboard import (
    Shot,
    Storyboard,
    compile_storyboard_to_hyperframes_html,
    evaluate_storyboard_scene,
    render_storyboard_media,
)
from vectorai.model.scene import Scene
from vectorai.svg.exporter import export_svg


@dataclass
class Production:
    """Ergonomic coordinator for static or multi-shot VectorAI-Tools productions."""

    name: str
    width: float = 1080.0
    height: float = 1920.0
    fps: int = 24
    brief: CreativeBrief | None = None
    style_bible: StyleBible | None = None
    background: str | None = None
    palette: dict[str, str] = field(default_factory=dict)
    scenes: dict[str, Scene] = field(default_factory=dict)
    shots: list[Shot] = field(default_factory=list)

    def __post_init__(self) -> None:
        if self.style_bible is None:
            self.style_bible = StyleBible.lineless_flat(
                name=f"{self.name}_lineless",
                palette=list(self.palette.values()),
            )

    def create_scene(
        self,
        scene_id: str = "main",
        *,
        width: float | None = None,
        height: float | None = None,
        background: str | None = None,
        palette: dict[str, str] | None = None,
        title: str | None = None,
    ) -> Scene:
        """Create and register a Scene inheriting canvas size, palette, and art direction."""
        resolved_palette = dict(self.palette)
        if palette:
            resolved_palette.update(palette)
        bg = background if background is not None else self.background
        meta: dict[str, Any] = {}
        if self.style_bible is not None:
            meta["art_direction"] = self.style_bible.aesthetic_direction
            if self.style_bible.identity_profile is not None:
                meta["identity_profile"] = self.style_bible.identity_profile
        scene = Scene(
            width=width or self.width,
            height=height or self.height,
            background=bg,
            palette=resolved_palette,
            title=title or f"{self.name}:{scene_id}",
            metadata=meta,
        )
        self.scenes[scene_id] = scene
        return scene

    def add_shot(
        self,
        shot_id: str,
        scene: Scene,
        *,
        duration: float,
        timeline: Timeline | None = None,
        behaviors: list[dict[str, Any]] | None = None,
        transition_out: TransitionSpec | None = None,
        narrative_role: str = "",
        archetype: str = "",
        metadata: dict[str, Any] | None = None,
    ) -> Shot:
        """Append a Shot to this production's storyboard sequence."""
        tl = timeline if timeline is not None else Timeline(duration=duration, fps=self.fps)
        if behaviors:
            tl.behaviors.extend(behaviors)
        shot = Shot(
            id=shot_id,
            scene=scene,
            timeline=tl,
            duration=duration,
            transition_out=transition_out,
            narrative_role=narrative_role,
            archetype=archetype,
            metadata=dict(metadata or {}),
        )
        self.shots.append(shot)
        return shot

    def build_storyboard(self) -> Storyboard:
        """Assemble a Storyboard from the registered shots."""
        if not self.shots:
            raise ValueError(
                "Production has no shots. Call production.add_shot(shot_id, scene, duration=...) first."
            )
        meta: dict[str, Any] = {}
        if self.brief is not None:
            meta["brief"] = self.brief.to_dict() if hasattr(self.brief, "to_dict") else str(self.brief)
        if self.style_bible is not None:
            meta["style_bible"] = (
                self.style_bible.to_dict() if hasattr(self.style_bible, "to_dict") else str(self.style_bible)
            )
        return Storyboard(
            shots=list(self.shots),
            width=float(self.width),
            height=float(self.height),
            fps=self.fps,
            title=self.name,
            metadata=meta,
        )

    def export_scene_svg(
        self,
        scene_id: str = "main",
        output_path: str | Path | None = None,
        *,
        precision: int = 3,
        pretty: bool = True,
    ) -> str:
        """Export a registered Scene to SVG (optionally writing to output_path)."""
        if scene_id not in self.scenes:
            raise ValueError(
                f"Scene {scene_id!r} not found in Production. "
                f"Available scenes: {sorted(self.scenes.keys())}."
            )
        return export_svg(
            self.scenes[scene_id],
            output_path=output_path,
            precision=precision,
            pretty=pretty,
        )

    def evaluate_at(self, t: float) -> Scene:
        """Evaluate the multi-shot Storyboard at timestamp ``t`` (seconds)."""
        return evaluate_storyboard_scene(self.build_storyboard(), t)

    def compile_hyperframes(
        self,
        output_path: str | Path,
        *,
        composition_id: str | None = None,
    ) -> str:
        """Compile this production's Storyboard to HyperFrames-compatible HTML.

        Writes to ``output_path`` and returns the generated HTML string.
        """
        sb = self.build_storyboard()
        out_path = compile_storyboard_to_hyperframes_html(
            sb,
            output_path,
            composition_id=composition_id or self.name,
        )
        return Path(out_path).read_text(encoding="utf-8")

    def render_media(
        self,
        output_path: str | Path,
        *,
        fps: int | None = None,
        width: int | None = None,
    ) -> dict[str, Any]:
        """Render the Storyboard to GIF/MP4/PNG sequence via VectorAI-Tools' native renderer."""
        return render_storyboard_media(
            self.build_storyboard(),
            output_path,
            fps=fps or self.fps,
            width=width,
        )


__all__ = ["Production"]
