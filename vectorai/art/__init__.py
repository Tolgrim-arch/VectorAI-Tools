"""Artistic vector craft package exports."""

from vectorai.art.organic import (
    VALID_HANDCRAFTED_MODES,
    deform_silhouette_local_d,
    handcrafted_contour_d,
    organic_blob_d,
    organic_curve_d,
    painterly_stroke_d,
    validate_organic_integrity,
)
from vectorai.art.projection import (
    build_procedural_variations,
    build_projected_3d,
    foreshorten_path_d,
)
from vectorai.art.shading import (
    adjust_color,
    apply_volume_gradient,
    build_ambient_occlusion,
    build_cast_shadow,
    build_cel_shading,
    build_contact_shadow,
    build_rim_light,
    build_specular_highlight,
)
from vectorai.art.silhouette import (
    brush_stroke_d,
    compute_pressure_widths,
    expressive_silhouette_d,
    skeleton_volume_d,
    spine_volume_d,
)
from vectorai.art.simplification import (
    SHAPE_LANGUAGES,
    abstract_silhouette,
    analyze_shape_hierarchy,
    apply_shape_language,
    exaggerate_proportions,
    node_to_abstract_path_d,
    prune_irrelevant_details,
    unify_masses,
)
from vectorai.art.textures import (
    VALID_MATERIALS,
    apply_material_finish,
    build_hatching,
    build_stippling,
    create_procedural_pattern,
)

__all__ = [
    "SHAPE_LANGUAGES",
    "VALID_HANDCRAFTED_MODES",
    "VALID_MATERIALS",
    "abstract_silhouette",
    "adjust_color",
    "analyze_shape_hierarchy",
    "apply_material_finish",
    "apply_shape_language",
    "apply_volume_gradient",
    "brush_stroke_d",
    "build_ambient_occlusion",
    "build_cast_shadow",
    "build_cel_shading",
    "build_contact_shadow",
    "build_hatching",
    "build_procedural_variations",
    "build_projected_3d",
    "build_rim_light",
    "build_specular_highlight",
    "build_stippling",
    "compute_pressure_widths",
    "create_procedural_pattern",
    "deform_silhouette_local_d",
    "exaggerate_proportions",
    "expressive_silhouette_d",
    "foreshorten_path_d",
    "handcrafted_contour_d",
    "node_to_abstract_path_d",
    "organic_blob_d",
    "organic_curve_d",
    "painterly_stroke_d",
    "prune_irrelevant_details",
    "skeleton_volume_d",
    "spine_volume_d",
    "unify_masses",
    "validate_organic_integrity",
]
