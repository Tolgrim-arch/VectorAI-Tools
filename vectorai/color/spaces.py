"""Perceptually uniform color space conversions (sRGB, HSL, HSV, OKLab, OKLCH), gamut mapping, and contrast."""

from __future__ import annotations

import colorsys
import math
from typing import Any

RGB = tuple[float, float, float]
OKLab = tuple[float, float, float]
OKLCH = tuple[float, float, float]


def parse_hex(color: str) -> RGB:
    """Parse #RGB or #RRGGBB into sRGB floats in [0, 1]."""
    s = color.strip()
    if not s.startswith("#"):
        raise ValueError(f"Expected hex color starting with '#', got {color!r}")
    h = s[1:]
    if len(h) == 3:
        h = "".join(ch * 2 for ch in h)
    if len(h) != 6:
        raise ValueError(f"Invalid hex color length: {color!r}")
    return (int(h[0:2], 16) / 255.0, int(h[2:4], 16) / 255.0, int(h[4:6], 16) / 255.0)


def format_hex(rgb: RGB) -> str:
    """Format sRGB floats (clamped to [0, 1]) as lowercase #rrggbb."""
    r = max(0, min(255, round(rgb[0] * 255.0)))
    g = max(0, min(255, round(rgb[1] * 255.0)))
    b = max(0, min(255, round(rgb[2] * 255.0)))
    return f"#{r:02x}{g:02x}{b:02x}"


def srgb_to_linear(c: float) -> float:
    if c <= 0.04045:
        return c / 12.92
    return ((c + 0.055) / 1.055) ** 2.4


def linear_to_srgb(c: float) -> float:
    if c <= 0.0031308:
        return 12.92 * c
    return 1.055 * (max(0.0, c) ** (1.0 / 2.4)) - 0.055


def is_in_srgb_gamut(rgb: RGB, tol: float = 1e-4) -> bool:
    """Return True if all sRGB channels lie within [0, 1] (within tolerance)."""
    return all(-tol <= ch <= 1.0 + tol for ch in rgb)


def rgb_to_hsl(rgb: RGB) -> tuple[float, float, float]:
    """Return (H in [0, 360), S in [0, 1], L in [0, 1])."""
    h, l_val, s = colorsys.rgb_to_hls(*rgb)
    return (h * 360.0 % 360.0, s, l_val)


def hsl_to_rgb(h_deg: float, s: float, l_val: float) -> RGB:
    return colorsys.hls_to_rgb((h_deg % 360.0) / 360.0, max(0.0, min(1.0, l_val)), max(0.0, min(1.0, s)))


def rgb_to_hsv(rgb: RGB) -> tuple[float, float, float]:
    """Return (H in [0, 360), S in [0, 1], V in [0, 1])."""
    h, s, v = colorsys.rgb_to_hsv(*rgb)
    return (h * 360.0 % 360.0, s, v)


def hsv_to_rgb(h_deg: float, s: float, v: float) -> RGB:
    return colorsys.hsv_to_rgb((h_deg % 360.0) / 360.0, max(0.0, min(1.0, s)), max(0.0, min(1.0, v)))


def rgb_to_oklab(rgb: RGB) -> OKLab:
    """Convert sRGB [0, 1] to Björn Ottosson OKLab (L in [0, 1], a, b)."""
    r = srgb_to_linear(rgb[0])
    g = srgb_to_linear(rgb[1])
    b = srgb_to_linear(rgb[2])

    l_lin = 0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b
    m_lin = 0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b
    s_lin = 0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b

    l_c = math.cbrt(l_lin)
    m_c = math.cbrt(m_lin)
    s_c = math.cbrt(s_lin)

    L = 0.2104542553 * l_c + 0.7936177850 * m_c - 0.0040720468 * s_c
    a = 1.9779984951 * l_c - 2.4285922050 * m_c + 0.4505937099 * s_c
    b_out = 0.0259040371 * l_c + 0.7827717662 * m_c - 0.8086757660 * s_c
    return (L, a, b_out)


def oklab_to_linear_rgb(lab: OKLab) -> RGB:
    """Convert OKLab to unbounded linear RGB (channels may fall outside [0, 1] if out of gamut)."""
    L, a, b = lab
    l_c = L + 0.3963377774 * a + 0.2158037573 * b
    m_c = L - 0.1055613458 * a - 0.0638541728 * b
    s_c = L - 0.0894841775 * a - 1.2914855480 * b

    l_lin = l_c * l_c * l_c
    m_lin = m_c * m_c * m_c
    s_lin = s_c * s_c * s_c

    r = +4.0767416621 * l_lin - 3.3077115913 * m_lin + 0.2309699292 * s_lin
    g = -1.2684380046 * l_lin + 2.6097574011 * m_lin - 0.3413193965 * s_lin
    b_out = -0.0041960863 * l_lin - 0.7034186147 * m_lin + 1.7076147010 * s_lin
    return (r, g, b_out)


def oklab_to_rgb_unclamped(lab: OKLab) -> RGB:
    r, g, b = oklab_to_linear_rgb(lab)
    return (
        linear_to_srgb(r) if r >= 0 else -linear_to_srgb(-r),
        linear_to_srgb(g) if g >= 0 else -linear_to_srgb(-g),
        linear_to_srgb(b) if b >= 0 else -linear_to_srgb(-b),
    )


def oklab_to_oklch(lab: OKLab) -> OKLCH:
    """Convert OKLab to OKLCH (L in [0, 1], C >= 0, h in [0, 360))."""
    L, a, b = lab
    C = math.hypot(a, b)
    h = math.degrees(math.atan2(b, a)) % 360.0 if C > 1e-7 else 0.0
    return (L, C, h)


def oklch_to_oklab(lch: OKLCH) -> OKLab:
    L, C, h_deg = lch
    rad = math.radians(h_deg)
    return (L, C * math.cos(rad), C * math.sin(rad))


def rgb_to_oklch(rgb: RGB) -> OKLCH:
    return oklab_to_oklch(rgb_to_oklab(rgb))


def gamut_map_oklch(L: float, C: float, h_deg: float) -> tuple[RGB, OKLCH, bool]:
    """Map an OKLCH color into sRGB gamut by binary-searching chroma C while preserving L and h.

    Returns (srgb_clamped, mapped_oklch, was_out_of_gamut).
    """
    L = max(0.0, min(1.0, float(L)))
    C = max(0.0, float(C))
    h = float(h_deg) % 360.0

    if L <= 1e-5:
        return (0.0, 0.0, 0.0), (0.0, 0.0, h), C > 1e-4
    if L >= 1.0 - 1e-5:
        return (1.0, 1.0, 1.0), (1.0, 0.0, h), C > 1e-4

    raw_rgb = oklab_to_rgb_unclamped(oklch_to_oklab((L, C, h)))
    if is_in_srgb_gamut(raw_rgb):
        clamped = (max(0.0, min(1.0, raw_rgb[0])), max(0.0, min(1.0, raw_rgb[1])), max(0.0, min(1.0, raw_rgb[2])))
        return clamped, (L, C, h), False

    lo, hi = 0.0, C
    for _ in range(28):
        mid = (lo + hi) * 0.5
        cand = oklab_to_rgb_unclamped(oklch_to_oklab((L, mid, h)))
        if is_in_srgb_gamut(cand, tol=1e-5):
            lo = mid
        else:
            hi = mid

    mapped_rgb = oklab_to_rgb_unclamped(oklch_to_oklab((L, lo, h)))
    clamped = (
        max(0.0, min(1.0, mapped_rgb[0])),
        max(0.0, min(1.0, mapped_rgb[1])),
        max(0.0, min(1.0, mapped_rgb[2])),
    )
    return clamped, (L, lo, h), True


def oklch_to_hex(L: float, C: float, h_deg: float) -> str:
    rgb, _, _ = gamut_map_oklch(L, C, h_deg)
    return format_hex(rgb)


def adjust_oklch(
    color_hex: str,
    *,
    dl: float = 0.0,
    dc: float = 0.0,
    dh: float = 0.0,
    warmth: float = 0.0,
) -> str:
    """Adjust lightness, chroma, hue, and color temperature in perceptual OKLCH space."""
    L, C, h = rgb_to_oklch(parse_hex(color_hex))
    new_l = max(0.02, min(0.98, L + dl))
    new_c = max(0.0, C + dc)
    new_h = (h + dh) % 360.0
    if warmth != 0.0:
        # Warmth > 0 nudges hue gently toward warm amber (65 deg); < 0 toward cool blue (245 deg)
        target_h = 65.0 if warmth > 0 else 245.0
        diff = ((target_h - new_h + 180.0) % 360.0) - 180.0
        new_h = (new_h + diff * min(0.5, abs(warmth) * 0.35)) % 360.0
        new_c = max(0.02, new_c + abs(warmth) * 0.02)
    return oklch_to_hex(new_l, new_c, new_h)


def relative_luminance(rgb: RGB) -> float:
    """WCAG 2.1 relative luminance in [0, 1]."""
    r, g, b = srgb_to_linear(rgb[0]), srgb_to_linear(rgb[1]), srgb_to_linear(rgb[2])
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast_ratio(hex_a: str, hex_b: str) -> float:
    """WCAG 2.1 contrast ratio in [1.0, 21.0]."""
    la = relative_luminance(parse_hex(hex_a))
    lb = relative_luminance(parse_hex(hex_b))
    hi, lo = (la, lb) if la >= lb else (lb, la)
    return round((hi + 0.05) / (lo + 0.05), 3)


def oklab_distance(hex_a: str, hex_b: str) -> float:
    """Perceptual Euclidean distance (ΔE) in OKLab."""
    a = rgb_to_oklab(parse_hex(hex_a))
    b = rgb_to_oklab(parse_hex(hex_b))
    return round(math.sqrt((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2), 4)


def describe_color(color_hex: str) -> dict[str, Any]:
    """Return full multi-space representation of a hex color (RGB, HSL, HSV, OKLab, OKLCH, luminance)."""
    rgb = parse_hex(color_hex)
    hsl = rgb_to_hsl(rgb)
    hsv = rgb_to_hsv(rgb)
    lab = rgb_to_oklab(rgb)
    lch = oklab_to_oklch(lab)
    return {
        "hex": format_hex(rgb),
        "rgb": [round(rgb[0] * 255), round(rgb[1] * 255), round(rgb[2] * 255)],
        "rgb_norm": [round(c, 4) for c in rgb],
        "hsl": {"h": round(hsl[0], 2), "s": round(hsl[1], 4), "l": round(hsl[2], 4)},
        "hsv": {"h": round(hsv[0], 2), "s": round(hsv[1], 4), "v": round(hsv[2], 4)},
        "oklab": {"L": round(lab[0], 4), "a": round(lab[1], 4), "b": round(lab[2], 4)},
        "oklch": {"L": round(lch[0], 4), "C": round(lch[1], 4), "h": round(lch[2], 2)},
        "relative_luminance": round(relative_luminance(rgb), 4),
    }
