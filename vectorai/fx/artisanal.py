"""Deterministic artisanal & handcrafted visual FX for animated vector illustrations.

Clearly separates:
- Static spatial deformation (hand_drawn_wobble, paper_cutout_shadow)
- Temporal animated variation quantized to configurable boil_fps (6, 8, 12, 15 Hz)
  independently of final video FPS (line_boil, organic_jitter)
- Composable tactile finishes (paper_grain, risograph_grain, gouache_texture,
  ink_bleed, halftone)

100% deterministic from (seed, time_sec): never uses Date.now(), unseeded random,
or independent clocks.
"""

from __future__ import annotations

import copy
import io
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from vectorai.art.organic import handcrafted_contour_d
from vectorai.geometry.deform import node_to_editable_path
from vectorai.model.geometry import Transform2D
from vectorai.model.nodes import GroupNode, PathNode, VectorNode
from vectorai.model.scene import Scene
from vectorai.svg.exporter import export_svg


def quantize_time_step(time_sec: float, rate_hz: float) -> int:
    """Quantize composition time (seconds) into a discrete step at rate_hz (e.g. 6, 8, 12, 15 Hz)."""
    t = max(0.0, float(time_sec))
    hz = max(0.5, float(rate_hz))
    return int(math.floor(t * hz + 1e-9))


def _hash_unit(a: int, b: int, seed: int) -> float:
    """Deterministic hash in [0.0, 1.0) from integer coordinates and seed (zero global RNG state)."""
    h = (a * 374761393 + b * 668265263 + seed * 1442695041) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    h = (h ^ (h >> 16)) & 0xFFFFFFFF
    return h / 4294967296.0


@dataclass
class ArtisanalFXConfig:
    """Composable artisanal FX configuration with per-effect intensities in [0.0, 1.0]."""

    seed: int = 42
    boil_fps: float = 8.0  # 6, 8, 12, 15 Hz independent of video FPS

    # Static spatial deformations (constant over time)
    hand_drawn_wobble: float = 0.0
    edge_jitter: float = 0.0  # pronounced handmade edge/contour roughening (0.0 .. 1.0)
    edge_jitter_scale: float = 3.5  # cell size in pixels for smooth organic edge displacement
    paper_cutout_shadow: float = 0.0
    shadow_offset: tuple[int, int] = (4, 6)
    shadow_blur: float = 3.0

    # Temporal animated variations (quantized to boil_fps)
    line_boil: float = 0.0
    organic_jitter: float = 0.0

    # Composable tactile surface finishes
    paper_grain: float = 0.0
    risograph_grain: float = 0.0
    gouache_texture: float = 0.0
    ink_bleed: float = 0.0
    halftone: float = 0.0
    halftone_cell: int = 6
    animate_grain: bool = False  # If True, grain steps at boil_fps; otherwise static


def _apply_vector_fx_to_node(node: VectorNode, config: ArtisanalFXConfig, step: int) -> None:
    """Apply static wobble and/or temporal line boil + organic jitter to a single node."""
    # 1. Static spatial wobble (independent of time step)
    if config.hand_drawn_wobble > 0.0 and isinstance(node, PathNode):
        node.d = handcrafted_contour_d(
            node.d,
            mode="wobble",
            intensity=min(0.45, config.hand_drawn_wobble * 0.45),
            frequency=2.5,
            seed=config.seed,
            scale_adaptive=True,
        )

    # 2. Temporal Line Boil (subtle low-frequency redraw at boil_fps, preserving structure)
    if config.line_boil > 0.0 and isinstance(node, PathNode):
        boil_seed = config.seed + step * 97
        node.d = handcrafted_contour_d(
            node.d,
            mode="painted",
            intensity=min(0.28, config.line_boil * 0.25),
            frequency=2.0,
            seed=boil_seed,
            scale_adaptive=True,
        )
    elif config.line_boil > 0.0 and not isinstance(node, GroupNode):
        # Convert primitive to editable path only if line_boil is requested on it
        try:
            ep = node_to_editable_path(node)
            _ = ep  # primitives stay non-destructive if not PathNode; jitter handles transform
        except Exception:
            pass

    # 3. Temporal Organic Jitter (subtle micro-translation & micro-rotation at boil_fps)
    if config.organic_jitter > 0.0:
        amp = min(1.0, config.organic_jitter)
        dx = (_hash_unit(step, 1, config.seed) - 0.5) * 3.0 * amp
        dy = (_hash_unit(step, 2, config.seed) - 0.5) * 3.0 * amp
        deg = (_hash_unit(step, 3, config.seed) - 0.5) * 2.2 * amp
        bb = node.world_bbox()
        if bb is not None:
            cx, cy = (bb.min_x + bb.max_x) * 0.5, (bb.min_y + bb.max_y) * 0.5
        else:
            cx, cy = 0.0, 0.0
        t = (
            Transform2D.translate(cx + dx, cy + dy)
            .compose(Transform2D.rotate(deg))
            .compose(Transform2D.translate(-cx, -cy))
        )
        node.transform = node.transform.compose(t)


def apply_artisanal_fx_to_scene(
    scene: Scene,
    config: ArtisanalFXConfig,
    *,
    target_ids: list[str] | set[str] | None = None,
    time_sec: float = 0.0,
) -> Scene:
    """Non-destructively return a new Scene with static & temporal vector FX applied to selected nodes."""
    cloned = copy.deepcopy(scene)
    step = quantize_time_step(time_sec, config.boil_fps)
    targets = set(target_ids) if target_ids is not None else None

    for node in cloned.iter_nodes():
        if targets is not None and node.id not in targets:
            continue
        _apply_vector_fx_to_node(node, config, step)
    return cloned


def apply_artisanal_fx_image(img: Any, config: ArtisanalFXConfig, *, time_sec: float = 0.0) -> Any:
    """Apply deterministic tactile surface FX (cutout shadow, ink bleed, gouache, riso, halftone, paper grain)."""
    from PIL import Image, ImageFilter

    base = img.convert("RGBA")
    w, h = base.size
    step = quantize_time_step(time_sec, config.boil_fps) if config.animate_grain else 0
    grain_seed = config.seed + step * 131

    # 0. Pronounced handmade edge jitter (smooth 2D value-noise displacement across all contours)
    if config.edge_jitter > 0.0:
        cell_sz = max(1.5, float(config.edge_jitter_scale))
        amp = max(0.0, min(1.0, float(config.edge_jitter))) * 2.6
        src_px = base.load()
        displaced = Image.new("RGBA", (w, h))
        dst_px = displaced.load()
        j_seed = config.seed + 509

        def _val_noise(gx: float, gy: float, s: int) -> float:
            ix, iy = int(math.floor(gx)), int(math.floor(gy))
            fx, fy = gx - ix, gy - iy
            ux = fx * fx * (3.0 - 2.0 * fx)
            uy = fy * fy * (3.0 - 2.0 * fy)
            v00 = _hash_unit(ix, iy, s)
            v10 = _hash_unit(ix + 1, iy, s)
            v01 = _hash_unit(ix, iy + 1, s)
            v11 = _hash_unit(ix + 1, iy + 1, s)
            return (v00 * (1.0 - ux) + v10 * ux) * (1.0 - uy) + (v01 * (1.0 - ux) + v11 * ux) * uy

        for y in range(h):
            gy = y / cell_sz
            for x in range(w):
                gx = x / cell_sz
                dx = (_val_noise(gx, gy, j_seed) - 0.5) * 2.0 * amp
                dy = (_val_noise(gx, gy, j_seed + 71) - 0.5) * 2.0 * amp
                sx = max(0, min(w - 1, round(x + dx)))
                sy = max(0, min(h - 1, round(y + dy)))
                dst_px[x, y] = src_px[sx, sy]
        base = displaced

    # 1. Static Paper Cutout Shadow (drop shadow behind opaque alpha)
    if config.paper_cutout_shadow > 0.0:
        alpha = base.getchannel("A")
        sh_alpha = alpha.point(lambda a: int(a * min(1.0, config.paper_cutout_shadow) * 0.45))
        shadow = Image.new("RGBA", (w, h), (28, 25, 36, 0))
        shadow.putalpha(sh_alpha)
        if config.shadow_blur > 0:
            shadow = shadow.filter(ImageFilter.GaussianBlur(radius=config.shadow_blur))
        canvas = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        canvas.alpha_composite(shadow, dest=config.shadow_offset)
        canvas.alpha_composite(base)
        base = canvas

    # 2. Ink Bleed (subtle darkening expansion of dark contours)
    if config.ink_bleed > 0.0:
        bleed = base.filter(ImageFilter.MinFilter(size=3))
        base = Image.blend(base, bleed, alpha=min(0.4, config.ink_bleed * 0.35))

    # 3. Risograph Grain (subtle channel misregistration + grainy speckle)
    if config.risograph_grain > 0.0:
        riso_amp = min(1.0, config.risograph_grain)
        r, g, b, a = base.split()
        shift = max(1, round(riso_amp * 2))
        r_shifted = Image.new("L", (w, h), 0)
        r_shifted.paste(r, (shift, 0))
        b_shifted = Image.new("L", (w, h), 0)
        b_shifted.paste(b, (-shift, 0))
        misreg = Image.merge("RGBA", (r_shifted, g, b_shifted, a))
        base = Image.blend(base, misreg, alpha=riso_amp * 0.45)

    # 4. Pixel-level deterministic passes: gouache, halftone, paper grain
    need_px = (
        config.gouache_texture > 0.0
        or config.halftone > 0.0
        or config.paper_grain > 0.0
        or config.risograph_grain > 0.0
    )
    if need_px:
        out = base.copy()
        px = out.load()
        cell = max(3, int(config.halftone_cell))
        for y in range(h):
            for x in range(w):
                r, g, b, a = px[x, y]
                if a == 0:
                    continue
                factor = 1.0

                # Gouache-like low-frequency brushstroke wash (multiplicative so saturated colors don't clip)
                if config.gouache_texture > 0.0:
                    wash = (
                        0.6 * math.sin(x * 0.09 + config.seed) * math.cos(y * 0.07 - config.seed * 0.5)
                        + 0.4 * math.sin((x + y) * 0.05 + config.seed * 1.3)
                    )
                    factor += wash * 0.14 * min(1.0, config.gouache_texture)

                # Ordered Halftone screen
                if config.halftone > 0.0:
                    lum = (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255.0
                    cx = ((x % cell) + 0.5) / cell - 0.5
                    cy = ((y % cell) + 0.5) / cell - 0.5
                    dist = math.hypot(cx, cy)
                    dot_r = (1.0 - lum) * 0.55
                    if dist < dot_r:
                        factor -= 0.16 * min(1.0, config.halftone)

                # Deterministic Paper Grain & Risograph speckle (works evenly on saturated yellows/oranges/greens)
                grain_strength = max(config.paper_grain, config.risograph_grain * 0.7)
                if grain_strength > 0.0:
                    n = _hash_unit(x, y, grain_seed) - 0.55  # slightly shadow-biased to avoid clipping bright channels
                    factor += n * 0.24 * min(1.0, grain_strength)

                if factor != 1.0:
                    px[x, y] = (
                        max(0, min(255, round(r * factor))),
                        max(0, min(255, round(g * factor))),
                        max(0, min(255, round(b * factor))),
                        a,
                    )
        base = out

    return base


def render_scene_with_artisanal_fx(
    scene: Scene,
    config: ArtisanalFXConfig,
    *,
    target_ids: list[str] | set[str] | None = None,
    time_sec: float = 0.0,
    output_png: str | Path | None = None,
) -> Any:
    """Render a Scene with non-destructive artisanal FX at deterministic composition time_sec."""
    import resvg_py
    from PIL import Image

    fx_scene = apply_artisanal_fx_to_scene(scene, config, target_ids=target_ids, time_sec=time_sec)
    svg_text = export_svg(fx_scene)
    raw = resvg_py.svg_to_bytes(svg_string=svg_text)
    with Image.open(io.BytesIO(raw)) as img:
        out_img = apply_artisanal_fx_image(img, config, time_sec=time_sec)

    if output_png is not None:
        p = Path(output_png)
        p.parent.mkdir(parents=True, exist_ok=True)
        out_img.save(p)
    return out_img
