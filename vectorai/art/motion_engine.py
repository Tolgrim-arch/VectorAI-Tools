"""Commercial-grade 2D Motion Engine v2 for VectorAI-Tools & HyperFrames.

Provides exact Python <-> HyperFrames parity for agency-grade motion graphics:
- Exact de Casteljau `trim_path_d` (supporting both `trim_start` and `trim_end`)
- Universal Cubic Path Morphing (`resample_path_to_cubics`, `morph_any_paths_d`, `MorphTrack`)
- Perceptual OKLab Color Interpolation (`ColorTrack` for `fill`, `stroke`, `__background__`)
- Virtual `Camera2D` (pan, zoom, Dutch tilt, deterministic impact shake) + 2.5D Parallax (`depth`)
- Multi-track JSON-serializable `Timeline` (`to_dict` / `from_dict` / `to_json` / `from_json`)
- Integrated stateless `ParticleEmitter` VFX & full-screen `TransitionSpec` wipes
- Direct zero-dependency `compile_timeline_to_hyperframes_html` compiler
"""

from __future__ import annotations

import copy
import json
import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from vectorai.art.choreography import TransitionSpec, build_transition_group
from vectorai.art.motion_dynamics import (
    anticipation_overshoot_ease,
    spring_eval,
    step_hold_time,
)
from vectorai.art.particles import ParticleEmitter, build_emitter_group
from vectorai.color.spaces import (
    format_hex,
    linear_to_srgb,
    oklab_to_linear_rgb,
    parse_hex,
    rgb_to_oklab,
)
from vectorai.export.motion_ready import to_dom_inline_svg
from vectorai.geometry.path_ir import (
    CubicBezier,
    EditablePath,
    LineSegment,
    QuadBezier,
    Subpath,
    parse_svg_path,
)
from vectorai.model.geometry import Point2D, Transform2D, fmt_num
from vectorai.model.nodes import GroupNode, LayerNode, PathNode, VectorNode
from vectorai.model.scene import Scene


def _lerp(a: float, b: float, u: float) -> float:
    return a + (b - a) * u


def _lerp_pt(a: Point2D, b: Point2D, u: float) -> Point2D:
    return Point2D(_lerp(a.x, b.x, u), _lerp(a.y, b.y, u))


def lerp_hex_oklab(hex_a: str, hex_b: str, u: float) -> str:
    """Perceptually uniform OKLab interpolation between two #rrggbb hex colors."""
    t = max(0.0, min(1.0, float(u)))
    if t <= 0.0:
        return hex_a
    if t >= 1.0:
        return hex_b
    la, aa, ba = rgb_to_oklab(parse_hex(hex_a))
    lb, ab, bb = rgb_to_oklab(parse_hex(hex_b))
    lr, lg, lb_lin = oklab_to_linear_rgb((_lerp(la, lb, t), _lerp(aa, ab, t), _lerp(ba, bb, t)))
    rgb = (
        max(0.0, min(1.0, linear_to_srgb(lr))),
        max(0.0, min(1.0, linear_to_srgb(lg))),
        max(0.0, min(1.0, linear_to_srgb(lb_lin))),
    )
    return format_hex(rgb)


def evaluate_easing(u: float, easing: str = "ease_out", *, stiffness: float = 180.0, damping: float = 14.0) -> float:
    """Evaluate a named easing curve for normalized progress u in [0, 1]."""
    x = max(0.0, min(1.0, float(u)))
    e = easing.strip().lower()
    if e == "linear":
        return x
    if e == "hold":
        return 0.0 if x < 1.0 else 1.0
    if e == "ease_in_out":
        return 0.5 - 0.5 * math.cos(x * math.pi)
    if e == "ease_out":
        return 1.0 - (1.0 - x) ** 3
    if e == "ease_in":
        return x * x * x
    if e == "anticipation_overshoot":
        return anticipation_overshoot_ease(x)
    if e == "spring":
        return 0.0 if x <= 0.0 else (1.0 if x >= 1.0 else spring_eval(x, stiffness=stiffness, damping=damping))
    return x


def trim_path_d(
    path_d: str,
    *,
    start_ratio: float = 0.0,
    end_ratio: float = 1.0,
    precision: int = 2,
) -> str:
    """Trim an SVG path to [start_ratio, end_ratio] using exact de Casteljau subdivision."""
    s0 = max(0.0, min(1.0, float(start_ratio)))
    s1 = max(0.0, min(1.0, float(end_ratio)))
    if s1 <= s0 + 1e-6:
        return ""
    ep = parse_svg_path(path_d)
    if not ep.subpaths:
        return ""

    out_subpaths: list[Subpath] = []
    for sp in ep.subpaths:
        if not sp.segments:
            continue
        lengths = [max(1e-6, seg.length()) for seg in sp.segments]
        total = sum(lengths)
        d0, d1 = s0 * total, s1 * total
        acc = 0.0
        kept: list[Any] = []
        for seg, slen in zip(sp.segments, lengths, strict=True):
            seg_start, seg_end = acc, acc + slen
            acc = seg_end
            if seg_end <= d0 or seg_start >= d1:
                continue
            t_a = max(0.0, (d0 - seg_start) / slen)
            t_b = min(1.0, (d1 - seg_start) / slen)
            cur = seg
            if t_a > 1e-6:
                _, cur = cur.split(t_a)
                t_b = (t_b - t_a) / max(1e-6, 1.0 - t_a)
            if t_b < 1.0 - 1e-6:
                cur, _ = cur.split(t_b)
            kept.append(cur)
        if kept:
            out_subpaths.append(Subpath(segments=kept, closed=(sp.closed and s0 <= 1e-6 and s1 >= 1.0 - 1e-6)))

    return EditablePath(subpaths=out_subpaths).to_svg_d(precision=precision)


def _seg_to_cubic(seg: Any) -> CubicBezier:
    """Elevate any LineSegment, QuadBezier, or CubicBezier to an exact CubicBezier."""
    if isinstance(seg, CubicBezier):
        return seg
    if isinstance(seg, LineSegment):
        p0, p3 = seg.p0, seg.p1
        p1 = _lerp_pt(p0, p3, 1.0 / 3.0)
        p2 = _lerp_pt(p0, p3, 2.0 / 3.0)
        return CubicBezier(p0, p1, p2, p3)
    if isinstance(seg, QuadBezier):
        p0, q1, p2 = seg.p0, seg.p1, seg.p2
        c1 = Point2D(p0.x + (2.0 / 3.0) * (q1.x - p0.x), p0.y + (2.0 / 3.0) * (q1.y - p0.y))
        c2 = Point2D(p2.x + (2.0 / 3.0) * (q1.x - p2.x), p2.y + (2.0 / 3.0) * (q1.y - p2.y))
        return CubicBezier(p0, c1, c2, p2)
    raise ValueError(f"Unsupported segment type: {type(seg).__name__}")


def resample_path_to_cubics(path_d: str, num_segments: int = 16) -> tuple[list[CubicBezier], bool]:
    """Resample any SVG path's primary subpath into exactly `num_segments` arc-length-uniform CubicBeziers."""
    ep = parse_svg_path(path_d)
    if not ep.subpaths or not ep.subpaths[0].segments:
        raise ValueError("Cannot resample empty SVG path")
    sp = ep.subpaths[0]
    n = max(2, int(num_segments))
    cubics = [_seg_to_cubic(s) for s in sp.segments]
    lengths = [max(1e-6, c.length()) for c in cubics]
    total = sum(lengths)

    # Sample `n` uniform parameter points along arc length and split into cubics
    def _sample_subcurve(d_start: float, d_end: float) -> CubicBezier:
        # Locate start & end points + tangents via exact segment evaluation
        def _at_dist(dist: float) -> tuple[Point2D, Point2D]:
            clamped = max(0.0, min(total, dist))
            acc = 0.0
            for c, slen in zip(cubics, lengths, strict=True):
                if acc + slen >= clamped - 1e-6 or c is cubics[-1]:
                    u = max(0.0, min(1.0, (clamped - acc) / slen))
                    pt = c.point_at(u)
                    # Analytical derivative tangent
                    inv = 1.0 - u
                    tx = 3.0 * inv * inv * (c.p1.x - c.p0.x) + 6.0 * inv * u * (c.p2.x - c.p1.x) + 3.0 * u * u * (c.p3.x - c.p2.x)
                    ty = 3.0 * inv * inv * (c.p1.y - c.p0.y) + 6.0 * inv * u * (c.p2.y - c.p1.y) + 3.0 * u * u * (c.p3.y - c.p2.y)
                    mag = math.hypot(tx, ty)
                    t_vec = Point2D(tx / mag, ty / mag) if mag > 1e-6 else Point2D(1.0, 0.0)
                    return (pt, t_vec)
                acc += slen
            return (cubics[-1].p3, Point2D(1.0, 0.0))

        p0, t0 = _at_dist(d_start)
        p3, t3 = _at_dist(d_end)
        seg_len = max(1e-3, math.hypot(p3.x - p0.x, p3.y - p0.y))
        handle = seg_len / 3.0
        p1 = Point2D(p0.x + t0.x * handle, p0.y + t0.y * handle)
        p2 = Point2D(p3.x - t3.x * handle, p3.y - t3.y * handle)
        return CubicBezier(p0, p1, p2, p3)

    step = total / n
    out = [_sample_subcurve(i * step, (i + 1) * step) for i in range(n)]
    return (out, sp.closed)


def morph_paths_d(path_d_a: str, path_d_b: str, u: float, *, precision: int = 2) -> str:
    """Interpolate between two topologically compatible SVG paths at u in [0, 1]."""
    ep_a = parse_svg_path(path_d_a)
    ep_b = parse_svg_path(path_d_b)
    if len(ep_a.subpaths) != len(ep_b.subpaths):
        raise ValueError("morph_paths_d requires identical subpath counts")

    out_sps: list[Subpath] = []
    for sp_a, sp_b in zip(ep_a.subpaths, ep_b.subpaths, strict=True):
        if len(sp_a.segments) != len(sp_b.segments):
            raise ValueError("morph_paths_d requires identical segment counts per subpath")
        segs: list[Any] = []
        for sa, sb in zip(sp_a.segments, sp_b.segments, strict=True):
            if type(sa) is not type(sb):
                raise ValueError(f"morph_paths_d segment type mismatch: {type(sa).__name__} vs {type(sb).__name__}")
            if isinstance(sa, LineSegment) and isinstance(sb, LineSegment):
                segs.append(LineSegment(_lerp_pt(sa.p0, sb.p0, u), _lerp_pt(sa.p1, sb.p1, u)))
            elif isinstance(sa, QuadBezier) and isinstance(sb, QuadBezier):
                segs.append(
                    QuadBezier(
                        _lerp_pt(sa.p0, sb.p0, u),
                        _lerp_pt(sa.p1, sb.p1, u),
                        _lerp_pt(sa.p2, sb.p2, u),
                    )
                )
            elif isinstance(sa, CubicBezier) and isinstance(sb, CubicBezier):
                segs.append(
                    CubicBezier(
                        _lerp_pt(sa.p0, sb.p0, u),
                        _lerp_pt(sa.p1, sb.p1, u),
                        _lerp_pt(sa.p2, sb.p2, u),
                        _lerp_pt(sa.p3, sb.p3, u),
                    )
                )
        out_sps.append(Subpath(segments=segs, closed=sp_a.closed and sp_b.closed))

    return EditablePath(subpaths=out_sps).to_svg_d(precision=precision)


def morph_any_paths_d(
    path_d_a: str,
    path_d_b: str,
    u: float,
    *,
    num_segments: int = 16,
    precision: int = 2,
) -> str:
    """Universal SVG path morphing between ANY two shapes (even with different topologies)."""
    t = max(0.0, min(1.0, float(u)))
    if t <= 0.0:
        return path_d_a
    if t >= 1.0:
        return path_d_b
    ca, closed_a = resample_path_to_cubics(path_d_a, num_segments=num_segments)
    cb, closed_b = resample_path_to_cubics(path_d_b, num_segments=num_segments)

    # Align phase offset for closed shapes to minimize vertex travel (prevents bow-tie twisting)
    if closed_a and closed_b:
        n = len(ca)
        best_shift = 0
        best_cost = float("inf")
        for shift in range(n):
            cost = sum(
                (ca[i].p0.x - cb[(i + shift) % n].p0.x) ** 2 + (ca[i].p0.y - cb[(i + shift) % n].p0.y) ** 2
                for i in range(n)
            )
            if cost < best_cost:
                best_cost = cost
                best_shift = shift
        if best_shift:
            cb = cb[best_shift:] + cb[:best_shift]

    segs = [
        CubicBezier(
            _lerp_pt(sa.p0, sb.p0, t),
            _lerp_pt(sa.p1, sb.p1, t),
            _lerp_pt(sa.p2, sb.p2, t),
            _lerp_pt(sa.p3, sb.p3, t),
        )
        for sa, sb in zip(ca, cb, strict=True)
    ]
    return EditablePath(subpaths=[Subpath(segments=segs, closed=closed_a and closed_b)]).to_svg_d(precision=precision)


@dataclass
class Keyframe:
    """Single numeric keyframe at composition time `t` (seconds)."""

    t: float
    value: float
    easing: str = "ease_out"
    stiffness: float = 180.0
    damping: float = 14.0

    def to_dict(self) -> dict[str, Any]:
        return {
            "t": float(self.t),
            "value": float(self.value),
            "easing": self.easing,
            "stiffness": float(self.stiffness),
            "damping": float(self.damping),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Keyframe:
        return cls(
            t=float(data["t"]),
            value=float(data["value"]),
            easing=str(data.get("easing", "ease_out")),
            stiffness=float(data.get("stiffness", 180.0)),
            damping=float(data.get("damping", 14.0)),
        )


@dataclass
class ColorKeyframe:
    """Single hex color keyframe interpolated perceptually in OKLab."""

    t: float
    color: str
    easing: str = "ease_in_out"

    def to_dict(self) -> dict[str, Any]:
        return {"t": float(self.t), "color": self.color, "easing": self.easing}

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ColorKeyframe:
        return cls(t=float(data["t"]), color=str(data["color"]), easing=str(data.get("easing", "ease_in_out")))


@dataclass
class ColorTrack:
    """Perceptual OKLab color track targeting a node's `fill`, `stroke`, or `__background__`."""

    target: str
    prop: str = "fill"  # "fill" | "stroke" | "background"
    keyframes: list[ColorKeyframe] = field(default_factory=list)

    def evaluate(self, t: float) -> str | None:
        if not self.keyframes:
            return None
        kfs = sorted(self.keyframes, key=lambda k: k.t)
        if t <= kfs[0].t:
            return kfs[0].color
        if t >= kfs[-1].t:
            return kfs[-1].color
        for i in range(len(kfs) - 1):
            k0, k1 = kfs[i], kfs[i + 1]
            if k0.t <= t <= k1.t:
                u = (t - k0.t) / max(1e-6, k1.t - k0.t)
                e = evaluate_easing(u, k1.easing)
                return lerp_hex_oklab(k0.color, k1.color, e)
        return kfs[-1].color

    def to_dict(self) -> dict[str, Any]:
        return {
            "target": self.target,
            "prop": self.prop,
            "keyframes": [k.to_dict() for k in sorted(self.keyframes, key=lambda kf: kf.t)],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ColorTrack:
        return cls(
            target=str(data["target"]),
            prop=str(data.get("prop", "fill")),
            keyframes=[ColorKeyframe.from_dict(k) for k in data.get("keyframes", [])],
        )


@dataclass
class MorphTrack:
    """Universal shape morphing track between arbitrary SVG path strings."""

    target: str
    from_d: str
    to_d: str
    start_t: float = 0.0
    duration: float = 0.6
    easing: str = "anticipation_overshoot"
    num_segments: int = 16

    def evaluate(self, t: float) -> str:
        if t <= self.start_t:
            return self.from_d
        if t >= self.start_t + self.duration:
            return self.to_d
        u = (t - self.start_t) / max(1e-6, self.duration)
        e = max(0.0, min(1.0, evaluate_easing(u, self.easing)))
        return morph_any_paths_d(self.from_d, self.to_d, e, num_segments=self.num_segments)

    def to_dict(self) -> dict[str, Any]:
        return {
            "target": self.target,
            "from_d": self.from_d,
            "to_d": self.to_d,
            "start_t": float(self.start_t),
            "duration": float(self.duration),
            "easing": self.easing,
            "num_segments": int(self.num_segments),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> MorphTrack:
        return cls(
            target=str(data["target"]),
            from_d=str(data["from_d"]),
            to_d=str(data["to_d"]),
            start_t=float(data.get("start_t", 0.0)),
            duration=float(data.get("duration", 0.6)),
            easing=str(data.get("easing", "anticipation_overshoot")),
            num_segments=int(data.get("num_segments", 16)),
        )


@dataclass
class Track:
    """Numeric property track targeting a node ID (or '__camera__')."""

    target: str
    prop: str  # tx, ty, scale_x, scale_y, rotation_deg, skew_x, skew_y, opacity, trim_start, trim_end, squash, cam_*
    keyframes: list[Keyframe] = field(default_factory=list)

    def evaluate(self, t: float) -> float:
        if not self.keyframes:
            return 0.0
        kfs = sorted(self.keyframes, key=lambda k: k.t)
        if t <= kfs[0].t:
            return kfs[0].value
        if t >= kfs[-1].t:
            return kfs[-1].value
        for i in range(len(kfs) - 1):
            k0, k1 = kfs[i], kfs[i + 1]
            if k0.t <= t <= k1.t:
                span = max(1e-6, k1.t - k0.t)
                u = (t - k0.t) / span
                e = evaluate_easing(u, k1.easing, stiffness=k1.stiffness, damping=k1.damping)
                return _lerp(k0.value, k1.value, e)
        return kfs[-1].value

    def to_dict(self) -> dict[str, Any]:
        return {
            "target": self.target,
            "prop": self.prop,
            "keyframes": [k.to_dict() for k in sorted(self.keyframes, key=lambda kf: kf.t)],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Track:
        return cls(
            target=str(data["target"]),
            prop=str(data["prop"]),
            keyframes=[Keyframe.from_dict(k) for k in data.get("keyframes", [])],
        )


@dataclass
class CameraShake:
    """Deterministic decaying impact camera shake."""

    start_t: float
    duration: float = 0.25
    intensity: float = 8.0
    frequency: float = 28.0

    def to_dict(self) -> dict[str, Any]:
        return {
            "start_t": float(self.start_t),
            "duration": float(self.duration),
            "intensity": float(self.intensity),
            "frequency": float(self.frequency),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> CameraShake:
        return cls(
            start_t=float(data["start_t"]),
            duration=float(data.get("duration", 0.25)),
            intensity=float(data.get("intensity", 8.0)),
            frequency=float(data.get("frequency", 28.0)),
        )


@dataclass
class Timeline:
    """Declarative multi-track motion choreography + virtual 2D camera + particles + transitions."""

    duration: float = 3.0
    fps: int = 30
    hold_fps: float | None = None
    tracks: list[Track] = field(default_factory=list)
    color_tracks: list[ColorTrack] = field(default_factory=list)
    morph_tracks: list[MorphTrack] = field(default_factory=list)
    camera_shakes: list[CameraShake] = field(default_factory=list)
    particle_emitters: list[ParticleEmitter] = field(default_factory=list)
    transitions: list[TransitionSpec] = field(default_factory=list)
    behaviors: list[dict[str, Any]] = field(default_factory=list)

    def add_track(self, target: str, prop: str, keyframes: list[Keyframe]) -> None:
        self.tracks.append(Track(target=target, prop=prop, keyframes=keyframes))

    def add_color_track(self, target: str, prop: str, keyframes: list[ColorKeyframe]) -> None:
        self.color_tracks.append(ColorTrack(target=target, prop=prop, keyframes=keyframes))

    def add_morph(
        self,
        target: str,
        from_d: str,
        to_d: str,
        *,
        start_t: float = 0.0,
        duration: float = 0.6,
        easing: str = "anticipation_overshoot",
        num_segments: int = 16,
    ) -> None:
        self.morph_tracks.append(
            MorphTrack(
                target=target,
                from_d=from_d,
                to_d=to_d,
                start_t=start_t,
                duration=duration,
                easing=easing,
                num_segments=num_segments,
            )
        )

    def add_emitter(self, emitter: ParticleEmitter) -> None:
        self.particle_emitters.append(emitter)

    def add_transition(self, transition: TransitionSpec) -> None:
        self.transitions.append(transition)

    def evaluate_camera(self, t: float, width: float, height: float) -> dict[str, float]:
        """Evaluate virtual 2D camera (x, y, zoom, rotation_deg) including deterministic impact shakes."""
        cam = {"x": width * 0.5, "y": height * 0.5, "zoom": 1.0, "rotation_deg": 0.0}
        for tr in self.tracks:
            if tr.target != "__camera__":
                continue
            val = tr.evaluate(t)
            if tr.prop == "cam_x":
                cam["x"] = val
            elif tr.prop == "cam_y":
                cam["y"] = val
            elif tr.prop == "cam_zoom":
                cam["zoom"] = max(0.1, val)
            elif tr.prop == "cam_rot":
                cam["rotation_deg"] = val

        for sh in self.camera_shakes:
            if sh.start_t <= t <= sh.start_t + sh.duration:
                u = (t - sh.start_t) / max(1e-6, sh.duration)
                decay = (1.0 - u) ** 2
                cam["x"] += math.sin(u * math.tau * sh.frequency * sh.duration) * sh.intensity * decay
                cam["y"] += math.cos(u * math.tau * sh.frequency * sh.duration * 1.3) * sh.intensity * 0.7 * decay
        return {k: round(v, 4) for k, v in cam.items()}

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": 2,
            "duration": float(self.duration),
            "fps": int(self.fps),
            "hold_fps": self.hold_fps,
            "tracks": [tr.to_dict() for tr in self.tracks],
            "color_tracks": [ct.to_dict() for ct in self.color_tracks],
            "morph_tracks": [mt.to_dict() for mt in self.morph_tracks],
            "camera_shakes": [s.to_dict() for s in self.camera_shakes],
            "particle_emitters": [pe.to_dict() for pe in self.particle_emitters],
            "transitions": [tr.to_dict() for tr in self.transitions],
            "behaviors": list(self.behaviors),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Timeline:
        return cls(
            duration=float(data.get("duration", 3.0)),
            fps=int(data.get("fps", 30)),
            hold_fps=float(data["hold_fps"]) if data.get("hold_fps") is not None else None,
            tracks=[Track.from_dict(t) for t in data.get("tracks", [])],
            color_tracks=[ColorTrack.from_dict(c) for c in data.get("color_tracks", [])],
            morph_tracks=[MorphTrack.from_dict(m) for m in data.get("morph_tracks", [])],
            camera_shakes=[CameraShake.from_dict(s) for s in data.get("camera_shakes", [])],
            particle_emitters=[ParticleEmitter.from_dict(p) for p in data.get("particle_emitters", [])],
            transitions=[TransitionSpec.from_dict(tr) for tr in data.get("transitions", [])],
            behaviors=list(data.get("behaviors", [])),
        )

    def to_json(self, *, indent: int | None = 2) -> str:
        return json.dumps(self.to_dict(), indent=indent)

    @classmethod
    def from_json(cls, raw: str) -> Timeline:
        return cls.from_dict(json.loads(raw))

    @classmethod
    def from_legacy_animation_spec(cls, spec: dict[str, Any]) -> Timeline:
        """Convert legacy vectorai/export/animation.py animation_spec into a v2 Timeline."""
        dur = float(spec.get("duration", 2.0))
        fps = int(spec.get("fps", 24))
        tl = cls(duration=dur, fps=fps)
        for tr in spec.get("tracks", []):
            tid = str(tr.get("target") or tr.get("node_id") or "")
            prop = str(tr.get("property") or tr.get("prop") or "tx")
            if not tid:
                continue
            kfs: list[Keyframe] = []
            for kf in tr.get("keyframes", []):
                t_val = float(kf.get("t", kf.get("time", 0.0)))
                val = float(kf.get("value", 0.0))
                kfs.append(Keyframe(t=t_val, value=val, easing=str(kf.get("easing", "linear"))))
            if kfs:
                tl.tracks.append(Track(target=tid, prop=prop, keyframes=kfs))
        return tl


def stagger_tracks(
    target_ids: list[str],
    prop: str,
    from_val: float,
    to_val: float,
    *,
    start: float = 0.0,
    stagger: float = 0.08,
    duration: float = 0.45,
    easing: str = "spring",
) -> list[Track]:
    """Generate staggered choreography tracks for kinetic typography, badges, or icon cascades."""
    out: list[Track] = []
    for idx, tid in enumerate(target_ids):
        t0 = start + idx * stagger
        out.append(
            Track(
                target=tid,
                prop=prop,
                keyframes=[
                    Keyframe(t=t0, value=from_val, easing="linear"),
                    Keyframe(t=t0 + duration, value=to_val, easing=easing),
                ],
            )
        )
    return out


def _apply_parallax_offset(node: VectorNode, cam_dx: float, cam_dy: float) -> None:
    depth = node.metadata.get("depth")
    if depth is not None:
        d = float(depth)
        if abs(d - 1.0) > 1e-4:
            # Offset opposite to camera shift scaled by (1 - depth)
            node.transform = Transform2D.translate(cam_dx * (1.0 - d), cam_dy * (1.0 - d)).compose(node.transform)
    if isinstance(node, (GroupNode, LayerNode)):
        for ch in node.children:
            _apply_parallax_offset(ch, cam_dx, cam_dy)


def evaluate_timeline_scene(scene: Scene, timeline: Timeline, t: float) -> Scene:
    """Non-destructively evaluate a Scene at composition time `t` using Timeline v2 + Camera2D."""
    eval_t = step_hold_time(t, hold_fps=timeline.hold_fps) if timeline.hold_fps else max(0.0, float(t))
    cloned = copy.deepcopy(scene)

    # 0. Optional declarative behavioral rig tracks (if rig_tracks is available)
    if timeline.behaviors:
        try:
            from vectorai.art.rig_tracks import apply_behavior_tracks

            apply_behavior_tracks(cloned, timeline.behaviors, eval_t)
        except ImportError:
            pass

    # 1. Evaluate numeric property tracks
    props_by_target: dict[str, dict[str, float]] = {}
    for tr in timeline.tracks:
        if tr.target == "__camera__":
            continue
        props_by_target.setdefault(tr.target, {})[tr.prop] = tr.evaluate(eval_t)

    for tid, props in props_by_target.items():
        node = cloned.find_node(tid)
        if node is None:
            continue
        if "opacity" in props:
            node.style.opacity = max(0.0, min(1.0, props["opacity"]))
        if ("trim_start" in props or "trim_end" in props) and isinstance(node, PathNode):
            node.d = trim_path_d(
                node.d,
                start_ratio=props.get("trim_start", 0.0),
                end_ratio=props.get("trim_end", 1.0),
            )

        tx = props.get("tx", 0.0)
        ty = props.get("ty", 0.0)
        rot = props.get("rotation_deg", 0.0)
        sx = props.get("scale_x", 1.0)
        sy = props.get("scale_y", 1.0)
        skx = props.get("skew_x", 0.0)
        sky = props.get("skew_y", 0.0)
        if "squash" in props:
            sq = max(-0.5, min(0.8, props["squash"]))
            sy *= 1.0 + sq
            sx /= 1.0 + sq

        if (
            any(abs(v) > 1e-5 for v in (tx, ty, rot, skx, sky))
            or abs(sx - 1.0) > 1e-5
            or abs(sy - 1.0) > 1e-5
        ):
            pv = node.metadata.get("pivot")
            if isinstance(pv, list) and len(pv) == 2:
                px, py = float(pv[0]), float(pv[1])
            else:
                bb = node.world_bbox()
                px, py = ((bb.min_x + bb.max_x) * 0.5, (bb.min_y + bb.max_y) * 0.5) if bb else (0.0, 0.0)
            mat = Transform2D.translate(px + tx, py + ty).compose(Transform2D.rotate(rot))
            if abs(skx) > 1e-5 or abs(sky) > 1e-5:
                mat = mat.compose(Transform2D(a=1.0, b=math.tan(math.radians(sky)), c=math.tan(math.radians(skx)), d=1.0))
            mat = mat.compose(Transform2D.scale(sx, sy)).compose(Transform2D.translate(-px, -py))
            node.transform = node.transform.compose(mat)

    # 2. Evaluate perceptual OKLab color tracks
    for ct in timeline.color_tracks:
        col = ct.evaluate(eval_t)
        if col is None:
            continue
        if ct.target == "__background__" or ct.prop == "background":
            cloned.background = col
            continue
        node = cloned.find_node(ct.target)
        if node is None:
            continue
        if ct.prop == "stroke":
            node.style.stroke = col
        else:
            node.style.fill = col

    # 3. Evaluate universal path morph tracks
    for mt in timeline.morph_tracks:
        node = cloned.find_node(mt.target)
        if isinstance(node, PathNode):
            node.d = mt.evaluate(eval_t)

    # 4. Evaluate stateless vector particle emitters
    if timeline.particle_emitters:
        vfx_children: list[VectorNode] = []
        for em in timeline.particle_emitters:
            g = build_emitter_group(em, eval_t)
            if g is not None:
                vfx_children.append(g)
        if vfx_children:
            cloned.layers.append(LayerNode(id="__particles_layer__", children=vfx_children))

    # 5. Apply 2.5D parallax & virtual 2D camera framing
    cam = timeline.evaluate_camera(eval_t, cloned.width, cloned.height)
    cx, cy = cloned.width * 0.5, cloned.height * 0.5
    cam_dx, cam_dy = cam["x"] - cx, cam["y"] - cy
    if abs(cam_dx) > 1e-4 or abs(cam_dy) > 1e-4:
        for layer in cloned.layers:
            _apply_parallax_offset(layer, cam_dx, cam_dy)

    if (
        abs(cam["zoom"] - 1.0) > 1e-4
        or abs(cam["rotation_deg"]) > 1e-4
        or abs(cam_dx) > 1e-4
        or abs(cam_dy) > 1e-4
    ):
        cam_t = (
            Transform2D.translate(cx, cy)
            .compose(Transform2D.scale(cam["zoom"], cam["zoom"]))
            .compose(Transform2D.rotate(-cam["rotation_deg"]))
            .compose(Transform2D.translate(-cam["x"], -cam["y"]))
        )
        cam_group = GroupNode(id="__camera_rig__", children=list(cloned.layers), transform=cam_t)
        cloned.layers = [LayerNode(id="camera_layer", children=[cam_group])]

    # 6. Full-screen transitions sit above the camera rig
    if timeline.transitions:
        tr_children: list[VectorNode] = []
        for tr_spec in timeline.transitions:
            tg = build_transition_group(tr_spec, eval_t, cloned.width, cloned.height)
            if tg is not None:
                tr_children.append(tg)
        if tr_children:
            cloned.layers.append(LayerNode(id="__transitions_layer__", children=tr_children))

    return cloned


def _precompute_morph_payload(mt: MorphTrack) -> dict[str, Any]:
    """Pre-resample MorphTrack into flat cubic arrays for fast zero-parse JS interpolation."""
    ca, closed_a = resample_path_to_cubics(mt.from_d, num_segments=mt.num_segments)
    cb, closed_b = resample_path_to_cubics(mt.to_d, num_segments=mt.num_segments)
    if closed_a and closed_b:
        n = len(ca)
        best_shift = min(
            range(n),
            key=lambda s: sum(
                (ca[i].p0.x - cb[(i + s) % n].p0.x) ** 2 + (ca[i].p0.y - cb[(i + s) % n].p0.y) ** 2
                for i in range(n)
            ),
        )
        if best_shift:
            cb = cb[best_shift:] + cb[:best_shift]
    return {
        "target": mt.target,
        "start_t": mt.start_t,
        "duration": mt.duration,
        "easing": mt.easing,
        "closed": closed_a and closed_b,
        "a": [[round(c.p0.x, 2), round(c.p0.y, 2), round(c.p1.x, 2), round(c.p1.y, 2), round(c.p2.x, 2), round(c.p2.y, 2), round(c.p3.x, 2), round(c.p3.y, 2)] for c in ca],
        "b": [[round(c.p0.x, 2), round(c.p0.y, 2), round(c.p1.x, 2), round(c.p1.y, 2), round(c.p2.x, 2), round(c.p2.y, 2), round(c.p3.x, 2), round(c.p3.y, 2)] for c in cb],
    }


def compile_timeline_to_hyperframes_html(
    scene: Scene,
    timeline: Timeline,
    output_html: str | Path,
    *,
    composition_id: str = "vectorai-motion",
    title: str = "VectorAI-Tools × HyperFrames Motion",
    id_prefix: str = "",
    fx_preset: dict[str, Any] | None = None,
    fx_targets: list[str] | None = None,
) -> Path:
    """Compile a Scene + declarative Timeline v2 directly into a self-contained, seekable HyperFrames HTML."""
    inline_svg = to_dom_inline_svg(scene, id_prefix=id_prefix)
    tl_dict = timeline.to_dict()
    tl_dict["morph_compiled"] = [_precompute_morph_payload(m) for m in timeline.morph_tracks]
    tl_json = json.dumps(tl_dict)
    fx_json = json.dumps({"preset": fx_preset, "targets": fx_targets or []})
    w, h = int(round(scene.width)), int(round(scene.height))

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <title>{title}</title>
  <style>
    html, body {{ margin: 0; padding: 0; overflow: hidden; background: {scene.background or '#0f172a'}; }}
    #stage {{ position: relative; width: {w}px; height: {h}px; overflow: hidden; }}
    #camera-rig {{ width: {w}px; height: {h}px; transform-origin: {fmt_num(w * 0.5, 1)}px {fmt_num(h * 0.5, 1)}px; }}
  </style>
</head>
<body>
  <div id="stage" data-composition-id="{composition_id}" data-start="0" data-duration="{timeline.duration}" data-width="{w}" data-height="{h}" data-fps="{timeline.fps}">
    <div id="camera-rig" class="clip" data-start="0" data-duration="{timeline.duration}" data-track-index="0">
      {inline_svg}
    </div>
  </div>
  <script>
    const TL = {tl_json};
    const FX = {fx_json};
    const PREFIX = {json.dumps(id_prefix)};
    const W = {w}, H = {h};
    const SVG_NS = "http://www.w3.org/2000/svg";

    function hashUnit(a, b, seed) {{
      let h = Math.imul(a, 374761393) + Math.imul(b, 668265263) + Math.imul(seed, 1442695041);
      h = Math.imul(h ^ (h >>> 13), 1274126177);
      h = (h ^ (h >>> 16)) >>> 0;
      return h / 4294967296;
    }}

    function springEval(t, k = 180, c = 14, m = 1) {{
      if (t <= 0) return 0;
      const w0 = Math.sqrt(k / m), z = c / (2 * Math.sqrt(k * m));
      if (z < 1) {{
        const wd = w0 * Math.sqrt(1 - z * z);
        return 1 - Math.exp(-z * w0 * t) * (Math.cos(wd * t) + (z * w0 / wd) * Math.sin(wd * t));
      }}
      return 1 - Math.exp(-w0 * t) * (1 + w0 * t);
    }}

    function evalEase(u, e, k, c) {{
      const x = Math.max(0, Math.min(1, u));
      if (e === "linear") return x;
      if (e === "hold") return x < 1 ? 0 : 1;
      if (e === "ease_in_out") return 0.5 - 0.5 * Math.cos(x * Math.PI);
      if (e === "ease_out") return 1 - Math.pow(1 - x, 3);
      if (e === "ease_in") return x * x * x;
      if (e === "spring") return x <= 0 ? 0 : (x >= 1 ? 1 : springEval(x, k, c, 1));
      if (e === "anticipation_overshoot") {{
        if (x < 0.22) return -0.14 * Math.sin((x / 0.22) * Math.PI);
        if (x < 0.78) return (0.5 - 0.5 * Math.cos(((x - 0.22) / 0.56) * Math.PI)) * 1.12;
        return 1 + 0.12 * Math.cos(((x - 0.78) / 0.22) * Math.PI * 0.5);
      }}
      return x;
    }}

    function parseHex(h) {{
      const s = h.replace("#", "");
      return [parseInt(s.slice(0, 2), 16) / 255, parseInt(s.slice(2, 4), 16) / 255, parseInt(s.slice(4, 6), 16) / 255];
    }}
    function s2l(c) {{ return c <= 0.04045 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4); }}
    function l2s(c) {{ return c <= 0.0031308 ? 12.92 * c : 1.055 * Math.pow(Math.max(0, c), 1 / 2.4) - 0.055; }}
    function rgbToOklab(rgb) {{
      const r = s2l(rgb[0]), g = s2l(rgb[1]), b = s2l(rgb[2]);
      const l = Math.cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b);
      const m = Math.cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b);
      const s = Math.cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b);
      return [0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s, 1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s, 0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s];
    }}
    function oklabToHex(lab) {{
      const l = lab[0] + 0.3963377774 * lab[1] + 0.2158037573 * lab[2];
      const m = lab[0] - 0.1055613458 * lab[1] - 0.0638541728 * lab[2];
      const s = lab[0] - 0.0894841775 * lab[1] - 1.2914855480 * lab[2];
      const l3 = l * l * l, m3 = m * m * m, s3 = s * s * s;
      const r = Math.max(0, Math.min(255, Math.round(l2s(4.0767416621 * l3 - 3.3077115913 * m3 + 0.2309699292 * s3) * 255)));
      const g = Math.max(0, Math.min(255, Math.round(l2s(-1.2684380046 * l3 + 2.6097574011 * m3 - 0.3413193965 * s3) * 255)));
      const b = Math.max(0, Math.min(255, Math.round(l2s(-0.0041960863 * l3 - 0.7034186147 * m3 + 1.7076147010 * s3) * 255)));
      return "#" + [r, g, b].map(v => v.toString(16).padStart(2, "0")).join("");
    }}
    function lerpOklabHex(a, b, u) {{
      const la = rgbToOklab(parseHex(a)), lb = rgbToOklab(parseHex(b));
      return oklabToHex([la[0] + (lb[0] - la[0]) * u, la[1] + (lb[1] - la[1]) * u, la[2] + (lb[2] - la[2]) * u]);
    }}

    function evalTrack(tr, t) {{
      const kfs = tr.keyframes;
      if (!kfs.length) return 0;
      if (t <= kfs[0].t) return kfs[0].value;
      if (t >= kfs[kfs.length - 1].t) return kfs[kfs.length - 1].value;
      for (let i = 0; i < kfs.length - 1; i++) {{
        const a = kfs[i], b = kfs[i + 1];
        if (t >= a.t && t <= b.t) {{
          const u = (t - a.t) / Math.max(1e-6, b.t - a.t);
          return a.value + (b.value - a.value) * evalEase(u, b.easing, b.stiffness, b.damping);
        }}
      }}
      return kfs[kfs.length - 1].value;
    }}

    function evalColorTrack(ct, t) {{
      const kfs = ct.keyframes;
      if (!kfs.length) return null;
      if (t <= kfs[0].t) return kfs[0].color;
      if (t >= kfs[kfs.length - 1].t) return kfs[kfs.length - 1].color;
      for (let i = 0; i < kfs.length - 1; i++) {{
        const a = kfs[i], b = kfs[i + 1];
        if (t >= a.t && t <= b.t) {{
          const u = (t - a.t) / Math.max(1e-6, b.t - a.t);
          return lerpOklabHex(a.color, b.color, evalEase(u, b.easing, 180, 14));
        }}
      }}
      return kfs[kfs.length - 1].color;
    }}

    function renderParticles(svgRoot, t) {{
      let layer = svgRoot.querySelector("#__vfx_particles__");
      if (!layer) {{
        layer = document.createElementNS(SVG_NS, "g");
        layer.setAttribute("id", "__vfx_particles__");
        svgRoot.appendChild(layer);
      }}
      layer.innerHTML = "";
      for (const em of TL.particle_emitters || []) {{
        let et = t;
        if (em.hold_fps) et = Math.floor(Math.max(0, et) * em.hold_fps + 1e-9) / em.hold_fps;
        const dt = et - em.start_t;
        if (dt < 0 || dt > em.duration) continue;
        const u = Math.max(0, Math.min(1, dt / Math.max(1e-6, em.duration)));
        const [ox, oy] = em.origin;
        const pal = em.colors && em.colors.length ? em.colors : ["#38bdf8"];
        if (em.kind === "confetti_burst") {{
          for (let i = 0; i < em.count; i++) {{
            const h1 = hashUnit(i, 1, em.seed), h2 = hashUnit(i, 2, em.seed), h3 = hashUnit(i, 3, em.seed), h4 = hashUnit(i, 4, em.seed);
            const ang = (em.direction_deg + (h1 - 0.5) * em.spread_deg) * Math.PI / 180;
            const spd = em.speed * (0.45 + 0.85 * h2);
            const dragT = (1 - Math.exp(-dt * 2.2)) / 2.2;
            const px = ox + Math.cos(ang) * spd * dragT;
            const py = oy + Math.sin(ang) * spd * dragT + 0.5 * em.gravity * dt * dt;
            const rot = h3 * 360 + (h4 - 0.5) * 720 * dt;
            const op = Math.max(0, Math.min(1, (1 - u) * 1.45));
            const sz = em.size * (0.7 + 0.6 * h3);
            const el = document.createElementNS(SVG_NS, "rect");
            el.setAttribute("x", (-sz * 0.575).toFixed(1));
            el.setAttribute("y", (-sz * 0.275).toFixed(1));
            el.setAttribute("width", (sz * 1.15).toFixed(1));
            el.setAttribute("height", (sz * 0.55).toFixed(1));
            el.setAttribute("rx", (sz * 0.25).toFixed(1));
            el.setAttribute("fill", pal[i % pal.length]);
            el.setAttribute("opacity", op.toFixed(3));
            el.setAttribute("transform", `translate(${{px.toFixed(1)}},${{py.toFixed(1)}}) rotate(${{rot.toFixed(1)}})`);
            layer.appendChild(el);
          }}
        }} else if (em.kind === "shockwave_ring") {{
          const rings = Math.max(1, Math.min(4, em.count));
          for (let i = 0; i < rings; i++) {{
            const lu = (u - i * 0.14) / Math.max(0.15, 1 - i * 0.14);
            if (lu <= 0 || lu >= 1) continue;
            const eu = 1 - Math.pow(1 - lu, 3);
            const c = document.createElementNS(SVG_NS, "circle");
            c.setAttribute("cx", ox.toFixed(1));
            c.setAttribute("cy", oy.toFixed(1));
            c.setAttribute("r", (em.radius * (0.12 + 0.88 * eu)).toFixed(1));
            c.setAttribute("fill", "none");
            c.setAttribute("stroke", pal[i % pal.length]);
            c.setAttribute("stroke-width", Math.max(1, em.size * (1 - lu) * 0.9).toFixed(1));
            c.setAttribute("opacity", (1 - lu).toFixed(3));
            layer.appendChild(c);
          }}
        }}
      }}
    }}

    function seekTo(rawT) {{
      let t = Math.max(0, Math.min(TL.duration, Number(rawT) || 0));
      if (TL.hold_fps) t = Math.floor(t * TL.hold_fps + 1e-9) / TL.hold_fps;

      const byTarget = {{}};
      const cam = {{ x: W * 0.5, y: H * 0.5, zoom: 1, rot: 0 }};
      for (const tr of TL.tracks) {{
        const v = evalTrack(tr, t);
        if (tr.target === "__camera__") {{
          if (tr.prop === "cam_x") cam.x = v;
          else if (tr.prop === "cam_y") cam.y = v;
          else if (tr.prop === "cam_zoom") cam.zoom = Math.max(0.1, v);
          else if (tr.prop === "cam_rot") cam.rot = v;
        }} else {{
          (byTarget[tr.target] ||= {{}})[tr.prop] = v;
        }}
      }}

      for (const sh of TL.camera_shakes || []) {{
        if (t >= sh.start_t && t <= sh.start_t + sh.duration) {{
          const u = (t - sh.start_t) / Math.max(1e-6, sh.duration);
          const dec = (1 - u) * (1 - u);
          cam.x += Math.sin(u * Math.PI * 2 * sh.frequency * sh.duration) * sh.intensity * dec;
          cam.y += Math.cos(u * Math.PI * 2 * sh.frequency * sh.duration * 1.3) * sh.intensity * 0.7 * dec;
        }}
      }}

      // Exact matrix parity with Python: T(W/2, H/2) * S(zoom) * R(-rot) * T(-cam.x, -cam.y)
      const rig = document.getElementById("camera-rig");
      if (rig) {{
        const dx = W * 0.5 - cam.x, dy = H * 0.5 - cam.y;
        rig.style.transform = `scale(${{cam.zoom.toFixed(4)}}) rotate(${{(-cam.rot).toFixed(2)}}deg) translate(${{dx.toFixed(2)}}px, ${{dy.toFixed(2)}}px)`;
      }}

      // 2.5D Parallax for nodes with data-depth
      const camDx = cam.x - W * 0.5, camDy = cam.y - H * 0.5;
      document.querySelectorAll("[data-depth]").forEach((el) => {{
        const d = parseFloat(el.getAttribute("data-depth") || "1");
        if (Math.abs(d - 1) > 1e-4) {{
          el.style.translate = `${{(camDx * (1 - d)).toFixed(2)}}px ${{(camDy * (1 - d)).toFixed(2)}}px`;
        }}
      }});

      for (const [tid, p] of Object.entries(byTarget)) {{
        const el = document.getElementById(PREFIX + tid);
        if (!el) continue;
        if (p.opacity !== undefined) el.style.opacity = String(Math.max(0, Math.min(1, p.opacity)));
        if ((p.trim_start !== undefined || p.trim_end !== undefined) && typeof el.getTotalLength === "function") {{
          const L = el.getTotalLength();
          const s0 = Math.max(0, Math.min(1, p.trim_start ?? 0));
          const s1 = Math.max(0, Math.min(1, p.trim_end ?? 1));
          const seg = Math.max(0, s1 - s0) * L;
          el.style.strokeDasharray = `${{seg.toFixed(2)}} ${{(L + 1).toFixed(2)}}`;
          el.style.strokeDashoffset = `${{(-s0 * L).toFixed(2)}}`;
        }}
        let sx = p.scale_x ?? 1, sy = p.scale_y ?? 1;
        if (p.squash !== undefined) {{ sy *= (1 + p.squash); sx /= (1 + p.squash); }}
        const skx = p.skew_x || 0, sky = p.skew_y || 0;
        const skewStr = (Math.abs(skx) > 1e-4 || Math.abs(sky) > 1e-4) ? ` skew(${{skx.toFixed(2)}}deg, ${{sky.toFixed(2)}}deg)` : "";
        // Compose like Python: base(node.transform) · T(pivot + t) · R · K · S · T(-pivot).
        // A CSS transform replaces the SVG transform attribute, so the base matrix is re-applied explicitly.
        if (el.__vaiBase === undefined) {{
          const bv = el.transform && el.transform.baseVal;
          const bm = bv && bv.numberOfItems ? bv.consolidate().matrix : null;
          el.__vaiBase = bm ? `matrix(${{bm.a}},${{bm.b}},${{bm.c}},${{bm.d}},${{bm.e}},${{bm.f}}) ` : "";
        }}
        const pvx = parseFloat(el.dataset.pivotX || "0"), pvy = parseFloat(el.dataset.pivotY || "0");
        el.style.transformBox = "view-box";
        el.style.transformOrigin = "0px 0px";
        el.style.transform = `${{el.__vaiBase}}translate(${{(pvx + (p.tx || 0)).toFixed(3)}}px, ${{(pvy + (p.ty || 0)).toFixed(3)}}px) rotate(${{(p.rotation_deg || 0).toFixed(3)}}deg)${{skewStr}} scale(${{sx.toFixed(5)}}, ${{sy.toFixed(5)}}) translate(${{(-pvx).toFixed(3)}}px, ${{(-pvy).toFixed(3)}}px)`;
      }}

      for (const ct of TL.color_tracks || []) {{
        const col = evalColorTrack(ct, t);
        if (!col) continue;
        if (ct.target === "__background__" || ct.prop === "background") {{
          document.body.style.background = col;
          const bg = document.getElementById(PREFIX + "__background__");
          if (bg) bg.setAttribute("fill", col);
          continue;
        }}
        const el = document.getElementById(PREFIX + ct.target);
        if (el) el.setAttribute(ct.prop === "stroke" ? "stroke" : "fill", col);
      }}

      for (const mt of TL.morph_compiled || []) {{
        const el = document.getElementById(PREFIX + mt.target);
        if (!el) continue;
        const u = Math.max(0, Math.min(1, (t - mt.start_t) / Math.max(1e-6, mt.duration)));
        const e = Math.max(0, Math.min(1, evalEase(u, mt.easing, 180, 14)));
        const segs = mt.a.map((ca, i) => {{
          const cb = mt.b[i];
          const v = ca.map((val, j) => (val + (cb[j] - val) * e).toFixed(2));
          return (i === 0 ? `M ${{v[0]}} ${{v[1]}} ` : "") + `C ${{v[2]}} ${{v[3]}} ${{v[4]}} ${{v[5]}} ${{v[6]}} ${{v[7]}}`;
        }});
        el.setAttribute("d", segs.join(" ") + (mt.closed ? " Z" : ""));
      }}

      const svgRoot = document.querySelector("#camera-rig svg");
      if (svgRoot && TL.particle_emitters && TL.particle_emitters.length) {{
        renderParticles(svgRoot, t);
      }}
    }}

    // HyperFrames drives GSAP-style timelines registered in window.__timelines.
    // This dependency-free adapter exposes the subset it calls and forwards to seekTo (no GSAP/CDN needed).
    (function () {{
      const D = {timeline.duration};
      let _t = 0;
      const adapter = {{
        seek(t) {{ _t = Math.max(0, Math.min(D, Number(t) || 0)); seekTo(_t); return adapter; }},
        totalTime(t) {{ return t === undefined ? _t : adapter.seek(t); }},
        time(t) {{ return t === undefined ? _t : adapter.seek(t); }},
        progress(p) {{ return p === undefined ? (D ? _t / D : 0) : adapter.seek(p * D); }},
        totalProgress(p) {{ return adapter.progress(p); }},
        duration() {{ return D; }},
        totalDuration() {{ return D; }},
        pause(t) {{ if (t !== undefined) adapter.seek(t); return adapter; }},
        play() {{ return adapter; }},
        paused() {{ return true; }},
        isActive() {{ return false; }},
        timeScale() {{ return 1; }},
        getChildren() {{ return []; }},
        eventCallback() {{ return adapter; }},
        invalidate() {{ return adapter; }},
        kill() {{ return adapter; }},
      }};
      window.__timelines = window.__timelines || {{}};
      window.__timelines["{composition_id}"] = adapter;
    }})();
    window.hyperframesSeek = seekTo;
    window.__hfSeek = seekTo;
    window.seekTo = seekTo;
    seekTo(0);
  </script>
</body>
</html>
"""
    out = Path(output_html)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8")
    return out
