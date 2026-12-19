"""FX Studio Preset Bridge & High-Level Motion Rendering Pipeline.

Loads presets exported by `tools/fx_studio.html` (`vectorai_fx_presets.json`),
exposes built-in studio presets out-of-the-box, applies deterministic Artisanal +
Pixel-Art FX chains per frame, and renders Timeline v2 scenes directly to GIF,
PNG frame sequences, or MP4 (when ffmpeg is installed) with optional contact-sheet
visual review.
"""

from __future__ import annotations

import io
import json
import shutil
import subprocess
from pathlib import Path
from typing import Any

from vectorai.fx.artisanal import ArtisanalFXConfig, apply_artisanal_fx_image
from vectorai.fx.pixel_art import PixelArtConfig, apply_pixel_art_fx_image
from vectorai.model.scene import Scene
from vectorai.svg.exporter import export_svg

# Built-in presets synced directly with tools/fx_studio.html
BUILTIN_FX_PRESETS: dict[str, dict[str, Any]] = {
    "pixelart-smart-and-better": {
        "artisanal": {"enabled": False, "edge_jitter": 0.35, "edge_jitter_scale": 6.5, "paper_grain": 0.3, "gouache_texture": 0.25, "halftone": 0.0, "seed": 42, "boil_fps": 8.0},
        "pixel_art": {"enabled": True, "virtual_width": 256, "virtual_height": 256, "dither_mode": "bayer2", "dither_strength": 0.2, "outline_mode": "smart", "inner_outline": False, "outer_outline": True, "outline_thickness": 1},
    },
    "handmade-3fps-mejor-preajuste": {
        "artisanal": {"enabled": True, "edge_jitter": 0.4, "edge_jitter_scale": 3.0, "paper_grain": 0.5, "gouache_texture": 0.0, "halftone": 0.0, "seed": 42, "boil_fps": 3.0, "animate_grain": True},
        "pixel_art": {"enabled": False},
    },
    "handmade-and-pixelart-professional": {
        "artisanal": {"enabled": True, "edge_jitter": 0.3, "edge_jitter_scale": 14.0, "paper_grain": 0.0, "gouache_texture": 0.0, "halftone": 0.0, "seed": 42, "boil_fps": 3.0},
        "pixel_art": {"enabled": True, "virtual_width": 256, "virtual_height": 256, "dither_mode": "bayer2", "dither_strength": 0.2, "outline_mode": "smart", "inner_outline": False, "outer_outline": True, "outline_thickness": 1},
    },
    "editorial-risograph": {
        "artisanal": {"enabled": True, "edge_jitter": 0.22, "edge_jitter_scale": 6.0, "paper_grain": 0.35, "risograph_grain": 0.35, "gouache_texture": 0.15, "halftone": 0.15, "seed": 42, "boil_fps": 6.0},
        "pixel_art": {"enabled": False},
    },
    "clean-commercial": {
        "artisanal": {"enabled": False},
        "pixel_art": {"enabled": False},
    },
}


def load_fx_presets(presets_file: str | Path | None = None) -> dict[str, dict[str, Any]]:
    """Load built-in FX Studio presets merged with an optional external `vectorai_fx_presets.json`."""
    merged = {k: dict(v) for k, v in BUILTIN_FX_PRESETS.items()}
    if presets_file is not None:
        p = Path(presets_file)
        if p.exists():
            data = json.loads(p.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                merged.update(data)
    return merged


def apply_fx_preset_image(
    img: Any,
    preset: str | dict[str, Any],
    *,
    time_sec: float = 0.0,
    presets_file: str | Path | None = None,
) -> Any:
    """Apply an FX Studio preset (by name or dict) deterministically to a PIL Image."""
    if isinstance(preset, str):
        all_presets = load_fx_presets(presets_file)
        if preset not in all_presets:
            raise ValueError(f"Unknown FX preset {preset!r}; available: {sorted(all_presets)}")
        cfg = all_presets[preset]
    else:
        cfg = preset

    out = img
    art = cfg.get("artisanal") or {}
    if art.get("enabled"):
        acfg = ArtisanalFXConfig(
            seed=int(art.get("seed", 42)),
            boil_fps=float(art.get("boil_fps", 8.0)),
            edge_jitter=float(art.get("edge_jitter", 0.0)),
            edge_jitter_scale=float(art.get("edge_jitter_scale", 3.5)),
            paper_grain=float(art.get("paper_grain", 0.0)),
            risograph_grain=float(art.get("risograph_grain", 0.0)),
            gouache_texture=float(art.get("gouache_texture", 0.0)),
            halftone=float(art.get("halftone", 0.0)),
            paper_cutout_shadow=float(art.get("paper_cutout_shadow", 0.0)),
            ink_bleed=float(art.get("ink_bleed", 0.0)),
            animate_grain=bool(art.get("animate_grain", True)),
        )
        out = apply_artisanal_fx_image(out, acfg, time_sec=time_sec)

    px = cfg.get("pixel_art") or {}
    if px.get("enabled"):
        dmode = str(px.get("dither_mode", "bayer2")).lower()
        bayer_size = 4 if "4" in dmode else 2
        dither_strength = 0.0 if dmode == "none" else float(px.get("dither_strength", 0.2))
        palette = px.get("palette") or ["#1e293b", "#3d405b", "#e07a5f", "#f4d35e", "#81b29a", "#f5ebd2", "#ffffff"]
        pcfg = PixelArtConfig(
            virtual_width=int(px.get("virtual_width", 128)),
            virtual_height=int(px.get("virtual_height", 128)),
            palette=list(palette),
            bayer_size=bayer_size,
            dither_strength=dither_strength,
            outline_mode=str(px.get("outline_mode", "smart")),
            outer_outline=bool(px.get("outer_outline", True)),
            inner_outline=bool(px.get("inner_outline", False)),
            outline_thickness=int(px.get("outline_thickness", 1)),
        )
        out = apply_pixel_art_fx_image(out, pcfg)

    return out


def render_timeline_media(
    scene: Scene,
    timeline: Any,
    output_path: str | Path,
    *,
    fps: int | None = None,
    scale: float = 1.0,
    fx_preset: str | dict[str, Any] | None = None,
    presets_file: str | Path | None = None,
    review_sheet_path: str | Path | None = None,
) -> dict[str, Any]:
    """Render a Scene + Timeline v2 directly to GIF, MP4 (via ffmpeg), or PNG frame folder."""
    import resvg_py
    from PIL import Image

    from vectorai.art.motion_engine import evaluate_timeline_scene

    use_fps = max(1, int(fps or timeline.fps or 24))
    n_frames = max(1, int(round(timeline.duration * use_fps)))
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)

    frames: list[Image.Image] = []
    for idx in range(n_frames):
        t = idx / use_fps
        ev_scene = evaluate_timeline_scene(scene, timeline, t)
        svg_str = export_svg(ev_scene, precision=2, pretty=False)
        png_bytes = resvg_py.svg_to_bytes(svg_string=svg_str, zoom=max(0.25, float(scale)))
        img = Image.open(io.BytesIO(png_bytes)).convert("RGBA")
        if fx_preset is not None:
            img = apply_fx_preset_image(img, fx_preset, time_sec=t, presets_file=presets_file)
        frames.append(img)

    ext = out.suffix.lower()
    if ext == ".gif":
        frames[0].save(
            out,
            save_all=True,
            append_images=frames[1:],
            duration=max(20, int(round(1000.0 / use_fps))),
            loop=0,
            disposal=2,
        )
    elif ext == ".mp4":
        ffmpeg = shutil.which("ffmpeg")
        if not ffmpeg:
            raise RuntimeError("ffmpeg is required for .mp4 export; use .gif or a directory for PNG frames.")
        tmp_dir = out.parent / f".{out.stem}_frames"
        tmp_dir.mkdir(parents=True, exist_ok=True)
        for i, fr in enumerate(frames):
            fr.convert("RGB").save(tmp_dir / f"frame_{i:04d}.png")
        subprocess.run(
            [
                ffmpeg,
                "-y",
                "-framerate",
                str(use_fps),
                "-i",
                str(tmp_dir / "frame_%04d.png"),
                "-c:v",
                "libx264",
                "-pix_fmt",
                "yuv420p",
                "-crf",
                "18",
                str(out),
            ],
            check=True,
            capture_output=True,
        )
        shutil.rmtree(tmp_dir, ignore_errors=True)
    else:
        out.mkdir(parents=True, exist_ok=True)
        for i, fr in enumerate(frames):
            fr.save(out / f"frame_{i:04d}.png")

    review_report: dict[str, Any] | None = None
    if review_sheet_path is not None:
        from vectorai.preview.animation_review import review_animation_frames

        review_report = review_animation_frames(frames, contact_sheet_path=review_sheet_path, max_sheet_frames=12)

    return {
        "ok": True,
        "output": str(out.resolve()),
        "frames": n_frames,
        "fps": use_fps,
        "duration": timeline.duration,
        "fx_preset": fx_preset if isinstance(fx_preset, str) else ("custom" if fx_preset else None),
        "review": review_report,
    }
