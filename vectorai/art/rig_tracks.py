"""Declarative Behavioral Character & Mascot Rig Tracks for Timeline v2.

Connects VectorAI-Tools' rigging & motion dynamics solvers directly into `Timeline.behaviors`:
- `breathe`: organic volume-preserving chest/body breathing (`idle_breathe`)
- `blink`: deterministic natural single + occasional double blinks (`deterministic_blink`)
- `gaze`: smooth pupil tracking toward timed `(x, y)` offsets
- `viseme_script`: timed lip-sync switching across mouth shape node IDs
- `walk_cycle`: live `evaluate_walk_cycle` updating silicone legs, aligned feet, and pelvis bob
- `tail_wave`: travelling wave updating a flexible tail PathNode
"""

from __future__ import annotations

import math
from typing import Any

from vectorai.art.motion_dynamics import deterministic_blink, idle_breathe
from vectorai.art.rig_motion import (
    build_aligned_foot_d,
    evaluate_walk_cycle,
    flexible_tail_d,
    silicone_limb_d,
)
from vectorai.model.geometry import Transform2D
from vectorai.model.nodes import PathNode, VectorNode
from vectorai.model.scene import Scene


def _pivot_of(node: VectorNode) -> tuple[float, float]:
    pv = node.metadata.get("pivot")
    if isinstance(pv, list) and len(pv) == 2:
        return (float(pv[0]), float(pv[1]))
    bb = node.world_bbox()
    if bb is not None:
        return ((bb.min_x + bb.max_x) * 0.5, (bb.min_y + bb.max_y) * 0.5)
    return (0.0, 0.0)


def apply_behavior_tracks(scene: Scene, behaviors: list[dict[str, Any]], t: float) -> None:
    """Apply declarative character/mascot behaviors to `scene` in-place at composition time `t`."""
    for bh in behaviors:
        kind = str(bh.get("kind", "")).strip().lower()

        if kind == "breathe":
            node = scene.find_node(str(bh.get("target", "")))
            if node is None:
                continue
            br = idle_breathe(
                t,
                rate_hz=float(bh.get("rate_hz", 0.45)),
                amplitude=float(bh.get("amplitude", 0.028)),
            )
            px, py = _pivot_of(node)
            tr = (
                Transform2D.translate(px, py + br["lift_y"])
                .compose(Transform2D.scale(br["sx"], br["sy"]))
                .compose(Transform2D.translate(-px, -py))
            )
            node.transform = node.transform.compose(tr)

        elif kind == "blink":
            targets = bh.get("targets") or ([bh["target"]] if bh.get("target") else [])
            lid = deterministic_blink(
                t,
                interval=float(bh.get("interval", 2.6)),
                duration=float(bh.get("duration", 0.14)),
                double_blink_every=int(bh.get("double_blink_every", 3)),
            )
            sy = max(0.08, 1.0 - lid * 0.92)
            for tid in targets:
                node = scene.find_node(str(tid))
                if node is None:
                    continue
                px, py = _pivot_of(node)
                tr = (
                    Transform2D.translate(px, py)
                    .compose(Transform2D.scale(1.0, sy))
                    .compose(Transform2D.translate(-px, -py))
                )
                node.transform = node.transform.compose(tr)

        elif kind == "gaze":
            targets = bh.get("targets") or ([bh["target"]] if bh.get("target") else [])
            keys = sorted(bh.get("keyframes", []), key=lambda k: float(k.get("t", 0.0)))
            if not keys:
                continue
            gx, gy = float(keys[0].get("dx", 0.0)), float(keys[0].get("dy", 0.0))
            if t >= float(keys[-1].get("t", 0.0)):
                gx, gy = float(keys[-1].get("dx", 0.0)), float(keys[-1].get("dy", 0.0))
            else:
                for i in range(len(keys) - 1):
                    k0, k1 = keys[i], keys[i + 1]
                    t0, t1 = float(k0.get("t", 0.0)), float(k1.get("t", 0.0))
                    if t0 <= t <= t1:
                        u = (t - t0) / max(1e-6, t1 - t0)
                        eu = 0.5 - 0.5 * math.cos(u * math.pi)
                        gx = float(k0.get("dx", 0.0)) + (float(k1.get("dx", 0.0)) - float(k0.get("dx", 0.0))) * eu
                        gy = float(k0.get("dy", 0.0)) + (float(k1.get("dy", 0.0)) - float(k0.get("dy", 0.0))) * eu
                        break
            for tid in targets:
                node = scene.find_node(str(tid))
                if node is not None:
                    node.transform = node.transform.compose(Transform2D.translate(gx, gy))

        elif kind == "viseme_script":
            # Switches visibility among named mouth shape nodes: {"closed": "m_closed", "ah": "m_ah", ...}
            shapes: dict[str, str] = bh.get("shapes", {})
            script: list[dict[str, Any]] = sorted(bh.get("script", []), key=lambda s: float(s.get("t", 0.0)))
            active = str(bh.get("default", "closed"))
            for item in script:
                if t >= float(item.get("t", 0.0)):
                    active = str(item.get("viseme", active))
            for name, nid in shapes.items():
                node = scene.find_node(str(nid))
                if node is not None:
                    node.visible = name == active

        elif kind == "tail_wave":
            node = scene.find_node(str(bh.get("target", "")))
            if isinstance(node, PathNode):
                origin = bh.get("origin", [0.0, 0.0])
                node.d = flexible_tail_d(
                    (float(origin[0]), float(origin[1])),
                    length=float(bh.get("length", 70.0)),
                    base_angle_deg=float(bh.get("base_angle_deg", 160.0)),
                    phase=t * float(bh.get("speed", 1.2)),
                    wave_amp=float(bh.get("amplitude", 18.0)),
                    wave_cycles=float(bh.get("cycles", 1.2)),
                )

        elif kind == "walk_cycle":
            # Live silicone walk cycle updating left/right legs, aligned feet, and optional body bob
            phase = (t * float(bh.get("cycles_per_sec", 1.4))) % 1.0
            hip_l = bh.get("hip_left")
            hip_r = bh.get("hip_right")
            if isinstance(hip_l, list) and isinstance(hip_r, list):
                hip_x = (float(hip_l[0]) + float(hip_r[0])) * 0.5
                hip_y = (float(hip_l[1]) + float(hip_r[1])) * 0.5
                hip_off = abs(float(hip_r[0]) - float(hip_l[0])) * 0.5
            else:
                hip_x = float(bh.get("hip_x", 270.0))
                hip_y = float(bh.get("hip_y", 500.0))
                hip_off = float(bh.get("hip_offset_x", 14.0))
            limb_th = float(bh.get("limb_thickness", 16.0))
            direction = int(bh.get("facing", bh.get("direction", 1)))
            wc = evaluate_walk_cycle(
                phase,
                hip_x=hip_x,
                hip_y=hip_y,
                ground_y=float(bh.get("ground_y", 620.0)),
                stride_length=float(bh.get("stride_length", 56.0)),
                step_height=float(bh.get("step_height", 26.0)),
                limb_thickness=limb_th,
                direction=direction,
                hip_offset_x=hip_off,
            )
            for side, leg_key, foot_key in (
                ("left_leg", "leg_left_id", "foot_left_id"),
                ("right_leg", "leg_right_id", "foot_right_id"),
            ):
                leg_data = wc.get(side) or wc.get(side.replace("_leg", ""), {})
                leg_node = scene.find_node(str(bh.get(leg_key, "")))
                if isinstance(leg_node, PathNode) and "hip" in leg_data and "ankle" in leg_data:
                    leg_d, _ = silicone_limb_d(
                        leg_data["hip"],
                        leg_data["ankle"],
                        bend_dir=int(bh.get("bend_dir", direction)),
                    )
                    leg_node.d = leg_d
                foot_node = scene.find_node(str(bh.get(foot_key, "")))
                if isinstance(foot_node, PathNode) and "ankle" in leg_data:
                    foot_node.d = build_aligned_foot_d(
                        leg_data["ankle"],
                        foot_angle_deg=float(leg_data.get("foot_angle_deg", 0.0)),
                        limb_thickness=limb_th,
                        direction=direction,
                    )
            body_id = bh.get("body_id")
            if body_id:
                body_node = scene.find_node(str(body_id))
                if body_node is not None:
                    body_node.transform = body_node.transform.compose(Transform2D.translate(0.0, float(wc.get("pelvis_bob_y", 0.0))))
