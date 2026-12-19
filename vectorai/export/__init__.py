"""Professional vector illustration export system for VectorAI-Tools."""

from vectorai.export.animation import (
    evaluate_animation_frame_scene,
    export_animated_svg,
    export_animation_frames,
    export_sprite_sheet,
)
from vectorai.export.compat import (
    audit_export_compatibility,
    probe_external_renderers,
    verify_optimization_equivalence,
)
from vectorai.export.hyperframes import (
    MOTION_SAFE_ZONES,
    build_hyperframes_scene_html,
    export_hyperframes_html,
    prefix_svg_ids,
)
from vectorai.export.motion_ready import (
    check_morph_compatibility,
    export_motion_ready,
    to_dom_inline_svg,
)
from vectorai.export.pdf import export_vector_pdf
from vectorai.export.pipeline import apply_color_variant, export_illustration, export_variants
from vectorai.export.profiles import (
    EXPORT_PROFILES,
    ExportProfile,
    get_export_profile,
    list_export_profiles,
)
from vectorai.export.text_outlines import convert_scene_text_to_paths, text_node_to_outline_group

__all__ = [
    "EXPORT_PROFILES",
    "MOTION_SAFE_ZONES",
    "ExportProfile",
    "apply_color_variant",
    "audit_export_compatibility",
    "build_hyperframes_scene_html",
    "check_morph_compatibility",
    "convert_scene_text_to_paths",
    "evaluate_animation_frame_scene",
    "export_animated_svg",
    "export_animation_frames",
    "export_hyperframes_html",
    "export_illustration",
    "export_motion_ready",
    "export_sprite_sheet",
    "export_variants",
    "export_vector_pdf",
    "get_export_profile",
    "list_export_profiles",
    "prefix_svg_ids",
    "probe_external_renderers",
    "text_node_to_outline_group",
    "to_dom_inline_svg",
    "verify_optimization_equivalence",
]
