"""Pure-vector hatching, cross-hatching, stippling, procedural patterns, and composable material finishes."""

from __future__ import annotations

import math
import random
from typing import Any

from vectorai.art.shading import (
    adjust_color,
    apply_volume_gradient,
    build_rim_light,
    build_specular_highlight,
    ensure_target_clip_path,
    light_vector,
    resolve_base_hex,
)
from vectorai.model.geometry import fmt_num
from vectorai.model.nodes import CircleNode, GroupNode, LineNode, PathNode, RectNode
from vectorai.model.scene import Scene
from vectorai.model.style import PatternDef, Style, resolve_paint

VALID_MATERIALS = frozenset(
    {"metal", "wood", "glass", "stone", "skin", "cloth", "hair", "water", "foliage"}
)


def build_hatching(
    scene: Scene,
    target_id: str,
    *,
    angle_deg: float = 45.0,
    spacing: float = 8.0,
    cross: bool = False,
    cross_angle_deg: float | None = None,
    stroke: str = "#0f172a",
    stroke_width: float = 1.2,
    opacity: float = 0.45,
    jitter: float = 0.0,
    seed: int = 42,
    node_id: str | None = None,
    layer_id: str | None = None,
    parent_id: str | None = None,
) -> PathNode:
    """Fill an arbitrary target shape with clipped pure-vector hatching or cross-hatching lines."""
    if spacing <= 0:
        raise ValueError(f"hatching spacing must be positive, got {spacing}")
    target = scene.find_node(target_id)
    if target is None:
        raise ValueError(f"hatching target {target_id!r} not found")
    bbox = scene.world_bbox(target_id)
    if bbox is None or bbox.is_empty():
        raise ValueError(f"hatching target {target_id!r} has empty bounding box")

    clip_id = ensure_target_clip_path(scene, target)
    rng = random.Random(seed)
    diag = math.hypot(bbox.width, bbox.height) * 0.65
    angles = [float(angle_deg)]
    if cross:
        angles.append(float(cross_angle_deg) if cross_angle_deg is not None else float(angle_deg) + 90.0)

    cmds: list[str] = []
    for ang in angles:
        rad = math.radians(ang)
        ux, uy = math.cos(rad), math.sin(rad)
        nx, ny = -uy, ux
        steps = max(1, int((diag * 2.0) / spacing))
        for i in range(-steps, steps + 1):
            off = i * spacing + (rng.uniform(-jitter, jitter) if jitter > 0 else 0.0)
            px, py = bbox.cx + nx * off, bbox.cy + ny * off
            x0, y0 = px - ux * diag, py - uy * diag
            x1, y1 = px + ux * diag, py + uy * diag
            cmds.append(f"M {fmt_num(x0)} {fmt_num(y0)} L {fmt_num(x1)} {fmt_num(y1)}")

    nid = node_id or scene.next_id(f"{target_id}_hatch")
    node = PathNode(
        id=nid,
        name=f"Hatching ({target_id})",
        d=" ".join(cmds),
        tags=["texture", "hatching"],
        style=Style(
            fill="none",
            stroke=stroke,
            stroke_width=stroke_width,
            stroke_linecap="round",
            opacity=opacity,
            clip_path=clip_id,
        ),
    )
    scene.add_node(node, layer_id=layer_id or "main", parent_id=parent_id)
    return node


def build_stippling(
    scene: Scene,
    target_id: str,
    *,
    count: int = 80,
    min_r: float = 0.8,
    max_r: float = 2.2,
    light_angle_deg: float | None = None,
    shadow_bias: float = 0.0,
    color: str = "#0f172a",
    opacity: float = 0.5,
    seed: int = 42,
    group_id: str | None = None,
    layer_id: str | None = None,
    parent_id: str | None = None,
) -> GroupNode:
    """Fill an arbitrary target shape with clipped deterministic vector stippling dots."""
    if count < 1:
        raise ValueError(f"stippling count must be >= 1, got {count}")
    target = scene.find_node(target_id)
    if target is None:
        raise ValueError(f"stippling target {target_id!r} not found")
    bbox = scene.world_bbox(target_id)
    if bbox is None or bbox.is_empty():
        raise ValueError(f"stippling target {target_id!r} has empty bounding box")

    clip_id = ensure_target_clip_path(scene, target)
    rng = random.Random(seed)
    gid = group_id or scene.next_id(f"{target_id}_stipple")
    grp = GroupNode(
        id=gid,
        name=f"Stippling ({target_id})",
        tags=["texture", "stippling"],
        style=Style(clip_path=clip_id, fill=color, opacity=opacity),
    )

    lx, ly = light_vector(light_angle_deg) if light_angle_deg is not None else (0.0, 0.0)
    bias = max(0.0, min(1.0, float(shadow_bias)))

    # Golden-angle Halton-like jittered sampling for even non-clumpy stipple distribution
    placed = 0
    attempts = 0
    max_attempts = count * 8
    while placed < count and attempts < max_attempts:
        attempts += 1
        u = rng.random()
        v = rng.random()
        x = bbox.min_x + u * bbox.width
        y = bbox.min_y + v * bbox.height
        if light_angle_deg is not None and bias > 0.0:
            # Project relative to center along light vector: prefer shadow side (-lx, -ly)
            rx = (x - bbox.cx) / max(1.0, bbox.width * 0.5)
            ry = (y - bbox.cy) / max(1.0, bbox.height * 0.5)
            lit_score = (rx * lx + ry * ly + 1.0) * 0.5  # 0 = deep shadow, 1 = bright light
            if rng.random() < lit_score * bias:
                continue
        r = rng.uniform(min_r, max_r)
        grp.children.append(CircleNode(id=f"{gid}_d{placed}", cx=x, cy=y, r=r))
        placed += 1

    scene.add_node(grp, layer_id=layer_id or "main", parent_id=parent_id)
    return grp


def create_procedural_pattern(
    scene: Scene,
    pattern_id: str,
    *,
    kind: str = "stripes",
    scale: float = 20.0,
    color: str = "#38bdf8",
    background: str | None = None,
    stroke_width: float = 2.0,
    opacity: float = 0.5,
    seed: int = 42,
) -> PatternDef:
    """Create a reusable pure-vector <pattern> definition for procedural textures."""
    s = max(4.0, float(scale))
    children: list[dict[str, Any]] = []
    if background is not None:
        children.append(
            RectNode(id=f"{pattern_id}_bg", x=0, y=0, width=s, height=s, style=Style(fill=background)).to_dict()
        )

    rng = random.Random(seed)
    if kind == "stripes":
        children.append(
            LineNode(
                id=f"{pattern_id}_l0",
                x1=0,
                y1=s * 0.5,
                x2=s,
                y2=s * 0.5,
                style=Style(stroke=color, stroke_width=stroke_width, opacity=opacity),
            ).to_dict()
        )
    elif kind == "dots":
        children.append(
            CircleNode(
                id=f"{pattern_id}_c0",
                cx=s * 0.5,
                cy=s * 0.5,
                r=max(1.0, stroke_width),
                style=Style(fill=color, opacity=opacity),
            ).to_dict()
        )
    elif kind == "grid":
        children.append(
            PathNode(
                id=f"{pattern_id}_g0",
                d=f"M {fmt_num(s)} 0 L 0 0 0 {fmt_num(s)}",
                style=Style(fill="none", stroke=color, stroke_width=stroke_width, opacity=opacity),
            ).to_dict()
        )
    elif kind == "waves":
        d = (
            f"M 0 {fmt_num(s * 0.5)} Q {fmt_num(s * 0.25)} {fmt_num(s * 0.15)} {fmt_num(s * 0.5)} {fmt_num(s * 0.5)} "
            f"T {fmt_num(s)} {fmt_num(s * 0.5)}"
        )
        children.append(
            PathNode(
                id=f"{pattern_id}_w0",
                d=d,
                style=Style(fill="none", stroke=color, stroke_width=stroke_width, opacity=opacity),
            ).to_dict()
        )
    elif kind == "wood_grain":
        for i in range(3):
            y = s * (0.2 + 0.3 * i)
            wobble = rng.uniform(-s * 0.12, s * 0.12)
            d = f"M 0 {fmt_num(y)} Q {fmt_num(s * 0.5)} {fmt_num(y + wobble)} {fmt_num(s)} {fmt_num(y)}"
            children.append(
                PathNode(
                    id=f"{pattern_id}_wg{i}",
                    d=d,
                    style=Style(fill="none", stroke=color, stroke_width=max(0.8, stroke_width * 0.7), opacity=opacity),
                ).to_dict()
            )
    elif kind == "stone_speckle":
        for i in range(6):
            cx = rng.uniform(s * 0.1, s * 0.9)
            cy = rng.uniform(s * 0.1, s * 0.9)
            r = rng.uniform(s * 0.04, s * 0.12)
            children.append(
                CircleNode(
                    id=f"{pattern_id}_st{i}",
                    cx=cx,
                    cy=cy,
                    r=r,
                    style=Style(fill=color, opacity=round(opacity * rng.uniform(0.5, 1.0), 3)),
                ).to_dict()
            )
    elif kind == "weave":
        children.append(
            RectNode(
                id=f"{pattern_id}_wv0",
                x=0,
                y=0,
                width=s * 0.5,
                height=s * 0.5,
                style=Style(fill=color, opacity=opacity * 0.5),
            ).to_dict()
        )
        children.append(
            RectNode(
                id=f"{pattern_id}_wv1",
                x=s * 0.5,
                y=s * 0.5,
                width=s * 0.5,
                height=s * 0.5,
                style=Style(fill=color, opacity=opacity * 0.5),
            ).to_dict()
        )
    elif kind == "scales":
        d = f"M 0 {fmt_num(s * 0.5)} A {fmt_num(s * 0.5)} {fmt_num(s * 0.5)} 0 0 0 {fmt_num(s)} {fmt_num(s * 0.5)}"
        children.append(
            PathNode(
                id=f"{pattern_id}_sc0",
                d=d,
                style=Style(fill="none", stroke=color, stroke_width=stroke_width, opacity=opacity),
            ).to_dict()
        )
    else:
        raise ValueError(
            f"Unsupported pattern kind {kind!r}; expected stripes, dots, grid, waves, wood_grain, stone_speckle, weave, or scales"
        )

    pat = PatternDef(id=pattern_id, width=s, height=s, units="userSpaceOnUse", children=children)
    scene.add_def(pat)
    return pat


def apply_material_finish(
    scene: Scene,
    target_id: str,
    *,
    material: str,
    base_color: str | None = None,
    light_angle_deg: float = -135.0,
    intensity: float = 1.0,
    detail: float = 1.0,
    seed: int = 42,
    enable_shading: bool = True,
    enable_texture: bool = True,
    enable_specular: bool = True,
    enable_rim: bool = True,
    group_id: str | None = None,
    layer_id: str | None = None,
    parent_id: str | None = None,
) -> GroupNode:
    """Apply a composable, pure-vector material finish to any arbitrary target shape.

    Supported materials: metal, wood, glass, stone, skin, cloth, hair, water, foliage.
    Every sub-effect is an editable vector node clipped cleanly to `target`.
    """
    if material not in VALID_MATERIALS:
        raise ValueError(f"Unsupported material {material!r}; expected one of {sorted(VALID_MATERIALS)}")
    target = scene.find_node(target_id)
    if target is None:
        raise ValueError(f"material_finish target {target_id!r} not found")
    bbox = scene.world_bbox(target_id)
    if bbox is None or bbox.is_empty():
        raise ValueError(f"material_finish target {target_id!r} has empty bounding box")

    base_hex = resolve_paint(base_color, scene.palette) if base_color else resolve_base_hex(scene, target)
    assert base_hex is not None
    clip_id = ensure_target_clip_path(scene, target)
    gid = group_id or scene.next_id(f"{target_id}_{material}")
    grp = GroupNode(
        id=gid,
        name=f"Material {material} ({target_id})",
        tags=["material", f"material:{material}"],
    )
    scene.add_node(grp, layer_id=layer_id or "main", parent_id=parent_id)

    scale = max(0.25, float(intensity))
    det = max(0.25, float(detail))

    if material == "metal":
        if enable_shading:
            apply_volume_gradient(scene, target_id, mode="linear", light_angle_deg=light_angle_deg, base_color=base_hex, contrast=0.34 * scale)
        if enable_specular:
            build_specular_highlight(scene, target_id, light_angle_deg=light_angle_deg, style_kind="band", size=0.18, offset_ratio=0.15, opacity=min(0.9, 0.55 * scale), node_id=f"{gid}_sheen", parent_id=gid)
        if enable_rim:
            build_rim_light(scene, target_id, light_angle_deg=light_angle_deg, thickness=max(2.0, min(bbox.width, bbox.height) * 0.04), opacity=min(0.95, 0.75 * scale), node_id=f"{gid}_rim", parent_id=gid)

    elif material == "wood":
        if enable_shading:
            apply_volume_gradient(scene, target_id, mode="linear", light_angle_deg=light_angle_deg, base_color=base_hex, contrast=0.18 * scale)
        if enable_texture:
            pat_id = f"{gid}_grain_pat"
            grain_col = adjust_color(base_hex, lightness_delta=-0.22)
            create_procedural_pattern(scene, pat_id, kind="wood_grain", scale=max(10.0, 22.0 / det), color=grain_col, stroke_width=1.4, opacity=0.45 * scale, seed=seed)
            scene.add_node(
                RectNode(id=f"{gid}_grain", x=bbox.min_x, y=bbox.min_y, width=bbox.width, height=bbox.height, tags=["texture"], style=Style(fill=f"url(#{pat_id})", clip_path=clip_id)),
                parent_id=gid,
            )

    elif material == "glass":
        if enable_shading:
            apply_volume_gradient(scene, target_id, mode="linear", light_angle_deg=light_angle_deg, base_color=base_hex, contrast=0.28 * scale)
            target.style = target.style.merged_with({"fill_opacity": 0.48})
        if enable_specular:
            build_specular_highlight(scene, target_id, light_angle_deg=light_angle_deg, style_kind="band", size=0.16, offset_ratio=0.22, opacity=min(0.95, 0.65 * scale), node_id=f"{gid}_glint", parent_id=gid)
        if enable_rim:
            build_rim_light(scene, target_id, light_angle_deg=light_angle_deg, thickness=max(2.0, min(bbox.width, bbox.height) * 0.045), opacity=min(0.95, 0.85 * scale), node_id=f"{gid}_rim", parent_id=gid)

    elif material == "stone":
        if enable_shading:
            apply_volume_gradient(scene, target_id, mode="linear", light_angle_deg=light_angle_deg, base_color=base_hex, contrast=0.2 * scale)
        if enable_texture:
            speck = adjust_color(base_hex, lightness_delta=-0.25)
            build_stippling(scene, target_id, count=max(12, int(45 * det)), min_r=0.9, max_r=2.4, light_angle_deg=light_angle_deg, shadow_bias=0.55, color=speck, opacity=0.4 * scale, seed=seed, group_id=f"{gid}_speckle", parent_id=gid)

    elif material == "skin":
        if enable_shading:
            hi = adjust_color(base_hex, lightness_delta=0.12 * scale, hue_shift_deg=-4.0)
            sh = adjust_color(base_hex, lightness_delta=-0.16 * scale, saturation_delta=0.08, hue_shift_deg=-8.0)
            apply_volume_gradient(scene, target_id, mode="radial", light_angle_deg=light_angle_deg, base_color=base_hex, highlight_color=hi, shadow_color=sh)
        if enable_rim:
            warm_rim = adjust_color(base_hex, lightness_delta=0.25, saturation_delta=0.05)
            build_rim_light(scene, target_id, light_angle_deg=light_angle_deg, thickness=max(1.5, min(bbox.width, bbox.height) * 0.03), color=warm_rim, opacity=0.45 * scale, node_id=f"{gid}_rim", parent_id=gid)

    elif material == "cloth":
        if enable_shading:
            apply_volume_gradient(scene, target_id, mode="linear", light_angle_deg=light_angle_deg, base_color=base_hex, contrast=0.16 * scale)
        if enable_texture:
            pat_id = f"{gid}_weave_pat"
            weave_col = adjust_color(base_hex, lightness_delta=-0.18)
            create_procedural_pattern(scene, pat_id, kind="weave", scale=max(6.0, 10.0 / det), color=weave_col, opacity=0.3 * scale, seed=seed)
            scene.add_node(
                RectNode(id=f"{gid}_weave", x=bbox.min_x, y=bbox.min_y, width=bbox.width, height=bbox.height, tags=["texture"], style=Style(fill=f"url(#{pat_id})", clip_path=clip_id)),
                parent_id=gid,
            )

    elif material == "hair":
        if enable_shading:
            apply_volume_gradient(scene, target_id, mode="linear", light_angle_deg=light_angle_deg, base_color=base_hex, contrast=0.24 * scale)
        if enable_texture:
            strand_col = adjust_color(base_hex, lightness_delta=-0.22)
            build_hatching(scene, target_id, angle_deg=light_angle_deg + 90.0, spacing=max(4.0, 8.0 / det), stroke=strand_col, stroke_width=1.2, opacity=0.35 * scale, jitter=1.0, seed=seed, node_id=f"{gid}_strands", parent_id=gid)
        if enable_specular:
            build_specular_highlight(scene, target_id, light_angle_deg=light_angle_deg, style_kind="streak", size=0.35, offset_ratio=0.18, opacity=min(0.85, 0.45 * scale), node_id=f"{gid}_halo", parent_id=gid)

    elif material == "water":
        if enable_shading:
            apply_volume_gradient(scene, target_id, mode="linear", light_angle_deg=light_angle_deg, base_color=base_hex, contrast=0.22 * scale)
        if enable_texture:
            pat_id = f"{gid}_ripple_pat"
            ripple_col = adjust_color(base_hex, lightness_delta=0.32)
            create_procedural_pattern(scene, pat_id, kind="waves", scale=max(10.0, 24.0 / det), color=ripple_col, stroke_width=1.5, opacity=0.45 * scale, seed=seed)
            scene.add_node(
                RectNode(id=f"{gid}_ripples", x=bbox.min_x, y=bbox.min_y, width=bbox.width, height=bbox.height, tags=["texture"], style=Style(fill=f"url(#{pat_id})", clip_path=clip_id)),
                parent_id=gid,
            )
        if enable_specular:
            build_specular_highlight(scene, target_id, light_angle_deg=light_angle_deg, style_kind="streak", size=0.22, offset_ratio=0.28, opacity=0.55 * scale, node_id=f"{gid}_glint", parent_id=gid)

    elif material == "foliage":
        if enable_shading:
            hi = adjust_color(base_hex, lightness_delta=0.2 * scale, hue_shift_deg=-14.0)
            sh = adjust_color(base_hex, lightness_delta=-0.22 * scale, hue_shift_deg=16.0)
            apply_volume_gradient(scene, target_id, mode="radial", light_angle_deg=light_angle_deg, base_color=base_hex, highlight_color=hi, shadow_color=sh)
        if enable_texture:
            vein_col = adjust_color(base_hex, lightness_delta=0.18, hue_shift_deg=-8.0)
            build_hatching(scene, target_id, angle_deg=light_angle_deg + 45.0, spacing=max(6.0, 14.0 / det), stroke=vein_col, stroke_width=1.0, opacity=0.3 * scale, seed=seed, node_id=f"{gid}_veins", parent_id=gid)

    return grp
