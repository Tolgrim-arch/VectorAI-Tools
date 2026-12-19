"""Target export profiles for browsers, games, web UI, icons, print, and vector editors."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any


@dataclass(frozen=True)
class ExportProfile:
    name: str
    description: str
    default_format: str
    optimize: bool
    pretty: bool
    precision: int
    text_to_paths: bool
    strip_metadata: bool
    inkscape_labels: bool
    animation_mode: str
    recommended_formats: tuple[str, ...]
    compatibility_notes: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


EXPORT_PROFILES: dict[str, ExportProfile] = {
    "browser": ExportProfile(
        name="browser",
        description="Modern web browsers (Chrome, Firefox, Safari, Edge): optimized SVG + CSS animations.",
        default_format="svg",
        optimize=True,
        pretty=False,
        precision=3,
        text_to_paths=False,
        strip_metadata=True,
        inkscape_labels=False,
        animation_mode="css",
        recommended_formats=("svg", "png"),
        compatibility_notes=(
            "CSS @keyframes animations are broadly supported across modern browsers.",
            "System font rendering varies across OSes; enable --text-to-paths for exact typography.",
            "Complex SVG filters may trigger GPU rasterization or vary slightly between Blink/Gecko/WebKit.",
        ),
    ),
    "web-ui": ExportProfile(
        name="web-ui",
        description="Web UI components & inline SVG: compact production SVG with clean viewBox and minimal DOM.",
        default_format="svg",
        optimize=True,
        pretty=False,
        precision=2,
        text_to_paths=False,
        strip_metadata=True,
        inkscape_labels=False,
        animation_mode="css",
        recommended_formats=("svg",),
        compatibility_notes=(
            "Prefer flat geometry and gradients over heavy SVG filters for 60fps UI rendering.",
            "Keep IDs unique when inlining multiple SVGs in the same HTML document.",
        ),
    ),
    "icon": ExportProfile(
        name="icon",
        description="App & UI iconography: ultra-compact SVG + crisp multi-size transparent PNG variants.",
        default_format="svg",
        optimize=True,
        pretty=False,
        precision=2,
        text_to_paths=True,
        strip_metadata=True,
        inkscape_labels=False,
        animation_mode="none",
        recommended_formats=("svg", "png"),
        compatibility_notes=(
            "Text is converted to outlines by default so icons never depend on system fonts.",
            "Avoid filters and sub-pixel strokes for small icon sizes (16px-32px).",
        ),
    ),
    "game": ExportProfile(
        name="game",
        description="Game engines (Godot, Unity, Phaser): transparent PNGs, animation sequences, and sprite sheets.",
        default_format="png",
        optimize=True,
        pretty=False,
        precision=2,
        text_to_paths=True,
        strip_metadata=True,
        inkscape_labels=False,
        animation_mode="none",
        recommended_formats=("png", "spritesheet", "frames", "svg"),
        compatibility_notes=(
            "Most game engines do not natively execute SVG filters, masks, or SMIL animations at runtime.",
            "Use transparent PNGs, frame sequences, or sprite sheets with JSON metadata for deterministic engine import.",
        ),
    ),
    "print": ExportProfile(
        name="print",
        description="Print & publication: high-precision vector PDF or outlined SVG without external dependencies.",
        default_format="pdf",
        optimize=False,
        pretty=True,
        precision=4,
        text_to_paths=True,
        strip_metadata=False,
        inkscape_labels=False,
        animation_mode="none",
        recommended_formats=("pdf", "svg"),
        compatibility_notes=(
            "Text is converted to vector outlines by default to prevent missing-font substitution.",
            "Native vector PDF supports solid fills, strokes, opacity, curves, and transforms; gradients/filters/masks require SVG->Inkscape/CairoSVG or high-DPI PNG.",
            "SVG animations are stripped/disallowed in print targets.",
        ),
    ),
    "editor": ExportProfile(
        name="editor",
        description="External vector editors (Inkscape, Illustrator, Figma): editable pretty SVG preserving layers & IDs.",
        default_format="svg",
        optimize=False,
        pretty=True,
        precision=4,
        text_to_paths=False,
        strip_metadata=False,
        inkscape_labels=True,
        animation_mode="none",
        recommended_formats=("svg", "scene"),
        compatibility_notes=(
            "Preserves semantic group hierarchy, persistent IDs, data-name/inkscape:label metadata, and full numeric precision.",
            "Illustrator/Figma may ignore SMIL animations and some CSS filter edge cases.",
        ),
    ),
    "hyperframes": ExportProfile(
        name="hyperframes",
        description="Optional motion-graphics profile for HyperFrames (HTML/CSS/GSAP): inline-ready SVG with preserved semantic IDs.",
        default_format="svg",
        optimize=True,
        pretty=False,
        precision=3,
        text_to_paths=False,
        strip_metadata=False,
        inkscape_labels=False,
        animation_mode="css",
        recommended_formats=("svg", "png", "frames"),
        compatibility_notes=(
            "Preserves semantic node IDs and group hierarchy for CSS @keyframes or GSAP timeline rigging.",
            "HyperFrames is strictly optional: exported SVGs remain 100% standard standalone SVG 1.1/2.0.",
            "For vertical 9:16 (1080x1920) 30-60s videos, keep key subjects inside safe zones (top 14%, bottom 20%, right 15%).",
        ),
    ),
}


def get_export_profile(name: str) -> ExportProfile:
    key = name.strip().lower()
    if key not in EXPORT_PROFILES:
        available = ", ".join(sorted(EXPORT_PROFILES))
        raise ValueError(f"Unknown export profile {name!r}; available: {available}")
    return EXPORT_PROFILES[key]


def list_export_profiles() -> list[dict[str, Any]]:
    return [EXPORT_PROFILES[k].to_dict() for k in sorted(EXPORT_PROFILES)]
