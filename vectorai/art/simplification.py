"""Artistic simplification, shape-language, visual mass unification, and hierarchy analysis."""

from __future__ import annotations

import math
from typing import Any

from vectorai.geometry.curves import simplify_points
from vectorai.geometry.deform import node_to_editable_path
from vectorai.geometry.path_ir import EditablePath, parse_svg_path
from vectorai.model.boolean_ops import boolean_nodes
from vectorai.model.geometry import Point2D, Transform2D, fmt_num
from vectorai.model.nodes import CircleNode, GroupNode, PathNode, RectNode, VectorNode
from vectorai.model.scene import Scene
from vectorai.model.style import Style

SHAPE_LANGUAGES: dict[str, dict[str, Any]] = {
    "round": {
        "mood": "friendly, approachable, soft, cozy, playful",
        "corner_ratio": 0.42,
        "curve_tension": 0.38,
        "asymmetry_hint": "subtle tilt or gentle squash-and-stretch",
    },
    "square": {
        "mood": "stable, trustworthy, architectural, grounded, sturdy",
        "corner_ratio": 0.12,
        "curve_tension": 0.08,
        "asymmetry_hint": "offset structural weight or stepped silhouette",
    },
    "triangular": {
        "mood": "dynamic, sharp, energetic, mischievous, directional",
        "corner_ratio": 0.04,
        "curve_tension": 0.0,
        "asymmetry_hint": "strong diagonal thrust and unequal apex angles",
    },
    "organic": {
        "mood": "natural, living, fluid, expressive, handcrafted",
        "corner_ratio": 0.30,
        "curve_tension": 0.48,
        "asymmetry_hint": "controlled rhythmic variation in contour curvature",
    },
}


def _sample_path_points(path_d: str, samples_per_seg: int = 8) -> tuple[list[Point2D], bool]:
    ep = parse_svg_path(path_d)
    if not ep.subpaths:
        return [], False
    sp = ep.subpaths[0]
    pts: list[Point2D] = []
    for seg in sp.segments:
        for i in range(samples_per_seg):
            t = i / samples_per_seg
            pts.append(seg.point_at(t))
    if sp.segments:
        pts.append(sp.segments[-1].point_at(1.0))
    return pts, sp.closed


def _points_to_path_d(pts: list[Point2D], *, closed: bool = True, precision: int = 2) -> str:
    if not pts:
        return ""
    parts = [f"M {fmt_num(pts[0].x, precision)} {fmt_num(pts[0].y, precision)}"]
    for p in pts[1:]:
        parts.append(f"L {fmt_num(p.x, precision)} {fmt_num(p.y, precision)}")
    if closed:
        parts.append("Z")
    return " ".join(parts)


def _rounded_polygon_d(pts: list[Point2D], *, radius: float, precision: int = 2) -> str:
    n = len(pts)
    if n < 3 or radius <= 0:
        return _points_to_path_d(pts, closed=True, precision=precision)
    cmds: list[str] = []
    for i in range(n):
        p_prev = pts[(i - 1) % n]
        p_curr = pts[i]
        p_next = pts[(i + 1) % n]
        d1 = math.hypot(p_curr.x - p_prev.x, p_curr.y - p_prev.y)
        d2 = math.hypot(p_next.x - p_curr.x, p_next.y - p_curr.y)
        r = min(radius, d1 * 0.45, d2 * 0.45)
        if d1 < 1e-6 or d2 < 1e-6 or r <= 1e-4:
            cmds.append(f"{'M' if i == 0 else 'L'} {fmt_num(p_curr.x, precision)} {fmt_num(p_curr.y, precision)}")
            continue
        p_in = Point2D(p_curr.x - (p_curr.x - p_prev.x) * (r / d1), p_curr.y - (p_curr.y - p_prev.y) * (r / d1))
        p_out = Point2D(p_curr.x + (p_next.x - p_curr.x) * (r / d2), p_curr.y + (p_next.y - p_curr.y) * (r / d2))
        cmds.append(f"{'M' if i == 0 else 'L'} {fmt_num(p_in.x, precision)} {fmt_num(p_in.y, precision)}")
        cmds.append(
            f"Q {fmt_num(p_curr.x, precision)} {fmt_num(p_curr.y, precision)} "
            f"{fmt_num(p_out.x, precision)} {fmt_num(p_out.y, precision)}"
        )
    cmds.append("Z")
    return " ".join(cmds)


def abstract_silhouette(
    path_d: str,
    *,
    tolerance: float = 3.0,
    precision: int = 2,
) -> str:
    """Simplify and abstract a vector path silhouette while preserving expressive landmarks."""
    pts, closed = _sample_path_points(path_d, samples_per_seg=10)
    if len(pts) < 3:
        return path_d
    simplified = simplify_points(pts, tolerance=max(0.2, float(tolerance)))
    if len(simplified) < 3:
        simplified = pts[:3]
    return _points_to_path_d(simplified, closed=closed, precision=precision)


def apply_shape_language(
    path_d: str,
    *,
    language: str = "round",
    strength: float = 0.5,
    seed: int = 42,
    precision: int = 2,
) -> str:
    """Transform an arbitrary closed/open contour toward a cohesive shape language (round, square, triangular, organic)."""
    lang = language.strip().lower()
    if lang not in SHAPE_LANGUAGES:
        raise ValueError(f"Unknown shape language {language!r}; expected one of {sorted(SHAPE_LANGUAGES)}")
    s = max(0.0, min(1.0, float(strength)))
    pts, closed = _sample_path_points(path_d, samples_per_seg=6)
    if len(pts) < 3:
        return path_d

    # Simplify first to key landmarks so shape-language transforms act cleanly on silhouette corners
    min_x = min(p.x for p in pts)
    max_x = max(p.x for p in pts)
    min_y = min(p.y for p in pts)
    max_y = max(p.y for p in pts)
    diag = math.hypot(max_x - min_x, max_y - min_y) or 1.0
    landmarks = simplify_points(pts, tolerance=max(1.0, diag * 0.025))
    if closed and len(landmarks) > 3 and math.hypot(landmarks[0].x - landmarks[-1].x, landmarks[0].y - landmarks[-1].y) < 1e-3:
        landmarks = landmarks[:-1]
    if len(landmarks) < 3:
        return path_d

    if lang == "round":
        radius = diag * 0.08 * (0.4 + 0.6 * s)
        return _rounded_polygon_d(landmarks, radius=radius, precision=precision)

    if lang == "square":
        # Quantize normals slightly toward axis-aligned / 45-deg bevels
        cx = (min_x + max_x) / 2.0
        cy = (min_y + max_y) / 2.0
        squared: list[Point2D] = []
        for p in landmarks:
            dx, dy = p.x - cx, p.y - cy
            bx = (max_x - cx) if dx >= 0 else (min_x - cx)
            by = (max_y - cy) if dy >= 0 else (min_y - cy)
            nx = p.x + (cx + bx - p.x) * (0.28 * s)
            ny = p.y + (cy + by - p.y) * (0.28 * s)
            squared.append(Point2D(nx, ny))
        radius = diag * 0.025 * (1.0 - 0.5 * s)
        return _rounded_polygon_d(squared, radius=max(0.5, radius), precision=precision)

    if lang == "triangular":
        # Emphasize sharp directional silhouette with crisp vertices
        sharp = simplify_points(landmarks, tolerance=max(1.5, diag * (0.04 + 0.05 * s)))
        if len(sharp) < 3:
            sharp = landmarks[:3]
        return _points_to_path_d(sharp, closed=closed, precision=precision)

    # Organic: controlled asymmetric sinusoidal displacement + smooth rounding
    cx = (min_x + max_x) / 2.0
    cy = (min_y + max_y) / 2.0
    organic: list[Point2D] = []
    for idx, p in enumerate(landmarks):
        ang = math.atan2(p.y - cy, p.x - cx)
        wobble = math.sin(ang * 2.0 + seed * 0.7) * 0.6 + math.cos(ang * 3.0 + idx * 0.5) * 0.4
        scale = 1.0 + wobble * 0.08 * s
        organic.append(Point2D(cx + (p.x - cx) * scale, cy + (p.y - cy) * scale))
    radius = diag * 0.06 * (0.5 + 0.5 * s)
    return _rounded_polygon_d(organic, radius=radius, precision=precision)


def unify_masses(
    scene: Scene,
    target_ids: list[str],
    new_id: str,
    *,
    style: Style | None = None,
    remove_sources: bool = True,
    layer_id: str | None = None,
    parent_id: str | None = None,
) -> PathNode:
    """Unify two or more overlapping visual masses into one cohesive silhouette PathNode."""
    if len(target_ids) < 2:
        raise ValueError("unify_masses requires at least 2 target node IDs")
    nodes: list[VectorNode] = []
    for tid in target_ids:
        nd = scene.find_node(tid)
        if nd is None:
            raise ValueError(f"Target node {tid!r} not found in scene")
        nodes.append(nd)

    merged_d, _ = boolean_nodes([(nd, Transform2D.identity()) for nd in nodes], "union")

    eff_style = style if style is not None else Style.from_dict(nodes[0].style.to_dict())
    result = PathNode(id=new_id, name=f"Unified mass ({new_id})", d=merged_d, style=eff_style)

    if remove_sources:
        for tid in target_ids:
            scene.remove_node(tid)

    if parent_id:
        parent = scene.find_node(parent_id)
        if not isinstance(parent, GroupNode):
            raise ValueError(f"Parent {parent_id!r} is not a GroupNode")
        parent.children.append(result)
    else:
        layer = scene.ensure_layer(layer_id or (scene.layers[0].id if scene.layers else "main"))
        layer.children.append(result)
    return result


def exaggerate_proportions(
    scene: Scene,
    target_id: str,
    *,
    scale_x: float = 1.0,
    scale_y: float = 1.0,
    skew_x: float = 0.0,
    pivot: str = "center",
) -> VectorNode:
    """Apply intentional proportion exaggeration / caricaturization around a semantic pivot."""
    node = scene.find_node(target_id)
    if node is None:
        raise ValueError(f"Target node {target_id!r} not found in scene")
    bb = scene.world_bbox(target_id)
    if bb is None:
        return node

    if pivot == "top":
        px, py = bb.cx, bb.min_y
    elif pivot == "bottom":
        px, py = bb.cx, bb.max_y
    elif pivot == "left":
        px, py = bb.min_x, bb.cy
    elif pivot == "right":
        px, py = bb.max_x, bb.cy
    else:
        px, py = bb.cx, bb.cy

    tf = Transform2D.scale(float(scale_x), float(scale_y), px, py)
    if abs(skew_x) > 1e-6:
        rad = math.radians(float(skew_x))
        skew_mat = Transform2D(1.0, 0.0, math.tan(rad), 1.0, -py * math.tan(rad), 0.0)
        tf = skew_mat.compose(tf)
    node.transform = tf.compose(node.transform)
    return node


def prune_irrelevant_details(
    scene: Scene,
    *,
    min_visual_ratio: float = 0.0015,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Identify (and optionally prune) visually irrelevant micro-details relative to canvas area.

    Never enforces an arbitrary node cap; evaluates each element by visual footprint.
    """
    vp = scene.viewport_bbox
    vp_area = max(1.0, vp.width * vp.height)
    candidates: list[dict[str, Any]] = []

    def _walk(container: GroupNode, parent_world: Transform2D) -> None:
        c_world = parent_world.compose(container.transform)
        for child in list(container.children):
            if not child.visible:
                continue
            if isinstance(child, GroupNode):
                _walk(child, c_world)
                continue
            bb = child.world_bbox(c_world)
            if bb is None:
                continue
            area = bb.width * bb.height
            ratio = area / vp_area
            if 0.0 < ratio < min_visual_ratio:
                candidates.append(
                    {
                        "id": child.id,
                        "kind": child.kind,
                        "area_ratio": round(ratio, 6),
                        "width": round(bb.width, 2),
                        "height": round(bb.height, 2),
                    }
                )
                if not dry_run:
                    container.children.remove(child)

    identity = Transform2D.identity()
    for layer in scene.layers:
        if layer.visible:
            _walk(layer, identity)

    return {
        "min_visual_ratio": min_visual_ratio,
        "dry_run": dry_run,
        "pruned_count": 0 if dry_run else len(candidates),
        "candidate_count": len(candidates),
        "details": candidates,
    }


def analyze_shape_hierarchy(scene: Scene) -> dict[str, Any]:
    """Classify shapes into primary/secondary/tertiary hierarchy and detect primitive-assembly risk."""
    vp = scene.viewport_bbox
    vp_area = max(1.0, vp.width * vp.height)
    drawables: list[dict[str, Any]] = []

    def _walk(container: GroupNode, parent_world: Transform2D) -> None:
        c_world = parent_world.compose(container.transform)
        for child in container.children:
            if not child.visible:
                continue
            if isinstance(child, GroupNode):
                _walk(child, c_world)
                continue
            bb = child.world_bbox(c_world)
            area = (bb.width * bb.height) if bb is not None else 0.0
            drawables.append(
                {
                    "id": child.id,
                    "kind": child.kind,
                    "area": area,
                    "area_ratio": round(area / vp_area, 5),
                    "is_primitive": isinstance(child, (CircleNode, RectNode)),
                }
            )

    identity = Transform2D.identity()
    for layer in scene.layers:
        if layer.visible:
            _walk(layer, identity)

    if not drawables:
        return {
            "total_drawables": 0,
            "primary": [],
            "secondary": [],
            "tertiary": [],
            "negative_space_ratio": 1.0,
            "primitive_assembly_risk": False,
            "guidance": ["Scene has no visible drawable shapes."],
        }

    max_area = max(d["area"] for d in drawables) or 1.0
    primary = [d for d in drawables if d["area"] >= max_area * 0.28]
    secondary = [d for d in drawables if max_area * 0.06 <= d["area"] < max_area * 0.28]
    tertiary = [d for d in drawables if d["area"] < max_area * 0.06]

    content_bb = scene.content_bbox()
    content_area = (content_bb.width * content_bb.height) if content_bb is not None else 0.0
    neg_space = round(max(0.0, 1.0 - min(1.0, content_area / vp_area)), 4)

    prim_ratio = sum(1 for d in drawables if d["is_primitive"]) / len(drawables)
    has_custom_paths = any(d["kind"] == "path" for d in drawables)
    primitive_risk = len(drawables) >= 6 and prim_ratio >= 0.85 and not has_custom_paths

    guidance: list[str] = []
    if primitive_risk:
        guidance.append(
            "High primitive-only ratio detected (circles/rects without unified silhouettes); "
            "consider 'unify_masses' or custom Bezier curves so the subject does not read as an arbitrary primitive assembly."
        )
    if len(tertiary) > max(12, len(primary) * 8):
        guidance.append(
            f"Scene has {len(tertiary)} tertiary micro-elements vs {len(primary)} primary masses; "
            "verify small-size legibility with 'preview --eval' or 'prune_details'."
        )
    if not guidance:
        guidance.append("Shape hierarchy (primary/secondary/tertiary) is balanced for its visual purpose.")

    return {
        "total_drawables": len(drawables),
        "primary": [d["id"] for d in primary],
        "secondary": [d["id"] for d in secondary],
        "tertiary": [d["id"] for d in tertiary],
        "counts": {"primary": len(primary), "secondary": len(secondary), "tertiary": len(tertiary)},
        "negative_space_ratio": neg_space,
        "primitive_assembly_risk": primitive_risk,
        "guidance": guidance,
    }


def node_to_abstract_path_d(node: VectorNode, *, tolerance: float = 3.0) -> str:
    """Convert any drawable VectorNode to an abstracted silhouette SVG path string."""
    ep: EditablePath = node_to_editable_path(node)
    return abstract_silhouette(ep.to_svg_d(), tolerance=tolerance)
