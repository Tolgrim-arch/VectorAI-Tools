"""Visual preview rendering, diagnostic SVG overlays, and multi-panel review sheets."""

from __future__ import annotations

import hashlib
import io
import math
from pathlib import Path
from typing import Any
from xml.etree import ElementTree as ET

from vectorai.model.geometry import Transform2D, fmt_num
from vectorai.model.nodes import GroupNode, VectorNode
from vectorai.model.scene import Scene
from vectorai.preview.rasterizer import rasterize_svg
from vectorai.svg.exporter import SVG_NS, export_svg

VALID_BACKGROUNDS = frozenset({"checker", "light", "dark", "transparent"})


def _require_pillow() -> Any:
    try:
        from PIL import Image, ImageDraw
    except ImportError as exc:
        raise RuntimeError(
            "Preview compositing and review sheets require 'Pillow'. "
            "Install with: pip install 'vectorai-tools[preview]'"
        ) from exc
    return Image, ImageDraw


def _auto_grid_step(width: float, height: float) -> float:
    span = max(width, height)
    if span <= 0:
        return 32.0
    raw = span / 8.0
    mag = 10.0 ** math.floor(math.log10(raw))
    for mult in (1.0, 2.0, 2.5, 5.0, 10.0):
        candidate = mag * mult
        if candidate >= raw:
            return candidate
    return mag * 10.0


def build_annotated_svg(
    scene: Scene,
    *,
    grid_step: float | None = None,
    show_bboxes: bool = False,
    show_ids: bool = False,
    show_rulers: bool = False,
) -> str:
    """Export scene SVG with crisp vector diagnostic overlays (grid, rulers, bboxes, node IDs)."""
    base_svg = export_svg(scene, pretty=False)
    if not (grid_step or show_bboxes or show_ids or show_rulers):
        return base_svg

    ET.register_namespace("", SVG_NS)
    root = ET.fromstring(base_svg)
    vp = scene.viewport_bbox
    overlay = ET.SubElement(root, f"{{{SVG_NS}}}g")
    overlay.set("id", "__vectorai_overlay__")

    step = float(grid_step) if grid_step and grid_step > 0 else (_auto_grid_step(vp.width, vp.height) if show_rulers else 0.0)
    stroke_unit = max(0.75, min(vp.width, vp.height) / 512.0)
    label_size = max(9.0, min(vp.width, vp.height) / 42.0)

    if step > 0:
        grid_g = ET.SubElement(overlay, f"{{{SVG_NS}}}g")
        grid_g.set("stroke", "#38bdf8")
        grid_g.set("stroke-opacity", "0.28")
        grid_g.set("stroke-width", fmt_num(stroke_unit))
        x = math.ceil(vp.min_x / step) * step
        while x <= vp.max_x + 1e-6:
            ln = ET.SubElement(grid_g, f"{{{SVG_NS}}}line")
            ln.set("x1", fmt_num(x))
            ln.set("y1", fmt_num(vp.min_y))
            ln.set("x2", fmt_num(x))
            ln.set("y2", fmt_num(vp.max_y))
            if show_rulers and x > vp.min_x and x < vp.max_x:
                txt = ET.SubElement(overlay, f"{{{SVG_NS}}}text")
                txt.set("x", fmt_num(x + 2.0 * stroke_unit))
                txt.set("y", fmt_num(vp.min_y + label_size))
                txt.set("fill", "#0284c7")
                txt.set("font-family", "monospace")
                txt.set("font-size", fmt_num(label_size * 0.85))
                txt.text = fmt_num(x, 1)
            x += step

        y = math.ceil(vp.min_y / step) * step
        while y <= vp.max_y + 1e-6:
            ln = ET.SubElement(grid_g, f"{{{SVG_NS}}}line")
            ln.set("x1", fmt_num(vp.min_x))
            ln.set("y1", fmt_num(y))
            ln.set("x2", fmt_num(vp.max_x))
            ln.set("y2", fmt_num(y))
            if show_rulers and y > vp.min_y and y < vp.max_y:
                txt = ET.SubElement(overlay, f"{{{SVG_NS}}}text")
                txt.set("x", fmt_num(vp.min_x + 2.0 * stroke_unit))
                txt.set("y", fmt_num(y - 2.0 * stroke_unit))
                txt.set("fill", "#0284c7")
                txt.set("font-family", "monospace")
                txt.set("font-size", fmt_num(label_size * 0.85))
                txt.text = fmt_num(y, 1)
            y += step

    if show_bboxes or show_ids:
        def _walk(node: VectorNode, parent_world: Transform2D) -> None:
            if not node.visible:
                return
            combined = parent_world.compose(node.transform)
            if isinstance(node, GroupNode):
                for child in node.children:
                    _walk(child, combined)
                return
            bbox = node.world_bbox(parent_world)
            if bbox is None:
                return
            if show_bboxes:
                rect = ET.SubElement(overlay, f"{{{SVG_NS}}}rect")
                rect.set("x", fmt_num(bbox.min_x))
                rect.set("y", fmt_num(bbox.min_y))
                rect.set("width", fmt_num(bbox.width))
                rect.set("height", fmt_num(bbox.height))
                rect.set("fill", "none")
                rect.set("stroke", "#f43f5e")
                rect.set("stroke-width", fmt_num(stroke_unit * 1.2))
                rect.set("stroke-dasharray", f"{fmt_num(stroke_unit * 4)} {fmt_num(stroke_unit * 3)}")
            if show_ids:
                tag_y = max(vp.min_y + label_size, bbox.min_y - 2.0 * stroke_unit)
                tag_x = max(vp.min_x + 2.0 * stroke_unit, bbox.min_x)
                txt = ET.SubElement(overlay, f"{{{SVG_NS}}}text")
                txt.set("x", fmt_num(tag_x))
                txt.set("y", fmt_num(tag_y))
                txt.set("fill", "#f43f5e")
                txt.set("font-family", "monospace")
                txt.set("font-size", fmt_num(label_size))
                txt.set("font-weight", "bold")
                txt.text = node.id

        identity = Transform2D.identity()
        for layer in scene.layers:
            _walk(layer, identity)

    return f'<?xml version="1.0" encoding="UTF-8"?>\n{ET.tostring(root, encoding="unicode")}\n'


def _make_backdrop(width: int, height: int, background: str) -> Any:
    Image, ImageDraw = _require_pillow()
    if background == "light":
        return Image.new("RGBA", (width, height), (248, 250, 252, 255))
    if background == "dark":
        return Image.new("RGBA", (width, height), (15, 23, 42, 255))
    if background == "checker":
        img = Image.new("RGBA", (width, height), (226, 232, 240, 255))
        draw = ImageDraw.Draw(img)
        cell = max(8, min(width, height) // 32)
        for y in range(0, height, cell):
            for x in range(0, width, cell):
                if ((x // cell) + (y // cell)) % 2 == 1:
                    draw.rectangle([x, y, x + cell - 1, y + cell - 1], fill=(203, 213, 225, 255))
        return img
    return Image.new("RGBA", (width, height), (0, 0, 0, 0))


def _rasterize_to_pil(
    svg_text: str,
    *,
    width: int | None = None,
    height: int | None = None,
    scale: float = 1.0,
) -> tuple[Any, str]:
    Image, _ = _require_pillow()
    png_bytes, backend = rasterize_svg(svg_text, width=width, height=height, scale=scale)
    img = Image.open(io.BytesIO(png_bytes)).convert("RGBA")
    return img, backend


def render_preview_png(
    scene: Scene,
    output_path: str | Path,
    *,
    width: int | None = None,
    height: int | None = None,
    scale: float = 1.0,
    background: str = "checker",
    grid_step: float | None = None,
    show_bboxes: bool = False,
    show_ids: bool = False,
    show_rulers: bool = False,
) -> dict[str, Any]:
    """Render a Scene to a single PNG preview with optional backdrop and diagnostic overlays."""
    if background not in VALID_BACKGROUNDS:
        raise ValueError(
            f"Invalid preview background {background!r}; expected one of {sorted(VALID_BACKGROUNDS)}"
        )

    svg_text = build_annotated_svg(
        scene,
        grid_step=grid_step,
        show_bboxes=show_bboxes,
        show_ids=show_ids,
        show_rulers=show_rulers,
    )
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)

    if background == "transparent":
        png_bytes, backend = rasterize_svg(svg_text, width=width, height=height, scale=scale)
        out.write_bytes(png_bytes)
        Image, _ = _require_pillow()
        im = Image.open(io.BytesIO(png_bytes))
        w, h = im.size
    else:
        fg, backend = _rasterize_to_pil(svg_text, width=width, height=height, scale=scale)
        bg = _make_backdrop(fg.width, fg.height, background)
        composed = bg.copy()
        composed.alpha_composite(fg)
        buf = io.BytesIO()
        composed.save(buf, format="PNG")
        png_bytes = buf.getvalue()
        out.write_bytes(png_bytes)
        w, h = composed.size

    return {
        "output": str(out),
        "width": w,
        "height": h,
        "background": background,
        "backend": backend,
        "sha256": hashlib.sha256(png_bytes).hexdigest(),
    }


def _pixel_diff_ratio(img_a: Any, img_b: Any) -> float:
    if img_a.size != img_b.size:
        return 1.0
    a_bytes = img_a.tobytes()
    b_bytes = img_b.tobytes()
    total = img_a.width * img_a.height
    if total == 0:
        return 0.0
    changed = 0
    for i in range(0, len(a_bytes), 4):
        if a_bytes[i : i + 4] != b_bytes[i : i + 4]:
            changed += 1
    return round(changed / total, 6)


def render_review_sheet(
    scene: Scene,
    output_path: str | Path,
    *,
    previous: Scene | None = None,
    width: int | None = None,
    height: int | None = None,
    scale: float = 1.0,
    grid_step: float | None = None,
    show_bboxes: bool = True,
    show_ids: bool = True,
    show_rulers: bool = True,
) -> dict[str, Any]:
    """Render a 3-panel agent visual review sheet (Light / Dark / Annotated, or Before / After / Annotated)."""
    Image, ImageDraw = _require_pillow()

    curr_svg = export_svg(scene, pretty=False)
    annot_svg = build_annotated_svg(
        scene,
        grid_step=grid_step,
        show_bboxes=show_bboxes,
        show_ids=show_ids,
        show_rulers=show_rulers,
    )
    curr_fg, backend = _rasterize_to_pil(curr_svg, width=width, height=height, scale=scale)
    annot_fg, _ = _rasterize_to_pil(annot_svg, width=curr_fg.width, height=curr_fg.height)

    pw, ph = curr_fg.width, curr_fg.height
    panels: list[tuple[str, Any]] = []
    changed_ratio: float | None = None

    if previous is not None:
        prev_fg, _ = _rasterize_to_pil(
            export_svg(previous, pretty=False), width=pw, height=ph
        )
        changed_ratio = _pixel_diff_ratio(prev_fg, curr_fg)
        p1 = _make_backdrop(pw, ph, "checker")
        p1.alpha_composite(prev_fg)
        p2 = _make_backdrop(pw, ph, "checker")
        p2.alpha_composite(curr_fg)
        p3 = _make_backdrop(pw, ph, "light")
        p3.alpha_composite(annot_fg)
        panels = [("BEFORE", p1), ("AFTER", p2), ("ANNOTATED", p3)]
    else:
        p1 = _make_backdrop(pw, ph, "light")
        p1.alpha_composite(curr_fg)
        p2 = _make_backdrop(pw, ph, "dark")
        p2.alpha_composite(curr_fg)
        p3 = _make_backdrop(pw, ph, "light")
        p3.alpha_composite(annot_fg)
        panels = [("LIGHT", p1), ("DARK", p2), ("ANNOTATED", p3)]

    pad = 16
    header_h = 28
    sheet_w = pad + len(panels) * (pw + pad)
    sheet_h = pad + header_h + ph + pad

    sheet = Image.new("RGBA", (sheet_w, sheet_h), (30, 41, 59, 255))
    draw = ImageDraw.Draw(sheet)

    for idx, (label, panel_img) in enumerate(panels):
        x = pad + idx * (pw + pad)
        y = pad + header_h
        draw.text((x + 2, pad + 6), label, fill=(241, 245, 249, 255))
        sheet.paste(panel_img, (x, y))
        draw.rectangle([x, y, x + pw - 1, y + ph - 1], outline=(71, 85, 105, 255), width=1)

    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    buf = io.BytesIO()
    sheet.save(buf, format="PNG")
    png_bytes = buf.getvalue()
    out.write_bytes(png_bytes)

    result: dict[str, Any] = {
        "output": str(out),
        "width": sheet_w,
        "height": sheet_h,
        "panel_size": [pw, ph],
        "panels": [label for label, _ in panels],
        "backend": backend,
        "sha256": hashlib.sha256(png_bytes).hexdigest(),
    }
    if changed_ratio is not None:
        result["changed_pixel_ratio"] = changed_ratio
    return result
