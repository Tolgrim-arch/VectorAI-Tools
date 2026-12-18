"""Visual preview rasterization and review sheet exports."""

from vectorai.preview.evaluation import render_evaluation_sheet
from vectorai.preview.rasterizer import detect_rasterizer, rasterize_svg
from vectorai.preview.sheet import (
    VALID_BACKGROUNDS,
    build_annotated_svg,
    render_preview_png,
    render_review_sheet,
)

__all__ = [
    "VALID_BACKGROUNDS",
    "build_annotated_svg",
    "detect_rasterizer",
    "rasterize_svg",
    "render_evaluation_sheet",
    "render_preview_png",
    "render_review_sheet",
]
