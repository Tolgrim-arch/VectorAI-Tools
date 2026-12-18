"""Visual preview rasterization and review sheet exports."""

from vectorai.preview.evaluation import render_evaluation_sheet
from vectorai.preview.rasterizer import detect_rasterizer, rasterize_svg
from vectorai.preview.sheet import (
    VALID_BACKGROUNDS,
    build_annotated_svg,
    render_preview_png,
    render_review_sheet,
)
from vectorai.preview.views import (
    VALID_VIEW_MODES,
    build_nodes_and_handles_svg,
    build_wireframe_svg,
    compute_diff_map_image,
    crop_scene_region,
    isolate_scene_target,
    render_contact_sheet,
    render_diff_comparison_sheet,
    render_view_png,
)

__all__ = [
    "VALID_BACKGROUNDS",
    "VALID_VIEW_MODES",
    "build_annotated_svg",
    "build_nodes_and_handles_svg",
    "build_wireframe_svg",
    "compute_diff_map_image",
    "crop_scene_region",
    "detect_rasterizer",
    "isolate_scene_target",
    "rasterize_svg",
    "render_contact_sheet",
    "render_diff_comparison_sheet",
    "render_evaluation_sheet",
    "render_preview_png",
    "render_review_sheet",
    "render_view_png",
]
