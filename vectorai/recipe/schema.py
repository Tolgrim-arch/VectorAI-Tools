"""Recipe schema definitions, op catalog, and fuzzy field linting for AI agents."""

from __future__ import annotations

import difflib
from typing import Any

RECIPE_SCHEMA_VERSION = 1

STYLE_FIELDS: frozenset[str] = frozenset(
    {
        "fill",
        "fill_opacity",
        "fill_rule",
        "stroke",
        "stroke_width",
        "stroke_opacity",
        "stroke_linecap",
        "stroke_linejoin",
        "stroke_dasharray",
        "opacity",
        "font_family",
        "font_size",
        "font_weight",
        "text_anchor",
        "clip_path",
        "mask",
        "filter",
    }
)

COMMON_NODE_OP_FIELDS: frozenset[str] = (
    frozenset({"op", "id", "name", "tags", "pivot", "anchors", "layer", "parent", "index", "visible", "style", "transform", "metadata"})
    | STYLE_FIELDS
)

TOP_LEVEL_RECIPE_FIELDS: frozenset[str] = frozenset(
    {"schema_version", "extends", "canvas", "palette", "defs", "ops", "metadata"}
)

OP_SPECS: dict[str, dict[str, Any]] = {
    # Structure & definitions
    "layer": {
        "category": "structure",
        "summary": "Create or select a top-level layer.",
        "required": ["id"],
        "optional": ["name", "visible", "style", "transform", "metadata", *sorted(STYLE_FIELDS)],
        "example": {"op": "layer", "id": "foreground", "name": "Foreground"},
    },
    "group": {
        "category": "structure",
        "summary": "Create a group container node inside a layer or parent group.",
        "required": [],
        "optional": ["id", "name", "layer", "parent", "index", "visible", "style", "transform", "metadata", *sorted(STYLE_FIELDS)],
        "example": {"op": "group", "id": "badge", "layer": "main", "transform": {"translate": [64, 64]}},
    },
    "def": {
        "category": "structure",
        "summary": "Add or replace a reusable definition (linear_gradient, radial_gradient, clip_path).",
        "required": ["kind", "id"],
        "optional": ["x1", "y1", "x2", "y2", "cx", "cy", "r", "fx", "fy", "units", "stops", "children"],
        "example": {
            "op": "def",
            "kind": "linear_gradient",
            "id": "sky_grad",
            "x1": 0, "y1": 0, "x2": 0, "y2": 1,
            "stops": [{"offset": 0, "color": "#0ea5e9"}, {"offset": 1, "color": "#1e3a8a"}],
        },
    },
    # Low-level primitives
    "rect": {
        "category": "primitive",
        "summary": "Add a rectangle (optionally rounded via rx/ry).",
        "required": ["width", "height"],
        "optional": ["x", "y", "rx", "ry", *sorted(COMMON_NODE_OP_FIELDS - {"op"})],
        "example": {"op": "rect", "id": "card", "x": 32, "y": 32, "width": 200, "height": 120, "rx": 12, "fill": "#1e293b"},
    },
    "circle": {
        "category": "primitive",
        "summary": "Add a circle centered at (cx, cy) with radius r.",
        "required": ["cx", "cy", "r"],
        "optional": sorted(COMMON_NODE_OP_FIELDS - {"op"}),
        "example": {"op": "circle", "id": "sun", "cx": 256, "cy": 256, "r": 80, "fill": "#f59e0b"},
    },
    "ellipse": {
        "category": "primitive",
        "summary": "Add an ellipse centered at (cx, cy) with radii (rx, ry).",
        "required": ["cx", "cy", "rx", "ry"],
        "optional": sorted(COMMON_NODE_OP_FIELDS - {"op"}),
        "example": {"op": "ellipse", "id": "shadow", "cx": 256, "cy": 420, "rx": 110, "ry": 20, "fill": "#000000", "opacity": 0.2},
    },
    "line": {
        "category": "primitive",
        "summary": "Add a line segment from (x1, y1) to (x2, y2).",
        "required": ["x1", "y1", "x2", "y2"],
        "optional": sorted(COMMON_NODE_OP_FIELDS - {"op"}),
        "example": {"op": "line", "id": "axis", "x1": 40, "y1": 256, "x2": 472, "y2": 256, "stroke": "#94a3b8", "stroke_width": 2},
    },
    "polyline": {
        "category": "primitive",
        "summary": "Add an open polyline from a sequence of [x, y] points.",
        "required": ["points"],
        "optional": sorted(COMMON_NODE_OP_FIELDS - {"op"}),
        "example": {"op": "polyline", "id": "wave", "points": [[40, 200], [120, 140], [200, 200]], "fill": "none", "stroke": "#38bdf8", "stroke_width": 4},
    },
    "polygon": {
        "category": "primitive",
        "summary": "Add a closed polygon from a sequence of [x, y] points.",
        "required": ["points"],
        "optional": sorted(COMMON_NODE_OP_FIELDS - {"op"}),
        "example": {"op": "polygon", "id": "tri", "points": [[256, 64], [420, 380], [92, 380]], "fill": "#22c55e"},
    },
    "path": {
        "category": "primitive",
        "summary": "Add an arbitrary SVG path from a standard `d` path data string.",
        "required": ["d"],
        "optional": sorted(COMMON_NODE_OP_FIELDS - {"op"}),
        "example": {"op": "path", "id": "swoosh", "d": "M 40 256 C 140 120 372 392 472 256", "fill": "none", "stroke": "#f43f5e", "stroke_width": 6},
    },
    "text": {
        "category": "primitive",
        "summary": "Add a vector text element at (x, y).",
        "required": ["x", "y", "text"],
        "optional": sorted(COMMON_NODE_OP_FIELDS - {"op"}),
        "example": {"op": "text", "id": "label", "x": 256, "y": 460, "text": "VECTOR", "font_size": 28, "text_anchor": "middle", "fill": "#f8fafc"},
    },
    # High-level geometric builders
    "regular_polygon": {
        "category": "geometry",
        "summary": "Generate a regular n-gon centered at (cx, cy) with radius r and n sides.",
        "required": ["cx", "cy", "r", "sides"],
        "optional": ["rotation", *sorted(COMMON_NODE_OP_FIELDS - {"op"})],
        "example": {"op": "regular_polygon", "id": "hex", "cx": 256, "cy": 256, "r": 120, "sides": 6, "fill": "#6366f1"},
    },
    "star": {
        "category": "geometry",
        "summary": "Generate a star polygon with outer_r, inner_r, and point count.",
        "required": ["cx", "cy", "outer_r", "inner_r"],
        "optional": ["points", "rotation", *sorted(COMMON_NODE_OP_FIELDS - {"op"})],
        "example": {"op": "star", "id": "emblem", "cx": 256, "cy": 256, "outer_r": 110, "inner_r": 48, "points": 5, "fill": "#facc15"},
    },
    "arc": {
        "category": "geometry",
        "summary": "Generate an elliptical arc path (`close`: 'none', 'chord', or 'pie').",
        "required": ["cx", "cy", "rx", "ry", "start_deg", "end_deg"],
        "optional": ["close", *sorted(COMMON_NODE_OP_FIELDS - {"op"})],
        "example": {"op": "arc", "id": "slice", "cx": 256, "cy": 256, "rx": 100, "ry": 100, "start_deg": -90, "end_deg": 45, "close": "pie", "fill": "#10b981"},
    },
    "smooth_curve": {
        "category": "geometry",
        "summary": "Generate a smooth Catmull-Rom cubic Bezier path through waypoints.",
        "required": ["points"],
        "optional": ["closed", "tension", *sorted(COMMON_NODE_OP_FIELDS - {"op"})],
        "example": {"op": "smooth_curve", "id": "blob", "points": [[200, 120], [340, 180], [300, 340], [160, 290]], "closed": True, "tension": 0.25, "fill": "#ec4899"},
    },
    "calligraphic_stroke": {
        "category": "geometry",
        "summary": "Generate a variable-width calligraphic stroke polygon/path from waypoints and per-point widths.",
        "required": ["points", "widths"],
        "optional": ["closed", "precision", *sorted(COMMON_NODE_OP_FIELDS - {"op"})],
        "example": {"op": "calligraphic_stroke", "id": "brush", "points": [[40, 200], [160, 120], [280, 200]], "widths": [4, 18, 2], "fill": "#f8fafc"},
    },
    # Incremental editing operations
    "update": {
        "category": "edit",
        "summary": "Incrementally update geometric attributes, visibility, name, or metadata of an existing node.",
        "required": ["target"],
        "optional": ["set", "name", "visible", "metadata"],
        "example": {"op": "update", "target": "sun", "set": {"r": 96, "cy": 220}},
    },
    "restyle": {
        "category": "edit",
        "summary": "Merge or clear style properties on an existing node.",
        "required": ["target"],
        "optional": ["style", *sorted(STYLE_FIELDS)],
        "example": {"op": "restyle", "target": "emblem", "fill": "#38bdf8", "stroke": "#ffffff", "stroke_width": 4},
    },
    "transform": {
        "category": "edit",
        "summary": "Compose (or replace) a 2D affine transform on an existing node.",
        "required": ["target"],
        "optional": ["replace", "matrix", "translate", "rotate", "scale", "pivot", "skew_x", "skew_y"],
        "example": {"op": "transform", "target": "emblem", "rotate": 18, "pivot": [256, 256]},
    },
    "remove": {
        "category": "edit",
        "summary": "Remove an existing node or layer from the scene.",
        "required": ["target"],
        "optional": [],
        "example": {"op": "remove", "target": "shadow"},
    },
    "reorder": {
        "category": "edit",
        "summary": "Change the z-order or parent container of an existing node.",
        "required": ["target"],
        "optional": ["parent", "layer", "index", "position"],
        "example": {"op": "reorder", "target": "emblem", "position": "front"},
    },
    "clone": {
        "category": "edit",
        "summary": "Duplicate an existing node (or group) with a new ID and optional transform/style overrides.",
        "required": ["target"],
        "optional": ["id", "layer", "parent", "index", "transform", "style", *sorted(STYLE_FIELDS)],
        "example": {"op": "clone", "target": "emblem", "id": "emblem_copy", "transform": {"translate": [120, 0]}},
    },
    "set_palette": {
        "category": "edit",
        "summary": "Add or override named color tokens in the scene palette.",
        "required": ["colors"],
        "optional": [],
        "example": {"op": "set_palette", "colors": {"accent": "#22d3ee"}},
    },
    "set_canvas": {
        "category": "edit",
        "summary": "Update scene canvas dimensions, view_box, background, title, or description.",
        "required": [],
        "optional": ["width", "height", "view_box", "background", "title", "description"],
        "example": {"op": "set_canvas", "background": "#020617"},
    },
    # Spatial composition, alignment, symmetry, and arrays
    "align": {
        "category": "composition",
        "summary": "Align one or more nodes horizontally and/or vertically relative to canvas, selection, or a reference node.",
        "required": ["targets"],
        "optional": ["target", "horizontal", "vertical", "relative_to", "margin"],
        "example": {"op": "align", "targets": ["title", "emblem"], "horizontal": "center", "relative_to": "canvas"},
    },
    "distribute": {
        "category": "composition",
        "summary": "Evenly distribute 3+ nodes along x or y by equal gaps ('space_between') or centers ('centers').",
        "required": ["targets"],
        "optional": ["axis", "mode", "bounds", "margin"],
        "example": {"op": "distribute", "targets": ["dot_1", "dot_2", "dot_3"], "axis": "x", "mode": "space_between"},
    },
    "fit_to_viewbox": {
        "category": "composition",
        "summary": "Proportionally scale and center a target node/group/layer (or 'all') inside the viewBox with padding.",
        "required": [],
        "optional": ["target", "padding", "allow_upscale"],
        "example": {"op": "fit_to_viewbox", "target": "all", "padding": 32},
    },
    "mirror": {
        "category": "composition",
        "summary": "Clone (or transform in-place) a node mirrored across an x or y axis.",
        "required": ["target"],
        "optional": ["axis", "origin", "in_place", "id", "layer", "parent"],
        "example": {"op": "mirror", "target": "left_wing", "axis": "x", "origin": "canvas_center", "id": "right_wing"},
    },
    "linear_array": {
        "category": "composition",
        "summary": "Repeat a target node linearly count times with [dx, dy] step.",
        "required": ["target", "count", "step"],
        "optional": ["id_prefix"],
        "example": {"op": "linear_array", "target": "pillar", "count": 5, "step": [60, 0], "id_prefix": "pillar_"},
    },
    "grid_array": {
        "category": "composition",
        "summary": "Repeat a target node in a rows x cols grid with [dx, dy] spacing.",
        "required": ["target", "rows", "cols", "spacing"],
        "optional": ["id_prefix"],
        "example": {"op": "grid_array", "target": "tile", "rows": 3, "cols": 4, "spacing": [48, 48]},
    },
    "radial_array": {
        "category": "composition",
        "summary": "Repeat a target node radially around a center point.",
        "required": ["target", "count"],
        "optional": ["center", "start_deg", "end_deg", "rotate_items", "id_prefix"],
        "example": {"op": "radial_array", "target": "petal", "count": 8, "center": [256, 256], "rotate_items": True},
    },
    # Advanced geometric boolean & offset operations (optional shapely backend)
    "boolean": {
        "category": "geometry",
        "summary": "Combine 2+ closed shapes via union, difference, intersection, or xor into a clean SVG path.",
        "required": ["mode", "targets"],
        "optional": ["keep_sources", "segments", "precision", *sorted(COMMON_NODE_OP_FIELDS - {"op"})],
        "example": {"op": "boolean", "mode": "difference", "targets": ["outer_ring", "inner_hole"], "id": "donut"},
    },
    "offset": {
        "category": "geometry",
        "summary": "Expand (positive distance) or inset (negative distance) a closed shape into a new SVG path.",
        "required": ["target", "distance"],
        "optional": ["join_style", "keep_source", "segments", "precision", *sorted(COMMON_NODE_OP_FIELDS - {"op"})],
        "example": {"op": "offset", "target": "badge", "distance": 10, "join_style": "round", "id": "badge_halo"},
    },
    # Universal geometric engine operations
    "bezier": {
        "category": "geometry",
        "summary": "Create an explicit quadratic or cubic Bezier curve from control points.",
        "required": ["points"],
        "optional": ["degree", "closed", "precision", *sorted(COMMON_NODE_OP_FIELDS - {"op"})],
        "example": {"op": "bezier", "id": "c1", "degree": "cubic", "points": [[20, 100], [60, 20], [140, 180], [180, 100]], "fill": "none", "stroke": "#38bdf8", "stroke_width": 4},
    },
    "spline": {
        "category": "geometry",
        "summary": "Interpolate a C1-continuous spline ('catmull_rom', 'cardinal', or 'natural') through waypoints.",
        "required": ["points"],
        "optional": ["mode", "tension", "closed", "precision", *sorted(COMMON_NODE_OP_FIELDS - {"op"})],
        "example": {"op": "spline", "id": "sp1", "mode": "catmull_rom", "points": [[20, 100], [90, 40], [160, 140], [220, 80]], "fill": "none", "stroke": "#22c55e", "stroke_width": 4},
    },
    "fillet": {
        "category": "geometry",
        "summary": "Round corners of a target shape or point sequence with exact tangent circular arcs.",
        "required": ["radius"],
        "optional": ["target", "points", "closed", "keep_source", "samples_per_segment", "precision", *sorted(COMMON_NODE_OP_FIELDS - {"op"})],
        "example": {"op": "fillet", "target": "hex", "radius": 14, "id": "hex_rounded"},
    },
    "chamfer": {
        "category": "geometry",
        "summary": "Bevel corners of a target shape or point sequence by a fixed edge distance.",
        "required": ["distance"],
        "optional": ["target", "points", "closed", "keep_source", "samples_per_segment", "precision", *sorted(COMMON_NODE_OP_FIELDS - {"op"})],
        "example": {"op": "chamfer", "target": "plate", "distance": 12, "id": "plate_beveled"},
    },
    "simplify": {
        "category": "geometry",
        "summary": "Simplify a path or polygon using Ramer-Douglas-Peucker within tolerance.",
        "required": ["tolerance"],
        "optional": ["target", "points", "closed", "keep_source", "samples_per_segment", "precision", *sorted(COMMON_NODE_OP_FIELDS - {"op"})],
        "example": {"op": "simplify", "target": "rough_line", "tolerance": 2.5},
    },
    "smooth": {
        "category": "geometry",
        "summary": "Smooth a polygon or polyline via Chaikin corner-cutting subdivision.",
        "required": [],
        "optional": ["target", "points", "iterations", "closed", "keep_source", "samples_per_segment", "precision", *sorted(COMMON_NODE_OP_FIELDS - {"op"})],
        "example": {"op": "smooth", "target": "poly", "iterations": 2},
    },
    "extrude": {
        "category": "geometry",
        "summary": "Extrude a 2D contour by [dx, dy] into a group of side faces and a shifted front cap.",
        "required": [],
        "optional": ["target", "points", "vector", "dx", "dy", "closed", "side_fill", "front_fill", "keep_source", "precision", *sorted(COMMON_NODE_OP_FIELDS - {"op"})],
        "example": {"op": "extrude", "target": "star1", "vector": [18, 22], "side_fill": "#334155", "front_fill": "#38bdf8"},
    },
    "variable_stroke": {
        "category": "geometry",
        "summary": "Build a variable-width contour along waypoints or a target path with flat/round/pointed caps.",
        "required": ["widths"],
        "optional": ["target", "points", "cap", "closed", "samples", "keep_source", "precision", *sorted(COMMON_NODE_OP_FIELDS - {"op"})],
        "example": {"op": "variable_stroke", "points": [[40, 100], [120, 60], [200, 100]], "widths": [2, 18, 2], "cap": "pointed", "fill": "#f43f5e"},
    },
    "path_edit": {
        "category": "edit",
        "summary": "Manipulate individual anchors, segments, Bezier handles, and tangential continuity on a path.",
        "required": ["target", "action"],
        "optional": ["subpath", "anchor", "segment", "handle", "to", "t", "mode", "preserve_handles", "precision"],
        "example": {"op": "path_edit", "target": "curve", "action": "enforce_tangency", "anchor": 1, "mode": "smooth"},
    },
    "symmetry": {
        "category": "composition",
        "summary": "Apply horizontal, vertical, custom-line, radial, or dihedral symmetry to a target node.",
        "required": ["target", "mode"],
        "optional": ["origin", "line", "count", "center", "id", "id_prefix"],
        "example": {"op": "symmetry", "target": "petal", "mode": "dihedral", "count": 6, "center": [256, 256]},
    },
    "repeat_along_path": {
        "category": "composition",
        "summary": "Repeat and orient a target node evenly by arc length along a trajectory path.",
        "required": ["target", "path", "count"],
        "optional": ["start_t", "end_t", "align_tangent", "normal_offset", "keep_source", "id_prefix"],
        "example": {"op": "repeat_along_path", "target": "bead", "path": "wave", "count": 8, "align_tangent": True},
    },
    "deform": {
        "category": "geometry",
        "summary": "Warp a shape using a 2D FFD control-point lattice or parametric wave/bend/twist/taper.",
        "required": ["target", "mode"],
        "optional": ["rows", "cols", "offsets", "amplitude", "frequency", "phase", "angle", "amount", "strength", "axis", "keep_source", "precision", *sorted(COMMON_NODE_OP_FIELDS - {"op"})],
        "example": {"op": "deform", "target": "banner", "mode": "wave", "amplitude": 14, "frequency": 2},
    },
    "morph": {
        "category": "geometry",
        "summary": "Interpolate between two compatible shapes at parameter t or across multiple steps.",
        "required": ["source_a", "source_b"],
        "optional": ["t", "steps", "samples", "smooth", "id_prefix", "precision", *sorted(COMMON_NODE_OP_FIELDS - {"op"})],
        "example": {"op": "morph", "source_a": "square", "source_b": "circle", "t": 0.5, "id": "squircle"},
    },
    "organic_shape": {
        "category": "geometry",
        "summary": "Procedurally generate deterministic organic blobs, flowing waves, or recursive branches.",
        "required": ["kind"],
        "optional": ["cx", "cy", "r", "lobes", "irregularity", "samples", "x0", "y0", "x1", "y1", "amplitude", "cycles", "x", "y", "length", "angle", "depth", "spread", "decay", "seed", "precision", *sorted(COMMON_NODE_OP_FIELDS - {"op"})],
        "example": {"op": "organic_shape", "kind": "blob", "id": "amoeba", "cx": 256, "cy": 256, "r": 90, "lobes": 6, "seed": 7, "fill": "#10b981"},
    },
    "compound_path": {
        "category": "geometry",
        "summary": "Combine multiple target shapes or subpath strings into one compound path region.",
        "required": [],
        "optional": ["targets", "subpaths", "keep_sources", "precision", *sorted(COMMON_NODE_OP_FIELDS - {"op"})],
        "example": {"op": "compound_path", "id": "ring", "targets": ["outer", "inner"], "fill_rule": "evenodd"},
    },
    # Scene-level reuse, relative placement, constraints, anchors, and tags
    "use": {
        "category": "structure",
        "summary": "Explicitly reuse an existing node by ID via SVG <use href='#id'>.",
        "required": ["href"],
        "optional": ["x", "y", *sorted(COMMON_NODE_OP_FIELDS - {"op"})],
        "example": {"op": "use", "id": "eye_right", "href": "eye_left", "x": 40, "y": 0},
    },
    "place_relative": {
        "category": "composition",
        "summary": "Position a node relative to another node ('above', 'below', 'left_of', 'right_of', 'centered_on', 'anchor').",
        "required": ["target", "reference", "relation"],
        "optional": ["gap", "offset", "target_anchor", "ref_anchor"],
        "example": {"op": "place_relative", "target": "hand_l", "reference": "arm_l", "relation": "anchor", "target_anchor": "wrist", "ref_anchor": "wrist"},
    },
    "add_constraint": {
        "category": "composition",
        "summary": "Attach a persistent geometric constraint ('attach_anchor', 'align_with', 'keep_inside', 'match_size') to the scene.",
        "required": ["kind", "target"],
        "optional": ["reference", "target_anchor", "ref_anchor", "offset", "horizontal", "vertical", "margin", "padding", "ratio", "axis", "solve"],
        "example": {"op": "add_constraint", "kind": "attach_anchor", "target": "head", "target_anchor": "bottom_center", "reference": "torso", "ref_anchor": "top_center"},
    },
    "solve_constraints": {
        "category": "composition",
        "summary": "Deterministically enforce all persistent geometric constraints on the scene.",
        "required": [],
        "optional": ["iterations"],
        "example": {"op": "solve_constraints", "iterations": 2},
    },
    "set_anchors": {
        "category": "edit",
        "summary": "Set or clear the local pivot and named anchor points on an existing node.",
        "required": ["target"],
        "optional": ["pivot", "anchors"],
        "example": {"op": "set_anchors", "target": "torso", "pivot": [256, 280], "anchors": {"neck": [256, 210]}},
    },
    "set_tags": {
        "category": "edit",
        "summary": "Set, add, or remove semantic tags on an existing node for targeted querying.",
        "required": ["target"],
        "optional": ["tags", "add", "remove"],
        "example": {"op": "set_tags", "target": "eye_left", "add": ["face", "highlight"]},
    },
    # Artistic craft: silhouettes, brush pressure, lighting, shading, textures, materials, projection
    "skeleton_volume": {
        "category": "art",
        "summary": "Construct a unified organic/structural silhouette from tapered bones or a [x, y, r] spine chain.",
        "required": [],
        "optional": ["bones", "spine", "arc_steps", "precision", *sorted(COMMON_NODE_OP_FIELDS - {"op"})],
        "example": {"op": "skeleton_volume", "id": "arm", "spine": [[100, 100, 18], [160, 130, 14], [220, 110, 9]], "fill": "#f5d0a9"},
    },
    "expressive_silhouette": {
        "category": "art",
        "summary": "Sculpt a contour with controlled directional asymmetry, organic tension, and pinch.",
        "required": [],
        "optional": ["target", "points", "asymmetry", "tension", "pinch", "seed", "closed", "keep_source", "precision", *sorted(COMMON_NODE_OP_FIELDS - {"op"})],
        "example": {"op": "expressive_silhouette", "target": "blob", "asymmetry": 0.16, "seed": 7},
    },
    "brush_stroke": {
        "category": "art",
        "summary": "Simulate variable-width brush pressure (taper, swell, calligraphic nib, custom pressures) along any path.",
        "required": [],
        "optional": ["target", "points", "profile", "min_width", "max_width", "samples", "cap", "nib_angle", "pressures", "closed", "keep_source", "precision", *sorted(COMMON_NODE_OP_FIELDS - {"op"})],
        "example": {"op": "brush_stroke", "target": "ink_line", "profile": "calligraphic", "min_width": 1.5, "max_width": 9, "fill": "#0f172a"},
    },
    "cel_shade": {
        "category": "art",
        "summary": "Apply directional multi-band cel shading clipped strictly to any arbitrary target shape.",
        "required": ["target"],
        "optional": ["id", "layer", "parent", "light_angle", "bands", "shadow_color", "highlight_color", "shadow_opacity", "highlight_opacity", "terminator_offset"],
        "example": {"op": "cel_shade", "target": "sphere", "light_angle": -135, "bands": 3},
    },
    "rim_light": {
        "category": "art",
        "summary": "Generate a directional rim highlight hugging the light-facing silhouette edge of a target shape.",
        "required": ["target"],
        "optional": ["id", "layer", "parent", "light_angle", "thickness", "color", "opacity"],
        "example": {"op": "rim_light", "target": "sphere", "light_angle": -135, "thickness": 6, "color": "#e0f2fe"},
    },
    "cast_shadow": {
        "category": "art",
        "summary": "Project a directional cast shadow from a target onto a ground plane.",
        "required": ["target"],
        "optional": ["id", "layer", "parent", "light_angle", "length", "squash", "ground_y", "color", "opacity", "blur"],
        "example": {"op": "cast_shadow", "target": "pillar", "light_angle": -135, "length": 0.7, "opacity": 0.3},
    },
    "contact_shadow": {
        "category": "art",
        "summary": "Generate a tight grounded contact shadow directly beneath a target.",
        "required": ["target"],
        "optional": ["id", "layer", "parent", "spread", "height", "ground_y", "color", "opacity", "blur"],
        "example": {"op": "contact_shadow", "target": "sphere", "spread": 0.8, "height": 12},
    },
    "ambient_occlusion": {
        "category": "art",
        "summary": "Generate approximate ambient occlusion along a shape perimeter or cast by an occluder.",
        "required": ["target"],
        "optional": ["id", "layer", "parent", "occluder", "radius", "color", "opacity"],
        "example": {"op": "ambient_occlusion", "target": "torso", "occluder": "head", "radius": 10},
    },
    "specular_highlight": {
        "category": "art",
        "summary": "Place a directionally aligned stylized specular highlight ('crescent', 'dot', 'streak', 'band') clipped to target.",
        "required": ["target"],
        "optional": ["id", "layer", "parent", "light_angle", "style_kind", "size", "offset_ratio", "color", "opacity"],
        "example": {"op": "specular_highlight", "target": "gem", "light_angle": -135, "style_kind": "band"},
    },
    "volume_gradient": {
        "category": "art",
        "summary": "Generate and apply a directional linear or radial volume gradient to a target shape.",
        "required": ["target"],
        "optional": ["mode", "light_angle", "base_color", "highlight_color", "shadow_color", "contrast", "grad_id"],
        "example": {"op": "volume_gradient", "target": "sphere", "mode": "radial", "light_angle": -135, "contrast": 0.25},
    },
    "hatching": {
        "category": "art",
        "summary": "Fill any arbitrary target shape with clipped pure-vector hatching or cross-hatching lines.",
        "required": ["target"],
        "optional": ["id", "layer", "parent", "angle", "spacing", "cross", "cross_angle", "stroke", "stroke_width", "opacity", "jitter", "seed"],
        "example": {"op": "hatching", "target": "stone", "angle": 45, "spacing": 7, "cross": True},
    },
    "stippling": {
        "category": "art",
        "summary": "Fill any arbitrary target shape with clipped deterministic vector stippling dots (optional shadow bias).",
        "required": ["target"],
        "optional": ["id", "layer", "parent", "count", "min_r", "max_r", "light_angle", "shadow_bias", "color", "opacity", "seed"],
        "example": {"op": "stippling", "target": "rock", "count": 90, "light_angle": -135, "shadow_bias": 0.7},
    },
    "procedural_pattern": {
        "category": "art",
        "summary": "Create a reusable pure-vector <pattern> ('stripes', 'dots', 'grid', 'waves', 'wood_grain', 'stone_speckle', 'weave', 'scales').",
        "required": ["id"],
        "optional": ["kind", "scale", "color", "background", "stroke_width", "opacity", "seed", "apply_to"],
        "example": {"op": "procedural_pattern", "id": "wood_pat", "kind": "wood_grain", "scale": 20, "color": "#78350f"},
    },
    "material_finish": {
        "category": "art",
        "summary": "Apply composable pure-vector material techniques ('metal', 'wood', 'glass', 'stone', 'skin', 'cloth', 'hair', 'water', 'foliage') to any shape.",
        "required": ["target", "material"],
        "optional": ["id", "layer", "parent", "base_color", "light_angle", "intensity", "detail", "seed", "enable_shading", "enable_texture", "enable_specular", "enable_rim"],
        "example": {"op": "material_finish", "target": "shield", "material": "metal", "base_color": "#94a3b8", "light_angle": -135},
    },
    "project_3d": {
        "category": "art",
        "summary": "Project 3D solids ('box', 'pyramid', 'prism') or custom 3D meshes via isometric, orthographic, or conic perspective.",
        "required": [],
        "optional": ["id", "layer", "parent", "mode", "solid", "size", "vertices", "faces", "origin", "yaw", "pitch", "roll", "scale", "focal_length", "camera_z", "base_color", "light_dir_3d", "stroke", "stroke_width"],
        "example": {"op": "project_3d", "id": "iso_cube", "mode": "isometric", "solid": "box", "size": [100, 80, 100], "base_color": "#38bdf8"},
    },
    "foreshorten": {
        "category": "art",
        "summary": "Apply projective foreshortening / trapezoidal perspective warp to any 2D shape or path.",
        "required": ["target"],
        "optional": ["id", "top_scale", "bottom_scale", "left_scale", "right_scale", "compress_x", "compress_y", "keep_source", "precision", *sorted(COMMON_NODE_OP_FIELDS - {"op"})],
        "example": {"op": "foreshorten", "target": "road", "top_scale": 0.45, "bottom_scale": 1.25},
    },
    "procedural_variation": {
        "category": "art",
        "summary": "Generate reproducible seeded variations (scale, rotation, lightness) of any target node.",
        "required": ["target"],
        "optional": ["count", "spacing", "scale_jitter", "rotate_jitter", "lightness_jitter", "seed", "id_prefix"],
        "example": {"op": "procedural_variation", "target": "leaf", "count": 4, "spacing": [60, 0], "seed": 12},
    },
    "unify_masses": {
        "category": "art",
        "summary": "Merge two or more overlapping shapes into one cohesive silhouette mass.",
        "required": ["id", "targets"],
        "optional": ["style", "remove_sources", "layer", "parent"],
        "example": {"op": "unify_masses", "id": "torso_mass", "targets": ["chest", "hips"], "remove_sources": True},
    },
    "abstract_silhouette": {
        "category": "art",
        "summary": "Simplify and abstract a node's silhouette while preserving characteristic landmarks.",
        "required": ["target"],
        "optional": ["id", "tolerance", "replace", "style", "layer", "parent"],
        "example": {"op": "abstract_silhouette", "target": "bird_body", "tolerance": 4.0, "replace": True},
    },
    "shape_language": {
        "category": "art",
        "summary": "Transform a contour toward a cohesive shape language (round, square, triangular, organic).",
        "required": ["target", "language"],
        "optional": ["id", "strength", "seed", "precision", "replace", "style", "layer", "parent"],
        "example": {"op": "shape_language", "target": "mascot_body", "language": "round", "strength": 0.6, "replace": True},
    },
    "exaggerate_proportions": {
        "category": "art",
        "summary": "Apply intentional proportion exaggeration or caricaturization around a semantic pivot.",
        "required": ["target"],
        "optional": ["scale_x", "scale_y", "skew_x", "pivot"],
        "example": {"op": "exaggerate_proportions", "target": "head_group", "scale_x": 1.25, "scale_y": 1.2, "pivot": "bottom"},
    },
    "prune_details": {
        "category": "art",
        "summary": "Prune visually irrelevant micro-details below a relative canvas area ratio (no arbitrary node cap).",
        "required": [],
        "optional": ["min_visual_ratio", "dry_run"],
        "example": {"op": "prune_details", "min_visual_ratio": 0.0015},
    },
    "organic_curve": {
        "category": "art",
        "summary": "Build a C1-continuous organic curve with optional scale-adaptive low-frequency irregularity.",
        "required": ["points"],
        "optional": ["closed", "smoothness", "irregularity", "frequency", "seed", "scale_adaptive", "precision", *sorted(COMMON_NODE_OP_FIELDS - {"op"})],
        "example": {"op": "organic_curve", "id": "hill", "points": [[0, 100], [50, 60], [120, 80], [180, 100]], "closed": False, "irregularity": 0.2},
    },
    "organic_blob": {
        "category": "art",
        "summary": "Generate a customizable, C1-smooth organic blob with natural lobes and controlled asymmetry.",
        "required": ["cx", "cy", "rx"],
        "optional": ["ry", "lobes", "irregularity", "asymmetry", "rotation_deg", "seed", "precision", *sorted(COMMON_NODE_OP_FIELDS - {"op"})],
        "example": {"op": "organic_blob", "id": "cloud_blob", "cx": 120, "cy": 90, "rx": 60, "ry": 42, "lobes": 5, "irregularity": 0.22},
    },
    "handcrafted_contour": {
        "category": "art",
        "summary": "Apply intentional handcrafted imperfection ('wobble', 'cutout', or 'painted') to any shape or path.",
        "required": ["target"],
        "optional": ["id", "mode", "intensity", "frequency", "seed", "scale_adaptive", "samples", "precision", "replace", "style", "layer", "parent"],
        "example": {"op": "handcrafted_contour", "target": "plate", "mode": "painted", "intensity": 0.3, "replace": True},
    },
    "deform_local": {
        "category": "art",
        "summary": "Locally push or pull a silhouette around a focal point with smooth cosine falloff.",
        "required": ["target", "focus_x", "focus_y", "radius", "dx", "dy"],
        "optional": ["id", "samples", "precision", "replace", "style", "layer", "parent"],
        "example": {"op": "deform_local", "target": "cheek", "focus_x": 140, "focus_y": 110, "radius": 30, "dx": 8, "dy": 4, "replace": True},
    },
    "painterly_stroke": {
        "category": "art",
        "summary": "Convert a spine polyline into a closed variable-width vector brushstroke with rounded or pointed ends.",
        "required": ["points"],
        "optional": ["base_width", "taper_start", "taper_end", "cap_style", "wobble", "seed", "precision", *sorted(COMMON_NODE_OP_FIELDS - {"op"})],
        "example": {"op": "painterly_stroke", "id": "brush_accent", "points": [[20, 20], [80, 35], [140, 25]], "base_width": 10, "cap_style": "pointed"},
    },
    "rubber_hose_limb": {
        "category": "art",
        "summary": "Create a flexible rubber-hose limb group with an anatomical pivot at start and optional hand/foot cap.",
        "required": ["start", "end"],
        "optional": ["id", "bend", "bend_side", "thickness", "stroke", "end_cap_radius", "end_cap_fill", "precision", "layer", "parent"],
        "example": {"op": "rubber_hose_limb", "id": "arm_left", "start": [110, 160], "end": [60, 120], "bend": 0.4, "thickness": 10, "end_cap_radius": 9},
    },
    "cartoon_eye_rig": {
        "category": "art",
        "summary": "Build an independent cartoon eye group with sclera, movable pupil, optional highlight, and eyelid blink.",
        "required": ["cx", "cy", "rx"],
        "optional": ["id", "ry", "pupil_rx", "pupil_ry", "gaze_x", "gaze_y", "blink", "lid_angle", "sclera_fill", "pupil_fill", "lid_fill", "stroke", "stroke_width", "highlight", "precision", "layer", "parent"],
        "example": {"op": "cartoon_eye_rig", "id": "eye_left", "cx": 130, "cy": 110, "rx": 14, "ry": 18, "gaze_x": 0.3, "blink": 0.15},
    },
    "expressive_brow": {
        "category": "art",
        "summary": "Create an expressive eyebrow curve with controllable arch and emotional tilt.",
        "required": ["cx", "cy", "width"],
        "optional": ["id", "arch", "tilt_deg", "stroke", "stroke_width", "precision", "layer", "parent"],
        "example": {"op": "expressive_brow", "id": "brow_left", "cx": 130, "cy": 86, "width": 24, "arch": 0.3, "tilt_deg": -8},
    },
    "mouth_rig": {
        "category": "art",
        "summary": "Create an interchangeable mouth group supporting expressions and basic lip-sync visemes.",
        "required": ["cx", "cy", "width"],
        "optional": ["id", "height", "viseme", "cavity_fill", "tongue_fill", "stroke", "stroke_width", "show_tongue", "replace", "precision", "layer", "parent"],
        "example": {"op": "mouth_rig", "id": "mouth", "cx": 150, "cy": 148, "width": 28, "height": 14, "viseme": "open_a"},
    },
    "squash_stretch": {
        "category": "art",
        "summary": "Apply volume-preserving squash and stretch to any character part or group around a semantic pivot.",
        "required": ["target"],
        "optional": ["amount", "axis", "pivot"],
        "example": {"op": "squash_stretch", "target": "body_group", "amount": -0.18, "axis": "vertical", "pivot": "bottom"},
    },
    "set_pivot": {
        "category": "art",
        "summary": "Store an explicit anatomical pivot coordinate and transform-origin metadata on a node or group.",
        "required": ["target"],
        "optional": ["pivot", "x", "y"],
        "example": {"op": "set_pivot", "target": "head_group", "pivot": "bottom"},
    },
    "apply_identity_profile": {
        "category": "color",
        "summary": "Load an external portable VisualIdentityProfile JSON (or inline dict), register semantic colors, and optionally remap colors in OKLab while preserving brand/logo nodes.",
        "required": [],
        "optional": ["profile_path", "profile", "remap_colors", "preserve_colors", "preserve_tags", "preserve_ids"],
        "example": {"op": "apply_identity_profile", "profile_path": "examples/profiles/cozy_warm_editorial.json", "remap_colors": True},
    },
    "remap_palette": {
        "category": "color",
        "summary": "Remap scene colors in OKLab to a limited palette (HEX list, JSON, .gpl, .pal, .hex, or local image), preserving official brand/logo colors.",
        "required": ["palette"],
        "optional": ["max_colors", "preserve_colors", "preserve_tags", "preserve_ids"],
        "example": {"op": "remap_palette", "palette": ["#232946", "#eebbc3", "#fffffe", "#ffd166"], "preserve_tags": ["brand"]},
    },
    "node_graph": {
        "category": "art",
        "summary": "Build an animation-ready node-and-edge graph (neural nets, agent loops, cloud topologies, algorithms) with per-node pivots.",
        "required": ["nodes"],
        "optional": ["id", "edges", "node_radius", "node_fill", "edge_stroke", "edge_width", "curved", "precision", "layer", "parent"],
        "example": {"op": "node_graph", "id": "nn", "nodes": [{"id": "a", "x": 60, "y": 100}, {"id": "b", "x": 180, "y": 100}], "edges": [["a", "b"]]},
    },
    "git_timeline": {
        "category": "art",
        "summary": "Build an animation-ready Git branch, commit, fork, and merge diagram with semantic commit IDs and pivots.",
        "required": ["branches"],
        "optional": ["id", "origin_x", "origin_y", "step_x", "lane_gap", "commit_radius", "stroke_width", "precision", "layer", "parent"],
        "example": {"op": "git_timeline", "id": "repo_flow", "branches": [{"name": "main", "commits": ["c1", "c2"]}]},
    },
    "data_flow_stream": {
        "category": "art",
        "summary": "Build a directional data-flow track with evenly distributed animatable packets ('circle', 'pill', 'diamond').",
        "required": ["points"],
        "optional": ["id", "packet_count", "packet_radius", "packet_shape", "track_stroke", "track_width", "packet_fill", "precision", "layer", "parent"],
        "example": {"op": "data_flow_stream", "id": "api_flow", "points": [[30, 120], [150, 80], [270, 120]], "packet_count": 5},
    },
    "chart_primitive": {
        "category": "art",
        "summary": "Build an editorial, animation-ready chart primitive ('bar', 'sparkline', 'radial_gauge', 'comparison_split').",
        "required": ["values"],
        "optional": ["id", "kind", "x", "y", "width", "height", "colors", "precision", "layer", "parent"],
        "example": {"op": "chart_primitive", "id": "stats", "kind": "bar", "values": [24, 58, 86, 42]},
    },
    "soften_corners": {
        "category": "art",
        "summary": "Convert sharp polygon/path vertices into slightly rounded tips (no razor-sharp corners).",
        "required": ["target"],
        "optional": ["id", "radius", "precision", "replace", "style", "layer", "parent"],
        "example": {"op": "soften_corners", "target": "hair_back", "radius": 4.5, "replace": True},
    },
    "silicone_limb": {
        "category": "art",
        "summary": "Build a length-preserving circular-bend silicone-rod limb using 2-bone IK apex control.",
        "required": ["root", "target"],
        "optional": ["id", "rest_length", "bend_dir", "roundness", "thickness", "stroke", "precision", "layer", "parent"],
        "example": {"op": "silicone_limb", "id": "leg_front", "root": [170, 174], "target": [200, 248], "rest_length": 88, "bend_dir": -1},
    },
    "pointing_arm": {
        "category": "art",
        "summary": "Build a flexible silicone-rod arm with a stylized hand and index finger pointing naturally at a target (e.g., text on a chalkboard).",
        "required": ["shoulder", "target"],
        "optional": ["id", "arm_length", "bend_dir", "thickness", "sleeve_color", "hand_color", "hand_size", "precision", "layer", "parent"],
        "example": {"op": "pointing_arm", "id": "arm_point", "shoulder": [120, 160], "target": [240, 110], "arm_length": 150},
    },
    "flexible_tail": {
        "category": "art",
        "summary": "Build a C1-smooth flexible tail/ribbon with deterministic travelling follow-through waves.",
        "required": ["base"],
        "optional": ["id", "length", "segments", "base_angle_deg", "time_sec", "frequency", "amplitude_deg", "phase_lag", "thickness", "stroke", "precision", "layer", "parent"],
        "example": {"op": "flexible_tail", "id": "cat_tail", "base": [110, 210], "length": 85, "time_sec": 0.4},
    },
}


def lint_recipe_top_level(recipe: dict[str, Any]) -> list[str]:
    """Return fuzzy warnings for unknown top-level keys in a recipe."""
    warnings: list[str] = []
    for key in recipe:
        if key not in TOP_LEVEL_RECIPE_FIELDS:
            suggestion = difflib.get_close_matches(key, sorted(TOP_LEVEL_RECIPE_FIELDS), n=1, cutoff=0.6)
            hint = f" (did you mean {suggestion[0]!r}?)" if suggestion else ""
            warnings.append(f"Unknown top-level recipe field {key!r}{hint}")
    return warnings


def lint_op(op: dict[str, Any], index: int) -> list[str]:
    """Return fuzzy warnings for unknown fields on a recipe operation."""
    kind = op.get("op")
    if not isinstance(kind, str) or kind not in OP_SPECS:
        return []
    spec = OP_SPECS[kind]
    allowed = {"op", *spec["required"], *spec["optional"]}
    warnings: list[str] = []
    for key in op:
        if key not in allowed:
            suggestion = difflib.get_close_matches(key, sorted(allowed), n=1, cutoff=0.6)
            hint = f" (did you mean {suggestion[0]!r}?)" if suggestion else ""
            warnings.append(f"ops[{index}] ({kind}): unknown field {key!r}{hint}")
    return warnings


def build_recipe_schema(op_name: str | None = None) -> dict[str, Any]:
    """Return machine-readable recipe schema and operation catalog."""
    if op_name is not None:
        if op_name not in OP_SPECS:
            suggestion = difflib.get_close_matches(op_name, sorted(OP_SPECS), n=1, cutoff=0.5)
            hint = f"; did you mean {suggestion[0]!r}?" if suggestion else ""
            raise ValueError(f"Unknown op {op_name!r}{hint}")
        return {
            "schema_version": RECIPE_SCHEMA_VERSION,
            "op": op_name,
            "spec": OP_SPECS[op_name],
        }
    return {
        "schema_version": RECIPE_SCHEMA_VERSION,
        "top_level_fields": sorted(TOP_LEVEL_RECIPE_FIELDS),
        "style_fields": sorted(STYLE_FIELDS),
        "ops": OP_SPECS,
    }
