"""Perceptual visual evaluation sheets: light/dark, grayscale values, silhouette, and small-size thumbnails."""

from __future__ import annotations

import hashlib
import io
from pathlib import Path
from typing import Any

from vectorai.model.scene import Scene
from vectorai.preview.sheet import _make_backdrop, _rasterize_to_pil, _require_pillow
from vectorai.svg.exporter import export_svg


def _to_grayscale_rgba(img: Any) -> Any:
    """Convert RGBA image to perceptual grayscale while preserving alpha."""
    Image, _ = _require_pillow()
    r, g, b, a = img.split()
    gray = img.convert("L")
    return Image.merge("RGBA", (gray, gray, gray, a))


def _to_silhouette_rgba(fg_no_bg: Any) -> Any:
    """Convert non-transparent foreground pixels into a pure high-contrast dark silhouette."""
    Image, _ = _require_pillow()
    alpha = fg_no_bg.getchannel("A")
    # Threshold alpha > 16 to crisp silhouette ink
    mask = alpha.point(lambda v: 255 if v > 16 else 0)
    sil = Image.new("RGBA", fg_no_bg.size, (15, 23, 42, 0))
    solid = Image.new("RGBA", fg_no_bg.size, (15, 23, 42, 255))
    sil.paste(solid, (0, 0), mask)
    return sil


def render_evaluation_sheet(
    scene: Scene,
    output_path: str | Path,
    *,
    panel_width: int = 256,
    thumb_sizes: tuple[int, ...] = (32, 64, 128),
) -> dict[str, Any]:
    """Render a perception evaluation sheet: Light, Dark, Grayscale, Silhouette, and Small-Size Strip."""
    Image, ImageDraw = _require_pillow()

    aspect = scene.height / max(1.0, scene.width)
    pw = max(64, int(panel_width))
    ph = max(64, round(pw * aspect))

    full_svg = export_svg(scene, pretty=False)
    fg_full, backend = _rasterize_to_pil(full_svg, width=pw, height=ph)

    # Also rasterize without scene.background for pure silhouette extraction
    no_bg_scene = Scene.from_dict(scene.to_dict())
    no_bg_scene.background = None
    fg_nobg, _ = _rasterize_to_pil(export_svg(no_bg_scene, pretty=False), width=pw, height=ph)

    p_light = _make_backdrop(pw, ph, "light")
    p_light.alpha_composite(fg_full)

    p_dark = _make_backdrop(pw, ph, "dark")
    p_dark.alpha_composite(fg_full)

    p_gray = _to_grayscale_rgba(p_light)

    p_sil = _make_backdrop(pw, ph, "light")
    p_sil.alpha_composite(_to_silhouette_rgba(fg_nobg))

    top_panels = [
        ("LIGHT", p_light),
        ("DARK", p_dark),
        ("GRAYSCALE (VALUES)", p_gray),
        ("SILHOUETTE", p_sil),
    ]

    pad = 16
    header_h = 26
    max_thumb = max(thumb_sizes) if thumb_sizes else 64
    thumb_row_h = max_thumb + header_h + pad

    sheet_w = pad + len(top_panels) * (pw + pad)
    sheet_h = pad + header_h + ph + pad + thumb_row_h + pad

    sheet = Image.new("RGBA", (sheet_w, sheet_h), (30, 41, 59, 255))
    draw = ImageDraw.Draw(sheet)

    for idx, (label, panel_img) in enumerate(top_panels):
        x = pad + idx * (pw + pad)
        y = pad + header_h
        draw.text((x + 2, pad + 6), label, fill=(241, 245, 249, 255))
        sheet.paste(panel_img, (x, y))
        draw.rectangle([x, y, x + pw - 1, y + ph - 1], outline=(71, 85, 105, 255), width=1)

    # Bottom strip: actual reduced-size thumbnails on light and dark backdrops
    strip_y = pad + header_h + ph + pad
    draw.text((pad + 2, strip_y + 4), "SMALL-SIZE LEGIBILITY", fill=(241, 245, 249, 255))
    cursor_x = pad
    for sz in thumb_sizes:
        tw = max(8, int(sz))
        th = max(8, round(tw * aspect))
        t_fg, _ = _rasterize_to_pil(full_svg, width=tw, height=th)
        for bg_mode in ("light", "dark"):
            tile = _make_backdrop(tw, th, bg_mode)
            tile.alpha_composite(t_fg)
            ty = strip_y + header_h + (max_thumb - th) // 2
            sheet.paste(tile, (cursor_x, ty))
            draw.rectangle([cursor_x, ty, cursor_x + tw - 1, ty + th - 1], outline=(71, 85, 105, 255), width=1)
            cursor_x += tw + 10
        draw.text((cursor_x - (tw + 10) * 2, strip_y + header_h + max_thumb + 2), f"{tw}px", fill=(148, 163, 184, 255))
        cursor_x += 16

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
        "panels": [label for label, _ in top_panels],
        "thumb_sizes": list(thumb_sizes),
        "backend": backend,
        "sha256": hashlib.sha256(png_bytes).hexdigest(),
    }
