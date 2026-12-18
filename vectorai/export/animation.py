"""Standard SVG animation (CSS @keyframes / SMIL), PNG frame sequences, and sprite sheet exporter."""

from __future__ import annotations

import hashlib
import io
import json
import math
from pathlib import Path
from typing import Any
from xml.etree import ElementTree as ET

from vectorai.model.geometry import Transform2D, fmt_num
from vectorai.model.scene import Scene
from vectorai.preview.sheet import (
    VALID_BACKGROUNDS,
    _make_backdrop,
    _rasterize_to_pil,
    _require_pillow,
)
from vectorai.svg.exporter import SVG_NS, export_svg


def _interp_keyframes(keyframes: list[dict[str, Any]], progress: float) -> Any:
    """Linearly interpolate sorted keyframes at normalized progress in [0.0, 1.0]."""
    if not keyframes:
        return None
    ordered = sorted(keyframes, key=lambda k: float(k["t"]))
    if progress <= float(ordered[0]["t"]):
        return ordered[0]["value"]
    if progress >= float(ordered[-1]["t"]):
        return ordered[-1]["value"]
    for i in range(len(ordered) - 1):
        t0 = float(ordered[i]["t"])
        t1 = float(ordered[i + 1]["t"])
        if t0 <= progress <= t1:
            v0 = ordered[i]["value"]
            v1 = ordered[i + 1]["value"]
            if isinstance(v0, (int, float)) and isinstance(v1, (int, float)) and t1 > t0:
                u = (progress - t0) / (t1 - t0)
                return float(v0) + (float(v1) - float(v0)) * u
            return v0
    return ordered[-1]["value"]


def export_animated_svg(
    scene: Scene,
    animation_spec: dict[str, Any],
    *,
    mode: str = "css",
    reduced_motion: bool = True,
    precision: int = 3,
    pretty: bool = True,
) -> str:
    """Export an animated standard SVG using CSS @keyframes (web-compatible) or SMIL (<animate>/<animateTransform>)."""
    if mode not in ("css", "smil"):
        raise ValueError(f"Unsupported animation mode {mode!r}; expected 'css' or 'smil'")
    duration = max(0.05, float(animation_spec.get("duration", 2.0)))
    iterations = animation_spec.get("iterations", "infinite")
    tracks = animation_spec.get("tracks", [])
    if not isinstance(tracks, list) or not tracks:
        raise ValueError("Animation spec must contain a non-empty 'tracks' list")

    base_svg = export_svg(scene, precision=precision, pretty=pretty)
    ET.register_namespace("", SVG_NS)
    root = ET.fromstring(base_svg)

    if mode == "css":
        css_blocks: list[str] = []
        # Group tracks by target so transform properties combine cleanly
        by_target: dict[str, list[dict[str, Any]]] = {}
        for track in tracks:
            by_target.setdefault(str(track["target"]), []).append(track)

        iter_css = "infinite" if str(iterations).lower() in ("infinite", "indefinite") else str(iterations)
        for target_id, t_list in by_target.items():
            kf_name = f"va_anim_{target_id}"
            all_ts = sorted({float(kf["t"]) for tr in t_list for kf in tr.get("keyframes", [])})
            if not all_ts:
                continue
            frames_css: list[str] = []
            for t in all_ts:
                pct = f"{fmt_num(t * 100.0, 2)}%"
                decls: list[str] = []
                tx = ty = rot = 0.0
                sx = sy = 1.0
                has_tf = False
                for tr in t_list:
                    prop = str(tr["property"])
                    val = _interp_keyframes(tr["keyframes"], t)
                    if prop == "opacity":
                        decls.append(f"opacity:{fmt_num(float(val), 3)};")
                    elif prop == "fill":
                        decls.append(f"fill:{val};")
                    elif prop == "stroke_dashoffset":
                        decls.append(f"stroke-dashoffset:{fmt_num(float(val), 2)};")
                    elif prop == "translate_x":
                        tx = float(val)
                        has_tf = True
                    elif prop == "translate_y":
                        ty = float(val)
                        has_tf = True
                    elif prop == "rotate":
                        rot = float(val)
                        has_tf = True
                    elif prop == "scale":
                        sx = sy = float(val)
                        has_tf = True
                    elif prop == "scale_x":
                        sx = float(val)
                        has_tf = True
                    elif prop == "scale_y":
                        sy = float(val)
                        has_tf = True
                if has_tf:
                    parts: list[str] = []
                    if tx != 0.0 or ty != 0.0:
                        parts.append(f"translate({fmt_num(tx, 2)}px,{fmt_num(ty, 2)}px)")
                    if rot != 0.0:
                        parts.append(f"rotate({fmt_num(rot, 2)}deg)")
                    if sx != 1.0 or sy != 1.0:
                        parts.append(f"scale({fmt_num(sx, 3)},{fmt_num(sy, 3)})")
                    decls.append(f"transform:{' '.join(parts)};")
                frames_css.append(f"  {pct} {{ {' '.join(decls)} }}")
            css_blocks.append(f"@keyframes {kf_name} {{\n" + "\n".join(frames_css) + "\n}")
            css_blocks.append(
                f"#{target_id} {{ transform-box: fill-box; transform-origin: center; "
                f"animation: {kf_name} {fmt_num(duration, 3)}s linear {iter_css}; }}"
            )
        if reduced_motion:
            css_blocks.append("@media (prefers-reduced-motion: reduce) { * { animation: none !important; } }")
        style_el = ET.Element(f"{{{SVG_NS}}}style")
        style_el.text = "\n" + "\n".join(css_blocks) + "\n"
        root.insert(0, style_el)
    else:
        # SMIL <animate> / <animateTransform>
        repeat_smil = "indefinite" if str(iterations).lower() in ("infinite", "indefinite") else str(iterations)
        id_map = {el.attrib.get("id"): el for el in root.iter() if el.attrib.get("id")}
        for tr in tracks:
            target_id = str(tr["target"])
            el = id_map.get(target_id)
            if el is None:
                raise ValueError(f"Animation track references missing node id {target_id!r}")
            prop = str(tr["property"])
            kfs = sorted(tr.get("keyframes", []), key=lambda k: float(k["t"]))
            key_times = ";".join(fmt_num(float(k["t"]), 4) for k in kfs)
            if prop in ("opacity", "fill", "stroke_dashoffset"):
                attr = "stroke-dashoffset" if prop == "stroke_dashoffset" else prop
                vals = ";".join(str(k["value"]) for k in kfs)
                anim = ET.SubElement(el, f"{{{SVG_NS}}}animate")
                anim.set("attributeName", attr)
                anim.set("values", vals)
                anim.set("keyTimes", key_times)
                anim.set("dur", f"{fmt_num(duration, 3)}s")
                anim.set("repeatCount", repeat_smil)
            elif prop in ("translate_x", "translate_y", "rotate", "scale"):
                anim = ET.SubElement(el, f"{{{SVG_NS}}}animateTransform")
                anim.set("attributeName", "transform")
                anim.set("additive", "sum")
                if prop == "translate_x":
                    anim.set("type", "translate")
                    vals = ";".join(f"{fmt_num(float(k['value']), 2)} 0" for k in kfs)
                elif prop == "translate_y":
                    anim.set("type", "translate")
                    vals = ";".join(f"0 {fmt_num(float(k['value']), 2)}" for k in kfs)
                elif prop == "rotate":
                    anim.set("type", "rotate")
                    vals = ";".join(fmt_num(float(k["value"]), 2) for k in kfs)
                else:
                    anim.set("type", "scale")
                    vals = ";".join(fmt_num(float(k["value"]), 3) for k in kfs)
                anim.set("values", vals)
                anim.set("keyTimes", key_times)
                anim.set("dur", f"{fmt_num(duration, 3)}s")
                anim.set("repeatCount", repeat_smil)

    if pretty:
        ET.indent(root, space="  ")
    return f'<?xml version="1.0" encoding="UTF-8"?>\n{ET.tostring(root, encoding="unicode")}\n'


def evaluate_animation_frame_scene(scene: Scene, animation_spec: dict[str, Any], progress: float) -> Scene:
    """Evaluate a cloned Scene at normalized animation progress in [0.0, 1.0]."""
    frame_scene = Scene.from_dict(scene.to_dict())
    tracks = animation_spec.get("tracks", [])
    by_target: dict[str, list[dict[str, Any]]] = {}
    for tr in tracks:
        by_target.setdefault(str(tr["target"]), []).append(tr)

    for target_id, t_list in by_target.items():
        node = frame_scene.find_node(target_id)
        if node is None:
            raise ValueError(f"Animation track references missing node id {target_id!r}")
        tx = ty = rot = 0.0
        sx = sy = 1.0
        has_tf = False
        for tr in t_list:
            prop = str(tr["property"])
            val = _interp_keyframes(tr["keyframes"], progress)
            if prop == "opacity":
                node.style.opacity = max(0.0, min(1.0, float(val)))
            elif prop == "fill":
                node.style.fill = str(val)
            elif prop == "translate_x":
                tx = float(val)
                has_tf = True
            elif prop == "translate_y":
                ty = float(val)
                has_tf = True
            elif prop == "rotate":
                rot = float(val)
                has_tf = True
            elif prop == "scale":
                sx = sy = float(val)
                has_tf = True
            elif prop == "scale_x":
                sx = float(val)
                has_tf = True
            elif prop == "scale_y":
                sy = float(val)
                has_tf = True
        if has_tf:
            bb = frame_scene.world_bbox(target_id)
            cx, cy = (bb.cx, bb.cy) if bb is not None else (frame_scene.width / 2.0, frame_scene.height / 2.0)
            delta = Transform2D.identity()
            if tx != 0.0 or ty != 0.0:
                delta = delta.compose(Transform2D.translate(tx, ty))
            if rot != 0.0:
                delta = delta.compose(Transform2D.rotate(rot, cx, cy))
            if sx != 1.0 or sy != 1.0:
                delta = delta.compose(Transform2D.scale(sx, sy, cx, cy))
            node.transform = delta.compose(node.transform)
    return frame_scene


def export_animation_frames(
    scene: Scene,
    animation_spec: dict[str, Any],
    output_dir: str | Path,
    *,
    fps: int | None = None,
    frame_count: int | None = None,
    width: int | None = None,
    height: int | None = None,
    scale: float = 1.0,
    background: str = "transparent",
    prefix: str = "frame",
) -> dict[str, Any]:
    """Render deterministic PNG frame sequence for an animation spec."""
    if background not in VALID_BACKGROUNDS:
        raise ValueError(f"Invalid background {background!r}")
    duration = max(0.05, float(animation_spec.get("duration", 1.0)))
    eff_fps = int(fps or animation_spec.get("fps", 12))
    count = int(frame_count or max(2, round(duration * eff_fps)))
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    files: list[str] = []
    backend = "resvg_py"
    w = h = 0
    for idx in range(count):
        progress = idx / max(1, count - 1)
        f_scene = evaluate_animation_frame_scene(scene, animation_spec, progress)
        fg, backend = _rasterize_to_pil(export_svg(f_scene, pretty=False), width=width, height=height, scale=scale)
        if background != "transparent":
            canvas = _make_backdrop(fg.width, fg.height, background)
            canvas.alpha_composite(fg)
            img = canvas
        else:
            img = fg
        w, h = img.size
        f_path = out_dir / f"{prefix}_{idx:04d}.png"
        img.save(f_path, format="PNG")
        files.append(str(f_path.resolve()))

    return {
        "output_dir": str(out_dir.resolve()),
        "format": "frames",
        "frame_count": count,
        "fps": eff_fps,
        "duration": duration,
        "width": w,
        "height": h,
        "background": background,
        "backend": backend,
        "files": files,
    }


def export_sprite_sheet(
    items: list[tuple[str, Scene]],
    output_png: str | Path,
    output_meta: str | Path | None = None,
    *,
    columns: int | None = None,
    padding: int = 0,
    width: int | None = None,
    height: int | None = None,
    scale: float = 1.0,
    background: str = "transparent",
    fps: int | None = None,
    duration: float | None = None,
) -> dict[str, Any]:
    """Pack multiple scenes or animation frames into a transparent PNG sprite sheet + JSON metadata."""
    if not items:
        raise ValueError("Sprite sheet export requires at least one frame or scene")
    if background not in VALID_BACKGROUNDS:
        raise ValueError(f"Invalid background {background!r}")
    Image, _ = _require_pillow()

    rendered: list[tuple[str, Any]] = []
    backend = "resvg_py"
    max_w = 1
    max_h = 1
    for name, sc in items:
        fg, backend = _rasterize_to_pil(export_svg(sc, pretty=False), width=width, height=height, scale=scale)
        if background != "transparent":
            bg_img = _make_backdrop(fg.width, fg.height, background)
            bg_img.alpha_composite(fg)
            img = bg_img
        else:
            img = fg
        rendered.append((name, img))
        max_w = max(max_w, img.width)
        max_h = max(max_h, img.height)

    cols = max(1, min(len(rendered), int(columns or math.ceil(math.sqrt(len(rendered))))))
    rows = math.ceil(len(rendered) / cols)
    pad = max(0, int(padding))
    sheet_w = cols * max_w + max(0, cols - 1) * pad
    sheet_h = rows * max_h + max(0, rows - 1) * pad

    sheet = Image.new("RGBA", (sheet_w, sheet_h), (0, 0, 0, 0))
    frames_meta: list[dict[str, Any]] = []
    for idx, (name, img) in enumerate(rendered):
        r = idx // cols
        c = idx % cols
        x = c * (max_w + pad)
        y = r * (max_h + pad)
        sheet.paste(img, (x, y))
        frames_meta.append(
            {
                "name": name,
                "index": idx,
                "x": x,
                "y": y,
                "w": img.width,
                "h": img.height,
                "uv": [
                    round(x / sheet_w, 6),
                    round(y / sheet_h, 6),
                    round((x + img.width) / sheet_w, 6),
                    round((y + img.height) / sheet_h, 6),
                ],
            }
        )

    out_png = Path(output_png)
    out_png.parent.mkdir(parents=True, exist_ok=True)
    buf = io.BytesIO()
    sheet.save(buf, format="PNG")
    png_bytes = buf.getvalue()
    out_png.write_bytes(png_bytes)

    meta_path = Path(output_meta) if output_meta else out_png.with_suffix(".spritesheet.json")
    meta_doc: dict[str, Any] = {
        "schema_version": 1,
        "image": out_png.name,
        "width": sheet_w,
        "height": sheet_h,
        "cell_width": max_w,
        "cell_height": max_h,
        "columns": cols,
        "rows": rows,
        "padding": pad,
        "frame_count": len(frames_meta),
        "frames": frames_meta,
    }
    if fps is not None:
        meta_doc["fps"] = fps
    if duration is not None:
        meta_doc["duration"] = duration
    meta_path.write_text(json.dumps(meta_doc, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")

    return {
        "output": str(out_png.resolve()),
        "metadata_output": str(meta_path.resolve()),
        "format": "spritesheet",
        "width": sheet_w,
        "height": sheet_h,
        "columns": cols,
        "rows": rows,
        "frame_count": len(frames_meta),
        "backend": backend,
        "sha256": hashlib.sha256(png_bytes).hexdigest(),
    }
