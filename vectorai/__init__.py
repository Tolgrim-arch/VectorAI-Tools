"""VectorAI-Tools: deterministic vector graphics engine and CLI for AI agents."""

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
from vectorai.art.shading import build_flat_volume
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
    "MOTION_SAFE_ZONES",
    "BBox",
    "BeatGrid",
    "Bone",
    "CameraShake",
    "CircleNode",
    "CreativeBrief",
    "EllipseNode",
    "GroupNode",
    "Keyframe",
    "LayerNode",
    "LineNode",
    "PathNode",
    "Point2D",
    "PolygonNode",
    "PolylineNode",
    "Production",
    "RectNode",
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
    "apply_behavior_tracks",
    "apply_squash_stretch",
    "audit_lineless_coherence",
    "audit_storyboard_lineless_coherence",
    "build_cartoon_eye_rig",
    "build_depth_plane_colors",
    "build_expressive_brow",
    "build_flat_volume",
    "build_hyperframes_scene_html",
    "build_material_ramp",
    "build_mouth_rig",
    "build_rubber_hose_limb",
    "build_semantic_flat_palette",
    "compile_storyboard_to_hyperframes_html",
    "compile_timeline_to_hyperframes_html",
    "evaluate_storyboard_scene",
    "evaluate_timeline_scene",
    "export_hyperframes_html",
    "export_svg",
    "lineless_flat_profile",
    "macro_beat_pulse",
    "macro_orbit_float",
    "macro_punch_in",
    "macro_stomp_impact",
    "normalize_point",
    "normalize_points",
    "organic_blob_d",
    "organic_curve_d",
    "render_storyboard_media",
    "set_anatomical_pivot",
    "solve_two_bone_ik",
    "write_svg",
]
