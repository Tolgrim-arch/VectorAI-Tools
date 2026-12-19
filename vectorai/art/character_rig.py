"""Specialized cartoon, mascot, and motion-graphics character rigging utilities.

Provides template-free, composable building blocks for arbitrary character silhouettes:
- Rubber-hose flexible limbs with anatomical pivots
- Independent eye/pupil/eyelid rigs with gaze and blink control
- Expressive eyebrows and interchangeable mouth visemes for basic lip sync
- Volume-preserving squash and stretch around semantic/anatomical pivots
- Multi-variant expression and lip-sync export with persistent semantic IDs
"""

from __future__ import annotations

import copy
import json
import math
from pathlib import Path
from typing import Any

from vectorai.model.geometry import Point2D, Transform2D, fmt_num
from vectorai.model.nodes import CircleNode, EllipseNode, GroupNode, PathNode, VectorNode
from vectorai.model.scene import Scene
from vectorai.model.style import Style

VALID_VISEMES = frozenset(
    {
        "closed",
        "neutral",
        "smile",
        "frown",
        "open_a",
        "open_e",
        "open_o",
        "open_u",
        "m_b_p",
        "f_v",
        "surprised",
        "smirk",
    }
)


def _node_bbox_center_and_bounds(node: VectorNode) -> tuple[float, float, float, float]:
    bb = node.world_bbox()
    if bb is None:
        return (0.0, 0.0, 0.0, 0.0)
    return (bb.min_x, bb.min_y, bb.max_x, bb.max_y)


def resolve_semantic_pivot(
    node: VectorNode,
    *,
    pivot: str = "center",
    x: float | None = None,
    y: float | None = None,
) -> tuple[float, float]:
    """Resolve an anatomical pivot coordinate from explicit (x, y), stored metadata, or bbox anchor."""
    if x is not None and y is not None:
        return (float(x), float(y))
    if pivot == "stored" and isinstance(node.metadata.get("pivot"), list) and len(node.metadata["pivot"]) == 2:
        return (float(node.metadata["pivot"][0]), float(node.metadata["pivot"][1]))
    min_x, min_y, max_x, max_y = _node_bbox_center_and_bounds(node)
    cx = (min_x + max_x) * 0.5
    cy = (min_y + max_y) * 0.5
    anchors = {
        "center": (cx, cy),
        "bottom": (cx, max_y),
        "top": (cx, min_y),
        "left": (min_x, cy),
        "right": (max_x, cy),
        "bottom_left": (min_x, max_y),
        "bottom_right": (max_x, max_y),
        "top_left": (min_x, min_y),
        "top_right": (max_x, min_y),
    }
    return anchors.get(pivot, (cx, cy))


def set_anatomical_pivot(
    scene: Scene,
    target_id: str,
    *,
    pivot: str = "center",
    x: float | None = None,
    y: float | None = None,
) -> tuple[float, float]:
    """Store an explicit anatomical pivot on a node or group for animation rigging."""
    node = scene.find_node(target_id)
    if node is None:
        raise ValueError(f"set_anatomical_pivot target {target_id!r} not found")
    px, py = resolve_semantic_pivot(node, pivot=pivot, x=x, y=y)
    node.metadata["pivot"] = [round(px, 3), round(py, 3)]
    node.metadata["transform_origin"] = f"{fmt_num(px, 2)}px {fmt_num(py, 2)}px"
    return (px, py)


def rubber_hose_limb_d(
    start: list[float] | tuple[float, float] | Point2D,
    end: list[float] | tuple[float, float] | Point2D,
    *,
    bend: float = 0.35,
    bend_side: int = 1,
    precision: int = 2,
) -> str:
    """Build a smooth C1 rubber-hose limb centerline path from start to end with controllable bend."""
    p0 = start if isinstance(start, Point2D) else Point2D(float(start[0]), float(start[1]))
    p3 = end if isinstance(end, Point2D) else Point2D(float(end[0]), float(end[1]))
    dx, dy = p3.x - p0.x, p3.y - p0.y
    length = math.hypot(dx, dy) or 1.0
    nx, ny = (-dy / length) * (1 if bend_side >= 0 else -1), (dx / length) * (1 if bend_side >= 0 else -1)
    offset = length * float(bend)

    c1 = Point2D(p0.x + dx * 0.33 + nx * offset, p0.y + dy * 0.33 + ny * offset)
    c2 = Point2D(p0.x + dx * 0.67 + nx * offset, p0.y + dy * 0.67 + ny * offset)
    return (
        f"M {fmt_num(p0.x, precision)} {fmt_num(p0.y, precision)} "
        f"C {fmt_num(c1.x, precision)} {fmt_num(c1.y, precision)} "
        f"{fmt_num(c2.x, precision)} {fmt_num(c2.y, precision)} "
        f"{fmt_num(p3.x, precision)} {fmt_num(p3.y, precision)}"
    )


def build_rubber_hose_limb(
    limb_id: str,
    start: list[float] | tuple[float, float],
    end: list[float] | tuple[float, float],
    *,
    bend: float = 0.35,
    bend_side: int = 1,
    thickness: float = 12.0,
    stroke: str = "#1e293b",
    end_cap_radius: float = 0.0,
    end_cap_fill: str | None = None,
    precision: int = 2,
) -> GroupNode:
    """Create a semantic rubber-hose limb GroupNode with anatomical pivot at start and optional hand/foot cap."""
    d = rubber_hose_limb_d(start, end, bend=bend, bend_side=bend_side, precision=precision)
    limb_path = PathNode(
        id=f"{limb_id}_path",
        d=d,
        style=Style(
            fill="none",
            stroke=stroke,
            stroke_width=max(1.0, float(thickness)),
            stroke_linecap="round",
            stroke_linejoin="round",
        ),
    )
    children: list[VectorNode] = [limb_path]
    if end_cap_radius > 0:
        children.append(
            CircleNode(
                id=f"{limb_id}_end",
                cx=float(end[0]),
                cy=float(end[1]),
                r=float(end_cap_radius),
                style=Style(fill=end_cap_fill or stroke, stroke="none"),
            )
        )
    return GroupNode(
        id=limb_id,
        children=children,
        tags=["limb", "rubber_hose"],
        metadata={
            "pivot": [round(float(start[0]), 3), round(float(start[1]), 3)],
            "transform_origin": f"{fmt_num(float(start[0]), 2)}px {fmt_num(float(start[1]), 2)}px",
            "end_point": [round(float(end[0]), 3), round(float(end[1]), 3)],
        },
    )


def build_cartoon_eye_rig(
    eye_id: str,
    cx: float,
    cy: float,
    rx: float,
    ry: float | None = None,
    *,
    pupil_rx: float | None = None,
    pupil_ry: float | None = None,
    gaze_x: float = 0.0,
    gaze_y: float = 0.0,
    blink: float = 0.0,
    lid_angle: float = 0.0,
    sclera_fill: str = "#ffffff",
    pupil_fill: str = "#1e293b",
    lid_fill: str = "#f8d8c0",
    stroke: str | None = "#1e293b",
    stroke_width: float = 2.0,
    highlight: bool = True,
    precision: int = 2,
) -> GroupNode:
    """Build an independent cartoon eye rig with sclera, movable pupil, optional highlight, and eyelid blink."""
    erx = max(2.0, float(rx))
    ery = max(2.0, float(ry if ry is not None else rx))
    prx = max(1.0, float(pupil_rx if pupil_rx is not None else erx * 0.42))
    pry = max(1.0, float(pupil_ry if pupil_ry is not None else ery * 0.45))

    gx = max(-1.0, min(1.0, float(gaze_x)))
    gy = max(-1.0, min(1.0, float(gaze_y)))
    max_dx = max(0.0, erx - prx - 1.0)
    max_dy = max(0.0, ery - pry - 1.0)
    px = cx + gx * max_dx
    py = cy + gy * max_dy

    blink_clamped = max(0.0, min(1.0, float(blink)))

    sclera = EllipseNode(
        id=f"{eye_id}_sclera",
        cx=cx,
        cy=cy,
        rx=erx,
        ry=ery,
        style=Style(
            fill=sclera_fill,
            stroke=stroke if stroke else "none",
            stroke_width=stroke_width if stroke else None,
        ),
    )

    pupil_children: list[VectorNode] = [
        EllipseNode(
            id=f"{eye_id}_pupil_core",
            cx=px,
            cy=py,
            rx=prx,
            ry=pry,
            style=Style(fill=pupil_fill, stroke="none"),
        )
    ]
    if highlight and blink_clamped < 0.85:
        hr = max(1.0, min(prx, pry) * 0.32)
        pupil_children.append(
            CircleNode(
                id=f"{eye_id}_highlight",
                cx=px - prx * 0.28,
                cy=py - pry * 0.28,
                r=hr,
                style=Style(fill="#ffffff", stroke="none"),
            )
        )

    pupil_group = GroupNode(
        id=f"{eye_id}_pupil",
        children=pupil_children,
        tags=["pupil"],
        metadata={"gaze": [round(gx, 3), round(gy, 3)]},
    )

    children: list[VectorNode] = [sclera, pupil_group]

    if blink_clamped > 0.01:
        # Upper eyelid covering top fraction of the eye ellipse
        lid_y = (cy - ery) + (2.0 * ery * blink_clamped)
        tilt_dy = math.tan(math.radians(max(-25.0, min(25.0, float(lid_angle))))) * erx
        ly_left = lid_y - tilt_dy
        ly_right = lid_y + tilt_dy
        lid_d = (
            f"M {fmt_num(cx - erx - 1, precision)} {fmt_num(cy - ery - 1, precision)} "
            f"L {fmt_num(cx + erx + 1, precision)} {fmt_num(cy - ery - 1, precision)} "
            f"L {fmt_num(cx + erx + 1, precision)} {fmt_num(ly_right, precision)} "
            f"Q {fmt_num(cx, precision)} {fmt_num(lid_y + ery * 0.12 * (1.0 - blink_clamped), precision)} "
            f"{fmt_num(cx - erx - 1, precision)} {fmt_num(ly_left, precision)} Z"
        )
        children.append(
            PathNode(
                id=f"{eye_id}_eyelid",
                d=lid_d,
                style=Style(
                    fill=lid_fill,
                    stroke=stroke if stroke else "none",
                    stroke_width=stroke_width * 0.8 if stroke else None,
                ),
                tags=["eyelid"],
            )
        )

    return GroupNode(
        id=eye_id,
        children=children,
        tags=["eye", "face_rig"],
        metadata={
            "pivot": [round(cx, 3), round(cy, 3)],
            "transform_origin": f"{fmt_num(cx, 2)}px {fmt_num(cy, 2)}px",
            "blink": round(blink_clamped, 3),
        },
    )


def expressive_brow_d(
    cx: float,
    cy: float,
    width: float,
    *,
    arch: float = 0.2,
    tilt_deg: float = 0.0,
    precision: int = 2,
) -> str:
    """Build an expressive eyebrow curve with controllable arch and emotional tilt."""
    hw = max(2.0, float(width) * 0.5)
    rad = math.radians(float(tilt_deg))
    cos_a, sin_a = math.cos(rad), math.sin(rad)

    def _rot(lx: float, ly: float) -> tuple[float, float]:
        return (cx + lx * cos_a - ly * sin_a, cy + lx * sin_a + ly * cos_a)

    x1, y1 = _rot(-hw, 0.0)
    xc, yc = _rot(0.0, -float(arch) * hw)
    x2, y2 = _rot(hw, 0.0)
    return (
        f"M {fmt_num(x1, precision)} {fmt_num(y1, precision)} "
        f"Q {fmt_num(xc, precision)} {fmt_num(yc, precision)} "
        f"{fmt_num(x2, precision)} {fmt_num(y2, precision)}"
    )


def build_expressive_brow(
    brow_id: str,
    cx: float,
    cy: float,
    width: float,
    *,
    arch: float = 0.2,
    tilt_deg: float = 0.0,
    stroke: str = "#1e293b",
    stroke_width: float = 3.5,
    precision: int = 2,
) -> PathNode:
    """Create an expressive eyebrow PathNode with semantic pivot metadata."""
    d = expressive_brow_d(cx, cy, width, arch=arch, tilt_deg=tilt_deg, precision=precision)
    return PathNode(
        id=brow_id,
        d=d,
        style=Style(fill="none", stroke=stroke, stroke_width=stroke_width, stroke_linecap="round"),
        tags=["eyebrow", "face_rig"],
        metadata={
            "pivot": [round(cx, 3), round(cy, 3)],
            "transform_origin": f"{fmt_num(cx, 2)}px {fmt_num(cy, 2)}px",
        },
    )


def mouth_viseme_d(
    cx: float,
    cy: float,
    width: float,
    height: float = 12.0,
    *,
    viseme: str = "smile",
    precision: int = 2,
) -> tuple[str, bool]:
    """Return (svg_path_d, is_open_cavity) for a named mouth expression or lip-sync viseme."""
    v = viseme.strip().lower()
    if v not in VALID_VISEMES:
        raise ValueError(f"Unknown viseme {viseme!r}; expected one of {sorted(VALID_VISEMES)}")
    hw = max(2.0, float(width) * 0.5)
    hh = max(2.0, float(height) * 0.5)

    if v in {"closed", "neutral", "m_b_p"}:
        curve = 0.0 if v != "m_b_p" else hh * 0.15
        d = (
            f"M {fmt_num(cx - hw, precision)} {fmt_num(cy, precision)} "
            f"Q {fmt_num(cx, precision)} {fmt_num(cy + curve, precision)} "
            f"{fmt_num(cx + hw, precision)} {fmt_num(cy, precision)}"
        )
        return (d, False)
    if v == "smile":
        d = (
            f"M {fmt_num(cx - hw, precision)} {fmt_num(cy - hh * 0.2, precision)} "
            f"Q {fmt_num(cx, precision)} {fmt_num(cy + hh * 1.1, precision)} "
            f"{fmt_num(cx + hw, precision)} {fmt_num(cy - hh * 0.2, precision)}"
        )
        return (d, False)
    if v == "frown":
        d = (
            f"M {fmt_num(cx - hw, precision)} {fmt_num(cy + hh * 0.35, precision)} "
            f"Q {fmt_num(cx, precision)} {fmt_num(cy - hh * 0.9, precision)} "
            f"{fmt_num(cx + hw, precision)} {fmt_num(cy + hh * 0.35, precision)}"
        )
        return (d, False)
    if v == "smirk":
        d = (
            f"M {fmt_num(cx - hw * 0.9, precision)} {fmt_num(cy + hh * 0.1, precision)} "
            f"Q {fmt_num(cx + hw * 0.2, precision)} {fmt_num(cy + hh * 0.45, precision)} "
            f"{fmt_num(cx + hw, precision)} {fmt_num(cy - hh * 0.45, precision)}"
        )
        return (d, False)
    if v == "f_v":
        d = (
            f"M {fmt_num(cx - hw * 0.9, precision)} {fmt_num(cy - hh * 0.15, precision)} "
            f"Q {fmt_num(cx, precision)} {fmt_num(cy + hh * 0.35, precision)} "
            f"{fmt_num(cx + hw * 0.9, precision)} {fmt_num(cy - hh * 0.15, precision)} "
            f"Q {fmt_num(cx, precision)} {fmt_num(cy + hh * 0.1, precision)} "
            f"{fmt_num(cx - hw * 0.9, precision)} {fmt_num(cy - hh * 0.15, precision)} Z"
        )
        return (d, True)
    if v in {"open_o", "open_u", "surprised"}:
        rx = hw * (0.48 if v == "open_u" else 0.65)
        ry = hh * (0.95 if v == "surprised" else 0.8)
        k = 0.5522847498
        d = (
            f"M {fmt_num(cx, precision)} {fmt_num(cy - ry, precision)} "
            f"C {fmt_num(cx + rx * k, precision)} {fmt_num(cy - ry, precision)} "
            f"{fmt_num(cx + rx, precision)} {fmt_num(cy - ry * k, precision)} "
            f"{fmt_num(cx + rx, precision)} {fmt_num(cy, precision)} "
            f"C {fmt_num(cx + rx, precision)} {fmt_num(cy + ry * k, precision)} "
            f"{fmt_num(cx + rx * k, precision)} {fmt_num(cy + ry, precision)} "
            f"{fmt_num(cx, precision)} {fmt_num(cy + ry, precision)} "
            f"C {fmt_num(cx - rx * k, precision)} {fmt_num(cy + ry, precision)} "
            f"{fmt_num(cx - rx, precision)} {fmt_num(cy + ry * k, precision)} "
            f"{fmt_num(cx - rx, precision)} {fmt_num(cy, precision)} "
            f"C {fmt_num(cx - rx, precision)} {fmt_num(cy - ry * k, precision)} "
            f"{fmt_num(cx - rx * k, precision)} {fmt_num(cy - ry, precision)} "
            f"{fmt_num(cx, precision)} {fmt_num(cy - ry, precision)} Z"
        )
        return (d, True)

    # open_a / open_e
    top_y = cy - hh * (0.35 if v == "open_a" else 0.25)
    bot_y = cy + hh * (1.25 if v == "open_a" else 0.75)
    d = (
        f"M {fmt_num(cx - hw, precision)} {fmt_num(top_y, precision)} "
        f"Q {fmt_num(cx, precision)} {fmt_num(top_y - hh * 0.15, precision)} "
        f"{fmt_num(cx + hw, precision)} {fmt_num(top_y, precision)} "
        f"Q {fmt_num(cx, precision)} {fmt_num(bot_y, precision)} "
        f"{fmt_num(cx - hw, precision)} {fmt_num(top_y, precision)} Z"
    )
    return (d, True)


def build_mouth_rig(
    mouth_id: str,
    cx: float,
    cy: float,
    width: float,
    height: float = 12.0,
    *,
    viseme: str = "smile",
    cavity_fill: str = "#7f1d1d",
    tongue_fill: str = "#f87171",
    stroke: str = "#1e293b",
    stroke_width: float = 2.5,
    show_tongue: bool = True,
    precision: int = 2,
) -> GroupNode:
    """Create an interchangeable mouth GroupNode supporting expressions and basic lip-sync visemes."""
    d, is_open = mouth_viseme_d(cx, cy, width, height, viseme=viseme, precision=precision)
    children: list[VectorNode] = [
        PathNode(
            id=f"{mouth_id}_shape",
            d=d,
            style=Style(
                fill=cavity_fill if is_open else "none",
                stroke=stroke,
                stroke_width=stroke_width,
                stroke_linecap="round",
                stroke_linejoin="round",
            ),
        )
    ]
    if is_open and show_tongue and viseme in {"open_a", "open_e", "open_o"}:
        children.append(
            EllipseNode(
                id=f"{mouth_id}_tongue",
                cx=cx,
                cy=cy + height * 0.04,
                rx=max(1.5, width * 0.18),
                ry=max(1.0, height * 0.11),
                style=Style(fill=tongue_fill, stroke="none"),
            )
        )
    return GroupNode(
        id=mouth_id,
        children=children,
        tags=["mouth", "face_rig", f"viseme:{viseme}"],
        metadata={
            "pivot": [round(cx, 3), round(cy, 3)],
            "transform_origin": f"{fmt_num(cx, 2)}px {fmt_num(cy, 2)}px",
            "viseme": viseme,
        },
    )


def apply_squash_stretch(
    scene: Scene,
    target_id: str,
    *,
    amount: float = 0.2,
    axis: str = "vertical",
    pivot: str = "bottom",
) -> dict[str, Any]:
    """Apply volume-preserving squash & stretch around a semantic or stored anatomical pivot."""
    node = scene.find_node(target_id)
    if node is None:
        raise ValueError(f"apply_squash_stretch target {target_id!r} not found")
    clamped = max(-0.55, min(0.85, float(amount)))
    primary = 1.0 + clamped
    secondary = 1.0 / primary
    sx, sy = (secondary, primary) if axis == "vertical" else (primary, secondary)
    px, py = resolve_semantic_pivot(node, pivot=pivot)

    t = (
        Transform2D.translate(px, py)
        .compose(Transform2D.scale(sx, sy))
        .compose(Transform2D.translate(-px, -py))
    )
    node.transform = node.transform.compose(t)
    return {"target": target_id, "sx": round(sx, 4), "sy": round(sy, 4), "pivot": [round(px, 3), round(py, 3)]}


def export_character_variants(
    base_recipe: dict[str, Any],
    variants: dict[str, list[dict[str, Any]]],
    *,
    output_dir: str | Path | None = None,
) -> dict[str, Any]:
    """Generate deterministic expression, pose, or lip-sync viseme SVG variants from a base character recipe."""
    from vectorai.recipe.runner import run_recipe
    from vectorai.svg.exporter import export_svg

    out_path = Path(output_dir) if output_dir is not None else None
    if out_path is not None:
        out_path.mkdir(parents=True, exist_ok=True)

    results: dict[str, dict[str, Any]] = {}
    for variant_name, extra_ops in variants.items():
        recipe_copy = copy.deepcopy(base_recipe)
        recipe_copy.setdefault("ops", [])
        recipe_copy["ops"].extend(copy.deepcopy(extra_ops))
        res = run_recipe(recipe_copy)
        svg_text = export_svg(res.scene)

        # Collect semantic pivots present in the scene
        pivots: dict[str, list[float]] = {}
        for node in res.scene.iter_nodes():
            pv = node.metadata.get("pivot")
            if isinstance(pv, list) and len(pv) == 2:
                pivots[node.id] = pv

        entry: dict[str, Any] = {
            "variant": variant_name,
            "svg": svg_text,
            "pivots": pivots,
            "node_count": sum(1 for _ in res.scene.iter_nodes()),
        }
        if out_path is not None:
            svg_file = out_path / f"{variant_name}.svg"
            svg_file.write_text(svg_text, encoding="utf-8")
            entry["svg_path"] = str(svg_file)
        results[variant_name] = entry

    if out_path is not None:
        manifest = {
            name: {"svg_path": info["svg_path"], "pivots": info["pivots"], "node_count": info["node_count"]}
            for name, info in results.items()
        }
        (out_path / "variants_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    return {"variant_count": len(results), "variants": results}
