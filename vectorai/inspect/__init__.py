"""Scene inspection, structured diagnostics, and perceptual composition critique."""

from vectorai.inspect.composition import analyze_legibility, critique_scene, detect_visual_tangents
from vectorai.inspect.diagnostics import DIAGNOSTICS_SCHEMA_VERSION, inspect_scene

__all__ = [
    "DIAGNOSTICS_SCHEMA_VERSION",
    "analyze_legibility",
    "critique_scene",
    "detect_visual_tangents",
    "inspect_scene",
]
