"""Deterministic, stateless Vector Particle & Commercial VFX Engine.

Every particle is evaluated analytically as a pure function of `(seed, index, t)`,
guaranteeing 100% deterministic direct frame seeking in HyperFrames and Python:
- confetti_burst: directional/radial rounded confetti with gravity, drag & spin
- sparkle_twinkle: 4-point rounded star sparkles popping and rotating
- pop_burst: radial motion-design accent capsules expanding & tapering
- shockwave_ring: concentric expanding rings with decaying stroke & opacity
- speed_lines: dynamic high-energy radial/directional speed lines
- floating_bokeh: drifting soft geometric accents with parallax depth
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any

from vectorai.model.geometry import Transform2D, fmt_num
from vectorai.model.nodes import CircleNode, GroupNode, PathNode, RectNode
from vectorai.model.style import Style

VALID_EMITTER_KINDS = frozenset(
    {
        "confetti_burst",
        "sparkle_twinkle",
        "pop_burst",
        "shockwave_ring",
        "speed_lines",
        "floating_bokeh",
    }
)


def hash_unit(a: int, b: int, seed: int) -> float:
    """Deterministic hash in [0.0, 1.0) matching the JS runtime bit-for-bit."""
    h = (a * 374761393 + b * 668265263 + seed * 1442695041) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    h = (h ^ (h >> 16)) & 0xFFFFFFFF
    return h / 4294967296.0


def _sparkle_4pt_d(r: float) -> str:
    """Slightly rounded 4-point sparkle star centered at (0, 0)."""
    r_out = max(1.0, float(r))
    r_ctrl = r_out * 0.22
    pts = [
        (0.0, -r_out),
        (r_out, 0.0),
        (0.0, r_out),
        (-r_out, 0.0),
    ]
    ctrls = [
        (r_ctrl, -r_ctrl),
        (r_ctrl, r_ctrl),
        (-r_ctrl, r_ctrl),
        (-r_ctrl, -r_ctrl),
    ]
    parts = [f"M {fmt_num(pts[0][0], 2)} {fmt_num(pts[0][1], 2)}"]
    for i in range(4):
        nx, ny = pts[(i + 1) % 4]
        cx, cy = ctrls[i]
        parts.append(f"Q {fmt_num(cx, 2)} {fmt_num(cy, 2)} {fmt_num(nx, 2)} {fmt_num(ny, 2)}")
    parts.append("Z")
    return " ".join(parts)


@dataclass
class ParticleEmitter:
    """Declarative stateless vector particle emitter configuration."""

    id: str
    kind: str = "confetti_burst"
    origin: tuple[float, float] = (270.0, 480.0)
    start_t: float = 0.0
    duration: float = 1.4
    count: int = 24
    colors: list[str] = field(default_factory=lambda: ["#38bdf8", "#f472b6", "#facc15", "#34d399", "#a78bfa"])
    spread_deg: float = 360.0
    direction_deg: float = -90.0
    speed: float = 320.0
    gravity: float = 480.0
    size: float = 12.0
    radius: float = 180.0
    seed: int = 42
    depth: float = 1.0
    hold_fps: float | None = None

    def __post_init__(self) -> None:
        if self.kind not in VALID_EMITTER_KINDS:
            raise ValueError(f"Unsupported emitter kind {self.kind!r}; expected one of {sorted(VALID_EMITTER_KINDS)}")

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "kind": self.kind,
            "origin": [float(self.origin[0]), float(self.origin[1])],
            "start_t": float(self.start_t),
            "duration": float(self.duration),
            "count": int(self.count),
            "colors": list(self.colors),
            "spread_deg": float(self.spread_deg),
            "direction_deg": float(self.direction_deg),
            "speed": float(self.speed),
            "gravity": float(self.gravity),
            "size": float(self.size),
            "radius": float(self.radius),
            "seed": int(self.seed),
            "depth": float(self.depth),
            "hold_fps": self.hold_fps,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ParticleEmitter:
        orig = data.get("origin", [270.0, 480.0])
        return cls(
            id=str(data["id"]),
            kind=str(data.get("kind", "confetti_burst")),
            origin=(float(orig[0]), float(orig[1])),
            start_t=float(data.get("start_t", 0.0)),
            duration=float(data.get("duration", 1.4)),
            count=int(data.get("count", 24)),
            colors=list(data.get("colors", ["#38bdf8", "#f472b6", "#facc15", "#34d399", "#a78bfa"])),
            spread_deg=float(data.get("spread_deg", 360.0)),
            direction_deg=float(data.get("direction_deg", -90.0)),
            speed=float(data.get("speed", 320.0)),
            gravity=float(data.get("gravity", 480.0)),
            size=float(data.get("size", 12.0)),
            radius=float(data.get("radius", 180.0)),
            seed=int(data.get("seed", 42)),
            depth=float(data.get("depth", 1.0)),
            hold_fps=float(data["hold_fps"]) if data.get("hold_fps") is not None else None,
        )


def build_emitter_group(emitter: ParticleEmitter, t: float) -> GroupNode | None:
    """Evaluate a stateless ParticleEmitter at composition time `t` and return a vector GroupNode."""
    eval_t = float(t)
    if emitter.hold_fps and emitter.hold_fps > 0:
        eval_t = math.floor(max(0.0, eval_t) * emitter.hold_fps + 1e-9) / emitter.hold_fps

    dt = eval_t - emitter.start_t
    if dt < 0.0 or dt > emitter.duration:
        return None
    u = max(0.0, min(1.0, dt / max(1e-6, emitter.duration)))
    ox, oy = float(emitter.origin[0]), float(emitter.origin[1])
    palette = emitter.colors or ["#38bdf8"]
    children: list[Any] = []

    if emitter.kind == "confetti_burst":
        for i in range(max(1, emitter.count)):
            h1 = hash_unit(i, 1, emitter.seed)
            h2 = hash_unit(i, 2, emitter.seed)
            h3 = hash_unit(i, 3, emitter.seed)
            h4 = hash_unit(i, 4, emitter.seed)
            ang = math.radians(emitter.direction_deg + (h1 - 0.5) * emitter.spread_deg)
            spd = emitter.speed * (0.45 + 0.85 * h2)
            # Exponential air drag + gravity
            drag_t = (1.0 - math.exp(-dt * 2.2)) / 2.2
            px = ox + math.cos(ang) * spd * drag_t
            py = oy + math.sin(ang) * spd * drag_t + 0.5 * emitter.gravity * dt * dt
            rot = (h3 * 360.0) + (h4 - 0.5) * 720.0 * dt
            opacity = max(0.0, min(1.0, (1.0 - u) * 1.45))
            sz = emitter.size * (0.7 + 0.6 * h3)
            col = palette[i % len(palette)]
            tr = Transform2D.translate(px, py).compose(Transform2D.rotate(rot))
            if i % 3 == 0:
                children.append(
                    CircleNode(
                        id=f"{emitter.id}_p{i}",
                        cx=0.0,
                        cy=0.0,
                        r=round(sz * 0.42, 2),
                        style=Style(fill=col, opacity=round(opacity, 3)),
                        transform=tr,
                    )
                )
            else:
                w = sz * 1.15
                h = sz * 0.55
                children.append(
                    RectNode(
                        id=f"{emitter.id}_p{i}",
                        x=round(-w * 0.5, 2),
                        y=round(-h * 0.5, 2),
                        width=round(w, 2),
                        height=round(h, 2),
                        rx=round(h * 0.45, 2),
                        ry=round(h * 0.45, 2),
                        style=Style(fill=col, opacity=round(opacity, 3)),
                        transform=tr,
                    )
                )

    elif emitter.kind == "sparkle_twinkle":
        for i in range(max(1, emitter.count)):
            h1 = hash_unit(i, 11, emitter.seed)
            h2 = hash_unit(i, 12, emitter.seed)
            h3 = hash_unit(i, 13, emitter.seed)
            # Staggered sub-life inside emitter window
            phase_start = h1 * 0.45
            local_u = (u - phase_start) / max(0.2, 1.0 - phase_start)
            if local_u <= 0.0 or local_u >= 1.0:
                continue
            ang = h2 * math.tau
            dist = emitter.radius * (0.25 + 0.75 * h3)
            px = ox + math.cos(ang) * dist
            py = oy + math.sin(ang) * dist
            scale = math.sin(local_u * math.pi)
            rot = local_u * 65.0 + h1 * 45.0
            col = palette[i % len(palette)]
            r = emitter.size * (0.65 + 0.65 * h2) * max(0.05, scale)
            children.append(
                PathNode(
                    id=f"{emitter.id}_sp{i}",
                    d=_sparkle_4pt_d(r),
                    style=Style(fill=col, opacity=round(scale, 3)),
                    transform=Transform2D.translate(px, py).compose(Transform2D.rotate(rot)),
                )
            )

    elif emitter.kind == "pop_burst":
        n = max(4, emitter.count)
        ease_u = 1.0 - (1.0 - u) ** 3
        for i in range(n):
            ang = (i / n) * math.tau + math.radians(emitter.direction_deg)
            r0 = emitter.radius * (0.22 + 0.55 * ease_u)
            r1 = emitter.radius * (0.28 + 0.78 * ease_u)
            length = max(2.0, (r1 - r0) * (1.0 - u * 0.75))
            cx = ox + math.cos(ang) * (r0 + length * 0.5)
            cy = oy + math.sin(ang) * (r0 + length * 0.5)
            thick = max(2.0, emitter.size * 0.38 * (1.0 - u * 0.5))
            col = palette[i % len(palette)]
            tr = Transform2D.translate(cx, cy).compose(Transform2D.rotate(math.degrees(ang)))
            children.append(
                RectNode(
                    id=f"{emitter.id}_pb{i}",
                    x=round(-length * 0.5, 2),
                    y=round(-thick * 0.5, 2),
                    width=round(length, 2),
                    height=round(thick, 2),
                    rx=round(thick * 0.5, 2),
                    ry=round(thick * 0.5, 2),
                    style=Style(fill=col, opacity=round(max(0.0, 1.0 - u), 3)),
                    transform=tr,
                )
            )

    elif emitter.kind == "shockwave_ring":
        rings = max(1, min(4, emitter.count))
        for i in range(rings):
            delay = i * 0.14
            lu = (u - delay) / max(0.15, 1.0 - delay)
            if lu <= 0.0 or lu >= 1.0:
                continue
            eu = 1.0 - (1.0 - lu) ** 3
            r = max(2.0, emitter.radius * (0.12 + 0.88 * eu))
            sw = max(1.0, emitter.size * (1.0 - lu) * 0.9)
            col = palette[i % len(palette)]
            children.append(
                CircleNode(
                    id=f"{emitter.id}_sw{i}",
                    cx=round(ox, 2),
                    cy=round(oy, 2),
                    r=round(r, 2),
                    style=Style(fill="none", stroke=col, stroke_width=round(sw, 2), opacity=round(max(0.0, 1.0 - lu), 3)),
                )
            )

    elif emitter.kind == "speed_lines":
        n = max(6, emitter.count)
        step = int(math.floor(dt * (emitter.hold_fps or 12.0)))
        for i in range(n):
            h1 = hash_unit(i, step + 21, emitter.seed)
            h2 = hash_unit(i, step + 22, emitter.seed)
            ang = (i / n) * math.tau + (h1 - 0.5) * 0.18
            inner = emitter.radius * (0.55 + 0.25 * h2)
            outer = emitter.radius * (1.05 + 0.35 * h1)
            length = outer - inner
            cx = ox + math.cos(ang) * (inner + length * 0.5)
            cy = oy + math.sin(ang) * (inner + length * 0.5)
            thick = max(2.0, emitter.size * (0.25 + 0.35 * h2))
            col = palette[i % len(palette)]
            tr = Transform2D.translate(cx, cy).compose(Transform2D.rotate(math.degrees(ang)))
            children.append(
                RectNode(
                    id=f"{emitter.id}_sl{i}",
                    x=round(-length * 0.5, 2),
                    y=round(-thick * 0.5, 2),
                    width=round(length, 2),
                    height=round(thick, 2),
                    rx=round(thick * 0.5, 2),
                    ry=round(thick * 0.5, 2),
                    style=Style(fill=col, opacity=round(0.45 + 0.45 * math.sin(u * math.pi), 3)),
                    transform=tr,
                )
            )

    elif emitter.kind == "floating_bokeh":
        for i in range(max(1, emitter.count)):
            h1 = hash_unit(i, 31, emitter.seed)
            h2 = hash_unit(i, 32, emitter.seed)
            h3 = hash_unit(i, 33, emitter.seed)
            px = ox + (h1 - 0.5) * emitter.radius * 2.0 + math.sin(dt * (0.8 + h3) + h2 * math.tau) * 18.0
            py = oy + (h2 - 0.5) * emitter.radius * 2.0 - dt * (14.0 + 22.0 * h3)
            r = emitter.size * (0.5 + 1.1 * h3)
            col = palette[i % len(palette)]
            op = (0.18 + 0.25 * h1) * math.sin(min(1.0, u * 4.0) * math.pi * 0.5)
            children.append(
                CircleNode(
                    id=f"{emitter.id}_bk{i}",
                    cx=round(px, 2),
                    cy=round(py, 2),
                    r=round(r, 2),
                    style=Style(fill=col, opacity=round(max(0.0, min(1.0, op)), 3)),
                )
            )

    if not children:
        return None
    return GroupNode(
        id=f"__emitter_{emitter.id}__",
        children=children,
        metadata={"depth": emitter.depth, "emitter_kind": emitter.kind},
        tags=["particle_emitter", emitter.kind],
    )
