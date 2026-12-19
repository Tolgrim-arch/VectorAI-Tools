"""Recipe operation handlers for artistic craft, lighting, materials, textures, and 3D projection."""

from __future__ import annotations

from typing import Any

from vectorai.art.projection import (
    build_procedural_variations,
    build_projected_3d,
    foreshorten_path_d,
)
from vectorai.art.shading import (
    apply_volume_gradient,
    build_ambient_occlusion,
    build_cast_shadow,
    build_cel_shading,
    build_contact_shadow,
    build_rim_light,
    build_specular_highlight,
)
from vectorai.art.silhouette import (
    brush_stroke_d,
    expressive_silhouette_d,
    skeleton_volume_d,
    spine_volume_d,
)
from vectorai.art.textures import (
    apply_material_finish,
    build_hatching,
    build_stippling,
    create_procedural_pattern,
)
from vectorai.geometry.deform import node_to_editable_path
from vectorai.geometry.path_ir import EditablePath, LineSegment, Subpath
from vectorai.model.geometry import Point2D
from vectorai.model.nodes import PathNode
from vectorai.model.scene import Scene
from vectorai.recipe.composition import _find_node_context
from vectorai.recipe.operations import _attach_node, _common_node_kwargs, register_op
from vectorai.recipe.universal_ops import (
    _extract_points_from_op_or_target,
    _replace_or_attach_path,
)


@register_op("skeleton_volume")
def _op_skeleton_volume(scene: Scene, op: dict[str, Any]) -> None:
    precision = int(op.get("precision", 3))
    arc_steps = int(op.get("arc_steps", 12))
    if "spine" in op and op["spine"] is not None:
        d = spine_volume_d(op["spine"], arc_steps=arc_steps, precision=precision)
    elif "bones" in op and op["bones"] is not None:
        d = skeleton_volume_d(op["bones"], arc_steps=arc_steps, precision=precision)
    else:
        raise ValueError("skeleton_volume requires either 'bones' or 'spine'")
    node = PathNode(**_common_node_kwargs(scene, op, "skeleton"), d=d)
    _attach_node(scene, node, op)


@register_op("expressive_silhouette")
def _op_expressive_silhouette(scene: Scene, op: dict[str, Any]) -> None:
    pts, closed, src, parent = _extract_points_from_op_or_target(scene, op)
    d = expressive_silhouette_d(
        pts,
        asymmetry=float(op.get("asymmetry", 0.12)),
        tension=float(op.get("tension", 0.25)),
        pinch=float(op.get("pinch", 0.0)),
        seed=int(op.get("seed", 42)),
        closed=closed,
        precision=int(op.get("precision", 3)),
    )
    _replace_or_attach_path(scene, op, d, "silhouette", src, parent)


@register_op("brush_stroke")
def _op_brush_stroke(scene: Scene, op: dict[str, Any]) -> None:
    src = None
    parent = None
    if "target" in op and op["target"] is not None:
        src, parent, _ = _find_node_context(scene, str(op["target"]))
        ep = node_to_editable_path(src)
    elif "points" in op and op["points"] is not None:
        pts = [Point2D.from_any(p) for p in op["points"]]
        closed = bool(op.get("closed", False))
        segs = [LineSegment(pts[i], pts[(i + 1) % len(pts)]) for i in range(len(pts) if closed else len(pts) - 1)]
        ep = EditablePath([Subpath(segs, closed=closed)])
    else:
        raise ValueError("brush_stroke requires either 'target' or 'points'")

    d = brush_stroke_d(
        ep,
        profile=str(op.get("profile", "taper_both")),
        min_width=float(op.get("min_width", 1.5)),
        max_width=float(op.get("max_width", 10.0)),
        samples=int(op.get("samples", 32)),
        cap=str(op.get("cap", "pointed")),
        nib_angle_deg=float(op.get("nib_angle", 45.0)),
        pressures=op.get("pressures"),
        precision=int(op.get("precision", 3)),
    )
    kwargs = _common_node_kwargs(scene, op, "brush")
    if src is not None and not bool(op.get("keep_source", True)):
        scene.remove_node(src.id)
    attach_op = dict(op)
    if attach_op.get("parent") is None and attach_op.get("layer") is None and parent is not None:
        attach_op["parent"] = parent.id
    _attach_node(scene, PathNode(**kwargs, d=d), attach_op)


@register_op("cel_shade")
def _op_cel_shade(scene: Scene, op: dict[str, Any]) -> None:
    build_cel_shading(
        scene,
        str(op["target"]),
        light_angle_deg=float(op.get("light_angle", -135.0)),
        bands=int(op.get("bands", 2)),
        shadow_color=op.get("shadow_color"),
        highlight_color=op.get("highlight_color"),
        shadow_opacity=float(op.get("shadow_opacity", 0.35)),
        highlight_opacity=float(op.get("highlight_opacity", 0.25)),
        terminator_offset=float(op.get("terminator_offset", 0.22)),
        group_id=op.get("id"),
        layer_id=op.get("layer"),
        parent_id=op.get("parent"),
    )


@register_op("rim_light")
def _op_rim_light(scene: Scene, op: dict[str, Any]) -> None:
    build_rim_light(
        scene,
        str(op["target"]),
        light_angle_deg=float(op.get("light_angle", -135.0)),
        thickness=float(op.get("thickness", 6.0)),
        color=str(op.get("color", "#ffffff")),
        opacity=float(op.get("opacity", 0.75)),
        node_id=op.get("id"),
        layer_id=op.get("layer"),
        parent_id=op.get("parent"),
    )


@register_op("cast_shadow")
def _op_cast_shadow(scene: Scene, op: dict[str, Any]) -> None:
    build_cast_shadow(
        scene,
        str(op["target"]),
        light_angle_deg=float(op.get("light_angle", -135.0)),
        length=float(op.get("length", 0.65)),
        squash=float(op.get("squash", 0.32)),
        ground_y=float(op["ground_y"]) if op.get("ground_y") is not None else None,
        color=str(op.get("color", "#0f172a")),
        opacity=float(op.get("opacity", 0.28)),
        blur=float(op.get("blur", 0.0)),
        node_id=op.get("id"),
        layer_id=op.get("layer"),
        parent_id=op.get("parent"),
    )


@register_op("contact_shadow")
def _op_contact_shadow(scene: Scene, op: dict[str, Any]) -> None:
    build_contact_shadow(
        scene,
        str(op["target"]),
        spread=float(op.get("spread", 0.85)),
        height=float(op.get("height", 10.0)),
        ground_y=float(op["ground_y"]) if op.get("ground_y") is not None else None,
        color=str(op.get("color", "#020617")),
        opacity=float(op.get("opacity", 0.35)),
        blur=float(op.get("blur", 2.0)),
        node_id=op.get("id"),
        layer_id=op.get("layer"),
        parent_id=op.get("parent"),
    )


@register_op("ambient_occlusion")
def _op_ambient_occlusion(scene: Scene, op: dict[str, Any]) -> None:
    build_ambient_occlusion(
        scene,
        str(op["target"]),
        occluder_id=str(op["occluder"]) if op.get("occluder") is not None else None,
        radius=float(op.get("radius", 10.0)),
        color=str(op.get("color", "#0f172a")),
        opacity=float(op.get("opacity", 0.3)),
        node_id=op.get("id"),
        layer_id=op.get("layer"),
        parent_id=op.get("parent"),
    )


@register_op("specular_highlight")
def _op_specular_highlight(scene: Scene, op: dict[str, Any]) -> None:
    build_specular_highlight(
        scene,
        str(op["target"]),
        light_angle_deg=float(op.get("light_angle", -135.0)),
        style_kind=str(op.get("style_kind", "crescent")),
        size=float(op.get("size", 0.25)),
        offset_ratio=float(op.get("offset_ratio", 0.35)),
        color=str(op.get("color", "#ffffff")),
        opacity=float(op.get("opacity", 0.75)),
        node_id=op.get("id"),
        layer_id=op.get("layer"),
        parent_id=op.get("parent"),
    )


@register_op("volume_gradient")
def _op_volume_gradient(scene: Scene, op: dict[str, Any]) -> None:
    apply_volume_gradient(
        scene,
        str(op["target"]),
        mode=str(op.get("mode", "linear")),
        light_angle_deg=float(op.get("light_angle", -135.0)),
        base_color=op.get("base_color"),
        highlight_color=op.get("highlight_color"),
        shadow_color=op.get("shadow_color"),
        contrast=float(op.get("contrast", 0.22)),
        grad_id=op.get("grad_id"),
    )


@register_op("hatching")
def _op_hatching(scene: Scene, op: dict[str, Any]) -> None:
    build_hatching(
        scene,
        str(op["target"]),
        angle_deg=float(op.get("angle", 45.0)),
        spacing=float(op.get("spacing", 8.0)),
        cross=bool(op.get("cross", False)),
        cross_angle_deg=float(op["cross_angle"]) if op.get("cross_angle") is not None else None,
        stroke=str(op.get("stroke", "#0f172a")),
        stroke_width=float(op.get("stroke_width", 1.2)),
        opacity=float(op.get("opacity", 0.45)),
        jitter=float(op.get("jitter", 0.0)),
        seed=int(op.get("seed", 42)),
        node_id=op.get("id"),
        layer_id=op.get("layer"),
        parent_id=op.get("parent"),
    )


@register_op("stippling")
def _op_stippling(scene: Scene, op: dict[str, Any]) -> None:
    build_stippling(
        scene,
        str(op["target"]),
        count=int(op.get("count", 80)),
        min_r=float(op.get("min_r", 0.8)),
        max_r=float(op.get("max_r", 2.2)),
        light_angle_deg=float(op["light_angle"]) if op.get("light_angle") is not None else None,
        shadow_bias=float(op.get("shadow_bias", 0.0)),
        color=str(op.get("color", "#0f172a")),
        opacity=float(op.get("opacity", 0.5)),
        seed=int(op.get("seed", 42)),
        group_id=op.get("id"),
        layer_id=op.get("layer"),
        parent_id=op.get("parent"),
    )


@register_op("procedural_pattern")
def _op_procedural_pattern(scene: Scene, op: dict[str, Any]) -> None:
    pat_id = str(op["id"])
    create_procedural_pattern(
        scene,
        pat_id,
        kind=str(op.get("kind", "stripes")),
        scale=float(op.get("scale", 20.0)),
        color=str(op.get("color", "#38bdf8")),
        background=op.get("background"),
        stroke_width=float(op.get("stroke_width", 2.0)),
        opacity=float(op.get("opacity", 0.5)),
        seed=int(op.get("seed", 42)),
    )
    if op.get("apply_to") is not None:
        node = scene.find_node(str(op["apply_to"]))
        if node is None:
            raise ValueError(f"procedural_pattern apply_to target {op['apply_to']!r} not found")
        node.style = node.style.merged_with({"fill": f"url(#{pat_id})"})


@register_op("material_finish")
def _op_material_finish(scene: Scene, op: dict[str, Any]) -> None:
    apply_material_finish(
        scene,
        str(op["target"]),
        material=str(op["material"]),
        base_color=op.get("base_color"),
        light_angle_deg=float(op.get("light_angle", -135.0)),
        intensity=float(op.get("intensity", 1.0)),
        detail=float(op.get("detail", 1.0)),
        seed=int(op.get("seed", 42)),
        enable_shading=bool(op.get("enable_shading", True)),
        enable_texture=bool(op.get("enable_texture", True)),
        enable_specular=bool(op.get("enable_specular", True)),
        enable_rim=bool(op.get("enable_rim", True)),
        group_id=op.get("id"),
        layer_id=op.get("layer"),
        parent_id=op.get("parent"),
    )


@register_op("project_3d")
def _op_project_3d(scene: Scene, op: dict[str, Any]) -> None:
    build_projected_3d(
        scene,
        mode=str(op.get("mode", "isometric")),
        solid=op.get("solid"),
        size=op.get("size", [100.0, 100.0, 100.0]),
        vertices=op.get("vertices"),
        faces=op.get("faces"),
        origin=op.get("origin", [scene.viewport_bbox.cx, scene.viewport_bbox.cy]),
        yaw=float(op.get("yaw", 0.0)),
        pitch=float(op.get("pitch", 0.0)),
        roll=float(op.get("roll", 0.0)),
        scale=float(op.get("scale", 1.0)),
        focal_length=float(op.get("focal_length", 360.0)),
        camera_z=float(op.get("camera_z", 360.0)),
        base_color=str(op.get("base_color", "#64748b")),
        light_dir_3d=op.get("light_dir_3d", [-0.5, 0.8, 0.6]),
        stroke=op.get("stroke", "#0f172a"),
        stroke_width=float(op.get("stroke_width", 1.5)),
        group_id=op.get("id"),
        layer_id=op.get("layer"),
        parent_id=op.get("parent"),
    )


@register_op("foreshorten")
def _op_foreshorten(scene: Scene, op: dict[str, Any]) -> None:
    target_id = str(op["target"])
    node, parent, _ = _find_node_context(scene, target_id)
    ep = node_to_editable_path(node)
    bbox = ep.bbox()
    if bbox is None:
        raise ValueError(f"foreshorten target {target_id!r} has empty geometry")
    d = foreshorten_path_d(
        bbox,
        ep,
        top_scale=float(op.get("top_scale", 0.72)),
        bottom_scale=float(op.get("bottom_scale", 1.0)),
        left_scale=float(op.get("left_scale", 1.0)),
        right_scale=float(op.get("right_scale", 1.0)),
        compress_x=float(op.get("compress_x", 1.0)),
        compress_y=float(op.get("compress_y", 1.0)),
        precision=int(op.get("precision", 3)),
    )
    _replace_or_attach_path(scene, op, d, "foreshorten", node, parent)


@register_op("procedural_variation")
def _op_procedural_variation(scene: Scene, op: dict[str, Any]) -> None:
    build_procedural_variations(
        scene,
        str(op["target"]),
        count=int(op.get("count", 4)),
        spacing=op.get("spacing", [80.0, 0.0]),
        scale_jitter=float(op.get("scale_jitter", 0.12)),
        rotate_jitter_deg=float(op.get("rotate_jitter", 10.0)),
        lightness_jitter=float(op.get("lightness_jitter", 0.08)),
        seed=int(op.get("seed", 42)),
        id_prefix=op.get("id_prefix"),
    )


@register_op("unify_masses")
def _op_unify_masses(scene: Scene, op: dict[str, Any]) -> None:
    from vectorai.art.simplification import unify_masses
    from vectorai.model.style import Style

    targets = [str(t) for t in op["targets"]]
    style = Style.from_dict(op["style"]) if isinstance(op.get("style"), dict) else None
    unify_masses(
        scene,
        targets,
        str(op["id"]),
        style=style,
        remove_sources=bool(op.get("remove_sources", True)),
        layer_id=op.get("layer"),
        parent_id=op.get("parent"),
    )


@register_op("abstract_silhouette")
def _op_abstract_silhouette(scene: Scene, op: dict[str, Any]) -> None:
    from vectorai.art.simplification import node_to_abstract_path_d

    target_id = str(op["target"])
    ctx = scene.find_node_with_parent(target_id)
    if ctx is None:
        raise ValueError(f"abstract_silhouette target {target_id!r} not found")
    node, parent = ctx
    d = node_to_abstract_path_d(node, tolerance=float(op.get("tolerance", 3.0)))
    _replace_or_attach_path(scene, op, d, "abstract_silhouette", node, parent)


@register_op("shape_language")
def _op_shape_language(scene: Scene, op: dict[str, Any]) -> None:
    from vectorai.art.simplification import apply_shape_language

    target_id = str(op["target"])
    ctx = scene.find_node_with_parent(target_id)
    if ctx is None:
        raise ValueError(f"shape_language target {target_id!r} not found")
    node, parent = ctx
    ep = node_to_editable_path(node)
    d = apply_shape_language(
        ep.to_svg_d(),
        language=str(op.get("language", "round")),
        strength=float(op.get("strength", 0.5)),
        seed=int(op.get("seed", 42)),
        precision=int(op.get("precision", 2)),
    )
    _replace_or_attach_path(scene, op, d, "shape_language", node, parent)


@register_op("exaggerate_proportions")
def _op_exaggerate_proportions(scene: Scene, op: dict[str, Any]) -> None:
    from vectorai.art.simplification import exaggerate_proportions

    exaggerate_proportions(
        scene,
        str(op["target"]),
        scale_x=float(op.get("scale_x", 1.0)),
        scale_y=float(op.get("scale_y", 1.0)),
        skew_x=float(op.get("skew_x", 0.0)),
        pivot=str(op.get("pivot", "center")),
    )


@register_op("prune_details")
def _op_prune_details(scene: Scene, op: dict[str, Any]) -> None:
    from vectorai.art.simplification import prune_irrelevant_details

    prune_irrelevant_details(
        scene,
        min_visual_ratio=float(op.get("min_visual_ratio", 0.0015)),
        dry_run=bool(op.get("dry_run", False)),
    )


@register_op("organic_curve")
def _op_organic_curve(scene: Scene, op: dict[str, Any]) -> None:
    from vectorai.art.organic import organic_curve_d

    d = organic_curve_d(
        op["points"],
        closed=bool(op.get("closed", True)),
        smoothness=float(op.get("smoothness", 0.5)),
        irregularity=float(op.get("irregularity", 0.0)),
        frequency=float(op.get("frequency", 2.0)),
        seed=int(op.get("seed", 42)),
        scale_adaptive=bool(op.get("scale_adaptive", True)),
        precision=int(op.get("precision", 2)),
    )
    node = PathNode(**_common_node_kwargs(scene, op, "organic_curve"), d=d)
    _attach_node(scene, node, op)


@register_op("organic_blob")
def _op_organic_blob(scene: Scene, op: dict[str, Any]) -> None:
    from vectorai.art.organic import organic_blob_d

    d = organic_blob_d(
        float(op["cx"]),
        float(op["cy"]),
        float(op["rx"]),
        float(op["ry"]) if op.get("ry") is not None else None,
        lobes=int(op.get("lobes", 5)),
        irregularity=float(op.get("irregularity", 0.22)),
        asymmetry=float(op.get("asymmetry", 0.14)),
        rotation_deg=float(op.get("rotation_deg", 0.0)),
        seed=int(op.get("seed", 42)),
        precision=int(op.get("precision", 2)),
    )
    node = PathNode(**_common_node_kwargs(scene, op, "organic_blob"), d=d)
    _attach_node(scene, node, op)


@register_op("handcrafted_contour")
def _op_handcrafted_contour(scene: Scene, op: dict[str, Any]) -> None:
    from vectorai.art.organic import handcrafted_contour_d

    target_id = str(op["target"])
    ctx = scene.find_node_with_parent(target_id)
    if ctx is None:
        raise ValueError(f"handcrafted_contour target {target_id!r} not found")
    node, parent = ctx
    ep = node_to_editable_path(node)
    d = handcrafted_contour_d(
        ep.to_svg_d(),
        mode=str(op.get("mode", "painted")),
        intensity=float(op.get("intensity", 0.35)),
        frequency=float(op.get("frequency", 3.0)),
        seed=int(op.get("seed", 42)),
        scale_adaptive=bool(op.get("scale_adaptive", True)),
        samples=int(op.get("samples", 36)),
        precision=int(op.get("precision", 2)),
    )
    _replace_or_attach_path(scene, op, d, "handcrafted_contour", node, parent)


@register_op("deform_local")
def _op_deform_local(scene: Scene, op: dict[str, Any]) -> None:
    from vectorai.art.organic import deform_silhouette_local_d

    target_id = str(op["target"])
    ctx = scene.find_node_with_parent(target_id)
    if ctx is None:
        raise ValueError(f"deform_local target {target_id!r} not found")
    node, parent = ctx
    ep = node_to_editable_path(node)
    d = deform_silhouette_local_d(
        ep.to_svg_d(),
        focus_x=float(op["focus_x"]),
        focus_y=float(op["focus_y"]),
        radius=float(op["radius"]),
        dx=float(op["dx"]),
        dy=float(op["dy"]),
        samples=int(op.get("samples", 32)),
        precision=int(op.get("precision", 2)),
    )
    _replace_or_attach_path(scene, op, d, "deform_local", node, parent)


@register_op("painterly_stroke")
def _op_painterly_stroke(scene: Scene, op: dict[str, Any]) -> None:
    from vectorai.art.organic import painterly_stroke_d

    d = painterly_stroke_d(
        op["points"],
        base_width=float(op.get("base_width", 8.0)),
        taper_start=float(op.get("taper_start", 0.25)),
        taper_end=float(op.get("taper_end", 0.25)),
        cap_style=str(op.get("cap_style", "round")),
        wobble=float(op.get("wobble", 0.15)),
        seed=int(op.get("seed", 42)),
        precision=int(op.get("precision", 2)),
    )
    node = PathNode(**_common_node_kwargs(scene, op, "painterly_stroke"), d=d)
    _attach_node(scene, node, op)


@register_op("rubber_hose_limb")
def _op_rubber_hose_limb(scene: Scene, op: dict[str, Any]) -> None:
    from vectorai.art.character_rig import build_rubber_hose_limb

    limb_id = str(op.get("id") or scene.next_id("limb"))
    group = build_rubber_hose_limb(
        limb_id,
        op["start"],
        op["end"],
        bend=float(op.get("bend", 0.35)),
        bend_side=int(op.get("bend_side", 1)),
        thickness=float(op.get("thickness", 12.0)),
        stroke=str(op.get("stroke", "#1e293b")),
        end_cap_radius=float(op.get("end_cap_radius", 0.0)),
        end_cap_fill=op.get("end_cap_fill"),
        precision=int(op.get("precision", 2)),
    )
    _attach_node(scene, group, op)


@register_op("cartoon_eye_rig")
def _op_cartoon_eye_rig(scene: Scene, op: dict[str, Any]) -> None:
    from vectorai.art.character_rig import build_cartoon_eye_rig

    eye_id = str(op.get("id") or scene.next_id("eye"))
    group = build_cartoon_eye_rig(
        eye_id,
        float(op["cx"]),
        float(op["cy"]),
        float(op["rx"]),
        float(op["ry"]) if op.get("ry") is not None else None,
        pupil_rx=float(op["pupil_rx"]) if op.get("pupil_rx") is not None else None,
        pupil_ry=float(op["pupil_ry"]) if op.get("pupil_ry") is not None else None,
        gaze_x=float(op.get("gaze_x", 0.0)),
        gaze_y=float(op.get("gaze_y", 0.0)),
        blink=float(op.get("blink", 0.0)),
        lid_angle=float(op.get("lid_angle", 0.0)),
        sclera_fill=str(op.get("sclera_fill", "#ffffff")),
        pupil_fill=str(op.get("pupil_fill", "#1e293b")),
        lid_fill=str(op.get("lid_fill", "#f8d8c0")),
        stroke=op.get("stroke", "#1e293b"),
        stroke_width=float(op.get("stroke_width", 2.0)),
        highlight=bool(op.get("highlight", True)),
        precision=int(op.get("precision", 2)),
    )
    _attach_node(scene, group, op)


@register_op("expressive_brow")
def _op_expressive_brow(scene: Scene, op: dict[str, Any]) -> None:
    from vectorai.art.character_rig import build_expressive_brow

    brow_id = str(op.get("id") or scene.next_id("brow"))
    node = build_expressive_brow(
        brow_id,
        float(op["cx"]),
        float(op["cy"]),
        float(op["width"]),
        arch=float(op.get("arch", 0.2)),
        tilt_deg=float(op.get("tilt_deg", 0.0)),
        stroke=str(op.get("stroke", "#1e293b")),
        stroke_width=float(op.get("stroke_width", 3.5)),
        precision=int(op.get("precision", 2)),
    )
    _attach_node(scene, node, op)


@register_op("mouth_rig")
def _op_mouth_rig(scene: Scene, op: dict[str, Any]) -> None:
    from vectorai.art.character_rig import build_mouth_rig

    mouth_id = str(op.get("id") or scene.next_id("mouth"))
    if bool(op.get("replace", False)):
        existing = scene.find_node_with_parent(mouth_id)
        if existing is not None:
            old_node, parent = existing
            parent.children = [c for c in parent.children if c.id != old_node.id]
    group = build_mouth_rig(
        mouth_id,
        float(op["cx"]),
        float(op["cy"]),
        float(op["width"]),
        float(op.get("height", 12.0)),
        viseme=str(op.get("viseme", "smile")),
        cavity_fill=str(op.get("cavity_fill", "#7f1d1d")),
        tongue_fill=str(op.get("tongue_fill", "#f87171")),
        stroke=str(op.get("stroke", "#1e293b")),
        stroke_width=float(op.get("stroke_width", 2.5)),
        show_tongue=bool(op.get("show_tongue", True)),
        precision=int(op.get("precision", 2)),
    )
    _attach_node(scene, group, op)


@register_op("squash_stretch")
def _op_squash_stretch(scene: Scene, op: dict[str, Any]) -> None:
    from vectorai.art.character_rig import apply_squash_stretch

    apply_squash_stretch(
        scene,
        str(op["target"]),
        amount=float(op.get("amount", 0.2)),
        axis=str(op.get("axis", "vertical")),
        pivot=str(op.get("pivot", "bottom")),
    )


@register_op("set_pivot")
def _op_set_pivot(scene: Scene, op: dict[str, Any]) -> None:
    from vectorai.art.character_rig import set_anatomical_pivot

    set_anatomical_pivot(
        scene,
        str(op["target"]),
        pivot=str(op.get("pivot", "center")),
        x=float(op["x"]) if op.get("x") is not None else None,
        y=float(op["y"]) if op.get("y") is not None else None,
    )


@register_op("apply_identity_profile")
def _op_apply_identity_profile(scene: Scene, op: dict[str, Any]) -> None:
    from vectorai.color.profiles import (
        VisualIdentityProfile,
        apply_identity_profile,
        load_identity_profile,
    )

    if "profile_path" in op and op["profile_path"]:
        profile = load_identity_profile(str(op["profile_path"]))
    elif isinstance(op.get("profile"), dict):
        profile = VisualIdentityProfile.from_dict(op["profile"])
    else:
        raise ValueError("apply_identity_profile requires 'profile_path' or 'profile' dict")

    apply_identity_profile(
        scene,
        profile,
        remap_colors=bool(op.get("remap_colors", True)),
        preserve_colors=op.get("preserve_colors"),
        preserve_tags=op.get("preserve_tags"),
        preserve_ids=op.get("preserve_ids"),
    )


@register_op("remap_palette")
def _op_remap_palette(scene: Scene, op: dict[str, Any]) -> None:
    from vectorai.color.profiles import import_palette, remap_scene_to_palette

    palette = import_palette(op["palette"], max_colors=int(op.get("max_colors", 8)))
    remap_scene_to_palette(
        scene,
        palette,
        preserve_colors=op.get("preserve_colors"),
        preserve_tags=op.get("preserve_tags"),
        preserve_ids=op.get("preserve_ids"),
    )


@register_op("node_graph")
def _op_node_graph(scene: Scene, op: dict[str, Any]) -> None:
    from vectorai.art.tech_explainer import build_node_graph

    gid = str(op.get("id") or scene.next_id("graph"))
    group = build_node_graph(
        gid,
        op["nodes"],
        op.get("edges", []),
        node_radius=float(op.get("node_radius", 14.0)),
        node_fill=str(op.get("node_fill", "#38bdf8")),
        edge_stroke=str(op.get("edge_stroke", "#64748b")),
        edge_width=float(op.get("edge_width", 2.5)),
        curved=bool(op.get("curved", True)),
        precision=int(op.get("precision", 2)),
    )
    _attach_node(scene, group, op)


@register_op("git_timeline")
def _op_git_timeline(scene: Scene, op: dict[str, Any]) -> None:
    from vectorai.art.tech_explainer import build_git_timeline

    tid = str(op.get("id") or scene.next_id("git"))
    group = build_git_timeline(
        tid,
        op["branches"],
        origin_x=float(op.get("origin_x", 40.0)),
        origin_y=float(op.get("origin_y", 100.0)),
        step_x=float(op.get("step_x", 60.0)),
        lane_gap=float(op.get("lane_gap", 48.0)),
        commit_radius=float(op.get("commit_radius", 9.0)),
        stroke_width=float(op.get("stroke_width", 4.0)),
        precision=int(op.get("precision", 2)),
    )
    _attach_node(scene, group, op)


@register_op("data_flow_stream")
def _op_data_flow_stream(scene: Scene, op: dict[str, Any]) -> None:
    from vectorai.art.tech_explainer import build_data_flow_stream

    sid = str(op.get("id") or scene.next_id("stream"))
    group = build_data_flow_stream(
        sid,
        op["points"],
        packet_count=int(op.get("packet_count", 5)),
        packet_radius=float(op.get("packet_radius", 6.0)),
        packet_shape=str(op.get("packet_shape", "circle")),
        track_stroke=str(op.get("track_stroke", "#94a3b8")),
        track_width=float(op.get("track_width", 3.0)),
        packet_fill=str(op.get("packet_fill", "#f59e0b")),
        precision=int(op.get("precision", 2)),
    )
    _attach_node(scene, group, op)


@register_op("chart_primitive")
def _op_chart_primitive(scene: Scene, op: dict[str, Any]) -> None:
    from vectorai.art.tech_explainer import build_chart_primitive

    cid = str(op.get("id") or scene.next_id("chart"))
    group = build_chart_primitive(
        cid,
        [float(v) for v in op["values"]],
        kind=str(op.get("kind", "bar")),
        x=float(op.get("x", 40.0)),
        y=float(op.get("y", 40.0)),
        width=float(op.get("width", 240.0)),
        height=float(op.get("height", 140.0)),
        colors=op.get("colors"),
        precision=int(op.get("precision", 2)),
    )
    _attach_node(scene, group, op)


@register_op("soften_corners")
def _op_soften_corners(scene: Scene, op: dict[str, Any]) -> None:
    from vectorai.geometry.soft_corners import rounded_polygon_d
    from vectorai.model.nodes import PolygonNode, PolylineNode

    target_id = str(op["target"])
    ctx = scene.find_node_with_parent(target_id)
    if ctx is None:
        raise ValueError(f"soften_corners target {target_id!r} not found")
    node, parent = ctx
    radius = float(op.get("radius", 4.0))
    precision = int(op.get("precision", 2))
    if isinstance(node, (PolygonNode, PolylineNode)):
        pts = node.points
        closed = isinstance(node, PolygonNode)
    else:
        ep = node_to_editable_path(node)
        sp = ep.subpaths[0]
        pts = [seg.point_at(0.0) for seg in sp.segments]
        closed = sp.closed
    d = rounded_polygon_d(pts, radius=radius, closed=closed, precision=precision)
    _replace_or_attach_path(scene, op, d, "soften_corners", node, parent)


@register_op("silicone_limb")
def _op_silicone_limb(scene: Scene, op: dict[str, Any]) -> None:
    from vectorai.art.rig_motion import build_silicone_limb

    lid = str(op.get("id") or scene.next_id("limb"))
    group = build_silicone_limb(
        lid,
        op["root"],
        op["target"],
        rest_length=float(op["rest_length"]) if op.get("rest_length") is not None else None,
        bend_dir=int(op.get("bend_dir", 1)),
        roundness=float(op.get("roundness", 0.85)),
        thickness=float(op.get("thickness", 14.0)),
        stroke=str(op.get("stroke", "#1e293b")),
        precision=int(op.get("precision", 2)),
    )
    _attach_node(scene, group, op)


@register_op("pointing_arm")
def _op_pointing_arm(scene: Scene, op: dict[str, Any]) -> None:
    from vectorai.art.rig_motion import build_pointing_arm

    aid = str(op.get("id") or scene.next_id("arm"))
    group = build_pointing_arm(
        aid,
        op["shoulder"],
        op["target"],
        arm_length=float(op["arm_length"]) if op.get("arm_length") is not None else None,
        bend_dir=int(op.get("bend_dir", 1)),
        thickness=float(op.get("thickness", 12.0)),
        sleeve_color=str(op.get("sleeve_color", "#3b82f6")),
        hand_color=str(op.get("hand_color", "#ffd0c2")),
        hand_size=float(op.get("hand_size", 10.0)),
        precision=int(op.get("precision", 2)),
    )
    _attach_node(scene, group, op)


@register_op("flexible_tail")
def _op_flexible_tail(scene: Scene, op: dict[str, Any]) -> None:
    from vectorai.art.rig_motion import build_flexible_tail

    tid = str(op.get("id") or scene.next_id("tail"))
    node = build_flexible_tail(
        tid,
        op["base"],
        length=float(op.get("length", 80.0)),
        segments=int(op.get("segments", 8)),
        base_angle_deg=float(op.get("base_angle_deg", 180.0)),
        time_sec=float(op.get("time_sec", 0.0)),
        frequency=float(op.get("frequency", 1.5)),
        amplitude_deg=float(op.get("amplitude_deg", 28.0)),
        phase_lag=float(op.get("phase_lag", 0.65)),
        thickness=float(op.get("thickness", 10.0)),
        stroke=str(op.get("stroke", "#1e293b")),
        precision=int(op.get("precision", 2)),
    )
    _attach_node(scene, node, op)




