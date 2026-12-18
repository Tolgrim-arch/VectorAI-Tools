"""Advanced visual inspection views: isolation, region zoom, wireframe, nodes/handles, diff maps, and contact sheets."""

from __future__ import annotations

import hashlib
import io
import math
from pathlib import Path
from typing import Any
from xml.etree import ElementTree as ET

from vectorai.geometry.deform import node_to_editable_path
from vectorai.geometry.path_ir import CubicBezier, QuadBezier, _seg_end
from vectorai.model.geometry import Point2D, Transform2D, fmt_num
from vectorai.model.nodes import GroupNode, LayerNode, VectorNode, node_from_dict
from vectorai.model.scene import Scene
from vectorai.preview.evaluation import _to_grayscale_rgba, _to_silhouette_rgba
from vectorai.preview.rasterizer import rasterize_svg
from vectorai.preview.sheet import (
    VALID_BACKGROUNDS,
    _make_backdrop,
    _rasterize_to_pil,
    _require_pillow,
    build_annotated_svg,
)
from vectorai.svg.exporter import SVG_NS, export_svg

VALID_VIEW_MODES = frozenset({"normal", "silhouette", "wireframe", "nodes", "bboxes", "grayscale"})


def isolate_scene_target(
    scene: Scene,
    target_id: str,
    *,
    auto_crop: bool = True,
    crop_pad: float = 12.0,
) -> Scene:
    """Build a standalone Scene containing ONLY `target_id` (element or group) in its exact world position."""
    ctx = scene._find_with_parent_transform(target_id)
    if ctx is None:
        raise ValueError(f"Preview target {target_id!r} not found in scene")
    node, _, parent_world = ctx
    cloned = node_from_dict(node.to_dict())
    # Bake parent_world transform onto the isolated root so its world coordinates are preserved exactly
    cloned.transform = parent_world.compose(cloned.transform)

    isolated = Scene(
        width=scene.width,
        height=scene.height,
        view_box=scene.view_box,
        background=scene.background,
        palette=dict(scene.palette),
        defs=list(scene.defs),
    )
    if isinstance(cloned, LayerNode):
        isolated.layers.append(cloned)
    else:
        layer = isolated.ensure_layer("isolated")
        layer.children.append(cloned)

    if auto_crop:
        vb = isolated.visual_bbox(cloned.id) or isolated.content_bbox()
        if vb is not None and not vb.is_empty():
            padded = vb.expand(max(0.0, float(crop_pad)))
            isolated.view_box = (padded.min_x, padded.min_y, max(1.0, padded.width), max(1.0, padded.height))
            isolated.width = max(1.0, padded.width)
            isolated.height = max(1.0, padded.height)
    return isolated


def crop_scene_region(scene: Scene, region: tuple[float, float, float, float]) -> Scene:
    """Return a shallow-copied Scene whose viewBox is zoomed cleanly into (x, y, w, h) at full vector sharpness."""
    rx, ry, rw, rh = (float(v) for v in region)
    if rw <= 0 or rh <= 0:
        raise ValueError(f"Preview region width and height must be positive, got ({rw}, {rh})")
    cropped = Scene.from_dict(scene.to_dict())
    cropped.view_box = (rx, ry, rw, rh)
    cropped.width = rw
    cropped.height = rh
    return cropped


def build_wireframe_svg(scene: Scene, *, stroke_color: str = "#0284c7") -> str:
    """Render all visible vector contours as crisp wireframe outlines (fill='none')."""
    base_svg = export_svg(scene, pretty=False)
    ET.register_namespace("", SVG_NS)
    root = ET.fromstring(base_svg)
    vp = scene.viewport_bbox
    sw = fmt_num(max(0.8, min(vp.width, vp.height) / 360.0))

    shape_tags = {"rect", "circle", "ellipse", "line", "polyline", "polygon", "path"}
    for el in list(root.iter()):
        local = el.tag.split("}", 1)[1] if "}" in el.tag else el.tag
        if el.attrib.get("id") == "__background__":
            el.set("fill", "none")
            el.set("stroke", "#94a3b8")
            el.set("stroke-dasharray", "4 4")
            continue
        if local in shape_tags:
            el.set("fill", "none")
            el.set("stroke", stroke_color)
            el.set("stroke-width", sw)
            el.attrib.pop("opacity", None)
    return f'<?xml version="1.0" encoding="UTF-8"?>\n{ET.tostring(root, encoding="unicode")}\n'


def build_nodes_and_handles_svg(scene: Scene) -> str:
    """Overlay vector anchors, Bezier control handles, and tangent lines onto a faded wireframe of the scene."""
    wf_svg = build_wireframe_svg(scene, stroke_color="#64748b")
    ET.register_namespace("", SVG_NS)
    root = ET.fromstring(wf_svg)
    vp = scene.viewport_bbox
    unit = max(1.0, min(vp.width, vp.height) / 220.0)
    overlay = ET.SubElement(root, f"{{{SVG_NS}}}g")
    overlay.set("id", "__vectorai_nodes_overlay__")

    def _draw_anchor(pt: Point2D) -> None:
        r = unit * 1.4
        sq = ET.SubElement(overlay, f"{{{SVG_NS}}}rect")
        sq.set("x", fmt_num(pt.x - r))
        sq.set("y", fmt_num(pt.y - r))
        sq.set("width", fmt_num(r * 2.0))
        sq.set("height", fmt_num(r * 2.0))
        sq.set("fill", "#ffffff")
        sq.set("stroke", "#e11d48")
        sq.set("stroke-width", fmt_num(unit * 0.6))

    def _draw_handle(anchor: Point2D, handle: Point2D) -> None:
        ln = ET.SubElement(overlay, f"{{{SVG_NS}}}line")
        ln.set("x1", fmt_num(anchor.x))
        ln.set("y1", fmt_num(anchor.y))
        ln.set("x2", fmt_num(handle.x))
        ln.set("y2", fmt_num(handle.y))
        ln.set("stroke", "#0ea5e9")
        ln.set("stroke-width", fmt_num(unit * 0.45))
        ln.set("stroke-dasharray", f"{fmt_num(unit * 1.5)} {fmt_num(unit)}")
        dot = ET.SubElement(overlay, f"{{{SVG_NS}}}circle")
        dot.set("cx", fmt_num(handle.x))
        dot.set("cy", fmt_num(handle.y))
        dot.set("r", fmt_num(unit * 1.1))
        dot.set("fill", "#0ea5e9")

    def _walk(node: VectorNode, parent_world: Transform2D) -> None:
        if not node.visible:
            return
        combined = parent_world.compose(node.transform)
        if isinstance(node, GroupNode):
            for child in node.children:
                _walk(child, combined)
            return
        try:
            ep = node_to_editable_path(node)
        except ValueError:
            return
        for sp in ep.subpaths:
            for seg in sp.segments:
                p0 = combined.apply(seg.p0)
                p_end = combined.apply(_seg_end(seg))
                if isinstance(seg, CubicBezier):
                    _draw_handle(p0, combined.apply(seg.p1))
                    _draw_handle(p_end, combined.apply(seg.p2))
                elif isinstance(seg, QuadBezier):
                    _draw_handle(p0, combined.apply(seg.p1))
                    _draw_handle(p_end, combined.apply(seg.p1))
                _draw_anchor(p0)
                _draw_anchor(p_end)

    identity = Transform2D.identity()
    for layer in scene.layers:
        _walk(layer, identity)
    return f'<?xml version="1.0" encoding="UTF-8"?>\n{ET.tostring(root, encoding="unicode")}\n'


def compute_diff_map_image(img_a: Any, img_b: Any) -> tuple[Any, float, int]:
    """Build a visual RGBA difference heatmap between two equal-sized images.

    Returns (heatmap_image, changed_pixel_ratio, changed_pixel_count).
    """
    Image, _ = _require_pillow()
    if img_a.size != img_b.size:
        img_b = img_b.resize(img_a.size)
    w, h = img_a.size
    a_bytes = img_a.tobytes()
    b_bytes = img_b.tobytes()
    out = bytearray(len(a_bytes))
    changed = 0
    total = w * h

    for i in range(0, len(a_bytes), 4):
        dr = abs(a_bytes[i] - b_bytes[i])
        dg = abs(a_bytes[i + 1] - b_bytes[i + 1])
        db = abs(a_bytes[i + 2] - b_bytes[i + 2])
        da = abs(a_bytes[i + 3] - b_bytes[i + 3])
        mag = max(dr, dg, db, da)
        if mag > 2:
            changed += 1
            intensity = min(255, 110 + mag)
            out[i] = intensity
            out[i + 1] = 24
            out[i + 2] = min(255, 130 + mag // 2)
            out[i + 3] = 255
        else:
            # Dimmed grayscale context for unchanged pixels
            lum = int(0.299 * b_bytes[i] + 0.587 * b_bytes[i + 1] + 0.114 * b_bytes[i + 2])
            dim = int(28 + lum * 0.35)
            out[i] = dim
            out[i + 1] = dim
            out[i + 2] = dim
            out[i + 3] = 255

    heatmap = Image.frombytes("RGBA", (w, h), bytes(out))
    ratio = round(changed / total, 6) if total > 0 else 0.0
    return heatmap, ratio, changed


def render_view_png(
    scene: Scene,
    output_path: str | Path,
    *,
    view: str = "normal",
    target_id: str | None = None,
    region: tuple[float, float, float, float] | None = None,
    auto_crop: bool = True,
    crop_pad: float = 12.0,
    width: int | None = None,
    height: int | None = None,
    scale: float = 1.0,
    background: str = "checker",
    grid_step: float | None = None,
    show_bboxes: bool = False,
    show_ids: bool = False,
    show_rulers: bool = False,
) -> dict[str, Any]:
    """Render any specialized visual inspection view (normal, silhouette, wireframe, nodes, bboxes, grayscale)."""
    if view not in VALID_VIEW_MODES:
        raise ValueError(f"Invalid view mode {view!r}; expected one of {sorted(VALID_VIEW_MODES)}")
    if background not in VALID_BACKGROUNDS:
        raise ValueError(f"Invalid background {background!r}; expected one of {sorted(VALID_BACKGROUNDS)}")

    active_scene = scene
    if target_id is not None:
        active_scene = isolate_scene_target(active_scene, target_id, auto_crop=auto_crop, crop_pad=crop_pad)
    if region is not None:
        active_scene = crop_scene_region(active_scene, region)

    if view == "wireframe":
        svg_text = build_wireframe_svg(active_scene)
    elif view == "nodes":
        svg_text = build_nodes_and_handles_svg(active_scene)
    elif view == "bboxes":
        svg_text = build_annotated_svg(active_scene, grid_step=grid_step, show_bboxes=True, show_ids=True, show_rulers=show_rulers)
    elif view == "silhouette":
        no_bg = Scene.from_dict(active_scene.to_dict())
        no_bg.background = None
        svg_text = export_svg(no_bg, pretty=False)
    else:
        svg_text = build_annotated_svg(
            active_scene,
            grid_step=grid_step,
            show_bboxes=show_bboxes,
            show_ids=show_ids,
            show_rulers=show_rulers,
        )

    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)

    if background == "transparent" and view not in ("silhouette", "grayscale"):
        png_bytes, backend = rasterize_svg(svg_text, width=width, height=height, scale=scale)
        out.write_bytes(png_bytes)
        Image, _ = _require_pillow()
        w, h = Image.open(io.BytesIO(png_bytes)).size
    else:
        fg, backend = _rasterize_to_pil(svg_text, width=width, height=height, scale=scale)
        if view == "silhouette":
            fg = _to_silhouette_rgba(fg)
        bg = _make_backdrop(fg.width, fg.height, "light" if view == "silhouette" and background == "checker" else background)
        composed = bg.copy()
        composed.alpha_composite(fg)
        if view == "grayscale":
            composed = _to_grayscale_rgba(composed)
        buf = io.BytesIO()
        composed.save(buf, format="PNG")
        png_bytes = buf.getvalue()
        out.write_bytes(png_bytes)
        w, h = composed.size

    return {
        "output": str(out),
        "view": view,
        "target": target_id,
        "region": list(region) if region is not None else None,
        "width": w,
        "height": h,
        "background": background,
        "backend": backend,
        "sha256": hashlib.sha256(png_bytes).hexdigest(),
    }


def render_diff_comparison_sheet(
    scene: Scene,
    previous: Scene,
    output_path: str | Path,
    *,
    width: int | None = None,
    height: int | None = None,
    scale: float = 1.0,
) -> dict[str, Any]:
    """Render a 4-panel visual diff sheet: BEFORE | AFTER | DIFF MAP | ANNOTATED."""
    Image, ImageDraw = _require_pillow()
    curr_fg, backend = _rasterize_to_pil(export_svg(scene, pretty=False), width=width, height=height, scale=scale)
    pw, ph = curr_fg.width, curr_fg.height
    prev_fg, _ = _rasterize_to_pil(export_svg(previous, pretty=False), width=pw, height=ph)
    annot_fg, _ = _rasterize_to_pil(
        build_annotated_svg(scene, show_bboxes=True, show_ids=True, show_rulers=True),
        width=pw,
        height=ph,
    )

    p_before = _make_backdrop(pw, ph, "checker")
    p_before.alpha_composite(prev_fg)
    p_after = _make_backdrop(pw, ph, "checker")
    p_after.alpha_composite(curr_fg)
    diff_map, changed_ratio, changed_pixels = compute_diff_map_image(prev_fg, curr_fg)
    p_annot = _make_backdrop(pw, ph, "light")
    p_annot.alpha_composite(annot_fg)

    panels = [("BEFORE", p_before), ("AFTER", p_after), ("DIFF MAP", diff_map), ("ANNOTATED", p_annot)]
    pad = 16
    header_h = 28
    sheet_w = pad + len(panels) * (pw + pad)
    sheet_h = pad + header_h + ph + pad

    sheet = Image.new("RGBA", (sheet_w, sheet_h), (30, 41, 59, 255))
    draw = ImageDraw.Draw(sheet)
    for idx, (label, p_img) in enumerate(panels):
        x = pad + idx * (pw + pad)
        y = pad + header_h
        draw.text((x + 2, pad + 6), label, fill=(241, 245, 249, 255))
        sheet.paste(p_img, (x, y))
        draw.rectangle([x, y, x + pw - 1, y + ph - 1], outline=(71, 85, 105, 255), width=1)

    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    buf = io.BytesIO()
    sheet.save(buf, format="PNG")
    png_bytes = buf.getvalue()
    out.write_bytes(png_bytes)

    return {
        "output": str(out),
        "width": sheet_w,
        "height": sheet_h,
        "panel_size": [pw, ph],
        "panels": [lbl for lbl, _ in panels],
        "changed_pixel_ratio": changed_ratio,
        "changed_pixels": changed_pixels,
        "backend": backend,
        "sha256": hashlib.sha256(png_bytes).hexdigest(),
    }


def render_contact_sheet(
    items: list[tuple[str, Scene]],
    output_path: str | Path,
    *,
    columns: int = 3,
    tile_width: int = 256,
    background: str = "checker",
) -> dict[str, Any]:
    """Render a labeled grid contact sheet comparing multiple variant scenes side-by-side."""
    if not items:
        raise ValueError("contact_sheet requires at least one scene")
    Image, ImageDraw = _require_pillow()
    cols = max(1, min(int(columns), len(items)))
    rows = math.ceil(len(items) / cols)
    tw = max(48, int(tile_width))

    rendered: list[tuple[str, Any]] = []
    backend = "resvg_py"
    max_th = 48
    for label, sc in items:
        aspect = sc.height / max(1.0, sc.width)
        th = max(48, round(tw * aspect))
        fg, backend = _rasterize_to_pil(export_svg(sc, pretty=False), width=tw, height=th)
        tile = _make_backdrop(tw, th, background)
        tile.alpha_composite(fg)
        rendered.append((label, tile))
        max_th = max(max_th, th)

    pad = 16
    header_h = 24
    sheet_w = pad + cols * (tw + pad)
    sheet_h = pad + rows * (header_h + max_th + pad)

    sheet = Image.new("RGBA", (sheet_w, sheet_h), (30, 41, 59, 255))
    draw = ImageDraw.Draw(sheet)
    for idx, (label, tile) in enumerate(rendered):
        r = idx // cols
        c = idx % cols
        x = pad + c * (tw + pad)
        y_hdr = pad + r * (header_h + max_th + pad)
        y_img = y_hdr + header_h
        draw.text((x + 2, y_hdr + 4), label[:32], fill=(241, 245, 249, 255))
        sheet.paste(tile, (x, y_img))
        draw.rectangle([x, y_img, x + tile.width - 1, y_img + tile.height - 1], outline=(71, 85, 105, 255), width=1)

    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    buf = io.BytesIO()
    sheet.save(buf, format="PNG")
    png_bytes = buf.getvalue()
    out.write_bytes(png_bytes)

    return {
        "output": str(out),
        "width": sheet_w,
        "height": sheet_h,
        "count": len(rendered),
        "columns": cols,
        "rows": rows,
        "labels": [lbl for lbl, _ in rendered],
        "backend": backend,
        "sha256": hashlib.sha256(png_bytes).hexdigest(),
    }
