"""Pure-vector directional lighting, cel shading, rim light, shadows, AO, specular, and volume gradients."""

from __future__ import annotations

import colorsys
import math

from vectorai.geometry.deform import node_to_editable_path
from vectorai.model.geometry import Transform2D
from vectorai.model.nodes import EllipseNode, GroupNode, PathNode, RectNode, VectorNode
from vectorai.model.scene import Scene
from vectorai.model.style import (
    ClipPathDef,
    FilterDef,
    GradientStop,
    LinearGradientDef,
    RadialGradientDef,
    Style,
    resolve_paint,
)


def hex_to_rgb(color: str) -> tuple[float, float, float] | None:
    """Parse #RGB or #RRGGBB hex string into normalized (r, g, b) in [0, 1]."""
    s = color.strip()
    if not s.startswith("#"):
        return None
    h = s[1:]
    if len(h) == 3:
        h = "".join(ch * 2 for ch in h)
    if len(h) != 6:
        return None
    try:
        return (int(h[0:2], 16) / 255.0, int(h[2:4], 16) / 255.0, int(h[4:6], 16) / 255.0)
    except ValueError:
        return None


def rgb_to_hex(r: float, g: float, b: float) -> str:
    ri = max(0, min(255, round(r * 255.0)))
    gi = max(0, min(255, round(g * 255.0)))
    bi = max(0, min(255, round(b * 255.0)))
    return f"#{ri:02x}{gi:02x}{bi:02x}"


def adjust_color(
    color: str,
    *,
    lightness_delta: float = 0.0,
    saturation_delta: float = 0.0,
    hue_shift_deg: float = 0.0,
) -> str:
    """Shift a hex color in HLS space for coherent warm highlights and cool shadows."""
    rgb = hex_to_rgb(color)
    if rgb is None:
        return color
    h, l_val, s = colorsys.rgb_to_hls(*rgb)
    h = (h + hue_shift_deg / 360.0) % 1.0
    l_val = max(0.02, min(0.98, l_val + lightness_delta))
    s = max(0.0, min(1.0, s + saturation_delta))
    return rgb_to_hex(*colorsys.hls_to_rgb(h, l_val, s))


def light_vector(light_angle_deg: float = -45.0) -> tuple[float, float]:
    """Return unit vector pointing FROM the object TOWARD the light source (SVG y-down).

    Default -45 deg = upper-right light; -135 deg = upper-left light.
    """
    rad = math.radians(float(light_angle_deg))
    return math.cos(rad), math.sin(rad)


def ensure_target_clip_path(scene: Scene, target: VectorNode, clip_id: str | None = None) -> str:
    """Create a deterministic <clipPath> matching target's world geometry."""
    cid = clip_id or f"clip_{target.id}"
    parent_world = scene.world_transform(target.id).compose(target.transform.inverse())
    combined = parent_world.compose(target.transform)
    ep = node_to_editable_path(target)
    clip_node = PathNode(id=f"{cid}_geom", d=ep.to_svg_d(), transform=combined)
    scene.add_def(ClipPathDef(id=cid, children=[clip_node.to_dict()]))
    return cid


def resolve_base_hex(scene: Scene, node: VectorNode, fallback: str = "#64748b") -> str:
    raw = node.style.fill
    if raw:
        resolved = resolve_paint(raw, scene.palette)
        if resolved and resolved.startswith("#"):
            return resolved
    return fallback


def build_cel_shading(
    scene: Scene,
    target_id: str,
    *,
    light_angle_deg: float = -135.0,
    bands: int = 2,
    shadow_color: str | None = None,
    highlight_color: str | None = None,
    shadow_opacity: float = 0.35,
    highlight_opacity: float = 0.25,
    terminator_offset: float = 0.22,
    group_id: str | None = None,
    layer_id: str | None = None,
    parent_id: str | None = None,
) -> GroupNode:
    """Generate directional multi-band cel shading strictly clipped to any arbitrary target shape."""
    target = scene.find_node(target_id)
    if target is None:
        raise ValueError(f"cel_shade target {target_id!r} not found")
    bbox = scene.world_bbox(target_id)
    if bbox is None or bbox.is_empty():
        raise ValueError(f"cel_shade target {target_id!r} has empty bounding box")

    base_hex = resolve_base_hex(scene, target)
    sh_color = shadow_color or adjust_color(base_hex, lightness_delta=-0.22, saturation_delta=0.06, hue_shift_deg=12.0)
    hi_color = highlight_color or adjust_color(base_hex, lightness_delta=0.22, saturation_delta=-0.04, hue_shift_deg=-10.0)

    lx, ly = light_vector(light_angle_deg)
    clip_id = ensure_target_clip_path(scene, target)
    gid = group_id or scene.next_id(f"{target_id}_cel")

    grp = GroupNode(
        id=gid,
        name=f"Cel Shading ({target_id})",
        tags=["shading", "cel_shade"],
        style=Style(clip_path=clip_id),
    )

    span = math.hypot(bbox.width, bbox.height)
    # Shadow bands shifted away from light direction (-lx, -ly)
    shadow_bands = max(1, min(4, int(bands) - 1))
    for i in range(shadow_bands):
        frac = (i + 1) / (shadow_bands + 1)
        shift = span * (terminator_offset + 0.14 * i)
        # Build a curved terminator half-plane covering the shadow side
        cx = bbox.cx - lx * shift
        cy = bbox.cy - ly * shift
        r = span * 0.72
        band_node = EllipseNode(
            id=f"{gid}_shadow_{i}",
            cx=cx,
            cy=cy,
            rx=r,
            ry=r * 0.88,
            transform=Transform2D.rotate(light_angle_deg, cx=cx, cy=cy),
            style=Style(fill=sh_color, opacity=round(shadow_opacity * (0.75 + 0.25 * frac), 3)),
            tags=["shadow"],
        )
        # Use a large shadow plane covering the unlit side minus the lit core
        ep_t = node_to_editable_path(target)
        t_world = scene.world_transform(target_id)
        if not band_node.visible:
            continue
        # Subtract shifted target copy from full bounding rect -> crisp curved shadow crescent!
        try:
            from vectorai.model.boolean_ops import node_to_shapely, shapely_to_svg_path

            base_poly = node_to_shapely(target, t_world.compose(target.transform.inverse()))
            lit_poly = node_to_shapely(
                target,
                Transform2D.translate(lx * shift * 0.55, ly * shift * 0.55).compose(
                    t_world.compose(target.transform.inverse())
                ),
            )
            crescent = base_poly.difference(lit_poly)
            d, has_holes = shapely_to_svg_path(crescent)
            if d:
                grp.children.append(
                    PathNode(
                        id=f"{gid}_shadow_{i}",
                        d=d,
                        style=Style(
                            fill=sh_color,
                            opacity=round(shadow_opacity * (0.8 + 0.2 * frac), 3),
                            fill_rule="evenodd" if has_holes else None,
                        ),
                        tags=["shadow"],
                    )
                )
                continue
        except ImportError:
            pass
        # Pure-stdlib fallback using clipped shifted inverse overlay
        _ = ep_t
        grp.children.append(band_node)

    # Optional directional lit highlight band on the light-facing side
    if highlight_opacity > 0:
        hi_shift = span * 0.28
        grp.children.append(
            EllipseNode(
                id=f"{gid}_highlight",
                cx=bbox.cx + lx * hi_shift,
                cy=bbox.cy + ly * hi_shift,
                rx=bbox.width * 0.38,
                ry=bbox.height * 0.28,
                transform=Transform2D.rotate(light_angle_deg + 90.0, cx=bbox.cx + lx * hi_shift, cy=bbox.cy + ly * hi_shift),
                style=Style(fill=hi_color, opacity=highlight_opacity),
                tags=["highlight"],
            )
        )

    scene.add_node(grp, layer_id=layer_id or "main", parent_id=parent_id)
    return grp


def build_rim_light(
    scene: Scene,
    target_id: str,
    *,
    light_angle_deg: float = -135.0,
    thickness: float = 6.0,
    color: str = "#ffffff",
    opacity: float = 0.75,
    node_id: str | None = None,
    layer_id: str | None = None,
    parent_id: str | None = None,
) -> VectorNode:
    """Create a directional rim highlight hugging the light-facing silhouette edge of `target`."""
    target = scene.find_node(target_id)
    if target is None:
        raise ValueError(f"rim_light target {target_id!r} not found")
    lx, ly = light_vector(light_angle_deg)
    t_world = scene.world_transform(target_id)
    parent_world = t_world.compose(target.transform.inverse())
    nid = node_id or scene.next_id(f"{target_id}_rim")

    try:
        from vectorai.model.boolean_ops import node_to_shapely, shapely_to_svg_path

        base_poly = node_to_shapely(target, parent_world)
        # Shift silhouette AWAY from light; base - shifted leaves the thin light-facing rim!
        shifted_poly = node_to_shapely(
            target,
            Transform2D.translate(-lx * thickness, -ly * thickness).compose(parent_world),
        )
        rim = base_poly.difference(shifted_poly)
        d, has_holes = shapely_to_svg_path(rim)
        node: VectorNode = PathNode(
            id=nid,
            name=f"Rim Light ({target_id})",
            d=d,
            tags=["lighting", "rim_light"],
            style=Style(
                fill=color,
                opacity=opacity,
                fill_rule="evenodd" if has_holes else None,
            ),
        )
    except ImportError:
        clip_id = ensure_target_clip_path(scene, target)
        ep = node_to_editable_path(target)
        node = PathNode(
            id=nid,
            name=f"Rim Light ({target_id})",
            d=ep.to_svg_d(),
            transform=Transform2D.translate(lx * thickness * 0.5, ly * thickness * 0.5).compose(t_world),
            tags=["lighting", "rim_light"],
            style=Style(fill="none", stroke=color, stroke_width=thickness, opacity=opacity, clip_path=clip_id),
        )

    scene.add_node(node, layer_id=layer_id or "main", parent_id=parent_id)
    return node


def build_cast_shadow(
    scene: Scene,
    target_id: str,
    *,
    light_angle_deg: float = -135.0,
    length: float = 0.65,
    squash: float = 0.32,
    ground_y: float | None = None,
    color: str = "#0f172a",
    opacity: float = 0.28,
    blur: float = 0.0,
    node_id: str | None = None,
    layer_id: str | None = None,
    parent_id: str | None = None,
) -> PathNode:
    """Project a directional cast shadow of `target` onto a ground plane."""
    target = scene.find_node(target_id)
    if target is None:
        raise ValueError(f"cast_shadow target {target_id!r} not found")
    bbox = scene.world_bbox(target_id)
    if bbox is None:
        raise ValueError(f"cast_shadow target {target_id!r} has empty bounding box")

    lx, _ly = light_vector(light_angle_deg)
    gy = float(ground_y) if ground_y is not None else bbox.max_y
    skew_deg = max(-68.0, min(68.0, -lx * length * 55.0))

    # Project target geometry: anchor at (bbox.cx, gy), squash vertically, skew opposite to light
    proj = (
        Transform2D.translate(bbox.cx, gy)
        .compose(Transform2D.scale(1.0, max(0.08, squash)))
        .compose(Transform2D.skew_x(skew_deg))
        .compose(Transform2D.translate(-bbox.cx, -gy))
    )
    t_world = scene.world_transform(target_id)
    ep = node_to_editable_path(target)
    nid = node_id or scene.next_id(f"{target_id}_cast_shadow")

    filter_ref: str | None = None
    if blur > 0:
        fid = f"{nid}_blur"
        scene.add_def(FilterDef(id=fid, effect="blur", std_deviation=blur))
        filter_ref = fid

    shadow_node = PathNode(
        id=nid,
        name=f"Cast Shadow ({target_id})",
        d=ep.to_svg_d(),
        transform=proj.compose(t_world),
        tags=["shadow", "cast_shadow"],
        style=Style(fill=color, opacity=opacity, filter=filter_ref),
    )
    scene.add_node(shadow_node, layer_id=layer_id or "main", parent_id=parent_id)
    return shadow_node


def build_contact_shadow(
    scene: Scene,
    target_id: str,
    *,
    spread: float = 0.85,
    height: float = 10.0,
    ground_y: float | None = None,
    color: str = "#020617",
    opacity: float = 0.35,
    blur: float = 2.0,
    node_id: str | None = None,
    layer_id: str | None = None,
    parent_id: str | None = None,
) -> EllipseNode:
    """Create a tight grounded contact shadow directly beneath `target`."""
    bbox = scene.world_bbox(target_id)
    if bbox is None:
        raise ValueError(f"contact_shadow target {target_id!r} has empty bounding box")
    gy = float(ground_y) if ground_y is not None else bbox.max_y
    nid = node_id or scene.next_id(f"{target_id}_contact_shadow")

    filter_ref: str | None = None
    if blur > 0:
        fid = f"{nid}_blur"
        scene.add_def(FilterDef(id=fid, effect="blur", std_deviation=blur))
        filter_ref = fid

    node = EllipseNode(
        id=nid,
        name=f"Contact Shadow ({target_id})",
        cx=bbox.cx,
        cy=gy,
        rx=max(2.0, bbox.width * 0.5 * spread),
        ry=max(1.5, float(height) * 0.5),
        tags=["shadow", "contact_shadow"],
        style=Style(fill=color, opacity=opacity, filter=filter_ref),
    )
    scene.add_node(node, layer_id=layer_id or "main", parent_id=parent_id)
    return node


def build_ambient_occlusion(
    scene: Scene,
    target_id: str,
    *,
    occluder_id: str | None = None,
    radius: float = 10.0,
    color: str = "#0f172a",
    opacity: float = 0.3,
    node_id: str | None = None,
    layer_id: str | None = None,
    parent_id: str | None = None,
) -> PathNode:
    """Create approximate ambient occlusion clipped to `target` (either perimeter crease or from an occluder)."""
    target = scene.find_node(target_id)
    if target is None:
        raise ValueError(f"ambient_occlusion target {target_id!r} not found")
    clip_id = ensure_target_clip_path(scene, target)
    nid = node_id or scene.next_id(f"{target_id}_ao")

    fid = f"{nid}_blur"
    scene.add_def(FilterDef(id=fid, effect="blur", std_deviation=max(1.0, radius * 0.45)))

    if occluder_id is not None:
        occ = scene.find_node(occluder_id)
        if occ is None:
            raise ValueError(f"ambient_occlusion occluder {occluder_id!r} not found")
        ep = node_to_editable_path(occ)
        occ_world = scene.world_transform(occluder_id)
        node = PathNode(
            id=nid,
            name=f"AO ({target_id} <- {occluder_id})",
            d=ep.to_svg_d(),
            transform=occ_world,
            tags=["shadow", "ambient_occlusion"],
            style=Style(
                fill=color,
                stroke=color,
                stroke_width=radius,
                opacity=opacity,
                clip_path=clip_id,
                filter=fid,
            ),
        )
    else:
        ep = node_to_editable_path(target)
        t_world = scene.world_transform(target_id)
        node = PathNode(
            id=nid,
            name=f"Inner AO ({target_id})",
            d=ep.to_svg_d(),
            transform=t_world,
            tags=["shadow", "ambient_occlusion"],
            style=Style(
                fill="none",
                stroke=color,
                stroke_width=radius,
                opacity=opacity,
                clip_path=clip_id,
                filter=fid,
            ),
        )

    scene.add_node(node, layer_id=layer_id or "main", parent_id=parent_id)
    return node


def build_specular_highlight(
    scene: Scene,
    target_id: str,
    *,
    light_angle_deg: float = -135.0,
    style_kind: str = "crescent",
    size: float = 0.25,
    offset_ratio: float = 0.35,
    color: str = "#ffffff",
    opacity: float = 0.75,
    node_id: str | None = None,
    layer_id: str | None = None,
    parent_id: str | None = None,
) -> VectorNode:
    """Place a directionally aligned stylized specular highlight clipped to `target`."""
    target = scene.find_node(target_id)
    if target is None:
        raise ValueError(f"specular_highlight target {target_id!r} not found")
    bbox = scene.world_bbox(target_id)
    if bbox is None or bbox.is_empty():
        raise ValueError(f"specular_highlight target {target_id!r} has empty bounding box")

    lx, ly = light_vector(light_angle_deg)
    clip_id = ensure_target_clip_path(scene, target)
    nid = node_id or scene.next_id(f"{target_id}_spec")
    cx = bbox.cx + lx * bbox.width * 0.5 * offset_ratio
    cy = bbox.cy + ly * bbox.height * 0.5 * offset_ratio
    r_base = min(bbox.width, bbox.height) * max(0.04, size)

    if style_kind == "dot":
        node: VectorNode = EllipseNode(
            id=nid,
            cx=cx,
            cy=cy,
            rx=r_base * 0.55,
            ry=r_base * 0.38,
            transform=Transform2D.rotate(light_angle_deg + 90.0, cx=cx, cy=cy),
            tags=["highlight", "specular"],
            style=Style(fill=color, opacity=opacity, clip_path=clip_id),
        )
    elif style_kind == "band":
        # Clean diagonal metallic/glass sheen band across the surface
        band_w = max(4.0, r_base * 0.65)
        band_h = math.hypot(bbox.width, bbox.height) * 1.2
        node = RectNode(
            id=nid,
            x=cx - band_w * 0.5,
            y=cy - band_h * 0.5,
            width=band_w,
            height=band_h,
            transform=Transform2D.rotate(light_angle_deg + 90.0, cx=cx, cy=cy),
            tags=["highlight", "specular"],
            style=Style(fill=color, opacity=opacity, clip_path=clip_id),
        )
    elif style_kind in ("crescent", "streak"):
        rx = r_base * (1.2 if style_kind == "streak" else 0.9)
        ry = r_base * (0.22 if style_kind == "streak" else 0.35)
        node = EllipseNode(
            id=nid,
            cx=cx,
            cy=cy,
            rx=rx,
            ry=ry,
            transform=Transform2D.rotate(light_angle_deg + 90.0, cx=cx, cy=cy),
            tags=["highlight", "specular"],
            style=Style(fill=color, opacity=opacity, clip_path=clip_id),
        )
    else:
        raise ValueError(f"Unsupported specular style {style_kind!r}; expected crescent, dot, streak, or band")

    node.name = f"Specular ({target_id})"
    scene.add_node(node, layer_id=layer_id or "main", parent_id=parent_id)
    return node


def apply_volume_gradient(
    scene: Scene,
    target_id: str,
    *,
    mode: str = "linear",
    light_angle_deg: float = -135.0,
    base_color: str | None = None,
    highlight_color: str | None = None,
    shadow_color: str | None = None,
    contrast: float = 0.22,
    grad_id: str | None = None,
) -> str:
    """Generate a directional linear or radial volume gradient and apply it to `target`."""
    target = scene.find_node(target_id)
    if target is None:
        raise ValueError(f"volume_gradient target {target_id!r} not found")
    base_hex = base_color or resolve_base_hex(scene, target)
    resolved_base = resolve_paint(base_hex, scene.palette) or base_hex

    hi = highlight_color or adjust_color(resolved_base, lightness_delta=contrast, saturation_delta=-0.04, hue_shift_deg=-10.0)
    sh = shadow_color or adjust_color(resolved_base, lightness_delta=-contrast, saturation_delta=0.06, hue_shift_deg=12.0)

    lx, ly = light_vector(light_angle_deg)
    gid = grad_id or f"vol_grad_{target_id}"

    if mode == "linear":
        scene.add_def(
            LinearGradientDef(
                id=gid,
                x1=round(0.5 + lx * 0.5, 3),
                y1=round(0.5 + ly * 0.5, 3),
                x2=round(0.5 - lx * 0.5, 3),
                y2=round(0.5 - ly * 0.5, 3),
                stops=[
                    GradientStop(0.0, hi),
                    GradientStop(0.52, resolved_base),
                    GradientStop(1.0, sh),
                ],
            )
        )
    elif mode == "radial":
        fx = max(0.05, min(0.95, 0.5 + lx * 0.28))
        fy = max(0.05, min(0.95, 0.5 + ly * 0.28))
        scene.add_def(
            RadialGradientDef(
                id=gid,
                cx=0.5,
                cy=0.5,
                r=0.65,
                fx=round(fx, 3),
                fy=round(fy, 3),
                stops=[
                    GradientStop(0.0, hi),
                    GradientStop(0.55, resolved_base),
                    GradientStop(1.0, sh),
                ],
            )
        )
    else:
        raise ValueError(f"volume_gradient mode must be 'linear' or 'radial', got {mode!r}")

    target.style = target.style.merged_with({"fill": f"url(#{gid})"})
    return gid


def build_flat_volume(
    scene: Scene,
    target_id: str,
    *,
    light_angle_deg: float = -135.0,
    bands: int = 2,
    temperature_mode: str = "cool_shadow_warm_light",
    include_contact_shadow: bool = False,
    shadow_opacity: float = 0.85,
    highlight_opacity: float = 0.85,
    terminator_offset: float = 0.24,
    group_id: str | None = None,
    layer_id: str | None = None,
) -> GroupNode:
    """Apply crisp, solid-color lineless flat shading (zero gradients, zero blur) to a target node.

    Derives perceptual OKLCH shadow and highlight planes from the target's base fill
    and clips them cleanly to the target silhouette.
    """
    from vectorai.color.lineless import build_material_ramp

    target = scene.find_node(target_id)
    if target is None:
        raise ValueError(f"Target node {target_id!r} not found in scene")
    base_hex = resolve_base_hex(scene, target)
    ramp = build_material_ramp(base_hex, temperature_mode=temperature_mode)

    cel_group = build_cel_shading(
        scene,
        target_id,
        light_angle_deg=light_angle_deg,
        bands=bands,
        shadow_color=ramp["shadow_primary"],
        highlight_color=ramp["highlight_flat"],
        shadow_opacity=shadow_opacity,
        highlight_opacity=highlight_opacity,
        terminator_offset=terminator_offset,
        group_id=group_id or f"{target_id}_flat_volume",
        layer_id=layer_id,
    )
    if include_contact_shadow:
        build_contact_shadow(
            scene,
            target_id,
            color=ramp["contact_shadow"],
            opacity=0.28,
            layer_id=layer_id,
        )
    return cel_group


def add_clipped_shadow_plane(
    scene: Scene,
    target_id: str,
    plane_d: str,
    *,
    fill: str,
    opacity: float = 1.0,
    plane_id: str | None = None,
    layer_id: str | None = None,
) -> GroupNode:
    """Clip a custom flat shadow, highlight, or occlusion path cleanly to ``target_id``'s silhouette.

    Enables structure-dependent flat shading (custom plane breaks, cast occlusions,
    rim accents) without imposing uniform top-light/bottom-shadow bands.
    """
    target = scene.find_node(target_id)
    if target is None:
        raise ValueError(f"Target node {target_id!r} not found in scene")
    clip_id = ensure_target_clip_path(scene, target)
    gid = plane_id or scene.next_id(f"{target_id}_plane")
    grp = GroupNode(
        id=gid,
        style=Style(clip_path=f"url(#{clip_id})"),
        children=[
            PathNode(
                id=f"{gid}_shape",
                d=plane_d,
                style=Style(fill=fill, opacity=opacity),
            )
        ],
    )
    scene.add_node(grp, layer_id=layer_id or "main")
    return grp
