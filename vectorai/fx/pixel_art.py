"""Optional non-destructive pixel-art FX pipeline for VectorAI-Tools assets.

Preserves original SVGs untouched and provides deterministic virtual-resolution
rasterization, nearest-neighbor scaling, ordered Bayer 2x2 / 4x4 dithering,
limited-palette quantization, alpha-halo prevention, black & smart luminance-aware
outer/inner outlines, and object- vs composition-space grid anchoring.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from vectorai.color.spaces import parse_hex, relative_luminance

# True ordered Bayer threshold matrices (NOT random noise)
BAYER_2X2: tuple[tuple[float, ...], ...] = (
    (0.0 / 4.0, 2.0 / 4.0),
    (3.0 / 4.0, 1.0 / 4.0),
)

BAYER_4X4: tuple[tuple[float, ...], ...] = (
    (0.0 / 16.0, 8.0 / 16.0, 2.0 / 16.0, 10.0 / 16.0),
    (12.0 / 16.0, 4.0 / 16.0, 14.0 / 16.0, 6.0 / 16.0),
    (3.0 / 16.0, 11.0 / 16.0, 1.0 / 16.0, 9.0 / 16.0),
    (15.0 / 16.0, 7.0 / 16.0, 13.0 / 16.0, 5.0 / 16.0),
)

VALID_OUTLINE_MODES = frozenset({"none", "black", "smart"})
VALID_GRID_ANCHORS = frozenset({"object", "composition"})


@dataclass
class PixelArtConfig:
    """Configuration for deterministic non-destructive pixel-art FX."""

    virtual_width: int = 64
    virtual_height: int = 64
    palette: list[str] = field(
        default_factory=lambda: ["#1e293b", "#3d405b", "#e07a5f", "#f4d35e", "#81b29a", "#fdf8f0"]
    )
    bayer_size: int = 2  # 2 or 4
    dither_strength: float = 0.25  # 0.0 .. 1.0
    alpha_threshold: int = 128  # crisp alpha cutoff to prevent semi-transparent halos
    outline_mode: str = "black"  # "none" | "black" | "smart"
    outer_outline: bool = True
    inner_outline: bool = True
    outline_thickness: int = 1
    grid_anchor: str = "object"  # "object" | "composition"
    anchor_offset: tuple[int, int] = (0, 0)
    upscale_nearest: bool = True


def _palette_rgb_255(palette_hex: list[str]) -> list[tuple[int, int, int, float]]:
    out: list[tuple[int, int, int, float]] = []
    for h in palette_hex:
        r, g, b = parse_hex(h)
        lum = relative_luminance((r, g, b))
        out.append((round(r * 255), round(g * 255), round(b * 255), lum))
    if not out:
        raise ValueError("palette must contain at least one hex color")
    return out


def _nearest_rgb(r: int, g: int, b: int, pal: list[tuple[int, int, int, float]]) -> tuple[int, int, int]:
    best = pal[0]
    best_d = 10**9
    for pr, pg, pb, _ in pal:
        d = (r - pr) ** 2 + (g - pg) ** 2 + (b - pb) ** 2
        if d < best_d:
            best_d = d
            best = (pr, pg, pb, 0.0)
    return (best[0], best[1], best[2])


def _smart_outline_color(
    neighbor_rgb: tuple[int, int, int],
    pal: list[tuple[int, int, int, float]],
) -> tuple[int, int, int]:
    """Pick a palette color darker than the neighbor (or darkest available) for luminance-aware outlines."""
    n_lum = relative_luminance((neighbor_rgb[0] / 255.0, neighbor_rgb[1] / 255.0, neighbor_rgb[2] / 255.0))
    darker = [c for c in pal if c[3] < n_lum - 0.08]
    if darker:
        # Pick the darker color closest in hue/RGB to neighbor for cohesive pixel-art shading
        chosen = min(
            darker,
            key=lambda c: (c[0] - neighbor_rgb[0]) ** 2 + (c[1] - neighbor_rgb[1]) ** 2 + (c[2] - neighbor_rgb[2]) ** 2,
        )
        return (chosen[0], chosen[1], chosen[2])
    darkest = min(pal, key=lambda c: c[3])
    return (darkest[0], darkest[1], darkest[2])


def apply_pixel_art_fx_image(img: Any, config: PixelArtConfig) -> Any:
    """Apply the deterministic pixel-art FX pipeline to a PIL RGBA Image without mutating the input."""
    from PIL import Image

    if config.bayer_size not in (2, 4):
        raise ValueError("bayer_size must be 2 or 4")
    if config.outline_mode not in VALID_OUTLINE_MODES:
        raise ValueError(f"outline_mode must be one of {sorted(VALID_OUTLINE_MODES)}")
    if config.grid_anchor not in VALID_GRID_ANCHORS:
        raise ValueError(f"grid_anchor must be one of {sorted(VALID_GRID_ANCHORS)}")

    src = img.convert("RGBA")
    orig_w, orig_h = src.size
    vw = max(4, int(config.virtual_width))
    vh = max(4, int(config.virtual_height))
    pal = _palette_rgb_255(config.palette)
    matrix = BAYER_2X2 if config.bayer_size == 2 else BAYER_4X4
    msize = config.bayer_size
    dither_amp = max(0.0, min(1.0, float(config.dither_strength))) * 64.0
    ox, oy = config.anchor_offset if config.grid_anchor == "composition" else (0, 0)

    # 1. Downsample to virtual resolution via nearest-neighbor
    small = src.resize((vw, vh), Image.Resampling.NEAREST)
    px = small.load()

    # 2. Alpha cleanup (halo prevention) + ordered Bayer dithering + palette quantization
    grid: list[list[tuple[int, int, int, int]]] = [[(0, 0, 0, 0) for _ in range(vw)] for _ in range(vh)]
    for y in range(vh):
        for x in range(vw):
            r, g, b, a = px[x, y]
            if a < config.alpha_threshold:
                grid[y][x] = (0, 0, 0, 0)
                continue
            bayer_val = matrix[(y + oy) % msize][(x + ox) % msize] - 0.5
            bias = round(bayer_val * dither_amp)
            qr, qg, qb = _nearest_rgb(
                max(0, min(255, r + bias)),
                max(0, min(255, g + bias)),
                max(0, min(255, b + bias)),
                pal,
            )
            grid[y][x] = (qr, qg, qb, 255)

    # 3. Outer & optional inner outlines in virtual pixels
    out_grid = [row[:] for row in grid]
    thick = max(1, int(config.outline_thickness))
    if config.outline_mode != "none":
        if config.outer_outline:
            for y in range(vh):
                for x in range(vw):
                    if grid[y][x][3] > 0:
                        continue
                    neighbor_rgb: tuple[int, int, int] | None = None
                    for dy in range(-thick, thick + 1):
                        for dx in range(-thick, thick + 1):
                            if dx == 0 and dy == 0:
                                continue
                            if abs(dx) + abs(dy) > thick:
                                continue
                            nx, ny = x + dx, y + dy
                            if 0 <= nx < vw and 0 <= ny < vh and grid[ny][nx][3] > 0:
                                neighbor_rgb = grid[ny][nx][:3]
                                break
                        if neighbor_rgb is not None:
                            break
                    if neighbor_rgb is not None:
                        col = (0, 0, 0) if config.outline_mode == "black" else _smart_outline_color(neighbor_rgb, pal)
                        out_grid[y][x] = (col[0], col[1], col[2], 255)

        if config.inner_outline:
            for y in range(vh):
                for x in range(vw):
                    if grid[y][x][3] == 0:
                        continue
                    cur = grid[y][x][:3]
                    cur_lum = relative_luminance((cur[0] / 255.0, cur[1] / 255.0, cur[2] / 255.0))
                    # Pixel-perfect 4-connected internal boundary detection:
                    # Place outline on the darker/outer side of a clear color or luminance boundary
                    # so bright features (like eye sclera) keep their crisp shape.
                    is_edge = False
                    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        nx, ny = x + dx, y + dy
                        if 0 <= nx < vw and 0 <= ny < vh and grid[ny][nx][3] > 0:
                            nb = grid[ny][nx][:3]
                            if nb == cur:
                                continue
                            nb_lum = relative_luminance((nb[0] / 255.0, nb[1] / 255.0, nb[2] / 255.0))
                            rgb_diff = abs(cur[0] - nb[0]) + abs(cur[1] - nb[1]) + abs(cur[2] - nb[2])
                            if (nb_lum > cur_lum + 0.08) and (rgb_diff >= 60 or abs(nb_lum - cur_lum) >= 0.14):
                                is_edge = True
                                break
                    if is_edge:
                        col = (0, 0, 0) if config.outline_mode == "black" else _smart_outline_color(cur, pal)
                        out_grid[y][x] = (col[0], col[1], col[2], 255)

    out_small = Image.new("RGBA", (vw, vh))
    out_px = out_small.load()
    for y in range(vh):
        for x in range(vw):
            out_px[x, y] = out_grid[y][x]

    if config.upscale_nearest:
        return out_small.resize((orig_w, orig_h), Image.Resampling.NEAREST)
    return out_small


def render_svg_with_pixel_art_fx(
    svg_text: str,
    config: PixelArtConfig,
    *,
    output_png: str | Path | None = None,
) -> Any:
    """Non-destructively rasterize an SVG string and apply pixel-art FX."""
    import io

    import resvg_py
    from PIL import Image

    raw_bytes = resvg_py.svg_to_bytes(svg_string=svg_text)
    with Image.open(io.BytesIO(raw_bytes)) as img:
        result = apply_pixel_art_fx_image(img, config)

    if output_png is not None:
        out = Path(output_png)
        out.parent.mkdir(parents=True, exist_ok=True)
        result.save(out)
    return result
