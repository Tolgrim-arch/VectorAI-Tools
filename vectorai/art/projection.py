"""Isometric, orthographic, and conic perspective projections, foreshortening, and procedural variations."""

from __future__ import annotations

import math
import random
from collections.abc import Sequence
from typing import Any

from vectorai.art.shading import adjust_color
from vectorai.geometry.deform import deform_editable_path, node_to_editable_path
from vectorai.model.geometry import BBox, Point2D, Transform2D
from vectorai.model.nodes import GroupNode, PolygonNode
from vectorai.model.scene import Scene
from vectorai.model.style import Style

Vec3 = tuple[float, float, float]


def _rotate_3d(p: Vec3, yaw_deg: float, pitch_deg: float, roll_deg: float) -> Vec3:
    x, y, z = p
    # Yaw around Y
    ry = math.radians(yaw_deg)
    cy, sy = math.cos(ry), math.sin(ry)
    x, z = x * cy + z * sy, -x * sy + z * cy
    # Pitch around X
    rx = math.radians(pitch_deg)
    cx, sx = math.cos(rx), math.sin(rx)
    y, z = y * cx - z * sx, y * sx + z * cx
    # Roll around Z
    rz = math.radians(roll_deg)
    cz, sz = math.cos(rz), math.sin(rz)
    x, y = x * cz - y * sz, x * sz + y * cz
    return (x, y, z)


def _project_point(
    p: Vec3,
    *,
    mode: str,
    origin: tuple[float, float],
    scale: float,
    focal_length: float,
    camera_z: float,
) -> tuple[Point2D, float]:
    x, y, z = p
    ox, oy = origin
    if mode == "orthographic":
        return Point2D(ox + x * scale, oy - y * scale), z
    if mode == "isometric":
        # Classic 30-degree isometric basis
        cos30 = math.cos(math.radians(30.0))
        sin30 = 0.5
        px = ox + (x - z) * cos30 * scale
        py = oy + ((x + z) * sin30 - y) * scale
        return Point2D(px, py), (x + z - y)
    if mode == "conic":
        depth = max(10.0, camera_z - z)
        factor = (focal_length / depth) * scale
        return Point2D(ox + x * factor, oy - y * factor), z
    raise ValueError(f"Unsupported projection mode {mode!r}; expected 'orthographic', 'isometric', or 'conic'")


def _solid_mesh(solid: str, size: Sequence[float]) -> tuple[list[Vec3], list[list[int]]]:
    sx = float(size[0]) * 0.5
    sy = float(size[1] if len(size) > 1 else size[0]) * 0.5
    sz = float(size[2] if len(size) > 2 else size[0]) * 0.5

    if solid == "box":
        verts: list[Vec3] = [
            (-sx, -sy, -sz), (sx, -sy, -sz), (sx, sy, -sz), (-sx, sy, -sz),
            (-sx, -sy, sz), (sx, -sy, sz), (sx, sy, sz), (-sx, sy, sz),
        ]
        faces = [
            [0, 3, 2, 1],  # back
            [4, 5, 6, 7],  # front
            [0, 1, 5, 4],  # bottom
            [2, 3, 7, 6],  # top
            [0, 4, 7, 3],  # left
            [1, 2, 6, 5],  # right
        ]
        return verts, faces

    if solid == "pyramid":
        verts = [
            (-sx, -sy, -sz), (sx, -sy, -sz), (sx, -sy, sz), (-sx, -sy, sz),
            (0.0, sy, 0.0),
        ]
        faces = [
            [0, 1, 2, 3],
            [0, 4, 1],
            [1, 4, 2],
            [2, 4, 3],
            [3, 4, 0],
        ]
        return verts, faces

    if solid == "prism":
        sides = 6
        verts = []
        for y in (-sy, sy):
            for i in range(sides):
                ang = 2.0 * math.pi * i / sides
                verts.append((sx * math.cos(ang), y, sz * math.sin(ang)))
        faces = [
            list(range(sides - 1, -1, -1)),
            list(range(sides, 2 * sides)),
        ]
        for i in range(sides):
            j = (i + 1) % sides
            faces.append([i, j, sides + j, sides + i])
        return verts, faces

    raise ValueError(f"Unsupported 3D solid {solid!r}; expected 'box', 'pyramid', or 'prism'")


def _face_normal(pts: list[Vec3]) -> Vec3:
    if len(pts) < 3:
        return (0.0, 0.0, 1.0)
    a, b, c = pts[0], pts[1], pts[2]
    ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
    vx, vy, vz = c[0] - a[0], c[1] - a[1], c[2] - a[2]
    nx = uy * vz - uz * vy
    ny = uz * vx - ux * vz
    nz = ux * vy - uy * vx
    ln = math.sqrt(nx * nx + ny * ny + nz * nz)
    return (nx / ln, ny / ln, nz / ln) if ln > 1e-9 else (0.0, 0.0, 1.0)


def build_projected_3d(
    scene: Scene,
    *,
    mode: str = "isometric",
    solid: str | None = None,
    size: Sequence[float] = (100.0, 100.0, 100.0),
    vertices: Sequence[Sequence[float]] | None = None,
    faces: Sequence[Sequence[int]] | None = None,
    origin: Sequence[float] = (256.0, 256.0),
    yaw: float = 0.0,
    pitch: float = 0.0,
    roll: float = 0.0,
    scale: float = 1.0,
    focal_length: float = 360.0,
    camera_z: float = 360.0,
    base_color: str = "#64748b",
    light_dir_3d: Sequence[float] = (-0.5, 0.8, 0.6),
    stroke: str | None = "#0f172a",
    stroke_width: float = 1.5,
    group_id: str | None = None,
    layer_id: str | None = None,
    parent_id: str | None = None,
) -> GroupNode:
    """Project a 3D mesh or parametric solid into painter-sorted, directionally shaded 2D vector polygons."""
    if solid is not None:
        verts_3d, face_indices = _solid_mesh(solid, size)
    elif vertices is not None and faces is not None:
        verts_3d = [(float(v[0]), float(v[1]), float(v[2])) for v in vertices]
        face_indices = [[int(idx) for idx in f] for f in faces]
    else:
        raise ValueError("project_3d requires either 'solid' or both 'vertices' and 'faces'")

    rotated = [_rotate_3d(v, yaw, pitch, roll) for v in verts_3d]
    lx, ly, lz = float(light_dir_3d[0]), float(light_dir_3d[1]), float(light_dir_3d[2])
    llen = math.sqrt(lx * lx + ly * ly + lz * lz) or 1.0
    lx, ly, lz = lx / llen, ly / llen, lz / llen

    projected_faces: list[tuple[float, int, list[Point2D], str]] = []
    orig_xy = (float(origin[0]), float(origin[1]))

    for f_idx, idxs in enumerate(face_indices):
        f_verts = [rotated[i] for i in idxs]
        proj_pts: list[Point2D] = []
        depths: list[float] = []
        for v in f_verts:
            p2, depth = _project_point(
                v,
                mode=mode,
                origin=orig_xy,
                scale=scale,
                focal_length=focal_length,
                camera_z=camera_z,
            )
            proj_pts.append(p2)
            depths.append(depth)

        # Back-face culling via 2D signed area in SVG y-down coordinates
        area2 = sum(
            proj_pts[i].x * proj_pts[(i + 1) % len(proj_pts)].y
            - proj_pts[(i + 1) % len(proj_pts)].x * proj_pts[i].y
            for i in range(len(proj_pts))
        )
        if area2 > 0.0:
            # Back-facing polygon for standard CCW 3D winding
            continue

        nx, ny, nz = _face_normal(f_verts)
        ndotl = max(-1.0, min(1.0, nx * lx + ny * ly + nz * lz))
        shade_delta = ndotl * 0.24
        face_color = adjust_color(base_color, lightness_delta=shade_delta)
        avg_depth = sum(depths) / len(depths)
        projected_faces.append((avg_depth, f_idx, proj_pts, face_color))

    # Painter's algorithm: draw farthest faces first
    projected_faces.sort(key=lambda item: item[0])

    gid = group_id or scene.next_id(f"proj_{mode}")
    grp = GroupNode(
        id=gid,
        name=f"3D Projection ({mode})",
        tags=["projection", f"projection:{mode}"],
    )
    for _depth, f_idx, pts, color in projected_faces:
        grp.children.append(
            PolygonNode(
                id=f"{gid}_f{f_idx}",
                points=pts,
                style=Style(
                    fill=color,
                    stroke=stroke,
                    stroke_width=stroke_width if stroke else None,
                    stroke_linejoin="round" if stroke else None,
                ),
            )
        )

    scene.add_node(grp, layer_id=layer_id or "main", parent_id=parent_id)
    return grp


def foreshorten_path_d(
    bbox: BBox,
    path_node_or_ep: Any,
    *,
    top_scale: float = 0.72,
    bottom_scale: float = 1.0,
    left_scale: float = 1.0,
    right_scale: float = 1.0,
    compress_y: float = 1.0,
    compress_x: float = 1.0,
    precision: int = 3,
) -> str:
    """Apply projective foreshortening to any EditablePath or geometric node."""
    ep = path_node_or_ep if hasattr(path_node_or_ep, "subpaths") else node_to_editable_path(path_node_or_ep)
    w = bbox.width if bbox.width > 1e-9 else 1.0
    h = bbox.height if bbox.height > 1e-9 else 1.0
    cx, cy = bbox.cx, bbox.cy

    def _warp(pt: Point2D) -> Point2D:
        u = max(0.0, min(1.0, (pt.x - bbox.min_x) / w))
        v = max(0.0, min(1.0, (pt.y - bbox.min_y) / h))
        sx = top_scale + (bottom_scale - top_scale) * v
        sy = left_scale + (right_scale - left_scale) * u
        nx = cx + (pt.x - cx) * sx * compress_x
        ny = cy + (pt.y - cy) * sy * compress_y
        return Point2D(nx, ny)

    return deform_editable_path(ep, _warp).to_svg_d(precision=precision)


def build_procedural_variations(
    scene: Scene,
    target_id: str,
    *,
    count: int = 4,
    spacing: Sequence[float] = (80.0, 0.0),
    scale_jitter: float = 0.12,
    rotate_jitter_deg: float = 10.0,
    lightness_jitter: float = 0.08,
    seed: int = 42,
    id_prefix: str | None = None,
) -> list[str]:
    """Generate `count` deterministic procedural variations of any target node."""
    from vectorai.recipe.composition import (
        _apply_world_transform,
        _clone_node_into,
        _find_node_context,
    )

    if count < 1:
        raise ValueError(f"procedural_variation count must be >= 1, got {count}")
    source, parent, p_world = _find_node_context(scene, target_id)
    src_bbox = source.world_bbox(p_world)
    if src_bbox is None:
        raise ValueError(f"procedural_variation target {target_id!r} has empty bounding box")

    rng = random.Random(seed)
    dx, dy = float(spacing[0]), float(spacing[1])
    prefix = id_prefix or f"{target_id}_var_"
    created: list[str] = []

    for i in range(1, count + 1):
        cloned = _clone_node_into(scene, source, parent, new_id=f"{prefix}{i}")
        sc = max(0.2, 1.0 + rng.uniform(-scale_jitter, scale_jitter))
        rot = rng.uniform(-rotate_jitter_deg, rotate_jitter_deg)
        delta = (
            Transform2D.translate(dx * i, dy * i)
            .compose(Transform2D.rotate(rot, cx=src_bbox.cx, cy=src_bbox.cy))
            .compose(Transform2D.scale(sc, sc, cx=src_bbox.cx, cy=src_bbox.cy))
        )
        _, _, cp = _find_node_context(scene, cloned.id)
        _apply_world_transform(cloned, cp, delta)

        if lightness_jitter > 0 and cloned.style.fill and cloned.style.fill.startswith("#"):
            shifted = adjust_color(
                cloned.style.fill,
                lightness_delta=rng.uniform(-lightness_jitter, lightness_jitter),
            )
            cloned.style = cloned.style.merged_with({"fill": shifted})
        created.append(cloned.id)

    return created
