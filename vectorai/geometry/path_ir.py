"""Editable SVG Path IR with exact segment evaluation, de Casteljau subdivision, and handle manipulation."""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any

from vectorai.model.geometry import _PATH_TOKEN_RE, BBox, Point2D, fmt_num


@dataclass(slots=True)
class LineSegment:
    p0: Point2D
    p1: Point2D
    kind: str = field(init=False, default="line")

    def point_at(self, t: float) -> Point2D:
        return Point2D(
            self.p0.x + (self.p1.x - self.p0.x) * t,
            self.p0.y + (self.p1.y - self.p0.y) * t,
        )

    def tangent_at(self, t: float) -> Point2D:
        dx, dy = self.p1.x - self.p0.x, self.p1.y - self.p0.y
        length = math.hypot(dx, dy)
        return Point2D(dx / length, dy / length) if length > 1e-12 else Point2D(1.0, 0.0)

    def length(self, steps: int = 1) -> float:
        return self.p0.distance_to(self.p1)

    def split(self, t: float) -> tuple[LineSegment, LineSegment]:
        mid = self.point_at(t)
        return LineSegment(self.p0, mid), LineSegment(mid, self.p1)

    def sample(self, steps: int = 2) -> list[Point2D]:
        return [self.point_at(i / max(1, steps)) for i in range(max(1, steps) + 1)]

    def to_svg_cmd(self, precision: int = 3) -> str:
        return f"L {fmt_num(self.p1.x, precision)} {fmt_num(self.p1.y, precision)}"


@dataclass(slots=True)
class QuadBezier:
    p0: Point2D
    p1: Point2D
    p2: Point2D
    kind: str = field(init=False, default="quad")

    def point_at(self, t: float) -> Point2D:
        mt = 1.0 - t
        return Point2D(
            mt * mt * self.p0.x + 2.0 * mt * t * self.p1.x + t * t * self.p2.x,
            mt * mt * self.p0.y + 2.0 * mt * t * self.p1.y + t * t * self.p2.y,
        )

    def tangent_at(self, t: float) -> Point2D:
        mt = 1.0 - t
        dx = 2.0 * mt * (self.p1.x - self.p0.x) + 2.0 * t * (self.p2.x - self.p1.x)
        dy = 2.0 * mt * (self.p1.y - self.p0.y) + 2.0 * t * (self.p2.y - self.p1.y)
        length = math.hypot(dx, dy)
        return Point2D(dx / length, dy / length) if length > 1e-12 else Point2D(1.0, 0.0)

    def length(self, steps: int = 24) -> float:
        pts = self.sample(steps)
        return sum(pts[i].distance_to(pts[i + 1]) for i in range(len(pts) - 1))

    def split(self, t: float) -> tuple[QuadBezier, QuadBezier]:
        q0 = Point2D(self.p0.x + (self.p1.x - self.p0.x) * t, self.p0.y + (self.p1.y - self.p0.y) * t)
        q1 = Point2D(self.p1.x + (self.p2.x - self.p1.x) * t, self.p1.y + (self.p2.y - self.p1.y) * t)
        mid = Point2D(q0.x + (q1.x - q0.x) * t, q0.y + (q1.y - q0.y) * t)
        return QuadBezier(self.p0, q0, mid), QuadBezier(mid, q1, self.p2)

    def to_cubic(self) -> CubicBezier:
        c1 = Point2D(self.p0.x + (2.0 / 3.0) * (self.p1.x - self.p0.x), self.p0.y + (2.0 / 3.0) * (self.p1.y - self.p0.y))
        c2 = Point2D(self.p2.x + (2.0 / 3.0) * (self.p1.x - self.p2.x), self.p2.y + (2.0 / 3.0) * (self.p1.y - self.p2.y))
        return CubicBezier(self.p0, c1, c2, self.p2)

    def sample(self, steps: int = 16) -> list[Point2D]:
        return [self.point_at(i / max(1, steps)) for i in range(max(1, steps) + 1)]

    def to_svg_cmd(self, precision: int = 3) -> str:
        return (
            f"Q {fmt_num(self.p1.x, precision)} {fmt_num(self.p1.y, precision)} "
            f"{fmt_num(self.p2.x, precision)} {fmt_num(self.p2.y, precision)}"
        )


@dataclass(slots=True)
class CubicBezier:
    p0: Point2D
    p1: Point2D
    p2: Point2D
    p3: Point2D
    kind: str = field(init=False, default="cubic")

    def point_at(self, t: float) -> Point2D:
        mt = 1.0 - t
        return Point2D(
            mt**3 * self.p0.x + 3 * mt**2 * t * self.p1.x + 3 * mt * t**2 * self.p2.x + t**3 * self.p3.x,
            mt**3 * self.p0.y + 3 * mt**2 * t * self.p1.y + 3 * mt * t**2 * self.p2.y + t**3 * self.p3.y,
        )

    def tangent_at(self, t: float) -> Point2D:
        mt = 1.0 - t
        dx = (
            3 * mt * mt * (self.p1.x - self.p0.x)
            + 6 * mt * t * (self.p2.x - self.p1.x)
            + 3 * t * t * (self.p3.x - self.p2.x)
        )
        dy = (
            3 * mt * mt * (self.p1.y - self.p0.y)
            + 6 * mt * t * (self.p2.y - self.p1.y)
            + 3 * t * t * (self.p3.y - self.p2.y)
        )
        length = math.hypot(dx, dy)
        if length <= 1e-12:
            # Degenerate handle at endpoint: fall back to chord direction
            dx, dy = self.p3.x - self.p0.x, self.p3.y - self.p0.y
            length = math.hypot(dx, dy)
        return Point2D(dx / length, dy / length) if length > 1e-12 else Point2D(1.0, 0.0)

    def length(self, steps: int = 24) -> float:
        pts = self.sample(steps)
        return sum(pts[i].distance_to(pts[i + 1]) for i in range(len(pts) - 1))

    def split(self, t: float) -> tuple[CubicBezier, CubicBezier]:
        def lerp(a: Point2D, b: Point2D) -> Point2D:
            return Point2D(a.x + (b.x - a.x) * t, a.y + (b.y - a.y) * t)

        q0, q1, q2 = lerp(self.p0, self.p1), lerp(self.p1, self.p2), lerp(self.p2, self.p3)
        r0, r1 = lerp(q0, q1), lerp(q1, q2)
        mid = lerp(r0, r1)
        return CubicBezier(self.p0, q0, r0, mid), CubicBezier(mid, r1, q2, self.p3)

    def sample(self, steps: int = 20) -> list[Point2D]:
        return [self.point_at(i / max(1, steps)) for i in range(max(1, steps) + 1)]

    def to_svg_cmd(self, precision: int = 3) -> str:
        return (
            f"C {fmt_num(self.p1.x, precision)} {fmt_num(self.p1.y, precision)} "
            f"{fmt_num(self.p2.x, precision)} {fmt_num(self.p2.y, precision)} "
            f"{fmt_num(self.p3.x, precision)} {fmt_num(self.p3.y, precision)}"
        )


@dataclass(slots=True)
class ArcSegment:
    p0: Point2D
    rx: float
    ry: float
    rotation_deg: float
    large_arc: bool
    sweep: bool
    p1: Point2D
    kind: str = field(init=False, default="arc")

    def _center_params(self) -> tuple[float, float, float, float, float, float] | None:
        """SVG F.6.5 endpoint-to-center parameterization."""
        rx, ry = abs(self.rx), abs(self.ry)
        if rx <= 1e-9 or ry <= 1e-9 or self.p0.distance_to(self.p1) <= 1e-9:
            return None
        phi = math.radians(self.rotation_deg)
        cos_p, sin_p = math.cos(phi), math.sin(phi)
        dx2 = (self.p0.x - self.p1.x) / 2.0
        dy2 = (self.p0.y - self.p1.y) / 2.0
        x1p = cos_p * dx2 + sin_p * dy2
        y1p = -sin_p * dx2 + cos_p * dy2

        lam = (x1p * x1p) / (rx * rx) + (y1p * y1p) / (ry * ry)
        if lam > 1.0:
            scale = math.sqrt(lam)
            rx *= scale
            ry *= scale

        num = max(0.0, rx * rx * ry * ry - rx * rx * y1p * y1p - ry * ry * x1p * x1p)
        den = rx * rx * y1p * y1p + ry * ry * x1p * x1p
        coef = math.sqrt(num / den) if den > 1e-12 else 0.0
        if self.large_arc == self.sweep:
            coef = -coef
        cxp = coef * (rx * y1p / ry)
        cyp = coef * (-ry * x1p / rx)

        cx = cos_p * cxp - sin_p * cyp + (self.p0.x + self.p1.x) / 2.0
        cy = sin_p * cxp + cos_p * cyp + (self.p0.y + self.p1.y) / 2.0

        def vec_angle(ux: float, uy: float, vx: float, vy: float) -> float:
            dot = ux * vx + uy * vy
            det = ux * vy - uy * vx
            return math.atan2(det, dot)

        ux, uy = (x1p - cxp) / rx, (y1p - cyp) / ry
        vx, vy = (-x1p - cxp) / rx, (-y1p - cyp) / ry
        theta1 = vec_angle(1.0, 0.0, ux, uy)
        dtheta = vec_angle(ux, uy, vx, vy)
        if not self.sweep and dtheta > 0:
            dtheta -= 2.0 * math.pi
        elif self.sweep and dtheta < 0:
            dtheta += 2.0 * math.pi
        return cx, cy, rx, ry, theta1, dtheta

    def point_at(self, t: float) -> Point2D:
        params = self._center_params()
        if params is None:
            return LineSegment(self.p0, self.p1).point_at(t)
        cx, cy, rx, ry, theta1, dtheta = params
        phi = math.radians(self.rotation_deg)
        ang = theta1 + dtheta * t
        x = cx + rx * math.cos(ang) * math.cos(phi) - ry * math.sin(ang) * math.sin(phi)
        y = cy + rx * math.cos(ang) * math.sin(phi) + ry * math.sin(ang) * math.cos(phi)
        return Point2D(x, y)

    def tangent_at(self, t: float) -> Point2D:
        eps = 1e-4
        a = self.point_at(max(0.0, t - eps))
        b = self.point_at(min(1.0, t + eps))
        return LineSegment(a, b).tangent_at(0.5)

    def length(self, steps: int = 24) -> float:
        pts = self.sample(steps)
        return sum(pts[i].distance_to(pts[i + 1]) for i in range(len(pts) - 1))

    def split(self, t: float) -> tuple[ArcSegment, ArcSegment]:
        mid = self.point_at(t)
        params = self._center_params()
        if params is None:
            return (
                ArcSegment(self.p0, self.rx, self.ry, self.rotation_deg, False, self.sweep, mid),
                ArcSegment(mid, self.rx, self.ry, self.rotation_deg, False, self.sweep, self.p1),
            )
        _, _, rx, ry, _, dtheta = params
        la1 = abs(dtheta * t) > math.pi
        la2 = abs(dtheta * (1.0 - t)) > math.pi
        return (
            ArcSegment(self.p0, rx, ry, self.rotation_deg, la1, self.sweep, mid),
            ArcSegment(mid, rx, ry, self.rotation_deg, la2, self.sweep, self.p1),
        )

    def sample(self, steps: int = 24) -> list[Point2D]:
        return [self.point_at(i / max(1, steps)) for i in range(max(1, steps) + 1)]

    def to_svg_cmd(self, precision: int = 3) -> str:
        return (
            f"A {fmt_num(self.rx, precision)} {fmt_num(self.ry, precision)} "
            f"{fmt_num(self.rotation_deg, precision)} "
            f"{1 if self.large_arc else 0} {1 if self.sweep else 0} "
            f"{fmt_num(self.p1.x, precision)} {fmt_num(self.p1.y, precision)}"
        )


Segment = LineSegment | QuadBezier | CubicBezier | ArcSegment


def _seg_end(seg: Segment) -> Point2D:
    if isinstance(seg, CubicBezier):
        return seg.p3
    if isinstance(seg, QuadBezier):
        return seg.p2
    return seg.p1


def _set_seg_start(seg: Segment, pt: Point2D, preserve_handle: bool = True) -> None:
    dx, dy = pt.x - seg.p0.x, pt.y - seg.p0.y
    seg.p0 = pt
    if preserve_handle:
        if isinstance(seg, CubicBezier):
            seg.p1 = Point2D(seg.p1.x + dx, seg.p1.y + dy)
        elif isinstance(seg, QuadBezier):
            seg.p1 = Point2D(seg.p1.x + dx * 0.5, seg.p1.y + dy * 0.5)


def _set_seg_end(seg: Segment, pt: Point2D, preserve_handle: bool = True) -> None:
    old = _seg_end(seg)
    dx, dy = pt.x - old.x, pt.y - old.y
    if isinstance(seg, CubicBezier):
        seg.p3 = pt
        if preserve_handle:
            seg.p2 = Point2D(seg.p2.x + dx, seg.p2.y + dy)
    elif isinstance(seg, QuadBezier):
        seg.p2 = pt
        if preserve_handle:
            seg.p1 = Point2D(seg.p1.x + dx * 0.5, seg.p1.y + dy * 0.5)
    else:
        seg.p1 = pt


@dataclass(slots=True)
class Subpath:
    """Single continuous subpath consisting of ordered geometric segments."""

    segments: list[Segment] = field(default_factory=list)
    closed: bool = False

    @property
    def start(self) -> Point2D | None:
        return self.segments[0].p0 if self.segments else None

    def length(self) -> float:
        return sum(seg.length() for seg in self.segments)

    def sample_points(self, steps_per_seg: int = 16) -> list[Point2D]:
        if not self.segments:
            return []
        pts: list[Point2D] = [self.segments[0].p0]
        for seg in self.segments:
            seg_pts = seg.sample(1 if isinstance(seg, LineSegment) else steps_per_seg)
            pts.extend(seg_pts[1:])
        return pts

    def point_and_tangent_at_fraction(self, u: float) -> tuple[Point2D, Point2D]:
        if not self.segments:
            raise ValueError("Cannot evaluate empty subpath")
        u = max(0.0, min(1.0, float(u)))
        lengths = [seg.length() for seg in self.segments]
        total = sum(lengths)
        if total <= 1e-12:
            return self.segments[0].p0, Point2D(1.0, 0.0)
        target_dist = u * total
        acc = 0.0
        for seg, seg_len in zip(self.segments, lengths, strict=True):
            if acc + seg_len >= target_dist or seg is self.segments[-1]:
                local_t = (target_dist - acc) / seg_len if seg_len > 1e-12 else 0.0
                local_t = max(0.0, min(1.0, local_t))
                return seg.point_at(local_t), seg.tangent_at(local_t)
            acc += seg_len
        return _seg_end(self.segments[-1]), self.segments[-1].tangent_at(1.0)

    def to_svg_d(self, precision: int = 3) -> str:
        if not self.segments:
            return ""
        start = self.segments[0].p0
        parts = [f"M {fmt_num(start.x, precision)} {fmt_num(start.y, precision)}"]
        for seg in self.segments:
            parts.append(seg.to_svg_cmd(precision))
        if self.closed:
            parts.append("Z")
        return " ".join(parts)


@dataclass(slots=True)
class EditablePath:
    """Multi-subpath editable vector path supporting node, segment, and handle operations."""

    subpaths: list[Subpath] = field(default_factory=list)

    def to_svg_d(self, precision: int = 3) -> str:
        return " ".join(sp.to_svg_d(precision) for sp in self.subpaths if sp.segments)

    def total_length(self) -> float:
        return sum(sp.length() for sp in self.subpaths)

    def bbox(self) -> BBox | None:
        pts: list[Point2D] = []
        for sp in self.subpaths:
            pts.extend(sp.sample_points())
        return BBox.from_points(pts)

    def _get_subpath(self, subpath_idx: int) -> Subpath:
        if not (0 <= subpath_idx < len(self.subpaths)):
            raise IndexError(f"subpath index {subpath_idx} out of range (0..{len(self.subpaths) - 1})")
        return self.subpaths[subpath_idx]

    def move_anchor(
        self,
        subpath_idx: int,
        anchor_idx: int,
        new_pos: Point2D,
        *,
        preserve_handles: bool = True,
    ) -> None:
        """Move an anchor point and optionally translate its attached Bezier handles."""
        sp = self._get_subpath(subpath_idx)
        n_segs = len(sp.segments)
        if n_segs == 0:
            raise ValueError("Cannot move anchor on empty subpath")
        max_anchor = n_segs - 1 if sp.closed else n_segs
        if not (0 <= anchor_idx <= max_anchor):
            raise IndexError(f"anchor index {anchor_idx} out of range (0..{max_anchor})")

        if anchor_idx < n_segs:
            _set_seg_start(sp.segments[anchor_idx], new_pos, preserve_handles)
        if anchor_idx > 0:
            _set_seg_end(sp.segments[anchor_idx - 1], new_pos, preserve_handles)
        elif sp.closed:
            _set_seg_end(sp.segments[-1], new_pos, preserve_handles)

    def set_handle(
        self,
        subpath_idx: int,
        seg_idx: int,
        which: str,
        new_pos: Point2D,
    ) -> None:
        """Set an outgoing ('out'/'c1') or incoming ('in'/'c2') Bezier handle on a segment."""
        sp = self._get_subpath(subpath_idx)
        if not (0 <= seg_idx < len(sp.segments)):
            raise IndexError(f"segment index {seg_idx} out of range")
        seg = sp.segments[seg_idx]
        if isinstance(seg, LineSegment):
            # Upgrade line segment to cubic Bezier so handles can be sculpted freely
            c1 = seg.point_at(1.0 / 3.0)
            c2 = seg.point_at(2.0 / 3.0)
            seg = CubicBezier(seg.p0, c1, c2, seg.p1)
            sp.segments[seg_idx] = seg
        elif isinstance(seg, QuadBezier):
            seg = seg.to_cubic()
            sp.segments[seg_idx] = seg
        if not isinstance(seg, CubicBezier):
            raise ValueError(f"Cannot set Bezier handle on segment of kind {seg.kind!r}")
        if which in ("out", "c1"):
            seg.p1 = new_pos
        elif which in ("in", "c2"):
            seg.p2 = new_pos
        else:
            raise ValueError(f"handle selector must be 'out'/'c1' or 'in'/'c2', got {which!r}")

    def insert_anchor(self, subpath_idx: int, seg_idx: int, t: float = 0.5) -> None:
        """Subdivide a segment at parameter t in (0, 1) without altering curve geometry."""
        if not (0.0 < t < 1.0):
            raise ValueError(f"insert_anchor parameter t must be in (0, 1), got {t}")
        sp = self._get_subpath(subpath_idx)
        if not (0 <= seg_idx < len(sp.segments)):
            raise IndexError(f"segment index {seg_idx} out of range")
        left, right = sp.segments[seg_idx].split(t)
        sp.segments[seg_idx : seg_idx + 1] = [left, right]

    def delete_anchor(self, subpath_idx: int, anchor_idx: int) -> None:
        """Remove an anchor by merging its adjacent segments."""
        sp = self._get_subpath(subpath_idx)
        n = len(sp.segments)
        if n <= 1:
            raise ValueError("Cannot delete anchor from a 1-segment subpath")
        if sp.closed:
            idx = anchor_idx % n
            prev_seg = sp.segments[(idx - 1) % n]
            next_seg = sp.segments[idx]
            merged = LineSegment(prev_seg.p0, _seg_end(next_seg))
            if idx == 0:
                sp.segments = [merged, *sp.segments[1:-1]]
            else:
                sp.segments[idx - 1 : idx + 1] = [merged]
        else:
            if anchor_idx == 0:
                sp.segments.pop(0)
            elif anchor_idx == n:
                sp.segments.pop()
            elif 0 < anchor_idx < n:
                prev_seg = sp.segments[anchor_idx - 1]
                next_seg = sp.segments[anchor_idx]
                sp.segments[anchor_idx - 1 : anchor_idx + 1] = [LineSegment(prev_seg.p0, _seg_end(next_seg))]
            else:
                raise IndexError(f"anchor index {anchor_idx} out of range")

    def enforce_tangency(
        self,
        subpath_idx: int,
        anchor_idx: int,
        *,
        mode: str = "smooth",
    ) -> None:
        """Enforce G1 ('smooth') or C1 ('symmetric') tangential continuity across an anchor."""
        if mode not in ("smooth", "symmetric"):
            raise ValueError(f"tangency mode must be 'smooth' or 'symmetric', got {mode!r}")
        sp = self._get_subpath(subpath_idx)
        n = len(sp.segments)
        if n < 2:
            return
        if sp.closed:
            in_idx = (anchor_idx - 1) % n
            out_idx = anchor_idx % n
        else:
            if anchor_idx <= 0 or anchor_idx >= n:
                return
            in_idx = anchor_idx - 1
            out_idx = anchor_idx

        # Upgrade adjacent line/quad segments to cubic for smooth handle alignment
        for idx in (in_idx, out_idx):
            s = sp.segments[idx]
            if isinstance(s, LineSegment):
                sp.segments[idx] = CubicBezier(s.p0, s.point_at(1 / 3), s.point_at(2 / 3), s.p1)
            elif isinstance(s, QuadBezier):
                sp.segments[idx] = s.to_cubic()

        seg_in = sp.segments[in_idx]
        seg_out = sp.segments[out_idx]
        if not (isinstance(seg_in, CubicBezier) and isinstance(seg_out, CubicBezier)):
            raise ValueError("enforce_tangency requires line/quadratic/cubic segments at the anchor")

        anchor = seg_out.p0
        v_in = Point2D(anchor.x - seg_in.p2.x, anchor.y - seg_in.p2.y)
        v_out = Point2D(seg_out.p1.x - anchor.x, seg_out.p1.y - anchor.y)
        len_in = math.hypot(v_in.x, v_in.y)
        len_out = math.hypot(v_out.x, v_out.y)

        # Average unit tangent direction
        tx = (v_in.x / len_in if len_in > 1e-9 else 0.0) + (v_out.x / len_out if len_out > 1e-9 else 0.0)
        ty = (v_in.y / len_in if len_in > 1e-9 else 0.0) + (v_out.y / len_out if len_out > 1e-9 else 0.0)
        t_len = math.hypot(tx, ty)
        if t_len <= 1e-9:
            return
        ux, uy = tx / t_len, ty / t_len

        if mode == "symmetric":
            avg = (len_in + len_out) * 0.5
            len_in = len_out = avg

        seg_in.p2 = Point2D(anchor.x - ux * len_in, anchor.y - uy * len_in)
        seg_out.p1 = Point2D(anchor.x + ux * len_out, anchor.y + uy * len_out)


def parse_svg_path(d: str) -> EditablePath:
    """Parse any standard SVG path `d` string into an EditablePath IR."""
    tokens = _PATH_TOKEN_RE.findall(d)
    if not tokens:
        return EditablePath()

    subpaths: list[Subpath] = []
    current: Subpath | None = None
    idx = 0
    n = len(tokens)
    cmd = ""
    cx, cy = 0.0, 0.0
    sx, sy = 0.0, 0.0
    last_ctrl: Point2D | None = None
    last_cmd = ""

    def is_cmd(tok: str) -> bool:
        return len(tok) == 1 and tok.isalpha()

    def next_float() -> float:
        nonlocal idx
        if idx >= n or is_cmd(tokens[idx]):
            raise ValueError(f"Unexpected end of parameters for SVG path command {cmd!r}")
        val = float(tokens[idx])
        idx += 1
        return val

    while idx < n:
        if is_cmd(tokens[idx]):
            cmd = tokens[idx]
            idx += 1
        elif not cmd:
            raise ValueError(f"SVG path must start with a command, got {tokens[idx]!r}")

        if cmd in ("Z", "z"):
            if current is not None:
                if abs(cx - sx) > 1e-6 or abs(cy - sy) > 1e-6:
                    current.segments.append(LineSegment(Point2D(cx, cy), Point2D(sx, sy)))
                current.closed = True
            cx, cy = sx, sy
            last_ctrl = None
            last_cmd = cmd
            continue

        rel = cmd.islower()
        upper = cmd.upper()

        if upper == "M":
            x, y = next_float(), next_float()
            cx, cy = (cx + x, cy + y) if rel else (x, y)
            sx, sy = cx, cy
            current = Subpath(segments=[], closed=False)
            subpaths.append(current)
            last_ctrl = None
            last_cmd = cmd
            cmd = "l" if rel else "L"
        elif upper == "L":
            x, y = next_float(), next_float()
            nx, ny = (cx + x, cy + y) if rel else (x, y)
            if current is None:
                current = Subpath()
                subpaths.append(current)
            current.segments.append(LineSegment(Point2D(cx, cy), Point2D(nx, ny)))
            cx, cy = nx, ny
            last_ctrl = None
            last_cmd = cmd
        elif upper == "H":
            x = next_float()
            nx = cx + x if rel else x
            assert current is not None
            current.segments.append(LineSegment(Point2D(cx, cy), Point2D(nx, cy)))
            cx = nx
            last_ctrl = None
            last_cmd = cmd
        elif upper == "V":
            y = next_float()
            ny = cy + y if rel else y
            assert current is not None
            current.segments.append(LineSegment(Point2D(cx, cy), Point2D(cx, ny)))
            cy = ny
            last_ctrl = None
            last_cmd = cmd
        elif upper == "C":
            x1, y1 = next_float(), next_float()
            x2, y2 = next_float(), next_float()
            x, y = next_float(), next_float()
            p0 = Point2D(cx, cy)
            if rel:
                p1, p2, p3 = Point2D(cx + x1, cy + y1), Point2D(cx + x2, cy + y2), Point2D(cx + x, cy + y)
            else:
                p1, p2, p3 = Point2D(x1, y1), Point2D(x2, y2), Point2D(x, y)
            assert current is not None
            current.segments.append(CubicBezier(p0, p1, p2, p3))
            cx, cy = p3.x, p3.y
            last_ctrl = p2
            last_cmd = cmd
        elif upper == "S":
            x2, y2 = next_float(), next_float()
            x, y = next_float(), next_float()
            p0 = Point2D(cx, cy)
            if last_cmd.upper() in ("C", "S") and last_ctrl is not None:
                p1 = Point2D(2 * cx - last_ctrl.x, 2 * cy - last_ctrl.y)
            else:
                p1 = p0
            if rel:
                p2, p3 = Point2D(cx + x2, cy + y2), Point2D(cx + x, cy + y)
            else:
                p2, p3 = Point2D(x2, y2), Point2D(x, y)
            assert current is not None
            current.segments.append(CubicBezier(p0, p1, p2, p3))
            cx, cy = p3.x, p3.y
            last_ctrl = p2
            last_cmd = cmd
        elif upper == "Q":
            x1, y1 = next_float(), next_float()
            x, y = next_float(), next_float()
            p0 = Point2D(cx, cy)
            if rel:
                p1, p2 = Point2D(cx + x1, cy + y1), Point2D(cx + x, cy + y)
            else:
                p1, p2 = Point2D(x1, y1), Point2D(x, y)
            assert current is not None
            current.segments.append(QuadBezier(p0, p1, p2))
            cx, cy = p2.x, p2.y
            last_ctrl = p1
            last_cmd = cmd
        elif upper == "T":
            x, y = next_float(), next_float()
            p0 = Point2D(cx, cy)
            if last_cmd.upper() in ("Q", "T") and last_ctrl is not None:
                p1 = Point2D(2 * cx - last_ctrl.x, 2 * cy - last_ctrl.y)
            else:
                p1 = p0
            p2 = Point2D(cx + x, cy + y) if rel else Point2D(x, y)
            assert current is not None
            current.segments.append(QuadBezier(p0, p1, p2))
            cx, cy = p2.x, p2.y
            last_ctrl = p1
            last_cmd = cmd
        elif upper == "A":
            rx, ry = next_float(), next_float()
            rot = next_float()
            large = bool(int(next_float()))
            sweep = bool(int(next_float()))
            x, y = next_float(), next_float()
            nx, ny = (cx + x, cy + y) if rel else (x, y)
            assert current is not None
            current.segments.append(ArcSegment(Point2D(cx, cy), rx, ry, rot, large, sweep, Point2D(nx, ny)))
            cx, cy = nx, ny
            last_ctrl = None
            last_cmd = cmd
        else:
            raise ValueError(f"Unsupported SVG path command: {cmd!r}")

    return EditablePath(subpaths=[sp for sp in subpaths if sp.segments])


def analyze_path(path: EditablePath) -> dict[str, Any]:
    """Compute geometric continuity, degenerate segments, and accidental-gap diagnostics."""
    degenerate_segments = 0
    tangent_breaks: list[dict[str, Any]] = []
    accidental_gaps: list[dict[str, Any]] = []

    for sp_idx, sp in enumerate(path.subpaths):
        n = len(sp.segments)
        for seg_idx, seg in enumerate(sp.segments):
            if seg.length() <= 1e-6:
                degenerate_segments += 1
            if seg_idx > 0:
                prev_end = _seg_end(sp.segments[seg_idx - 1])
                gap = prev_end.distance_to(seg.p0)
                if gap > 1e-4:
                    accidental_gaps.append({"subpath": sp_idx, "segment": seg_idx, "gap": round(gap, 4)})
                t0 = sp.segments[seg_idx - 1].tangent_at(1.0)
                t1 = seg.tangent_at(0.0)
                dot = max(-1.0, min(1.0, t0.x * t1.x + t0.y * t1.y))
                angle_deg = math.degrees(math.acos(dot))
                if angle_deg > 1.0:
                    tangent_breaks.append(
                        {"subpath": sp_idx, "anchor": seg_idx, "angle_deg": round(angle_deg, 2)}
                    )
        if not sp.closed and n >= 2:
            end_gap = sp.segments[0].p0.distance_to(_seg_end(sp.segments[-1]))
            if 0.0 < end_gap <= 2.0:
                accidental_gaps.append(
                    {"subpath": sp_idx, "segment": n - 1, "gap": round(end_gap, 4), "nearly_closed": True}
                )

    return {
        "subpath_count": len(path.subpaths),
        "segment_count": sum(len(sp.segments) for sp in path.subpaths),
        "total_length": round(path.total_length(), 3),
        "degenerate_segments": degenerate_segments,
        "tangent_breaks": tangent_breaks,
        "accidental_gaps": accidental_gaps,
    }
