"""Rhythmic BeatGrid, Full-Screen Transitions, and Composable Commercial Choreography Macros.

All macros are pure Track/Emitter/Shake generators (never prefabricated art templates),
enabling AI agents to choreograph high-retention, beat-synced commercials in a few lines.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

from vectorai.model.geometry import fmt_num
from vectorai.model.nodes import CircleNode, GroupNode, PathNode, RectNode
from vectorai.model.style import Style

VALID_TRANSITION_KINDS = frozenset({"iris_wipe", "angled_wipe", "blob_wipe", "flash_cut"})


@dataclass
class BeatGrid:
    """Musical tempo grid converting beat/bar indices into exact composition seconds."""

    bpm: float = 128.0
    offset: float = 0.0
    beats_per_bar: int = 4

    @property
    def beat_sec(self) -> float:
        return 60.0 / max(20.0, float(self.bpm))

    def at(self, beat_num: float) -> float:
        """Return composition time in seconds for beat index `beat_num` (0-indexed)."""
        return round(self.offset + float(beat_num) * self.beat_sec, 4)

    def bar(self, bar_num: int, sub_beat: float = 0.0) -> float:
        """Return composition time in seconds for `(bar_num, sub_beat)`."""
        return self.at(bar_num * self.beats_per_bar + sub_beat)

    def span(self, beats: float) -> float:
        """Return duration in seconds for `beats`."""
        return round(float(beats) * self.beat_sec, 4)

    def beat_times(self, start_beat: float, end_beat: float, step: float = 1.0) -> list[float]:
        """Return list of beat timestamps from start_beat to end_beat inclusive."""
        out: list[float] = []
        cur = float(start_beat)
        st = max(0.0625, float(step))
        while cur <= float(end_beat) + 1e-6:
            out.append(self.at(cur))
            cur += st
        return out


@dataclass
class TransitionSpec:
    """Full-screen commercial transition overlay/wipe evaluated deterministically at time `t`."""

    id: str
    kind: str = "iris_wipe"  # iris_wipe | angled_wipe | blob_wipe | flash_cut
    start_t: float = 0.0
    duration: float = 0.45
    color: str = "#0f172a"
    accent_color: str | None = "#38bdf8"
    origin: tuple[float, float] | None = None
    direction: str = "in"  # "in" (covers then reveals) | "reveal" (uncovers) | "cover" (fills)

    def __post_init__(self) -> None:
        if self.kind not in VALID_TRANSITION_KINDS:
            raise ValueError(f"Unsupported transition kind {self.kind!r}; expected one of {sorted(VALID_TRANSITION_KINDS)}")

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "kind": self.kind,
            "start_t": float(self.start_t),
            "duration": float(self.duration),
            "color": self.color,
            "accent_color": self.accent_color,
            "origin": [float(self.origin[0]), float(self.origin[1])] if self.origin else None,
            "direction": self.direction,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> TransitionSpec:
        orig = data.get("origin")
        return cls(
            id=str(data["id"]),
            kind=str(data.get("kind", "iris_wipe")),
            start_t=float(data.get("start_t", 0.0)),
            duration=float(data.get("duration", 0.45)),
            color=str(data.get("color", "#0f172a")),
            accent_color=str(data["accent_color"]) if data.get("accent_color") is not None else None,
            origin=(float(orig[0]), float(orig[1])) if isinstance(orig, list) and len(orig) == 2 else None,
            direction=str(data.get("direction", "in")),
        )


def build_transition_group(tr: TransitionSpec, t: float, width: float, height: float) -> GroupNode | None:
    """Evaluate a TransitionSpec at time `t` and return an overlay GroupNode (or None if inactive)."""
    dt = float(t) - tr.start_t
    if dt < 0.0 or dt > tr.duration:
        return None
    u = max(0.0, min(1.0, dt / max(1e-6, tr.duration)))
    # Smooth ease-in-out
    eu = 0.5 - 0.5 * math.cos(u * math.pi)
    cx, cy = tr.origin if tr.origin is not None else (width * 0.5, height * 0.5)
    diag = math.hypot(width, height)
    children: list[Any] = []

    if tr.kind == "flash_cut":
        op = math.sin(u * math.pi) * 0.85
        children.append(
            RectNode(
                id=f"__tr_{tr.id}_flash__",
                x=0.0,
                y=0.0,
                width=width,
                height=height,
                style=Style(fill=tr.color, opacity=round(op, 3)),
            )
        )
    elif tr.kind == "iris_wipe":
        # Expand or contract a bold commercial circle wipe
        if tr.direction == "reveal":
            r = diag * 0.65 * (1.0 - eu)
        elif tr.direction == "cover":
            r = diag * 0.65 * eu
        else:
            r = diag * 0.65 * math.sin(eu * math.pi)
        if r > 1.0:
            if tr.accent_color:
                children.append(
                    CircleNode(
                        id=f"__tr_{tr.id}_accent__",
                        cx=round(cx, 2),
                        cy=round(cy, 2),
                        r=round(r + 18.0, 2),
                        style=Style(fill=tr.accent_color, opacity=0.92),
                    )
                )
            children.append(
                CircleNode(
                    id=f"__tr_{tr.id}_main__",
                    cx=round(cx, 2),
                    cy=round(cy, 2),
                    r=round(r, 2),
                    style=Style(fill=tr.color),
                )
            )
    elif tr.kind == "angled_wipe":
        # Sweeping angled ribbon wipe across the full viewport
        skew = width * 0.25
        span = width + skew * 2.0
        sweep_x = -span + eu * (span * 2.0)
        bar_w = width * 0.85
        d_main = (
            f"M {fmt_num(sweep_x, 1)} 0 "
            f"L {fmt_num(sweep_x + bar_w, 1)} 0 "
            f"L {fmt_num(sweep_x + bar_w - skew, 1)} {fmt_num(height, 1)} "
            f"L {fmt_num(sweep_x - skew, 1)} {fmt_num(height, 1)} Z"
        )
        if tr.accent_color:
            d_acc = (
                f"M {fmt_num(sweep_x + bar_w - 18.0, 1)} 0 "
                f"L {fmt_num(sweep_x + bar_w + 26.0, 1)} 0 "
                f"L {fmt_num(sweep_x + bar_w + 26.0 - skew, 1)} {fmt_num(height, 1)} "
                f"L {fmt_num(sweep_x + bar_w - 18.0 - skew, 1)} {fmt_num(height, 1)} Z"
            )
            children.append(PathNode(id=f"__tr_{tr.id}_accent__", d=d_acc, style=Style(fill=tr.accent_color)))
        children.append(PathNode(id=f"__tr_{tr.id}_main__", d=d_main, style=Style(fill=tr.color)))
    elif tr.kind == "blob_wipe":
        r = diag * 0.62 * math.sin(eu * math.pi)
        if r > 2.0:
            pts: list[tuple[float, float]] = []
            n = 16
            for i in range(n):
                ang = (i / n) * math.tau
                wobble = 1.0 + 0.14 * math.sin(ang * 3.0 + u * 4.0)
                pts.append((cx + math.cos(ang) * r * wobble, cy + math.sin(ang) * r * wobble))
            parts = [f"M {fmt_num(pts[0][0], 1)} {fmt_num(pts[0][1], 1)}"]
            for i in range(n):
                p1 = pts[(i + 1) % n]
                p2 = pts[(i + 2) % n]
                mx, my = (p1[0] + p2[0]) * 0.5, (p1[1] + p2[1]) * 0.5
                parts.append(f"Q {fmt_num(p1[0], 1)} {fmt_num(p1[1], 1)} {fmt_num(mx, 1)} {fmt_num(my, 1)}")
            parts.append("Z")
            children.append(PathNode(id=f"__tr_{tr.id}_blob__", d=" ".join(parts), style=Style(fill=tr.color)))

    if not children:
        return None
    return GroupNode(id=f"__transition_{tr.id}__", children=children, tags=["transition"])


# ---------------------------------------------------------------------------
# Composable Commercial Choreography Macros (pure Track generators)
# ---------------------------------------------------------------------------


def macro_punch_in(
    target_id: str,
    *,
    start: float = 0.0,
    duration: float = 0.42,
    from_scale: float = 0.15,
    drop_y: float = 36.0,
    stiffness: float = 240.0,
    damping: float = 13.0,
) -> list[Any]:
    """High-energy elastic punch-in entrance (opacity + scale spring + vertical pop)."""
    from vectorai.art.motion_engine import Keyframe, Track

    t0, t1 = float(start), float(start) + float(duration)
    return [
        Track(
            target=target_id,
            prop="opacity",
            keyframes=[Keyframe(0.0, 0.0, "hold"), Keyframe(t0, 0.0, "linear"), Keyframe(t0 + min(0.10, duration * 0.35), 1.0, "ease_out")],
        ),
        Track(
            target=target_id,
            prop="scale_x",
            keyframes=[Keyframe(0.0, from_scale, "hold"), Keyframe(t0, from_scale, "linear"), Keyframe(t1, 1.0, "spring", stiffness=stiffness, damping=damping)],
        ),
        Track(
            target=target_id,
            prop="scale_y",
            keyframes=[Keyframe(0.0, from_scale, "hold"), Keyframe(t0, from_scale, "linear"), Keyframe(t1, 1.0, "spring", stiffness=stiffness, damping=damping)],
        ),
        Track(
            target=target_id,
            prop="ty",
            keyframes=[Keyframe(0.0, drop_y, "hold"), Keyframe(t0, drop_y, "linear"), Keyframe(t1, 0.0, "spring", stiffness=stiffness, damping=damping)],
        ),
    ]


def macro_stomp_impact(
    target_id: str,
    *,
    start: float = 0.0,
    impact_t: float = 0.25,
    from_y: float = -180.0,
    squash_amount: float = -0.22,
    shake_intensity: float = 10.0,
) -> tuple[list[Any], Any]:
    """Heavy commercial stomp landing with squash-and-stretch settle + CameraShake."""
    from vectorai.art.motion_engine import CameraShake, Keyframe, Track

    t0 = float(start)
    ti = float(impact_t)
    tracks = [
        Track(
            target=target_id,
            prop="opacity",
            keyframes=[Keyframe(0.0, 0.0, "hold"), Keyframe(t0, 1.0, "hold")],
        ),
        Track(
            target=target_id,
            prop="ty",
            keyframes=[Keyframe(0.0, from_y, "hold"), Keyframe(t0, from_y, "linear"), Keyframe(ti, 0.0, "ease_in_out")],
        ),
        Track(
            target=target_id,
            prop="squash",
            keyframes=[
                Keyframe(t0, 0.14, "linear"),
                Keyframe(ti, squash_amount, "ease_out"),
                Keyframe(ti + 0.12, 0.08, "ease_out"),
                Keyframe(ti + 0.28, 0.0, "spring", stiffness=220.0, damping=14.0),
            ],
        ),
    ]
    shake = CameraShake(start_t=ti, duration=0.22, intensity=shake_intensity, frequency=30.0)
    return (tracks, shake)


def macro_beat_pulse(
    target_id: str,
    beat_times: list[float],
    *,
    peak_scale: float = 1.09,
    attack: float = 0.04,
    release: float = 0.16,
) -> list[Any]:
    """Rhythmic scale pulse synced to a list of beat timestamps."""
    from vectorai.art.motion_engine import Keyframe, Track

    kfs: list[Keyframe] = [Keyframe(0.0, 1.0, "linear")]
    for bt in sorted(beat_times):
        t0 = max(0.0, float(bt) - 0.01)
        kfs.append(Keyframe(round(t0, 4), 1.0, "linear"))
        kfs.append(Keyframe(round(bt + attack, 4), peak_scale, "ease_out"))
        kfs.append(Keyframe(round(bt + attack + release, 4), 1.0, "ease_out"))
    return [
        Track(target=target_id, prop="scale_x", keyframes=list(kfs)),
        Track(target=target_id, prop="scale_y", keyframes=list(kfs)),
    ]


def macro_orbit_float(
    target_id: str,
    *,
    start: float = 0.0,
    duration: float = 4.0,
    amp_x: float = 10.0,
    amp_y: float = 14.0,
    rot_deg: float = 4.0,
    samples: int = 20,
) -> list[Any]:
    """Organic Lissajous levitation for floating UI cards, badges, or mascots."""
    from vectorai.art.motion_engine import Keyframe, Track

    steps = max(6, int(samples))
    kx: list[Keyframe] = []
    ky: list[Keyframe] = []
    kr: list[Keyframe] = []
    for s in range(steps + 1):
        u = s / steps
        t = round(start + u * duration, 4)
        kx.append(Keyframe(t, round(math.sin(u * math.tau) * amp_x, 3), "linear"))
        ky.append(Keyframe(t, round(math.sin(u * math.tau * 2.0) * amp_y, 3), "linear"))
        kr.append(Keyframe(t, round(math.cos(u * math.tau) * rot_deg, 3), "linear"))
    return [
        Track(target=target_id, prop="tx", keyframes=kx),
        Track(target=target_id, prop="ty", keyframes=ky),
        Track(target=target_id, prop="rotation_deg", keyframes=kr),
    ]
