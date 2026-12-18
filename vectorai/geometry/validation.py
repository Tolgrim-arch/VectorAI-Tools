"""Deep geometric and topological validation for vector scenes and paths."""

from __future__ import annotations

from typing import Any

from vectorai.geometry.path_ir import analyze_path, parse_svg_path
from vectorai.model.geometry import Point2D
from vectorai.model.nodes import GroupNode, PathNode, PolygonNode, VectorNode
from vectorai.model.scene import Scene


def _segments_intersect(a1: Point2D, a2: Point2D, b1: Point2D, b2: Point2D) -> bool:
    """Proper segment-segment intersection test (pure Python fallback)."""
    def orient(p: Point2D, q: Point2D, r: Point2D) -> float:
        return (q.x - p.x) * (r.y - p.y) - (q.y - p.y) * (r.x - p.x)

    o1 = orient(a1, a2, b1)
    o2 = orient(a1, a2, b2)
    o3 = orient(b1, b2, a1)
    o4 = orient(b1, b2, a2)
    return (o1 * o2 < -1e-9) and (o3 * o4 < -1e-9)


def _polygon_has_self_intersection(pts: list[Point2D]) -> bool:
    n = len(pts)
    if n < 4:
        return False
    for i in range(n):
        a1, a2 = pts[i], pts[(i + 1) % n]
        for j in range(i + 2, n):
            if i == 0 and j == n - 1:
                continue
            b1, b2 = pts[j], pts[(j + 1) % n]
            if _segments_intersect(a1, a2, b1, b2):
                return True
    return False


def _polygon_signed_area(pts: list[Point2D]) -> float:
    n = len(pts)
    if n < 3:
        return 0.0
    acc = 0.0
    for i in range(n):
        p1, p2 = pts[i], pts[(i + 1) % n]
        acc += p1.x * p2.y - p2.x * p1.y
    return acc * 0.5


def validate_node_geometry(node: VectorNode) -> list[dict[str, Any]]:
    """Inspect a single node for geometric discontinuities, degenerate segments, and topology errors."""
    issues: list[dict[str, Any]] = []

    if isinstance(node, PolygonNode) and len(node.points) >= 3:
        area = abs(_polygon_signed_area(node.points))
        if area <= 1e-6:
            issues.append(
                {
                    "code": "zero_area_geometry",
                    "severity": "warning",
                    "node_id": node.id,
                    "message": f"Polygon {node.id!r} has zero or near-zero area.",
                }
            )
        if _polygon_has_self_intersection(node.points):
            issues.append(
                {
                    "code": "self_intersection",
                    "severity": "warning",
                    "node_id": node.id,
                    "message": f"Polygon {node.id!r} contains self-intersecting edges (topological error).",
                }
            )

    elif isinstance(node, PathNode) and node.d.strip():
        try:
            editable = parse_svg_path(node.d)
        except ValueError as exc:
            issues.append(
                {
                    "code": "invalid_path_syntax",
                    "severity": "error",
                    "node_id": node.id,
                    "message": f"Path {node.id!r} failed to parse: {exc}",
                }
            )
            return issues

        report = analyze_path(editable)
        if report["degenerate_segments"] > 0:
            issues.append(
                {
                    "code": "degenerate_segment",
                    "severity": "warning",
                    "node_id": node.id,
                    "message": f"Path {node.id!r} contains {report['degenerate_segments']} zero-length segment(s).",
                }
            )
        for gap in report["accidental_gaps"]:
            if gap.get("nearly_closed"):
                issues.append(
                    {
                        "code": "accidental_discontinuity",
                        "severity": "warning",
                        "node_id": node.id,
                        "message": (
                            f"Open subpath {gap['subpath']} on {node.id!r} ends within {gap['gap']} units "
                            "of its start (possible accidental unclosed contour)."
                        ),
                    }
                )
            else:
                issues.append(
                    {
                        "code": "accidental_discontinuity",
                        "severity": "warning",
                        "node_id": node.id,
                        "message": f"Subpath {gap['subpath']} segment {gap['segment']} on {node.id!r} has a {gap['gap']}-unit gap.",
                    }
                )
        for sp_idx, sp in enumerate(editable.subpaths):
            if sp.closed:
                pts = sp.sample_points(steps_per_seg=8)
                if len(pts) > 1 and pts[0].distance_to(pts[-1]) <= 1e-6:
                    pts = pts[:-1]
                if len(pts) >= 4 and _polygon_has_self_intersection(pts):
                    issues.append(
                        {
                            "code": "self_intersection",
                            "severity": "warning",
                            "node_id": node.id,
                            "message": f"Closed subpath {sp_idx} on {node.id!r} is self-intersecting.",
                        }
                    )

    return issues


def validate_scene_geometry(scene: Scene) -> list[dict[str, Any]]:
    """Run deep geometric and topological checks across all visible nodes in a Scene."""
    issues: list[dict[str, Any]] = []

    def _walk(node: VectorNode, ancestor_visible: bool) -> None:
        vis = ancestor_visible and node.visible
        if not vis:
            return
        if isinstance(node, GroupNode):
            for child in node.children:
                _walk(child, vis)
            return
        issues.extend(validate_node_geometry(node))

    for layer in scene.layers:
        _walk(layer, True)
    return issues
