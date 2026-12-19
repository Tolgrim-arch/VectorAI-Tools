"""Cinematic 2D motion dynamics: springs, anticipation/overshoot, arcs, smears, dust puffs & secondary motion.

All evaluators are pure, deterministic functions of composition time `t` (seconds),
making them 100% compatible with HyperFrames direct frame-seeking and sequential playback.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from typing import Any

from vectorai.model.geometry import fmt_num


def step_hold_time(t: float, *, hold_fps: float = 12.0) -> float:
    """Quantize continuous time `t` to animate 'on twos' (12fps) or 'on threes' (8fps) inside 30/60fps video."""
    hz = max(1.0, float(hold_fps))
    return math.floor(max(0.0, float(t)) * hz + 1e-9) / hz


def spring_eval(
    t: float,
    *,
    stiffness: float = 180.0,
    damping: float = 14.0,
    mass: float = 1.0,
) -> float:
    """Analytical damped harmonic oscillator going from 0.0 -> 1.0 with natural overshoot and settle."""
    time = max(0.0, float(t))
    if time == 0.0:
        return 0.0
    m = max(0.01, float(mass))
    k = max(0.1, float(stiffness))
    c = max(0.0, float(damping))
    omega0 = math.sqrt(k / m)
    zeta = c / (2.0 * math.sqrt(k * m))

    if zeta < 1.0:
        # Underdamped (bouncy overshoot)
        omega_d = omega0 * math.sqrt(1.0 - zeta * zeta)
        env = math.exp(-zeta * omega0 * time)
        return 1.0 - env * (math.cos(omega_d * time) + (zeta * omega0 / omega_d) * math.sin(omega_d * time))
    if abs(zeta - 1.0) < 1e-4:
        # Critically damped
        env = math.exp(-omega0 * time)
        return 1.0 - env * (1.0 + omega0 * time)
    # Overdamped
    sq = math.sqrt(zeta * zeta - 1.0)
    r1 = -omega0 * (zeta - sq)
    r2 = -omega0 * (zeta + sq)
    c2 = r1 / (r1 - r2)
    c1 = 1.0 - c2
    return 1.0 - (c1 * math.exp(r1 * time) + c2 * math.exp(r2 * time))


def anticipation_overshoot_ease(
    u: float,
    *,
    anticipation: float = 0.14,
    overshoot: float = 0.12,
) -> float:
    """Disney-style ease in [0, 1] -> dips negative (anticipation), crosses 1.0 (overshoot), settles at 1.0."""
    x = max(0.0, min(1.0, float(u)))
    if x == 0.0:
        return 0.0
    if x == 1.0:
        return 1.0
    if x < 0.22:
        # Anticipation dip
        p = x / 0.22
        return -float(anticipation) * math.sin(p * math.pi)
    if x < 0.78:
        # Fast expressive snap with overshoot
        p = (x - 0.22) / 0.56
        s = 0.5 - 0.5 * math.cos(p * math.pi)
        return s * (1.0 + float(overshoot))
    # Gentle settle from (1 + overshoot) back to 1.0
    p = (x - 0.78) / 0.22
    return 1.0 + float(overshoot) * math.cos(p * math.pi * 0.5)


def motion_arc_point(
    start: tuple[float, float] | list[float],
    end: tuple[float, float] | list[float],
    u: float,
    *,
    arc_height: float = -35.0,
) -> tuple[float, float]:
    """Interpolate from start to end along a natural parabolic 2D arc (never robotic straight lines)."""
    t = max(0.0, min(1.0, float(u)))
    x0, y0 = float(start[0]), float(start[1])
    x1, y1 = float(end[0]), float(end[1])
    mx = (x0 + x1) * 0.5
    my = (y0 + y1) * 0.5 + float(arc_height)
    # Quadratic Bezier evaluation
    inv = 1.0 - t
    x = inv * inv * x0 + 2.0 * inv * t * mx + t * t * x1
    y = inv * inv * y0 + 2.0 * inv * t * my + t * t * y1
    return (round(x, 3), round(y, 3))


def secondary_follow_through(
    primary_fn: Callable[[float], float],
    t: float,
    *,
    lag: float = 0.08,
    damping: float = 0.85,
) -> float:
    """Evaluate a secondary element (hair, ears, scarf, accessory) trailing behind a primary animation curve."""
    delayed_t = max(0.0, float(t) - max(0.0, float(lag)))
    return float(primary_fn(delayed_t)) * float(damping)


def deterministic_blink(
    t: float,
    *,
    interval: float = 2.8,
    duration: float = 0.14,
    double_blink_every: int = 3,
    rest_lid: float = 0.0,
) -> float:
    """Return eyelid closure in [rest_lid, 1.0] with natural single and occasional double blinks."""
    time = max(0.0, float(t))
    iv = max(0.5, float(interval))
    dur = max(0.04, float(duration))
    cycle_idx = int(time // iv)
    local_t = time - cycle_idx * iv

    # Primary blink near end of interval
    b1_start = iv - dur * 2.2
    if b1_start <= local_t <= b1_start + dur:
        p = (local_t - b1_start) / dur
        return max(rest_lid, rest_lid + (1.0 - rest_lid) * math.sin(p * math.pi))

    # Occasional double blink for organic life
    if double_blink_every > 0 and (cycle_idx % double_blink_every == double_blink_every - 1):
        b2_start = b1_start + dur * 1.35
        if b2_start <= local_t <= b2_start + dur:
            p = (local_t - b2_start) / dur
            return max(rest_lid, rest_lid + (1.0 - rest_lid) * math.sin(p * math.pi))

    return float(rest_lid)


def idle_breathe(t: float, *, rate_hz: float = 0.35, amplitude: float = 0.025) -> dict[str, float]:
    """Subtle organic breathing scale (sx, sy) and vertical chest lift for living holds."""
    wave = math.sin(max(0.0, float(t)) * math.tau * float(rate_hz))
    sy = 1.0 + wave * float(amplitude)
    sx = 1.0 / sy
    return {"sx": round(sx, 4), "sy": round(sy, 4), "lift_y": round(-wave * amplitude * 40.0, 3)}


def build_smear_arc_d(
    pivot: tuple[float, float] | list[float],
    radius: float,
    start_deg: float,
    end_deg: float,
    *,
    thickness: float = 18.0,
    precision: int = 2,
) -> str:
    """Build a tapered 2D animation smear-frame crescent arc between two fast limb/head poses."""
    px, py = float(pivot[0]), float(pivot[1])
    r_out = max(4.0, float(radius) + float(thickness) * 0.5)
    r_in = max(2.0, float(radius) - float(thickness) * 0.5)
    a0 = math.radians(float(start_deg))
    a1 = math.radians(float(end_deg))
    am = (a0 + a1) * 0.5

    s_x, s_y = px + math.cos(a0) * float(radius), py + math.sin(a0) * float(radius)
    e_x, e_y = px + math.cos(a1) * float(radius), py + math.sin(a1) * float(radius)
    mo_x, mo_y = px + math.cos(am) * r_out, py + math.sin(am) * r_out
    mi_x, mi_y = px + math.cos(am) * r_in, py + math.sin(am) * r_in

    return (
        f"M {fmt_num(s_x, precision)} {fmt_num(s_y, precision)} "
        f"Q {fmt_num(mo_x, precision)} {fmt_num(mo_y, precision)} {fmt_num(e_x, precision)} {fmt_num(e_y, precision)} "
        f"Q {fmt_num(mi_x, precision)} {fmt_num(mi_y, precision)} {fmt_num(s_x, precision)} {fmt_num(s_y, precision)} Z"
    )


def build_impact_dust_ops(
    prefix_id: str,
    origin: tuple[float, float] | list[float],
    progress: float,
    *,
    puff_count: int = 4,
    spread: float = 28.0,
    color: str = "#e2d5be",
) -> list[dict[str, Any]]:
    """Generate recipe ops for expanding & fading cartoon dust puffs on footstep or landing impact."""
    u = max(0.0, min(1.0, float(progress)))
    if u <= 0.0 or u >= 1.0:
        return []
    ox, oy = float(origin[0]), float(origin[1])
    opacity = round((1.0 - u) * 0.75, 3)
    ops: list[dict[str, Any]] = []
    n = max(2, int(puff_count))
    for i in range(n):
        side = -1.0 if i % 2 == 0 else 1.0
        tier = (i // 2 + 1) / max(1, (n + 1) // 2)
        cx = ox + side * spread * u * tier
        cy = oy - (8.0 + 10.0 * tier) * math.sin(u * math.pi * 0.7)
        r = max(1.5, (5.5 + 3.5 * tier) * math.sin(u * math.pi * 0.85))
        ops.append(
            {
                "op": "circle",
                "id": f"{prefix_id}_puff_{i}",
                "cx": round(cx, 2),
                "cy": round(cy, 2),
                "r": round(r, 2),
                "fill": color,
                "opacity": opacity,
            }
        )
    return ops
