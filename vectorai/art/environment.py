"""PHASE 06 environment primitives: perspective, depth staging, scatter and grounding.

These are small, composable helpers (not scene templates). They return plain
`PathNode`/`GroupNode`/`LayerNode` objects or geometry so agents can build any
interior, village, tech set or landscape with the existing lineless engine.

- `Perspective`: horizon + one or two vanishing points; projects boxes, floor
  grids and facades, and gives the correct figure scale for a ground point.
- `build_depth_stage`: ordered depth layers (far -> near) with atmospheric
  flat colors and `metadata["depth"]` so `motion_engine` camera parallax works.
- `scatter_points`: deterministic, minimum-distance scatter (repeat with
  variation) sorted back-to-front.
- `ground_node`: places any node (e.g. a character group) with its feet on a
  ground point at perspective-correct scale, plus a flat contact shadow.
"""

from __future__ import annotations

import math
import random
from collections.abc import Sequence
from dataclasses import dataclass

from vectorai.color.lineless import build_depth_plane_colors
from vectorai.model.geometry import Transform2D
from vectorai.model.nodes import EllipseNode, GroupNode, LayerNode, PathNode, VectorNode
from vectorai.model.style import Style

Pt = tuple[float, float]

__all__ = [
    "Perspective",
    "polygon_d",
    "build_depth_stage",
    "scatter_points",
    "ground_node",
]


def _fmt(v: float) -> str:
    s = f"{v:.2f}".rstrip("0").rstrip(".")
    return s if s not in ("-0", "") else "0"


def polygon_d(points: Sequence[Sequence[float]], *, close: bool = True) -> str:
    """SVG path data for a straight polygon (deterministic 2-decimal formatting)."""
    if len(points) < 2:
        raise ValueError("polygon_d needs at least 2 points")
    parts = [f"M{_fmt(points[0][0])} {_fmt(points[0][1])}"]
    parts += [f"L{_fmt(p[0])} {_fmt(p[1])}" for p in points[1:]]
    if close:
        parts.append("Z")
    return " ".join(parts)


def _lerp(a: Pt, b: Pt, t: float) -> Pt:
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


def _intersect(p1: Pt, p2: Pt, p3: Pt, p4: Pt) -> Pt:
    """Intersection of infinite lines p1-p2 and p3-p4."""
    d = (p1[0] - p2[0]) * (p3[1] - p4[1]) - (p1[1] - p2[1]) * (p3[0] - p4[0])
    if abs(d) < 1e-9:
        raise ValueError("lines are parallel; cannot intersect in perspective")
    a = p1[0] * p2[1] - p1[1] * p2[0]
    b = p3[0] * p4[1] - p3[1] * p4[0]
    return ((a * (p3[0] - p4[0]) - (p1[0] - p2[0]) * b) / d, (a * (p3[1] - p4[1]) - (p1[1] - p2[1]) * b) / d)


@dataclass(frozen=True)
class Perspective:
    """Linear perspective frame.

    One-point: give `vp` (single vanishing point on the horizon).
    Two-point: give `vp_left` and `vp_right` x positions (both on the horizon).
    `ref_y`/`ref_scale` calibrate figure scale: a figure whose feet are at
    `ref_y` is drawn at `ref_scale`; scale is proportional to the distance of
    the feet below the horizon (exact for a level camera over a flat ground).
    """

    horizon_y: float
    vp_x: float | None = None
    vp_left_x: float | None = None
    vp_right_x: float | None = None
    ref_y: float | None = None
    ref_scale: float = 1.0

    @property
    def vp(self) -> Pt:
        if self.vp_x is None:
            raise ValueError("one-point helpers need vp_x")
        return (self.vp_x, self.horizon_y)

    @property
    def vp_left(self) -> Pt:
        if self.vp_left_x is None:
            raise ValueError("two-point helpers need vp_left_x")
        return (self.vp_left_x, self.horizon_y)

    @property
    def vp_right(self) -> Pt:
        if self.vp_right_x is None:
            raise ValueError("two-point helpers need vp_right_x")
        return (self.vp_right_x, self.horizon_y)

    # ---------------------------------------------------------------- scale
    def scale_at(self, ground_y: float) -> float:
        """Figure scale for feet at `ground_y` (0 at the horizon, grows toward the viewer)."""
        ref = self.ref_y if self.ref_y is not None else self.horizon_y + 100.0
        denom = ref - self.horizon_y
        if abs(denom) < 1e-9:
            raise ValueError("ref_y must differ from horizon_y")
        return max(0.0, self.ref_scale * (ground_y - self.horizon_y) / denom)

    def height_at(self, ground_y: float, world_height: float) -> float:
        """Projected pixel height of an object of `world_height` (in ref-scale pixels) at `ground_y`."""
        return world_height * self.scale_at(ground_y)

    # ------------------------------------------------------------ one-point
    def toward_vp(self, p: Pt, t: float) -> Pt:
        """Point `t` (0..1) of the way from `p` to the one-point vanishing point."""
        return _lerp(p, self.vp, t)

    def room(self, width: float, height: float, back: Sequence[float]) -> dict[str, str]:
        """One-point room: `back` = (x0, y0, x1, y1) back-wall rectangle.

        Returns polygon path data for back/floor/ceiling/left/right planes,
        extended to the canvas edges through the vanishing point.
        """
        x0, y0, x1, y1 = back
        vp = self.vp

        def to_edge(p: Pt) -> Pt:
            dx, dy = p[0] - vp[0], p[1] - vp[1]
            ts = []
            if dx:
                ts += [(0 - vp[0]) / dx, (width - vp[0]) / dx]
            if dy:
                ts += [(0 - vp[1]) / dy, (height - vp[1]) / dy]
            t = min(t for t in ts if t > 1e-9)
            return (vp[0] + dx * t, vp[1] + dy * t)

        tl, tr, br, bl = (x0, y0), (x1, y0), (x1, y1), (x0, y1)
        etl, etr, ebr, ebl = to_edge(tl), to_edge(tr), to_edge(br), to_edge(bl)
        return {
            "back": polygon_d([tl, tr, br, bl]),
            "floor": polygon_d([bl, br, ebr, (width, height), (0, height), ebl]),
            "ceiling": polygon_d([etl, (0, 0), (width, 0), etr, tr, tl]),
            "left": polygon_d([(0, 0), etl, tl, bl, ebl, (0, height)]),
            "right": polygon_d([(width, 0), etr, tr, br, ebr, (width, height)]),
        }

    def floor_grid(self, y_near: float, y_far: float, x_span: Sequence[float], *, columns: int = 8, rows: int = 6) -> list[tuple[Pt, Pt]]:
        """One-point floor grid line segments (receding lines + perspective-spaced cross lines)."""
        vp = self.vp
        lines: list[tuple[Pt, Pt]] = []
        xa, xb = x_span
        for i in range(columns + 1):
            x = xa + (xb - xa) * i / columns
            t = (y_near - y_far) / (y_near - vp[1])
            lines.append(((x, y_near), _lerp((x, y_near), vp, t)))
        # cross lines: equal ground steps -> 1/distance spacing in screen
        d_near = y_near - vp[1]
        d_far = y_far - vp[1]
        inv_n, inv_f = 1.0 / d_near, 1.0 / d_far
        for j in range(rows + 1 if rows > 0 else 0):
            d = 1.0 / (inv_n + (inv_f - inv_n) * j / rows)
            t = 1 - d / d_near
            lines.append((_lerp((xa, y_near), vp, t), _lerp((xb, y_near), vp, t)))
        return lines

    # ------------------------------------------------------------ two-point
    def box(self, corner: Pt, height: float, left_len: float, right_len: float) -> dict[str, list[Pt]]:
        """Two-point box from its nearest bottom corner.

        `left_len`/`right_len` are fractions (0..1) of the way toward the left/right
        vanishing points along the ground edges. Returns corner lists for the
        `left` face, `right` face and `top` (or `bottom` when above the horizon).
        """
        vl, vr = self.vp_left, self.vp_right
        b0 = corner
        t0 = (corner[0], corner[1] - height)
        bl = _lerp(b0, vl, left_len)
        br = _lerp(b0, vr, right_len)
        tl = _intersect(t0, vl, bl, (bl[0], bl[1] - 1))
        tr = _intersect(t0, vr, br, (br[0], br[1] - 1))
        far_top = _intersect(tl, vr, tr, vl)
        far_bot = _intersect(bl, vr, br, vl)
        faces = {"left": [b0, bl, tl, t0], "right": [b0, br, tr, t0]}
        if t0[1] > self.horizon_y:
            faces["top"] = [t0, tl, far_top, tr]
        elif b0[1] < self.horizon_y:
            faces["bottom"] = [b0, bl, far_bot, br]
        faces["edges"] = [b0, bl, br, t0, tl, tr]  # reference points for details
        return faces

    def face_point(self, face: Sequence[Pt], u: float, v: float) -> Pt:
        """Bilinear point on a 4-corner face given as [b0, b1, t1, t0] (u along ground, v up).

        Not exact projective interpolation for large faces, but correct along
        edges; use `face_point_proj` when windows must align across a wide wall.
        """
        b = _lerp(face[0], face[1], u)
        t = _lerp(face[3], face[2], u)
        return _lerp(b, t, v)

    def face_point_proj(self, face: Sequence[Pt], u: float, v: float, vp: Pt) -> Pt:
        """Projectively correct point on a two-point face receding to `vp`.

        u is a true (world) fraction along the face via cross-ratio with the
        vanishing point; v is linear in height (exact for vertical edges).
        """
        b0, b1 = face[0], face[1]
        d0 = math.hypot(vp[0] - b0[0], vp[1] - b0[1])
        d1 = math.hypot(vp[0] - b1[0], vp[1] - b1[1])
        if d0 < 1e-9:
            return self.face_point(face, u, v)
        # inverse-distance interpolation reproduces perspective foreshortening
        w0, w1 = 1.0 / d0, 1.0 / d1
        s = (u * w1) / ((1 - u) * w0 + u * w1)
        return self.face_point(face, s, v)


def build_depth_stage(
    planes: Sequence[str],
    *,
    base_hex: str,
    atmosphere_hex: str,
    depths: Sequence[float] | None = None,
) -> tuple[list[LayerNode], dict[str, str]]:
    """Create far-to-near depth layers with atmospheric flat colors.

    `planes` are layer ids ordered far -> near. Returns the layers (append them
    to `scene.layers` in order) and `{plane_id: color}` so silhouettes in each
    plane share one desaturated, lighter tone as they recede. Each layer gets
    `metadata["depth"]` (far < 1 < near), read by camera parallax in timelines.
    """
    n = len(planes)
    if n < 2:
        raise ValueError("build_depth_stage needs at least 2 planes")
    colors = build_depth_plane_colors(base_hex, atmosphere_hex=atmosphere_hex, planes=n)
    colors = list(reversed(colors))  # index 0 = far
    if depths is None:
        depths = [0.2 + 1.0 * i / (n - 1) for i in range(n)]
    if len(depths) != n:
        raise ValueError("depths must match planes")
    layers, mapping = [], {}
    for pid, col, dep in zip(planes, colors, depths, strict=True):
        layer = LayerNode(id=pid, name=pid)
        layer.metadata["depth"] = float(dep)
        layer.metadata["plane_color"] = col
        layers.append(layer)
        mapping[pid] = col
    return layers, mapping


def scatter_points(
    region: Sequence[float],
    count: int,
    *,
    seed: int = 7,
    min_dist: float = 0.0,
    max_tries: int = 30,
    avoid: Sequence[Sequence[float]] = (),
) -> list[Pt]:
    """Deterministic scatter in `region` = (x0, y0, x1, y1), sorted back-to-front (by y).

    Rejection sampling keeps points `min_dist` apart; `avoid` holds
    (x0, y0, x1, y1) boxes to keep clear (paths, doors, characters).
    May return fewer than `count` points when the region is too crowded.
    """
    x0, y0, x1, y1 = region
    rng = random.Random(seed)
    pts: list[Pt] = []
    tries = 0
    while len(pts) < count and tries < count * max_tries:
        tries += 1
        p = (rng.uniform(x0, x1), rng.uniform(y0, y1))
        if any(a[0] <= p[0] <= a[2] and a[1] <= p[1] <= a[3] for a in avoid):
            continue
        if min_dist and any(math.hypot(p[0] - q[0], p[1] - q[1]) < min_dist for q in pts):
            continue
        pts.append(p)
    return sorted(pts, key=lambda q: (q[1], q[0]))


def ground_node(
    node: VectorNode,
    *,
    foot: Sequence[float],
    anchor: Sequence[float],
    scale: float,
    group_id: str | None = None,
    shadow_rx: float | None = None,
    shadow_color: str = "#1d1a2b",
    shadow_opacity: float = 0.16,
    flip: bool = False,
    namespace: str | None = None,
) -> GroupNode:
    """Place `node` so its local `anchor` (feet) lands on ground point `foot` at `scale`.

    Adds a flat contact-shadow ellipse (lineless, no blur) under the feet when
    `shadow_rx` is given (in node-local units). Use `Perspective.scale_at(foot_y)`
    for a perspective-correct scale.
    """
    if namespace:
        node = namespace_ids(node, namespace)
    gid = group_id or f"{node.id}_grounded"
    g = GroupNode(id=gid)
    sx = -scale if flip else scale
    g.transform = Transform2D(a=sx, b=0.0, c=0.0, d=scale, e=foot[0] - sx * anchor[0], f=foot[1] - scale * anchor[1])
    if shadow_rx:
        g.children.append(
            EllipseNode(
                id=f"{gid}_contact",
                cx=anchor[0],
                cy=anchor[1],
                rx=shadow_rx,
                ry=shadow_rx * 0.16,
                style=Style(fill=shadow_color, opacity=shadow_opacity),
            )
        )
    g.children.append(node)
    g.metadata["ground_point"] = [float(foot[0]), float(foot[1])]
    g.metadata["ground_scale"] = float(scale)
    g.metadata["pivot"] = [float(anchor[0]), float(anchor[1])]  # local feet: acting tracks pivot here
    return g


def namespace_ids(node: VectorNode, prefix: str, *, sep: str = "__") -> VectorNode:
    """Return a deep copy of `node` with every id (and descendant id) prefixed `prefix + sep`.

    Use it when the same character/prop is instanced twice, or two models share
    part names, so the scene keeps unique ids (required by SVG/DOM exporters).
    """
    import copy

    out = copy.deepcopy(node)
    stack = [out]
    while stack:
        n = stack.pop()
        if n.id:
            n.id = f"{prefix}{sep}{n.id}"
        stack.extend(getattr(n, "children", []) or [])
    return out


def face_node(node_id: str, pts: Sequence[Pt], fill: str, **style) -> PathNode:
    """Convenience: flat polygon PathNode."""
    return PathNode(id=node_id, d=polygon_d(pts), style=Style(fill=fill, **style))


__all__ += ["face_node", "namespace_ids"]
