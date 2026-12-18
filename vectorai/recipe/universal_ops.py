"""Universal geometric recipe operations: curves, fillet/chamfer, path editing, deform, morph, symmetry, organic."""

from __future__ import annotations

import math
from typing import Any

from vectorai.geometry.curves import (
    bezier_path_d,
    chamfer_polygon_d,
    extrude_contour_paths,
    fillet_polygon_d,
    simplify_points,
    smooth_points_chaikin,
    spline_path_d,
    variable_stroke_path_d,
)
from vectorai.geometry.deform import (
    build_lattice_mapper,
    build_parametric_warp,
    deform_editable_path,
    morph_paths,
    node_to_editable_path,
    organic_blob_d,
    organic_branch_d,
    organic_wave_d,
    reflect_across_line,
    resample_subpath_uniform,
)
from vectorai.model.geometry import Point2D, Transform2D, points_to_path_d
from vectorai.model.nodes import GroupNode, PathNode
from vectorai.model.scene import Scene
from vectorai.recipe.composition import (
    _apply_world_transform,
    _clone_node_into,
    _find_node_context,
)
from vectorai.recipe.operations import (
    _attach_node,
    _common_node_kwargs,
    _extract_style,
    register_op,
)


def _extract_points_from_op_or_target(
    scene: Scene, op: dict[str, Any]
) -> tuple[list[Point2D], bool, Any, Any]:
    """Return (points, closed, source_node_or_None, source_parent_or_None)."""
    if "points" in op and op["points"] is not None:
        pts = [Point2D.from_any(p) for p in op["points"]]
        closed = bool(op.get("closed", True))
        return pts, closed, None, None
    target_id = str(op["target"])
    node, parent, _p_world = _find_node_context(scene, target_id)
    ep = node_to_editable_path(node)
    if not ep.subpaths:
        raise ValueError(f"Target {target_id!r} has no geometric subpaths")
    sp = ep.subpaths[0]
    pts = sp.sample_points(steps_per_seg=int(op.get("samples_per_segment", 8)))
    if sp.closed and len(pts) > 1 and pts[0].distance_to(pts[-1]) <= 1e-6:
        pts = pts[:-1]
    closed = bool(op.get("closed", sp.closed))
    return pts, closed, node, parent


def _replace_or_attach_path(
    scene: Scene,
    op: dict[str, Any],
    d: str,
    prefix: str,
    source_node: Any,
    source_parent: Any,
) -> PathNode:
    kwargs = _common_node_kwargs(scene, op, prefix)
    if not _extract_style(op).to_dict() and source_node is not None:
        kwargs["style"] = source_node.style.merged_with({})
    if source_node is not None and not bool(op.get("keep_source", False)):
        if "id" not in op:
            kwargs["id"] = source_node.id
        if "transform" not in op:
            kwargs["transform"] = source_node.transform
        scene.remove_node(source_node.id)
    node = PathNode(**kwargs, d=d)
    attach_op = dict(op)
    if attach_op.get("parent") is None and attach_op.get("layer") is None and source_parent is not None:
        attach_op["parent"] = source_parent.id
    _attach_node(scene, node, attach_op)
    return node


@register_op("bezier")
def _op_bezier(scene: Scene, op: dict[str, Any]) -> None:
    pts = [Point2D.from_any(p) for p in op["points"]]
    d = bezier_path_d(
        pts,
        degree=str(op.get("degree", "cubic")),
        closed=bool(op.get("closed", False)),
        precision=int(op.get("precision", 3)),
    )
    node = PathNode(**_common_node_kwargs(scene, op, "bezier"), d=d)
    _attach_node(scene, node, op)


@register_op("spline")
def _op_spline(scene: Scene, op: dict[str, Any]) -> None:
    pts = [Point2D.from_any(p) for p in op["points"]]
    d = spline_path_d(
        pts,
        mode=str(op.get("mode", "catmull_rom")),
        tension=float(op.get("tension", 0.25)),
        closed=bool(op.get("closed", False)),
        precision=int(op.get("precision", 3)),
    )
    node = PathNode(**_common_node_kwargs(scene, op, "spline"), d=d)
    _attach_node(scene, node, op)


@register_op("fillet")
def _op_fillet(scene: Scene, op: dict[str, Any]) -> None:
    pts, closed, src, parent = _extract_points_from_op_or_target(scene, op)
    d = fillet_polygon_d(
        pts,
        radius=float(op["radius"]),
        closed=closed,
        precision=int(op.get("precision", 3)),
    )
    _replace_or_attach_path(scene, op, d, "fillet", src, parent)


@register_op("chamfer")
def _op_chamfer(scene: Scene, op: dict[str, Any]) -> None:
    pts, closed, src, parent = _extract_points_from_op_or_target(scene, op)
    d = chamfer_polygon_d(
        pts,
        distance=float(op["distance"]),
        closed=closed,
        precision=int(op.get("precision", 3)),
    )
    _replace_or_attach_path(scene, op, d, "chamfer", src, parent)


@register_op("simplify")
def _op_simplify(scene: Scene, op: dict[str, Any]) -> None:
    pts, closed, src, parent = _extract_points_from_op_or_target(scene, op)
    reduced = simplify_points(pts, tolerance=float(op["tolerance"]))
    d = points_to_path_d(reduced, closed=closed, precision=int(op.get("precision", 3)))
    _replace_or_attach_path(scene, op, d, "simplified", src, parent)


@register_op("smooth")
def _op_smooth(scene: Scene, op: dict[str, Any]) -> None:
    pts, closed, src, parent = _extract_points_from_op_or_target(scene, op)
    smoothed = smooth_points_chaikin(
        pts,
        iterations=int(op.get("iterations", 2)),
        closed=closed,
    )
    d = points_to_path_d(smoothed, closed=closed, precision=int(op.get("precision", 3)))
    _replace_or_attach_path(scene, op, d, "smoothed", src, parent)


@register_op("extrude")
def _op_extrude(scene: Scene, op: dict[str, Any]) -> None:
    pts, closed, src, parent = _extract_points_from_op_or_target(scene, op)
    vec = op.get("vector", [op.get("dx", 16.0), op.get("dy", 16.0)])
    dx, dy = float(vec[0]), float(vec[1])
    side_ds, front_d = extrude_contour_paths(
        pts, dx, dy, closed=closed, precision=int(op.get("precision", 3))
    )
    group_kwargs = _common_node_kwargs(scene, op, "extrude")
    if src is not None and not bool(op.get("keep_source", False)):
        if "transform" not in op:
            group_kwargs["transform"] = src.transform
        scene.remove_node(src.id)
    grp = GroupNode(**group_kwargs)

    side_style = _extract_style({"fill": op.get("side_fill", "#475569"), "stroke": op.get("stroke"), "stroke_width": op.get("stroke_width")})
    front_fill = op.get("front_fill") or (src.style.fill if src is not None else "#cbd5e1")
    front_style = _extract_style({"fill": front_fill, "stroke": op.get("stroke"), "stroke_width": op.get("stroke_width")})

    for idx, sd in enumerate(side_ds):
        grp.children.append(PathNode(id=f"{grp.id}_side_{idx}", d=sd, style=side_style))
    grp.children.append(PathNode(id=f"{grp.id}_front", d=front_d, style=front_style))

    attach_op = dict(op)
    if attach_op.get("parent") is None and attach_op.get("layer") is None and parent is not None:
        attach_op["parent"] = parent.id
    _attach_node(scene, grp, attach_op)


@register_op("variable_stroke")
def _op_variable_stroke(scene: Scene, op: dict[str, Any]) -> None:
    if "target" in op and op["target"] is not None:
        node, parent, _ = _find_node_context(scene, str(op["target"]))
        ep = node_to_editable_path(node)
        if not ep.subpaths:
            raise ValueError(f"variable_stroke target {op['target']!r} is empty")
        sp = ep.subpaths[0]
        widths_raw = op["widths"]
        samples = len(widths_raw) if isinstance(widths_raw, list) else int(op.get("samples", 24))
        pts = resample_subpath_uniform(sp, samples)
        closed = bool(op.get("closed", sp.closed))
    else:
        pts = [Point2D.from_any(p) for p in op["points"]]
        closed = bool(op.get("closed", False))
        node, parent = None, None

    d = variable_stroke_path_d(
        pts,
        widths=op["widths"],
        cap=str(op.get("cap", "round")),
        closed=closed,
        precision=int(op.get("precision", 3)),
    )
    kwargs = _common_node_kwargs(scene, op, "vstroke")
    if closed and kwargs["style"].fill_rule is None:
        kwargs["style"] = kwargs["style"].merged_with({"fill_rule": "evenodd"})
    if node is not None and not bool(op.get("keep_source", True)):
        scene.remove_node(node.id)
    out = PathNode(**kwargs, d=d)
    attach_op = dict(op)
    if attach_op.get("parent") is None and attach_op.get("layer") is None and parent is not None:
        attach_op["parent"] = parent.id
    _attach_node(scene, out, attach_op)


@register_op("path_edit")
def _op_path_edit(scene: Scene, op: dict[str, Any]) -> None:
    target_id = str(op["target"])
    node, parent, _ = _find_node_context(scene, target_id)
    ep = node_to_editable_path(node)
    action = str(op["action"])
    subpath_idx = int(op.get("subpath", 0))

    if action == "move_anchor":
        ep.move_anchor(
            subpath_idx,
            int(op["anchor"]),
            Point2D.from_any(op["to"]),
            preserve_handles=bool(op.get("preserve_handles", True)),
        )
    elif action == "set_handle":
        ep.set_handle(
            subpath_idx,
            int(op["segment"]),
            str(op["handle"]),
            Point2D.from_any(op["to"]),
        )
    elif action == "insert_anchor":
        ep.insert_anchor(subpath_idx, int(op["segment"]), float(op.get("t", 0.5)))
    elif action == "delete_anchor":
        ep.delete_anchor(subpath_idx, int(op["anchor"]))
    elif action == "enforce_tangency":
        ep.enforce_tangency(subpath_idx, int(op["anchor"]), mode=str(op.get("mode", "smooth")))
    else:
        raise ValueError(
            f"Unsupported path_edit action {action!r}; expected move_anchor, set_handle, "
            "insert_anchor, delete_anchor, or enforce_tangency"
        )

    new_d = ep.to_svg_d(precision=int(op.get("precision", 3)))
    if isinstance(node, PathNode):
        node.d = new_d
    else:
        # Upgrade primitive in-place to PathNode preserving id, style, transform, parent
        replacement = PathNode(
            id=node.id,
            d=new_d,
            style=node.style,
            transform=node.transform,
            visible=node.visible,
            name=node.name,
            metadata=dict(node.metadata),
        )
        scene.remove_node(node.id)
        scene.add_node(replacement, parent_id=parent.id if parent is not None else None)


@register_op("symmetry")
def _op_symmetry(scene: Scene, op: dict[str, Any]) -> None:
    target_id = str(op["target"])
    mode = str(op["mode"])
    source, parent, _ = _find_node_context(scene, target_id)
    vp = scene.viewport_bbox
    prefix = str(op.get("id_prefix", f"{target_id}_sym_"))

    if mode == "horizontal":
        origin = float(op.get("origin", vp.cx))
        t = Transform2D.scale(-1.0, 1.0, cx=origin, cy=0.0)
        cloned = _clone_node_into(scene, source, parent, new_id=op.get("id") or f"{prefix}h")
        _, _, cp = _find_node_context(scene, cloned.id)
        _apply_world_transform(cloned, cp, t)
    elif mode == "vertical":
        origin = float(op.get("origin", vp.cy))
        t = Transform2D.scale(1.0, -1.0, cx=0.0, cy=origin)
        cloned = _clone_node_into(scene, source, parent, new_id=op.get("id") or f"{prefix}v")
        _, _, cp = _find_node_context(scene, cloned.id)
        _apply_world_transform(cloned, cp, t)
    elif mode == "custom":
        line = op["line"]
        p1, p2 = Point2D.from_any(line[0]), Point2D.from_any(line[1])
        t = reflect_across_line(p1, p2)
        cloned = _clone_node_into(scene, source, parent, new_id=op.get("id") or f"{prefix}c")
        _, _, cp = _find_node_context(scene, cloned.id)
        _apply_world_transform(cloned, cp, t)
    elif mode in ("radial", "dihedral"):
        count = int(op.get("count", 6))
        if count < 2:
            raise ValueError(f"symmetry {mode!r} requires count >= 2")
        center = op.get("center", [vp.cx, vp.cy])
        cx, cy = float(center[0]), float(center[1])
        step = 360.0 / count
        if mode == "dihedral":
            # First mirror across vertical line through center, then rotate both
            mir = _clone_node_into(scene, source, parent, new_id=f"{prefix}m0")
            _, _, mp = _find_node_context(scene, mir.id)
            _apply_world_transform(mir, mp, Transform2D.scale(-1.0, 1.0, cx=cx, cy=0.0))
            bases = [(source, "r"), (mir, "m")]
        else:
            bases = [(source, "r")]
        for i in range(1, count):
            ang = step * i
            for base_node, tag in bases:
                cloned = _clone_node_into(scene, base_node, parent, new_id=f"{prefix}{tag}{i}")
                _, _, cp = _find_node_context(scene, cloned.id)
                _apply_world_transform(cloned, cp, Transform2D.rotate(ang, cx=cx, cy=cy))
    else:
        raise ValueError(f"Unsupported symmetry mode {mode!r}; expected horizontal, vertical, custom, radial, or dihedral")


@register_op("repeat_along_path")
def _op_repeat_along_path(scene: Scene, op: dict[str, Any]) -> None:
    target_id = str(op["target"])
    path_id = str(op["path"])
    count = int(op["count"])
    if count < 1:
        raise ValueError(f"repeat_along_path count must be >= 1, got {count}")

    source, parent, src_parent_world = _find_node_context(scene, target_id)
    src_bbox = source.world_bbox(src_parent_world)
    if src_bbox is None:
        raise ValueError(f"repeat_along_path target {target_id!r} has no visible bounding box")

    path_node, _, path_parent_world = _find_node_context(scene, path_id)
    ep = node_to_editable_path(path_node)
    if not ep.subpaths:
        raise ValueError(f"repeat_along_path trajectory {path_id!r} is empty")
    sp = ep.subpaths[0]
    path_world = path_parent_world.compose(path_node.transform)

    start_t = float(op.get("start_t", 0.0))
    end_t = float(op.get("end_t", 1.0))
    align_tangent = bool(op.get("align_tangent", True))
    normal_offset = float(op.get("normal_offset", 0.0))
    prefix = str(op.get("id_prefix", f"{target_id}_path_"))

    for i in range(count):
        if count == 1:
            u = (start_t + end_t) * 0.5
        elif sp.closed and abs(end_t - start_t) >= 1.0 - 1e-6:
            u = start_t + (end_t - start_t) * (i / count)
        else:
            u = start_t + (end_t - start_t) * (i / (count - 1))

        local_pt, local_tan = sp.point_and_tangent_at_fraction(u)
        world_pt = path_world.apply(local_pt)
        world_pt2 = path_world.apply(Point2D(local_pt.x + local_tan.x, local_pt.y + local_tan.y))
        tdx, tdy = world_pt2.x - world_pt.x, world_pt2.y - world_pt.y
        tlen = math.hypot(tdx, tdy)
        ux, uy = (tdx / tlen, tdy / tlen) if tlen > 1e-9 else (1.0, 0.0)
        nx, ny = -uy, ux

        dest_x = world_pt.x + nx * normal_offset
        dest_y = world_pt.y + ny * normal_offset

        cloned = _clone_node_into(scene, source, parent, new_id=f"{prefix}{i}")
        _, _, cp = _find_node_context(scene, cloned.id)
        delta = Transform2D.translate(dest_x - src_bbox.cx, dest_y - src_bbox.cy)
        if align_tangent:
            angle_deg = math.degrees(math.atan2(uy, ux))
            delta = Transform2D.rotate(angle_deg, cx=dest_x, cy=dest_y).compose(delta)
        _apply_world_transform(cloned, cp, delta)

    if not bool(op.get("keep_source", False)):
        scene.remove_node(target_id)


@register_op("deform")
def _op_deform(scene: Scene, op: dict[str, Any]) -> None:
    target_id = str(op["target"])
    mode = str(op["mode"])
    node, parent, _ = _find_node_context(scene, target_id)
    ep = node_to_editable_path(node)
    bbox = ep.bbox()
    if bbox is None:
        raise ValueError(f"deform target {target_id!r} has empty geometry")

    if mode == "lattice":
        rows = int(op.get("rows", 3))
        cols = int(op.get("cols", 3))
        raw_offsets = op.get("offsets", {})
        offsets: dict[tuple[int, int], tuple[float, float]] = {}
        if isinstance(raw_offsets, dict):
            for key, val in raw_offsets.items():
                r_s, c_s = str(key).split(",")
                offsets[(int(r_s.strip()), int(c_s.strip()))] = (float(val[0]), float(val[1]))
        elif isinstance(raw_offsets, list):
            for entry in raw_offsets:
                offsets[(int(entry["row"]), int(entry["col"]))] = (float(entry["dx"]), float(entry["dy"]))
        mapper = build_lattice_mapper(bbox, rows, cols, offsets)
    else:
        mapper = build_parametric_warp(bbox, mode, op)

    warped = deform_editable_path(ep, mapper)
    d = warped.to_svg_d(precision=int(op.get("precision", 3)))
    _replace_or_attach_path(scene, op, d, f"deform_{mode}", node, parent)


@register_op("morph")
def _op_morph(scene: Scene, op: dict[str, Any]) -> None:
    node_a, parent_a, _ = _find_node_context(scene, str(op["source_a"]))
    node_b, _, _ = _find_node_context(scene, str(op["source_b"]))
    ep_a = node_to_editable_path(node_a)
    ep_b = node_to_editable_path(node_b)
    samples = int(op.get("samples", 64))
    smooth = bool(op.get("smooth", False))
    precision = int(op.get("precision", 3))

    if "steps" in op and op["steps"] is not None:
        steps = int(op["steps"])
        if steps < 1:
            raise ValueError(f"morph steps must be >= 1, got {steps}")
        prefix = str(op.get("id_prefix", "morph_"))
        for i in range(1, steps + 1):
            t = i / (steps + 1)
            d = morph_paths(ep_a, ep_b, t, samples=samples, smooth=smooth, precision=precision)
            step_op = dict(op, id=f"{prefix}{i}")
            kwargs = _common_node_kwargs(scene, step_op, "morph")
            if not _extract_style(op).to_dict():
                kwargs["style"] = node_a.style.merged_with({})
            attach_op = dict(step_op)
            if attach_op.get("parent") is None and attach_op.get("layer") is None and parent_a is not None:
                attach_op["parent"] = parent_a.id
            _attach_node(scene, PathNode(**kwargs, d=d), attach_op)
    else:
        t = float(op.get("t", 0.5))
        d = morph_paths(ep_a, ep_b, t, samples=samples, smooth=smooth, precision=precision)
        kwargs = _common_node_kwargs(scene, op, "morph")
        if not _extract_style(op).to_dict():
            kwargs["style"] = node_a.style.merged_with({})
        attach_op = dict(op)
        if attach_op.get("parent") is None and attach_op.get("layer") is None and parent_a is not None:
            attach_op["parent"] = parent_a.id
        _attach_node(scene, PathNode(**kwargs, d=d), attach_op)


@register_op("organic_shape")
def _op_organic_shape(scene: Scene, op: dict[str, Any]) -> None:
    kind = str(op.get("kind", "blob"))
    seed = int(op.get("seed", 42))
    precision = int(op.get("precision", 3))
    if kind == "blob":
        d = organic_blob_d(
            cx=float(op["cx"]),
            cy=float(op["cy"]),
            radius=float(op["r"]),
            lobes=int(op.get("lobes", 5)),
            irregularity=float(op.get("irregularity", 0.22)),
            samples=int(op.get("samples", 24)),
            seed=seed,
            precision=precision,
        )
    elif kind == "wave":
        d = organic_wave_d(
            x0=float(op["x0"]),
            y0=float(op["y0"]),
            x1=float(op["x1"]),
            y1=float(op["y1"]),
            amplitude=float(op.get("amplitude", 20.0)),
            cycles=float(op.get("cycles", 2.5)),
            irregularity=float(op.get("irregularity", 0.25)),
            samples=int(op.get("samples", 24)),
            seed=seed,
            precision=precision,
        )
    elif kind == "branch":
        d = organic_branch_d(
            x=float(op["x"]),
            y=float(op["y"]),
            length=float(op["length"]),
            angle_deg=float(op.get("angle", -90.0)),
            depth=int(op.get("depth", 4)),
            spread_deg=float(op.get("spread", 28.0)),
            decay=float(op.get("decay", 0.72)),
            seed=seed,
            precision=precision,
        )
    else:
        raise ValueError(f"Unsupported organic_shape kind {kind!r}; expected 'blob', 'wave', or 'branch'")

    node = PathNode(**_common_node_kwargs(scene, op, f"organic_{kind}"), d=d)
    _attach_node(scene, node, op)


@register_op("compound_path")
def _op_compound_path(scene: Scene, op: dict[str, Any]) -> None:
    subpath_ds: list[str] = []
    first_node = None
    first_parent = None
    targets = op.get("targets", [])
    for tid in targets:
        node, parent, _ = _find_node_context(scene, str(tid))
        if first_node is None:
            first_node, first_parent = node, parent
        ep = node_to_editable_path(node)
        subpath_ds.append(ep.to_svg_d(precision=int(op.get("precision", 3))))
    for raw_d in op.get("subpaths", []):
        subpath_ds.append(str(raw_d))
    if not subpath_ds:
        raise ValueError("compound_path requires non-empty 'targets' or 'subpaths'")

    kwargs = _common_node_kwargs(scene, op, "compound")
    if not _extract_style(op).to_dict() and first_node is not None:
        kwargs["style"] = first_node.style.merged_with({})
    if kwargs["style"].fill_rule is None:
        kwargs["style"] = kwargs["style"].merged_with({"fill_rule": str(op.get("fill_rule", "evenodd"))})

    if not bool(op.get("keep_sources", False)):
        for tid in targets:
            if scene.find_node(str(tid)) is not None:
                scene.remove_node(str(tid))

    attach_op = dict(op)
    if attach_op.get("parent") is None and attach_op.get("layer") is None and first_parent is not None:
        attach_op["parent"] = first_parent.id
    _attach_node(scene, PathNode(**kwargs, d=" ".join(subpath_ds)), attach_op)
