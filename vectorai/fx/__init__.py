"""Optional non-destructive visual FX package for VectorAI-Tools (HTML & HyperFrames)."""

from __future__ import annotations

from pathlib import Path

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
    """Return the path to the zero-dependency Canvas 2D web/HyperFrames FX runtime script."""
    return Path(__file__).parent / "web" / "vectorai-pixel-fx.js"


__all__ = [
    "BAYER_2X2",
    "BAYER_4X4",
    "VALID_GRID_ANCHORS",
    "VALID_OUTLINE_MODES",
    "PixelArtConfig",
    "apply_pixel_art_fx_image",
    "render_svg_with_pixel_art_fx",
    "web_runtime_path",
]
