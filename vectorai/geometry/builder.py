"""Intentional vector path construction, axial profiles, and deterministic sculpting helpers.

Reuses ``EditablePath``, ``parse_svg_path``, ``build_parametric_warp``, and
``deform_editable_path`` without duplicating core geometry primitives.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from typing import Any

from vectorai.geometry.deform import build_parametric_warp, deform_editable_path
from vectorai.geometry.path_ir import (
    CubicBezier,
    EditablePath,
    LineSegment,
    QuadBezier,
    Subpath,
    parse_svg_path,
)
from vectorai.model.geometry import Point2D, Transform2D, normalize_point
from vectorai.model.nodes import PathNode
from vectorai.model.style import Style

PointLike = Point2D | Sequence[float] | dict[str, Any]


class PathBuilder:
    """Fluent builder for intentional SVG paths with smooth curves, sharp corners, and compound holes."""

    def __init__(self) -> None:
        self._subpaths: list[Subpath] = []
        self._current: Subpath | None = None
        self._cursor: Point2D | None = None
        self._last_ctrl: Point2D | None = None

    def _require_cursor(self, op_name: str) -> tuple[Subpath, Point2D]:
        if self._current is None or self._cursor is None:
            raise ValueError(
                f"PathBuilder.{op_name}() requires an active subpath. Call .move_to((x, y)) first."
            )
        return self._current, self._cursor

    def move_to(self, pt: PointLike) -> PathBuilder:
        """Start a new subpath at ``pt``."""
        p = normalize_point(pt)
        sp = Subpath(segments=[], closed=False)
        self._subpaths.append(sp)
        self._current = sp
        self._cursor = p
        self._subpath_start = p
        self._last_ctrl = None
        return self

    def line_to(self, pt: PointLike) -> PathBuilder:
        """Append a straight line segment (preserving sharp corners)."""
        sp, cur = self._require_cursor("line_to")
        p = normalize_point(pt)
        sp.segments.append(LineSegment(cur, p))
        self._cursor = p
        self._last_ctrl = None
        return self

    def quad_to(self, ctrl: PointLike, end: PointLike) -> PathBuilder:
        """Append a quadratic Bézier curve."""
        sp, cur = self._require_cursor("quad_to")
        c = normalize_point(ctrl)
        p = normalize_point(end)
        sp.segments.append(QuadBezier(cur, c, p))
        self._cursor = p
        self._last_ctrl = c
        return self

    def cubic_to(self, c1: PointLike, c2: PointLike, end: PointLike) -> PathBuilder:
        """Append a cubic Bézier curve with explicit outgoing (c1) and incoming (c2) handles."""
        sp, cur = self._require_cursor("cubic_to")
        p1 = normalize_point(c1)
        p2 = normalize_point(c2)
        p = normalize_point(end)
        sp.segments.append(CubicBezier(cur, p1, p2, p))
        self._cursor = p
        self._last_ctrl = p2
        return self

    def smooth_cubic_to(self, c2: PointLike, end: PointLike) -> PathBuilder:
        """Append a C1-continuous cubic Bézier reflecting the previous outgoing handle."""
        sp, cur = self._require_cursor("smooth_cubic_to")
        if self._last_ctrl is not None:
            c1 = Point2D(2.0 * cur.x - self._last_ctrl.x, 2.0 * cur.y - self._last_ctrl.y)
        else:
            c1 = cur
        return self.cubic_to(c1, c2, end)

    def close(self) -> PathBuilder:
        """Close the active subpath."""
        sp, cur = self._require_cursor("close")
        start = getattr(self, "_subpath_start", cur)
        if sp.segments and cur.distance_to(start) > 1e-6:
            sp.segments.append(LineSegment(cur, start))
        sp.closed = True
        self._cursor = start
        self._last_ctrl = None
        return self

    def add_hole_polygon(self, points: Sequence[PointLike]) -> PathBuilder:
        """Append a closed counter-wound subpath (hole) using evenodd/nonzero fill rules."""
        pts = [normalize_point(p) for p in points]
        if len(pts) < 3:
            raise ValueError("add_hole_polygon requires at least 3 points.")
        self.move_to(pts[0])
        for p in pts[1:]:
            self.line_to(p)
        return self.close()

    def reverse_last(self) -> PathBuilder:
        """Reverse the winding direction of the most recent subpath."""
        if not self._subpaths:
            raise ValueError("PathBuilder has no subpaths to reverse.")
        sp = self._subpaths[-1]
        rev_segs = []
        for seg in reversed(sp.segments):
            if isinstance(seg, LineSegment):
                rev_segs.append(LineSegment(seg.end, seg.start))
            elif isinstance(seg, QuadBezier):
                rev_segs.append(QuadBezier(seg.end, seg.ctrl, seg.start))
            elif isinstance(seg, CubicBezier):
                rev_segs.append(CubicBezier(seg.end, seg.c2, seg.c1, seg.start))
            else:
                rev_segs.append(seg)
        self._subpaths[-1] = Subpath(segments=rev_segs, closed=sp.closed)
        self._current = self._subpaths[-1]
        return self

    def to_editable_path(self) -> EditablePath:
        return EditablePath(subpaths=list(self._subpaths))

    def transform(self, xform: Transform2D) -> PathBuilder:
        """Apply an affine Transform2D to all subpaths in place."""
        ep = deform_editable_path(self.to_editable_path(), xform.apply)
        self._subpaths = list(ep.subpaths)
        self._current = self._subpaths[-1] if self._subpaths else None
        return self

    def to_d(self, precision: int = 2) -> str:
        """Serialize the built path to an SVG ``d`` string."""
        return self.to_editable_path().to_svg_d(precision=precision)

    def to_node(
        self,
        node_id: str,
        *,
        style: Style | None = None,
        fill_rule: str | None = None,
        precision: int = 2,
    ) -> PathNode:
        """Build a ``PathNode`` directly from this PathBuilder."""
        st = style if style is not None else Style()
        if fill_rule is not None:
            st = st.merged_with({"fill_rule": fill_rule})
        return PathNode(id=node_id, d=self.to_d(precision=precision), style=st)


def axial_profile_d(
    spine: Sequence[PointLike],
    widths: Sequence[float | tuple[float, float]],
    *,
    closed: bool = True,
    cap_start: str = "pointed",
    cap_end: str = "pointed",
    precision: int = 2,
) -> str:
    """Build a structured silhouette around an axis with symmetric or asymmetric width profiles.

    Generic constructor usable for leaves, hair strands, ceramic bodies, vessels,
    limbs, petals, trunks, or spouts. Each entry in ``widths`` may be a single float
    (symmetric half-width on both sides) or ``(left_w, right_w)`` for controlled asymmetry.
    """
    pts = [normalize_point(p) for p in spine]
    if len(pts) < 2:
        raise ValueError(f"axial_profile_d requires at least 2 spine points, got {len(pts)}")
    if len(widths) != len(pts):
        raise ValueError(
            f"widths length ({len(widths)}) must match spine length ({len(pts)})."
        )

    left_pts: list[Point2D] = []
    right_pts: list[Point2D] = []
    n = len(pts)

    for i, p in enumerate(pts):
        if i == 0:
            dx, dy = pts[1].x - p.x, pts[1].y - p.y
        elif i == n - 1:
            dx, dy = p.x - pts[i - 1].x, p.y - pts[i - 1].y
        else:
            dx, dy = pts[i + 1].x - pts[i - 1].x, pts[i + 1].y - pts[i - 1].y
        length = math.hypot(dx, dy)
        if length < 1e-9:
            nx, ny = 0.0, -1.0
        else:
            nx, ny = -dy / length, dx / length

        w = widths[i]
        if isinstance(w, (tuple, list)):
            lw, rw = float(w[0]), float(w[1])
        else:
            lw = rw = float(w)
        left_pts.append(Point2D(p.x + nx * lw, p.y + ny * lw))
        right_pts.append(Point2D(p.x - nx * rw, p.y - ny * rw))

    def _catmull_cubic(p0: Point2D, p1: Point2D, p2: Point2D, p3: Point2D) -> tuple[Point2D, Point2D]:
        c1 = Point2D(p1.x + (p2.x - p0.x) / 6.0, p1.y + (p2.y - p0.y) / 6.0)
        c2 = Point2D(p2.x - (p3.x - p1.x) / 6.0, p2.y - (p3.y - p1.y) / 6.0)
        return c1, c2

    pb = PathBuilder()
    start_anchor = pts[0] if cap_start == "pointed" else left_pts[0]
    pb.move_to(start_anchor)

    # Left side forward
    side_l = ([pts[0], *left_pts] if cap_start == "pointed" else list(left_pts))
    if cap_end == "pointed":
        side_l.append(pts[-1])
    for i in range(len(side_l) - 1):
        p0 = side_l[max(0, i - 1)]
        p1 = side_l[i]
        p2 = side_l[i + 1]
        p3 = side_l[min(len(side_l) - 1, i + 2)]
        c1, c2 = _catmull_cubic(p0, p1, p2, p3)
        pb.cubic_to(c1, c2, p2)

    # Right side backward
    side_r = list(reversed(right_pts))
    if cap_end == "pointed":
        side_r = [pts[-1], *side_r]
    else:
        pb.line_to(side_r[0])
    if cap_start == "pointed":
        side_r.append(pts[0])
    for i in range(len(side_r) - 1):
        p0 = side_r[max(0, i - 1)]
        p1 = side_r[i]
        p2 = side_r[i + 1]
        p3 = side_r[min(len(side_r) - 1, i + 2)]
        c1, c2 = _catmull_cubic(p0, p1, p2, p3)
        pb.cubic_to(c1, c2, p2)

    if closed:
        pb.close()
    return pb.to_d(precision=precision)


def deform_path_d(
    d: str,
    mode: str,
    *,
    strength: float = 0.25,
    axis: str = "y",
    precision: int = 2,
) -> str:
    """Apply a deterministic parametric sculpt/warp to an SVG path ``d`` string.

    Supported ``mode`` values (from ``build_parametric_warp``): ``'taper'``, ``'bend'``,
    ``'pinch'``, ``'bulge'``, ``'twist'``, ``'wave'``, ``'arc'``.
    """
    ep = parse_svg_path(d)
    bbox = ep.bbox()
    if bbox is None:
        return d
    mapper = build_parametric_warp(
        bbox,
        mode,
        {"amount": strength, "strength": strength, "axis": axis},
    )
    warped = deform_editable_path(ep, mapper)
    return warped.to_svg_d(precision=precision)


__all__ = [
    "PathBuilder",
    "axial_profile_d",
    "deform_path_d",
]
