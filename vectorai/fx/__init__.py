"""Optional non-destructive visual FX package for VectorAI-Tools (HTML & HyperFrames)."""

from __future__ import annotations

from pathlib import Path

from vectorai.fx.artisanal import (
    ArtisanalFXConfig,
    apply_artisanal_fx_image,
    apply_artisanal_fx_to_scene,
    quantize_time_step,
    render_scene_with_artisanal_fx,
)
from vectorai.fx.pixel_art import (
    BAYER_2X2,
    BAYER_4X4,
    VALID_GRID_ANCHORS,
    VALID_OUTLINE_MODES,
    PixelArtConfig,
    apply_pixel_art_fx_image,
    render_svg_with_pixel_art_fx,
)


def web_runtime_path() -> Path:
    """Return the path to the zero-dependency Canvas 2D web/HyperFrames pixel-art FX runtime script."""
    return Path(__file__).parent / "web" / "vectorai-pixel-fx.js"


def artisanal_web_runtime_path() -> Path:
    """Return the path to the deterministic web/HyperFrames artisanal FX runtime script."""
    return Path(__file__).parent / "web" / "vectorai-artisanal-fx.js"


__all__ = [
    "BAYER_2X2",
    "BAYER_4X4",
    "VALID_GRID_ANCHORS",
    "VALID_OUTLINE_MODES",
    "ArtisanalFXConfig",
    "PixelArtConfig",
    "apply_artisanal_fx_image",
    "apply_artisanal_fx_to_scene",
    "apply_pixel_art_fx_image",
    "artisanal_web_runtime_path",
    "quantize_time_step",
    "render_scene_with_artisanal_fx",
    "render_svg_with_pixel_art_fx",
    "web_runtime_path",
]
