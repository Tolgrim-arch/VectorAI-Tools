"""VectorAI-Tools: deterministic vector graphics engine and CLI for AI agents."""

from vectorai.art.birds import (
    BIRD_SPECIES,
    bird_flap_tracks,
    build_bird,
    build_bird_flight_scene,
    flap_stroke,
    sample_cyclic_track,
)
from vectorai.art.character_design import (
    EXPRESSION_PRESETS,
    AnchorSpec,
    CharacterIdentity,
    CharacterModel,
    CharacterPose,
    ExpressionSpec,
    PartSpec,
    audit_character_structure,
    limb_volume_d,
)
from vectorai.art.character_rig import (
    apply_squash_stretch,
    build_cartoon_eye_rig,
    build_expressive_brow,
    build_mouth_rig,
    build_rubber_hose_limb,
    set_anatomical_pivot,
)
from vectorai.art.choreography import (
    BeatGrid,
    TransitionSpec,
    macro_beat_pulse,
    macro_orbit_float,
    macro_punch_in,
    macro_stomp_impact,
)
from vectorai.art.composition import (
    ESSENTIAL_INFO_ROLES,
    FULL_BLEED_ART_ROLES,
    SEMANTIC_ROLES,
    SafeZoneProfile,
    adapt_composition_aspect,
    audit_composition_safe_zones,
    fit_node_to_region,
    get_node_role,
    place_multiline_text,
    safe_zone_profile,
    tag_composition_role,
)
from vectorai.art.environment import (
    Perspective,
    build_depth_stage,
    face_node,
    ground_node,
    polygon_d,
    scatter_points,
)
from vectorai.art.face import (
    EYE_SHAPES,
    MOUTH_SHAPES,
    FaceStyle,
    build_face,
    face_style_variant,
    mouth_shape_d,
)
from vectorai.art.layout_grid import CompositionGrid, LayoutBox, spatial_blueprint, type_scale
from vectorai.art.motion_engine import (
    CameraShake,
    Keyframe,
    Timeline,
    Track,
    compile_timeline_to_hyperframes_html,
    evaluate_timeline_scene,
)
from vectorai.art.organic import organic_blob_d, organic_curve_d
from vectorai.art.preproduction import CreativeBrief, StyleBible
from vectorai.art.rig_motion import Bone, SkeletonRig, solve_two_bone_ik
from vectorai.art.rig_tracks import apply_behavior_tracks
from vectorai.art.shading import add_clipped_shadow_plane, build_flat_volume
from vectorai.art.silhouette import skeleton_volume_d, spine_volume_d
from vectorai.art.storyboard import (
    Shot,
    Storyboard,
    compile_storyboard_to_hyperframes_html,
    evaluate_storyboard_scene,
    render_storyboard_media,
)
from vectorai.color.lineless import (
    build_depth_plane_colors,
    build_material_ramp,
    build_semantic_flat_palette,
    lineless_flat_profile,
)
from vectorai.export.hyperframes import (
    MOTION_SAFE_ZONES,
    build_hyperframes_scene_html,
    export_hyperframes_html,
)
from vectorai.geometry.builder import PathBuilder, axial_profile_d, deform_path_d
from vectorai.geometry.curves import (
    chamfer_polygon_d,
    fillet_polygon_d,
    spline_path_d,
    variable_stroke_path_d,
)
from vectorai.geometry.path_ir import analyze_path, parse_svg_path
from vectorai.geometry.soft_corners import rounded_polygon_d
from vectorai.geometry.validation import validate_scene_geometry
from vectorai.inspect.lineless_audit import (
    audit_lineless_coherence,
    audit_storyboard_lineless_coherence,
)
from vectorai.model.geometry import (
    BBox,
    Point2D,
    Transform2D,
    normalize_point,
    normalize_points,
)
from vectorai.model.nodes import (
    CircleNode,
    EllipseNode,
    GroupNode,
    LayerNode,
    LineNode,
    PathNode,
    PolygonNode,
    PolylineNode,
    RectNode,
    TextNode,
    UseNode,
)
from vectorai.model.scene import Scene
from vectorai.model.style import Style
from vectorai.svg.exporter import export_svg, write_svg
from vectorai.workflow import Production

__version__ = "0.1.0"

__all__ = [
    "BIRD_SPECIES",
    "bird_flap_tracks",
    "build_bird",
    "build_bird_flight_scene",
    "flap_stroke",
    "sample_cyclic_track",
    "ESSENTIAL_INFO_ROLES",
    "EXPRESSION_PRESETS",
    "FULL_BLEED_ART_ROLES",
    "MOTION_SAFE_ZONES",
    "SEMANTIC_ROLES",
    "AnchorSpec",
    "BBox",
    "BeatGrid",
    "Bone",
    "CameraShake",
    "CharacterIdentity",
    "CharacterModel",
    "CharacterPose",
    "CircleNode",
    "CompositionGrid",
    "CreativeBrief",
    "EllipseNode",
    "ExpressionSpec",
    "EYE_SHAPES",
    "MOUTH_SHAPES",
    "FaceStyle",
    "build_face",
    "Perspective",
    "build_depth_stage",
    "face_node",
    "ground_node",
    "polygon_d",
    "scatter_points",
    "face_style_variant",
    "mouth_shape_d",
    "limb_volume_d",
    "skeleton_volume_d",
    "spine_volume_d",
    "GroupNode",
    "Keyframe",
    "LayerNode",
    "LayoutBox",
    "LineNode",
    "PartSpec",
    "PathBuilder",
    "PathNode",
    "Point2D",
    "PolygonNode",
    "PolylineNode",
    "Production",
    "RectNode",
    "SafeZoneProfile",
    "Scene",
    "Shot",
    "SkeletonRig",
    "Storyboard",
    "Style",
    "StyleBible",
    "TextNode",
    "Timeline",
    "Track",
    "Transform2D",
    "TransitionSpec",
    "UseNode",
    "__version__",
    "adapt_composition_aspect",
    "add_clipped_shadow_plane",
    "analyze_path",
    "apply_behavior_tracks",
    "apply_squash_stretch",
    "audit_character_structure",
    "audit_composition_safe_zones",
    "audit_lineless_coherence",
    "audit_storyboard_lineless_coherence",
    "axial_profile_d",
    "build_cartoon_eye_rig",
    "build_depth_plane_colors",
    "build_expressive_brow",
    "build_flat_volume",
    "build_hyperframes_scene_html",
    "build_material_ramp",
    "build_mouth_rig",
    "build_rubber_hose_limb",
    "build_semantic_flat_palette",
    "chamfer_polygon_d",
    "compile_storyboard_to_hyperframes_html",
    "compile_timeline_to_hyperframes_html",
    "deform_path_d",
    "evaluate_storyboard_scene",
    "evaluate_timeline_scene",
    "export_hyperframes_html",
    "export_svg",
    "fillet_polygon_d",
    "fit_node_to_region",
    "get_node_role",
    "lineless_flat_profile",
    "macro_beat_pulse",
    "macro_orbit_float",
    "macro_punch_in",
    "macro_stomp_impact",
    "normalize_point",
    "normalize_points",
    "organic_blob_d",
    "organic_curve_d",
    "parse_svg_path",
    "place_multiline_text",
    "render_storyboard_media",
    "rounded_polygon_d",
    "safe_zone_profile",
    "set_anatomical_pivot",
    "solve_two_bone_ik",
    "spatial_blueprint",
    "spline_path_d",
    "tag_composition_role",
    "type_scale",
    "validate_scene_geometry",
    "variable_stroke_path_d",
    "write_svg",
]
