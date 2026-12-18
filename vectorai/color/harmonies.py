"""Color harmonies, limited/extended palettes, lighting ramps, tonal planes, and contrast analysis."""

from __future__ import annotations

import random
from typing import Any

from vectorai.color.spaces import (
    adjust_oklch,
    contrast_ratio,
    describe_color,
    oklab_distance,
    oklch_to_hex,
    parse_hex,
    rgb_to_oklch,
)

HARMONY_OFFSETS: dict[str, list[float]] = {
    "monochromatic": [0.0],
    "analogous": [-30.0, 0.0, 30.0],
    "complementary": [0.0, 180.0],
    "split_complementary": [0.0, 150.0, 210.0],
    "triadic": [0.0, 120.0, 240.0],
    "tetradic": [0.0, 60.0, 180.0, 240.0],
    "square": [0.0, 90.0, 180.0, 270.0],
}


def generate_harmony(
    base_hex: str,
    scheme: str = "analogous",
    *,
    steps: int = 5,
) -> list[str]:
    """Generate a perceptually uniform OKLCH color harmony with automatic sRGB gamut mapping."""
    if scheme not in HARMONY_OFFSETS:
        raise ValueError(f"Unsupported harmony scheme {scheme!r}; expected one of {sorted(HARMONY_OFFSETS)}")
    L, C, h = rgb_to_oklch(parse_hex(base_hex))
    if scheme == "monochromatic":
        n = max(2, int(steps))
        lo_l = max(0.16, L - 0.32)
        hi_l = min(0.92, L + 0.32)
        return [
            oklch_to_hex(lo_l + (hi_l - lo_l) * (i / (n - 1)), C * (0.75 + 0.25 * (1.0 - abs(2 * i / (n - 1) - 1))), h)
            for i in range(n)
        ]
    return [oklch_to_hex(L, C, (h + off) % 360.0) for off in HARMONY_OFFSETS[scheme]]


def generate_lighting_ramp(
    base_hex: str,
    *,
    steps: int = 5,
    contrast: float = 0.32,
    warm_light: bool = True,
    cool_shadow: bool = True,
) -> list[str]:
    """Generate a shadow-to-highlight perceptual value ramp in OKLCH with optional temperature shift."""
    n = max(2, int(steps))
    L, C, h = rgb_to_oklch(parse_hex(base_hex))
    ramp: list[str] = []
    for i in range(n):
        # t in [-1, 1]: -1 = deepest shadow, 0 = base midtone, +1 = brightest highlight
        t = (2.0 * i / (n - 1)) - 1.0
        new_l = max(0.08, min(0.96, L + t * contrast))
        # Taper chroma smoothly near white/black so highlights don't look neon and shadows stay rich
        chroma_factor = 1.0 - 0.35 * (t * t)
        new_c = max(0.0, C * chroma_factor)
        new_h = h
        if t > 0 and warm_light:
            diff = ((70.0 - h + 180.0) % 360.0) - 180.0
            new_h = (h + diff * 0.16 * t) % 360.0
        elif t < 0 and cool_shadow:
            diff = ((255.0 - h + 180.0) % 360.0) - 180.0
            new_h = (h + diff * 0.18 * (-t)) % 360.0
        ramp.append(oklch_to_hex(new_l, new_c, new_h))
    return ramp


def generate_palette(
    base_hex: str,
    *,
    mode: str = "limited",
    scheme: str = "split_complementary",
    dark_mode: bool = False,
) -> dict[str, Any]:
    """Generate a limited (semantic roles) or extended (multi-ramp) perceptual palette."""
    if mode not in ("limited", "extended"):
        raise ValueError(f"Palette mode must be 'limited' or 'extended', got {mode!r}")
    L, C, h = rgb_to_oklch(parse_hex(base_hex))
    harmony = generate_harmony(base_hex, scheme=scheme)
    secondary = harmony[1] if len(harmony) > 1 else adjust_oklch(base_hex, dh=30.0)
    accent = harmony[-1] if len(harmony) > 2 else adjust_oklch(base_hex, dh=180.0)

    if dark_mode:
        bg = oklch_to_hex(0.16, min(0.03, C * 0.2), h)
        surface = oklch_to_hex(0.24, min(0.04, C * 0.25), h)
        ink = oklch_to_hex(0.95, min(0.015, C * 0.1), h)
    else:
        bg = oklch_to_hex(0.96, min(0.015, C * 0.12), h)
        surface = oklch_to_hex(0.90, min(0.025, C * 0.18), h)
        ink = oklch_to_hex(0.18, min(0.03, C * 0.2), h)

    roles = {
        "bg": bg,
        "surface": surface,
        "primary": oklch_to_hex(L, C, h),
        "secondary": secondary,
        "accent": accent,
        "ink": ink,
    }
    if mode == "limited":
        return {"mode": "limited", "scheme": scheme, "roles": roles}

    return {
        "mode": "extended",
        "scheme": scheme,
        "roles": roles,
        "ramps": {
            "primary": generate_lighting_ramp(roles["primary"], steps=5),
            "secondary": generate_lighting_ramp(roles["secondary"], steps=5),
            "accent": generate_lighting_ramp(roles["accent"], steps=5),
            "neutral": generate_lighting_ramp(surface, steps=5, contrast=0.36, warm_light=False, cool_shadow=False),
        },
    }


def plan_tonal_planes(
    base_hex: str,
    *,
    planes: int = 3,
    dark_background: bool = False,
) -> list[dict[str, Any]]:
    """Separate foreground/midground/background planes by distinct perceptual OKLab lightness bands."""
    n = max(2, min(5, int(planes)))
    _, C, h = rgb_to_oklch(parse_hex(base_hex))
    names = ["background", "far_midground", "midground", "near_midground", "foreground"]
    labels = names[:n] if n <= len(names) else [f"plane_{i}" for i in range(n)]
    if n == 3:
        labels = ["background", "midground", "foreground"]
    elif n == 2:
        labels = ["background", "foreground"]

    out: list[dict[str, Any]] = []
    for i, label in enumerate(labels):
        t = i / (n - 1)
        if dark_background:
            # Dark bg -> lighter, higher-chroma foreground
            L_val = 0.20 + 0.62 * t
            C_val = C * (0.25 + 0.75 * t)
        else:
            # Light atmospheric bg -> darker, higher-chroma foreground
            L_val = 0.88 - 0.56 * t
            C_val = C * (0.25 + 0.85 * t)
        hx = oklch_to_hex(L_val, C_val, h)
        out.append({"plane": label, "hex": hx, "oklch_L": round(L_val, 3), "oklch_C": round(C_val, 4)})
    return out


def perceptual_variations(
    base_hex: str,
    *,
    count: int = 5,
    spread_l: float = 0.08,
    spread_c: float = 0.04,
    spread_h: float = 12.0,
    seed: int = 42,
) -> list[str]:
    """Generate deterministic, perceptually coherent OKLCH variations around a base color."""
    rng = random.Random(seed)
    return [
        adjust_oklch(
            base_hex,
            dl=rng.uniform(-spread_l, spread_l),
            dc=rng.uniform(-spread_c, spread_c),
            dh=rng.uniform(-spread_h, spread_h),
        )
        for _ in range(max(1, int(count)))
    ]


def analyze_palette_contrast(colors: list[str]) -> dict[str, Any]:
    """Analyze pairwise WCAG contrast, OKLab value spread, and monochrome/temperature traits (non-prescriptive)."""
    unique = list(dict.fromkeys(c.strip() for c in colors if c.strip().startswith("#")))
    described = [describe_color(c) for c in unique]
    pairs: list[dict[str, Any]] = []
    for i in range(len(unique)):
        for j in range(i + 1, len(unique)):
            cr = contrast_ratio(unique[i], unique[j])
            de = oklab_distance(unique[i], unique[j])
            pairs.append(
                {
                    "a": unique[i],
                    "b": unique[j],
                    "wcag_contrast": cr,
                    "oklab_delta_e": de,
                    "aa_large": cr >= 3.0,
                    "aa_normal": cr >= 4.5,
                }
            )
    l_vals = [d["oklch"]["L"] for d in described]
    hues = [d["oklch"]["h"] for d in described if d["oklch"]["C"] > 0.02]
    hue_span = (max(hues) - min(hues)) if len(hues) >= 2 else 0.0
    is_monochrome = len(hues) <= 1 or hue_span <= 18.0

    return {
        "color_count": len(unique),
        "lightness_range": [min(l_vals), max(l_vals)] if l_vals else [],
        "value_spread": round((max(l_vals) - min(l_vals)), 4) if l_vals else 0.0,
        "stylistic_traits": {
            "monochrome_or_tight_hue": is_monochrome,
            "note": "Descriptive traits only; monochrome or low-key palettes are valid artistic choices.",
        },
        "colors": described,
        "pairs": pairs,
    }
