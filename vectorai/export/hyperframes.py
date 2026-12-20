"""Optional HyperFrames HTML/SVG composition helper and vertical 9:16 motion safe-zone presets."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from vectorai.model.scene import Scene
from vectorai.svg.exporter import export_svg

# Standard vertical 9:16 (TikTok / Reels / Shorts) and horizontal 16:9 safe-zone presets.
MOTION_SAFE_ZONES: dict[str, dict[str, Any]] = {
    "vertical_9_16": {
        "width": 1080,
        "height": 1920,
        "aspect_ratio": "9:16",
        "recommended_duration_sec": [30, 60],
        "margins_ratio": {"top": 0.14, "bottom": 0.20, "left": 0.06, "right": 0.15},
        "safe_box": {"x": 65, "y": 269, "width": 853, "height": 1267},
        "notes": "Avoids top status/title chrome, bottom captions/CTA, and right-side social action icons.",
    },
    "vertical_9_16_draft": {
        "width": 540,
        "height": 960,
        "aspect_ratio": "9:16",
        "recommended_duration_sec": [30, 60],
        "margins_ratio": {"top": 0.14, "bottom": 0.20, "left": 0.06, "right": 0.15},
        "safe_box": {"x": 32, "y": 134, "width": 427, "height": 634},
        "notes": "Half-resolution fast-iteration vertical 9:16 preset.",
    },
    "landscape_16_9": {
        "width": 1920,
        "height": 1080,
        "aspect_ratio": "16:9",
        "recommended_duration_sec": [15, 90],
        "margins_ratio": {"top": 0.06, "bottom": 0.10, "left": 0.06, "right": 0.06},
        "safe_box": {"x": 115, "y": 65, "width": 1690, "height": 907},
        "notes": "Standard horizontal explainer / YouTube safe framing.",
    },
}

_ID_ATTR_RE = re.compile(r'\bid="([^"]+)"')
_URL_REF_RE = re.compile(r'url\(#([^)]+)\)')
_HREF_REF_RE = re.compile(r'href="#([^"]+)"')


def prefix_svg_ids(svg_text: str, prefix: str) -> str:
    """Prefix all internal SVG IDs and url(#...)/href="#..." references so multiple inline SVGs never collide."""
    clean_prefix = re.sub(r"[^a-zA-Z0-9_-]", "_", prefix).strip("_")
    if not clean_prefix:
        return svg_text
    ids = set(_ID_ATTR_RE.findall(svg_text))
    if not ids:
        return svg_text

    def _sub_id(m: re.Match[str]) -> str:
        return f'id="{clean_prefix}-{m.group(1)}"'

    def _sub_url(m: re.Match[str]) -> str:
        ref = m.group(1)
        return f"url(#{clean_prefix}-{ref})" if ref in ids else m.group(0)

    def _sub_href(m: re.Match[str]) -> str:
        ref = m.group(1)
        return f'href="#{clean_prefix}-{ref}"' if ref in ids else m.group(0)

    out = _ID_ATTR_RE.sub(_sub_id, svg_text)
    out = _URL_REF_RE.sub(_sub_url, out)
    out = _HREF_REF_RE.sub(_sub_href, out)
    return out


def build_hyperframes_scene_html(
    scene: Scene,
    *,
    composition_id: str = "scene_main",
    duration: float = 5.0,
    width: int | None = None,
    height: int | None = None,
    id_prefix: str | None = None,
    standalone: bool = True,
) -> str:
    """Generate an optional HyperFrames-compatible HTML composition embedding the Scene as inline SVG."""
    w = int(width or round(scene.width))
    h = int(height or round(scene.height))
    svg_raw = export_svg(scene, precision=3, pretty=False)
    svg_inline = "\n".join(ln for ln in svg_raw.splitlines() if not ln.strip().startswith("<?xml"))
    # HyperFrames reserves `data-layer` (deprecated alias of data-track-index; lint error), keep our marker privately
    svg_inline = svg_inline.replace('data-layer="true"', 'data-vai-layer="true"')
    if id_prefix:
        svg_inline = prefix_svg_ids(svg_inline, id_prefix)

    if not standalone:
        return (
            "<template>\n"
            "  <style>\n"
            "    #root { position: absolute; inset: 0; overflow: hidden; }\n"
            "    #root svg { width: 100%; height: 100%; display: block; }\n"
            "  </style>\n"
            f'  <div id="root" data-composition-id="{composition_id}" data-width="{w}" data-height="{h}">\n'
            f"    {svg_inline}\n"
            "  </div>\n"
            "  <script>\n"
            "    const tl = gsap.timeline({ paused: true });\n"
            f'    window.__timelines["{composition_id}"] = tl;\n'
            "  </script>\n"
            "</template>\n"
        )

    return (
        "<!DOCTYPE html>\n"
        '<html lang="en">\n'
        "<head>\n"
        '  <meta charset="UTF-8" />\n'
        f"  <title>{scene.title or composition_id}</title>\n"
        "  <style>\n"
        "    * { box-sizing: border-box; margin: 0; padding: 0; }\n"
        f"    html, body {{ width: {w}px; height: {h}px; overflow: hidden; }}\n"
        f"    #root {{ position: relative; width: {w}px; height: {h}px; overflow: hidden; }}\n"
        "    #root svg { width: 100%; height: 100%; display: block; }\n"
        "  </style>\n"
        "</head>\n"
        "<body>\n"
        f'  <div id="root" data-composition-id="{composition_id}" data-start="0" data-duration="{duration}" data-width="{w}" data-height="{h}" data-no-timeline>\n'
        f"    {svg_inline}\n"
        "  </div>\n"
        "</body>\n"
        "</html>\n"
    )


def export_hyperframes_html(
    scene: Scene,
    output_path: str | Path,
    *,
    composition_id: str = "scene_main",
    duration: float = 5.0,
    width: int | None = None,
    height: int | None = None,
    id_prefix: str | None = None,
    standalone: bool = True,
) -> dict[str, Any]:
    """Write an optional HyperFrames-compatible HTML composition file embedding the Scene's inline SVG."""
    html = build_hyperframes_scene_html(
        scene,
        composition_id=composition_id,
        duration=duration,
        width=width,
        height=height,
        id_prefix=id_prefix,
        standalone=standalone,
    )
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8")
    return {
        "ok": True,
        "output": str(out.resolve()),
        "format": "hyperframes_html",
        "composition_id": composition_id,
        "duration": duration,
        "width": int(width or round(scene.width)),
        "height": int(height or round(scene.height)),
        "standalone": standalone,
        "bytes": len(html.encode("utf-8")),
    }
