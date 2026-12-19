"""Rigging, bones, 2-bone IK, silicone-rod flexible limbs, tails, and natural walk-cycle solvers.

Designed for deterministic, animation-ready vector characters in VectorAI-Tools & HyperFrames:
- Hierarchical Bone & SkeletonRig (Forward Kinematics)
- Analytical 2-bone Inverse Kinematics with circular knee/elbow rounding
- Silicone-rod / rubber-hose flexible limbs with arc-length preservation & end-tangent alignment
- Pointing arm + index-finger rig for explaining text/diagrams (e.g., chalkboard pointing)
- Multi-segment flexible tails / ribbons with travelling follow-through waves
- Natural walk-cycle evaluator (flat stance contact, parabolic swing lift, circular knee bend, pelvis bob)
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any

from vectorai.model.geometry import Point2D, fmt_num
from vectorai.model.nodes import CircleNode, GroupNode, PathNode
from vectorai.model.style import Style


@dataclass
class Bone:
    """A single skeletal bone in a hierarchical 2D rig."""

    id: str
    length: float
    angle_deg: float = 0.0
    parent_id: str | None = None
    origin: tuple[float, float] = (0.0, 0.0)


@dataclass
class SkeletonRig:
    """Hierarchical 2D bone rig with deterministic Forward Kinematics."""

    bones: list[Bone] = field(default_factory=list)

    def solve_fk(self) -> dict[str, dict[str, Any]]:
        """Solve world start, end, and world_angle_deg for every bone in hierarchy order."""
        by_id = {b.id: b for b in self.bones}
        solved: dict[str, dict[str, Any]] = {}

        def _resolve(bid: str) -> dict[str, Any]:
            if bid in solved:
                return solved[bid]
            b = by_id[bid]
            if b.parent_id and b.parent_id in by_id:
                parent = _resolve(b.parent_id)
                sx, sy = parent["end"]
                w_ang = parent["world_angle_deg"] + b.angle_deg
            else:
                sx, sy = float(b.origin[0]), float(b.origin[1])
                w_ang = b.angle_deg
            rad = math.radians(w_ang)
            ex = sx + math.cos(rad) * b.length
            ey = sy + math.sin(rad) * b.length
            res = {
                "id": b.id,
                "start": (round(sx, 3), round(sy, 3)),
                "end": (round(ex, 3), round(ey, 3)),
                "world_angle_deg": round(w_ang, 3),
                "length": b.length,
            }
            solved[bid] = res
            return res

        for b in self.bones:
            _resolve(b.id)
        return solved


def solve_two_bone_ik(
    root: tuple[float, float] | list[float],
    target: tuple[float, float] | list[float],
    len1: float,
    len2: float,
    *,
    bend_dir: int = 1,
) -> dict[str, Any]:
    """Analytical 2-bone Inverse Kinematics returning root, joint (knee/elbow), effector, and angles."""
    rx, ry = float(root[0]), float(root[1])
    tx, ty = float(target[0]), float(target[1])
    l1 = max(1.0, float(len1))
    l2 = max(1.0, float(len2))

    dx, dy = tx - rx, ty - ry
    dist = math.hypot(dx, dy)
    max_reach = (l1 + l2) * 0.999
    min_reach = abs(l1 - l2) + 0.001

    base_ang = math.atan2(dy, dx) if dist > 1e-6 else 0.0
    clamped_dist = max(min_reach, min(max_reach, dist))

    # Law of cosines for angle at root
    cos_a = (l1 * l1 + clamped_dist * clamped_dist - l2 * l2) / (2.0 * l1 * clamped_dist)
    cos_a = max(-1.0, min(1.0, cos_a))
    ang_a = math.acos(cos_a)

    side = 1.0 if bend_dir >= 0 else -1.0
    upper_ang = base_ang + side * ang_a
    jx = rx + math.cos(upper_ang) * l1
    jy = ry + math.sin(upper_ang) * l1

    ex = rx + math.cos(base_ang) * clamped_dist
    ey = ry + math.sin(base_ang) * clamped_dist
    lower_ang = math.atan2(ey - jy, ex - jx)

    return {
        "root": (round(rx, 3), round(ry, 3)),
        "joint": (round(jx, 3), round(jy, 3)),
        "effector": (round(ex, 3), round(ey, 3)),
        "upper_angle_deg": round(math.degrees(upper_ang), 3),
        "lower_angle_deg": round(math.degrees(lower_ang), 3),
        "clamped": dist > max_reach or dist < min_reach,
    }


def silicone_limb_d(
    root: tuple[float, float] | list[float],
    target: tuple[float, float] | list[float],
    *,
    rest_length: float | None = None,
    bend_dir: int = 1,
    roundness: float = 0.85,
    precision: int = 2,
) -> tuple[str, dict[str, Any]]:
    """Build a smooth silicone-rod / circular-bend cubic Bezier centerline preserving limb length.

    Returns (svg_path_d, kinematics_info) including end_tangent_deg so hands/feet align naturally.
    """
    rx, ry = float(root[0]), float(root[1])
    tx, ty = float(target[0]), float(target[1])
    dx, dy = tx - rx, ty - ry
    chord = math.hypot(dx, dy)
    eff_rest = max(chord, float(rest_length)) if rest_length is not None else max(10.0, chord * 1.12)

    # Solve 2-bone IK with equal halves to locate the natural circular bend apex
    half = eff_rest * 0.5
    ik = solve_two_bone_ik((rx, ry), (tx, ty), half, half, bend_dir=bend_dir)
    jx, jy = ik["joint"]
    ex, ey = ik["effector"]

    # Control points pull toward the circular IK joint according to roundness
    r = max(0.15, min(1.0, float(roundness)))
    # For a smooth circular silicone-rod arc, control points sit ~2/3 of the way toward the joint
    w = 0.35 + 0.45 * r
    c1x = rx + (jx - rx) * w
    c1y = ry + (jy - ry) * w
    c2x = ex + (jx - ex) * w
    c2y = ey + (jy - ey) * w

    d = (
        f"M {fmt_num(rx, precision)} {fmt_num(ry, precision)} "
        f"C {fmt_num(c1x, precision)} {fmt_num(c1y, precision)} "
        f"{fmt_num(c2x, precision)} {fmt_num(c2y, precision)} "
        f"{fmt_num(ex, precision)} {fmt_num(ey, precision)}"
    )
    end_tan = math.degrees(math.atan2(ey - c2y, ex - c2x))
    return (
        d,
        {
            "root": (round(rx, 3), round(ry, 3)),
            "joint": (round(jx, 3), round(jy, 3)),
            "effector": (round(ex, 3), round(ey, 3)),
            "end_tangent_deg": round(end_tan, 3),
            "rest_length": round(eff_rest, 3),
        },
    )


def build_silicone_limb(
    limb_id: str,
    root: tuple[float, float] | list[float],
    target: tuple[float, float] | list[float],
    *,
    rest_length: float | None = None,
    bend_dir: int = 1,
    roundness: float = 0.85,
    thickness: float = 14.0,
    stroke: str = "#1e293b",
    precision: int = 2,
) -> GroupNode:
    """Create a silicone-rod flexible limb GroupNode with round caps and IK metadata."""
    d, info = silicone_limb_d(
        root,
        target,
        rest_length=rest_length,
        bend_dir=bend_dir,
        roundness=roundness,
        precision=precision,
    )
    path_node = PathNode(
        id=f"{limb_id}_curve",
        d=d,
        style=Style(
            fill="none",
            stroke=stroke,
            stroke_width=max(1.0, float(thickness)),
            stroke_linecap="round",
            stroke_linejoin="round",
        ),
        tags=["silicone_limb"],
    )
    rx, ry = info["root"]
    return GroupNode(
        id=limb_id,
        children=[path_node],
        tags=["limb", "silicone_limb"],
        metadata={
            "pivot": [rx, ry],
            "transform_origin": f"{fmt_num(rx, 2)}px {fmt_num(ry, 2)}px",
            "joint": list(info["joint"]),
            "effector": list(info["effector"]),
            "end_tangent_deg": info["end_tangent_deg"],
        },
    )


def build_pointing_arm(
    arm_id: str,
    shoulder: tuple[float, float] | list[float],
    target: tuple[float, float] | list[float],
    *,
    arm_length: float | None = None,
    bend_dir: int = 1,
    thickness: float = 12.0,
    sleeve_color: str = "#3b82f6",
    hand_color: str = "#ffd0c2",
    hand_size: float = 10.0,
    precision: int = 2,
) -> GroupNode:
    """Build a flexible silicone-rod arm with a stylized hand & extended index finger pointing at target."""
    sx, sy = float(shoulder[0]), float(shoulder[1])
    tx, ty = float(target[0]), float(target[1])
    # Pull wrist back slightly from target so the index finger tip reaches target cleanly
    dx, dy = tx - sx, ty - sy
    dist = math.hypot(dx, dy) or 1.0
    finger_len = hand_size * 1.9
    wrist_x = tx - (dx / dist) * finger_len
    wrist_y = ty - (dy / dist) * finger_len

    d, info = silicone_limb_d(
        (sx, sy),
        (wrist_x, wrist_y),
        rest_length=arm_length,
        bend_dir=bend_dir,
        roundness=0.9,
        precision=precision,
    )
    wx, wy = info["effector"]
    # Point hand & index finger directly toward target
    ang = math.atan2(ty - wy, tx - wx)
    cos_a, sin_a = math.cos(ang), math.sin(ang)

    def _pt(lx: float, ly: float) -> tuple[float, float]:
        return (wx + lx * cos_a - ly * sin_a, wy + lx * sin_a + ly * cos_a)

    palm_cx, palm_cy = _pt(hand_size * 0.35, 0.0)
    f_start = _pt(hand_size * 0.5, -hand_size * 0.25)
    f_tip = _pt(finger_len, -hand_size * 0.25)
    finger_d = (
        f"M {fmt_num(f_start[0], precision)} {fmt_num(f_start[1], precision)} "
        f"L {fmt_num(f_tip[0], precision)} {fmt_num(f_tip[1], precision)}"
    )

    arm_curve = PathNode(
        id=f"{arm_id}_arm",
        d=d,
        style=Style(
            fill="none",
            stroke=sleeve_color,
            stroke_width=max(2.0, float(thickness)),
            stroke_linecap="round",
        ),
    )
    palm = CircleNode(
        id=f"{arm_id}_palm",
        cx=palm_cx,
        cy=palm_cy,
        r=hand_size * 0.72,
        style=Style(fill=hand_color, stroke="none"),
    )
    index_finger = PathNode(
        id=f"{arm_id}_index_finger",
        d=finger_d,
        style=Style(
            fill="none",
            stroke=hand_color,
            stroke_width=max(2.5, hand_size * 0.42),
            stroke_linecap="round",
        ),
    )
    return GroupNode(
        id=arm_id,
        children=[arm_curve, palm, index_finger],
        tags=["limb", "pointing_arm", "silicone_limb"],
        metadata={
            "pivot": [round(sx, 3), round(sy, 3)],
            "transform_origin": f"{fmt_num(sx, 2)}px {fmt_num(sy, 2)}px",
            "target": [round(tx, 3), round(ty, 3)],
            "wrist": [round(wx, 3), round(wy, 3)],
        },
    )


def flexible_tail_d(
    base: tuple[float, float] | list[float],
    *,
    length: float = 80.0,
    segments: int = 8,
    base_angle_deg: float = 180.0,
    time_sec: float = 0.0,
    frequency: float = 1.5,
    amplitude_deg: float = 28.0,
    phase_lag: float = 0.65,
    precision: int = 2,
) -> str:
    """Build a C1-smooth flexible tail/ribbon centerline with deterministic travelling follow-through wave."""
    bx, by = float(base[0]), float(base[1])
    n = max(3, int(segments))
    seg_len = max(1.0, float(length)) / n
    pts: list[Point2D] = [Point2D(bx, by)]
    cx, cy = bx, by
    for i in range(1, n + 1):
        u = i / n
        wave = math.sin(time_sec * math.tau * frequency - u * math.tau * phase_lag)
        # Amplitude grows naturally from root to tip (whip/follow-through)
        ang = math.radians(base_angle_deg + wave * amplitude_deg * (0.25 + 0.75 * u))
        cx += math.cos(ang) * seg_len
        cy += math.sin(ang) * seg_len
        pts.append(Point2D(cx, cy))

    # Convert points to smooth cubic Bezier
    parts = [f"M {fmt_num(pts[0].x, precision)} {fmt_num(pts[0].y, precision)}"]
    for i in range(len(pts) - 1):
        p0 = pts[max(0, i - 1)]
        p1 = pts[i]
        p2 = pts[i + 1]
        p3 = pts[min(len(pts) - 1, i + 2)]
        c1x = p1.x + (p2.x - p0.x) / 6.0
        c1y = p1.y + (p2.y - p0.y) / 6.0
        c2x = p2.x - (p3.x - p1.x) / 6.0
        c2y = p2.y - (p3.y - p1.y) / 6.0
        parts.append(
            f"C {fmt_num(c1x, precision)} {fmt_num(c1y, precision)} "
            f"{fmt_num(c2x, precision)} {fmt_num(c2y, precision)} "
            f"{fmt_num(p2.x, precision)} {fmt_num(p2.y, precision)}"
        )
    return " ".join(parts)


def build_flexible_tail(
    tail_id: str,
    base: tuple[float, float] | list[float],
    *,
    length: float = 80.0,
    segments: int = 8,
    base_angle_deg: float = 180.0,
    time_sec: float = 0.0,
    frequency: float = 1.5,
    amplitude_deg: float = 28.0,
    phase_lag: float = 0.65,
    thickness: float = 10.0,
    stroke: str = "#1e293b",
    precision: int = 2,
) -> PathNode:
    """Create a flexible animated tail/ribbon PathNode with base pivot metadata."""
    d = flexible_tail_d(
        base,
        length=length,
        segments=segments,
        base_angle_deg=base_angle_deg,
        time_sec=time_sec,
        frequency=frequency,
        amplitude_deg=amplitude_deg,
        phase_lag=phase_lag,
        precision=precision,
    )
    bx, by = float(base[0]), float(base[1])
    return PathNode(
        id=tail_id,
        d=d,
        style=Style(
            fill="none",
            stroke=stroke,
            stroke_width=max(1.0, float(thickness)),
            stroke_linecap="round",
            stroke_linejoin="round",
        ),
        tags=["tail", "flexible_limb"],
        metadata={
            "pivot": [round(bx, 3), round(by, 3)],
            "transform_origin": f"{fmt_num(bx, 2)}px {fmt_num(by, 2)}px",
        },
    )


def build_aligned_foot_d(
    ankle: tuple[float, float] | list[float],
    *,
    foot_angle_deg: float = 0.0,
    limb_thickness: float = 20.0,
    direction: int = 1,
    precision: int = 2,
) -> str:
    """Build a slightly-rounded geometric foot scaled to limb_thickness so round leg caps never swallow the foot."""
    from vectorai.geometry.soft_corners import rounded_polygon_d

    ax, ay = float(ankle[0]), float(ankle[1])
    d_sign = 1.0 if direction >= 0 else -1.0
    t = max(6.0, float(limb_thickness))
    half_t = t * 0.5
    rad = math.radians(float(foot_angle_deg))
    ca, sa = math.cos(rad), math.sin(rad)

    def _p(lx: float, ly: float) -> list[float]:
        sx = lx * d_sign
        return [ax + sx * ca - ly * sa, ay + sx * sa + ly * ca]

    # Sole sits at +half_t (flush with ground_y when ankle is lifted by half_t), toe extends cleanly to +1.15 * t
    pts = [
        _p(-half_t, -half_t * 0.25),
        _p(half_t * 0.85, -half_t * 0.35),
        _p(t * 1.15, half_t * 0.45),
        _p(t * 1.08, half_t),
        _p(-half_t * 0.9, half_t),
    ]
    return rounded_polygon_d(pts, radius=max(2.0, t * 0.16), closed=True, precision=precision)


def evaluate_walk_cycle(
    phase: float,
    *,
    hip_x: float = 160.0,
    hip_y: float = 175.0,
    ground_y: float = 250.0,
    stride_length: float = 64.0,
    step_height: float = 24.0,
    leg_length: float | None = None,
    limb_thickness: float = 0.0,
    direction: int = 1,
    hip_offset_x: float = 10.0,
) -> dict[str, Any]:
    """Evaluate a natural 2-legged walk cycle at normalized phase in [0, 1).

    When limb_thickness > 0, the ankle target is automatically elevated by limb_thickness / 2
    above ground_y so round stroke caps and attached feet sit flush on ground_y without clipping
    or swallowing the foot.
    """
    p = float(phase) % 1.0
    d_sign = 1.0 if direction >= 0 else -1.0
    bob_y = -math.sin(p * math.tau * 2.0 - math.pi * 0.5) * (step_height * 0.22)
    body_tilt = math.sin(p * math.tau) * 3.5 + d_sign * 2.5

    cur_hip_y = hip_y + bob_y
    ankle_ground_y = ground_y - max(0.0, float(limb_thickness)) * 0.5
    vert_span = max(20.0, ankle_ground_y - hip_y)
    eff_leg = float(leg_length) if leg_length is not None else math.hypot(vert_span, stride_length * 0.42)

    def _eval_leg(leg_phase: float, hx: float) -> dict[str, Any]:
        lp = leg_phase % 1.0
        half_s = stride_length * 0.5
        if lp < 0.5:
            u = lp / 0.5
            fx = hx + d_sign * (half_s - stride_length * u)
            fy = ankle_ground_y
            foot_angle = 0.0
            in_stance = True
        else:
            u = (lp - 0.5) / 0.5
            ease_u = 0.5 - 0.5 * math.cos(u * math.pi)
            fx = hx + d_sign * (-half_s + stride_length * ease_u)
            fy = ankle_ground_y - math.sin(u * math.pi) * step_height
            foot_angle = d_sign * math.sin(u * math.tau) * -14.0
            in_stance = False

        knee_dir = -1 if d_sign > 0 else 1
        curve_d, kin = silicone_limb_d(
            (hx, cur_hip_y),
            (fx, fy),
            rest_length=eff_leg,
            bend_dir=knee_dir,
            roundness=0.92,
        )
        ankle = kin["effector"]
        res: dict[str, Any] = {
            "hip": (round(hx, 3), round(cur_hip_y, 3)),
            "knee": kin["joint"],
            "ankle": ankle,
            "foot": ankle,
            "foot_angle_deg": round(foot_angle, 2),
            "in_stance": in_stance,
            "leg_d": curve_d,
        }
        if limb_thickness > 0.0:
            res["foot_d"] = build_aligned_foot_d(
                ankle,
                foot_angle_deg=foot_angle,
                limb_thickness=limb_thickness,
                direction=direction,
            )
        return res

    front_leg = _eval_leg(p, hip_x + hip_offset_x)
    back_leg = _eval_leg(p + 0.5, hip_x - hip_offset_x)

    return {
        "phase": round(p, 4),
        "pelvis_bob_y": round(bob_y, 3),
        "body_tilt_deg": round(body_tilt, 3),
        "ground_y": round(ground_y, 3),
        "front_leg": front_leg,
        "back_leg": back_leg,
    }
