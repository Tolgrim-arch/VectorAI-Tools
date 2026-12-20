"""Lineless Flat Art profile and perceptual OKLCH semantic flat-color palette builders.

Reuses ``VisualIdentityProfile`` and ``vectorai.color.spaces`` (OKLCH) without
creating competing identity systems or imposing fixed palettes.
"""

from __future__ import annotations

from vectorai.color.profiles import VisualIdentityProfile, normalize_hex
from vectorai.color.spaces import (
    contrast_ratio,
    oklch_to_hex,
    parse_hex,
    rgb_to_oklch,
)


def lineless_flat_profile(
    name: str = "lineless_flat_default",
    *,
    primary_palette: list[str] | None = None,
    semantic_colors: dict[str, str] | None = None,
    detail_level: str = "rich",
    exceptions: list[str] | None = None,
    notes: str = "",
) -> VisualIdentityProfile:
    """Create a reusable VisualIdentityProfile configured for professional lineless flat art.

    Expresses silhouette, outline, gradient, shading, shape hierarchy, depth-plane,
    and exception policies without locking the agent to a single palette or theme.
    """
    return VisualIdentityProfile(
        name=name,
        description=notes
        or "Professional lineless flat art: expressive solid-color silhouettes, flat-color shading, and chromatic depth separation without systematic outer outlines or default gradients.",
        primary_palette=[normalize_hex(c) for c in (primary_palette or [])],
        semantic_colors={k: normalize_hex(v) for k, v in (semantic_colors or {}).items()},
        outline_colors=[],
        contrast_rules={
            "figure_ground_min_ratio": 2.5,
            "separation_method": "chromatic_and_value_contrast",
        },
        shape_style={
            "silhouette_treatment": "expressive_solid_color_masses",
            "outline_policy": "no_systematic_outer_outlines",
            "internal_lines_policy": "permitted_for_expression_structure_symbolism",
            "gradient_policy": "disallowed_by_default",
            "blur_and_specular_policy": "disallowed_by_default",
            "geometric_language": "organic_bezier_with_controlled_asymmetry",
            "shape_hierarchy": ["primary_silhouette", "secondary_forms", "expressive_internal_details"],
            "plane_separation": ["occlusion", "scale", "perspective", "chromatic_separation"],
        },
        stroke_width={"outer_outline": 0.0, "internal_detail_max": 6.0},
        detail_level=detail_level,
        shading_techniques=[
            "flat_form_shadow",
            "flat_cast_shadow",
            "stylized_contact_shadow",
            "flat_highlight_plane",
            "flat_rim_light",
        ],
        material_treatment={
            "mode": "flat_color_planes",
            "specular_gradients": False,
            "soft_blur_shadows": False,
        },
        composition_rules={
            "canvas_utilization": "full_bleed_artwork_with_semantic_text_safe_zones",
            "negative_space": "intentional",
        },
        constraints_and_exceptions={
            "art_direction": "lineless_flat_art",
            "justified_exceptions": list(exceptions or []),
        },
    )


def build_material_ramp(
    base_hex: str,
    *,
    shadow_shift: float = -0.14,
    deep_shadow_shift: float = -0.25,
    highlight_shift: float = 0.12,
    temperature_mode: str = "cool_shadow_warm_light",
) -> dict[str, str]:
    """Build perceptual OKLCH flat-color material variants for volume without gradients.

    Shifts lightness, chroma, and hue temperature perceptually instead of naive RGB
    multiplication, returning ready-to-use solid HEX colors.
    """
    base = normalize_hex(base_hex)
    l_val, c_val, h_val = rgb_to_oklch(parse_hex(base))

    if temperature_mode == "cool_shadow_warm_light":
        shadow_hue_delta = -14.0
        highlight_hue_delta = 12.0
    elif temperature_mode == "warm_shadow_cool_light":
        shadow_hue_delta = 14.0
        highlight_hue_delta = -12.0
    else:
        shadow_hue_delta = 0.0
        highlight_hue_delta = 0.0

    def _step(dl: float, dc_mult: float, dh: float) -> str:
        nl = max(0.06, min(0.97, l_val + dl))
        nc = max(0.0, min(0.32, c_val * dc_mult))
        nh = (h_val + dh) % 360.0
        return oklch_to_hex(nl, nc, nh)

    shadow_primary = _step(shadow_shift, 1.08, shadow_hue_delta)
    shadow_secondary = _step(deep_shadow_shift, 0.96, shadow_hue_delta * 1.4)
    highlight_flat = _step(highlight_shift, 0.85, highlight_hue_delta)
    rim_light = _step(highlight_shift * 1.55, 0.72, highlight_hue_delta * 1.2)
    contact_shadow = _step(deep_shadow_shift * 1.35, 0.75, shadow_hue_delta * 1.6)
    detail_accent = _step(
        -0.22 if l_val > 0.55 else 0.22,
        1.12,
        shadow_hue_delta if l_val > 0.55 else highlight_hue_delta,
    )

    return {
        "base": base,
        "shadow_primary": shadow_primary,
        "shadow_secondary": shadow_secondary,
        "highlight_flat": highlight_flat,
        "rim_light": rim_light,
        "contact_shadow": contact_shadow,
        "detail_accent": detail_accent,
    }


def build_depth_plane_colors(
    base_hex: str,
    *,
    atmosphere_hex: str = "#f3eee5",
    planes: int = 3,
) -> list[str]:
    """Generate chromatically separated flat colors from foreground (index 0) to distant background.

    Blends perceptually in OKLCH toward ``atmosphere_hex`` (reducing chroma and
    shifting lightness) to convey depth without gradients or blur.
    """
    if planes < 2:
        raise ValueError(f"planes must be >= 2, got {planes}")
    fg_l, fg_c, fg_h = rgb_to_oklch(parse_hex(normalize_hex(base_hex)))
    at_l, at_c, at_h = rgb_to_oklch(parse_hex(normalize_hex(atmosphere_hex)))

    # Shortest angular hue delta
    dh = ((at_h - fg_h + 180.0) % 360.0) - 180.0
    out: list[str] = []
    for idx in range(planes):
        # 0.0 for foreground, up to ~0.68 for farthest plane so silhouette still reads
        t = (idx / (planes - 1)) * 0.68
        nl = fg_l + (at_l - fg_l) * t
        nc = fg_c * (1.0 - 0.55 * t) + at_c * (0.25 * t)
        nh = (fg_h + dh * t * 0.5) % 360.0
        out.append(oklch_to_hex(max(0.05, min(0.97, nl)), max(0.0, nc), nh))
    return out


def build_semantic_flat_palette(
    *,
    background: str,
    primary: str,
    secondary: str | None = None,
    accent: str | None = None,
    prefix: str = "",
) -> dict[str, str]:
    """Build a flat semantic palette dict ready for ``Scene(palette=...)``.

    Preserves full agent control over color choices while deriving coherent
    perceptual shadow, highlight, and contrast roles.
    """
    p = f"{prefix}_" if prefix else ""
    bg = normalize_hex(background)
    prim = build_material_ramp(primary)
    palette: dict[str, str] = {
        f"{p}bg": bg,
        f"{p}primary": prim["base"],
        f"{p}primary_shadow": prim["shadow_primary"],
        f"{p}primary_deep": prim["shadow_secondary"],
        f"{p}primary_light": prim["highlight_flat"],
        f"{p}primary_rim": prim["rim_light"],
        f"{p}contact_shadow": prim["contact_shadow"],
        f"{p}detail": prim["detail_accent"],
    }
    if secondary:
        sec = build_material_ramp(secondary)
        palette[f"{p}secondary"] = sec["base"]
        palette[f"{p}secondary_shadow"] = sec["shadow_primary"]
        palette[f"{p}secondary_light"] = sec["highlight_flat"]
    if accent:
        acc = build_material_ramp(accent)
        palette[f"{p}accent"] = acc["base"]
        palette[f"{p}accent_shadow"] = acc["shadow_primary"]
        palette[f"{p}accent_light"] = acc["highlight_flat"]

    # Pick a high-contrast ink/detail color against background
    dark_ink = "#1e242b"
    light_ink = "#f8f5ef"
    palette[f"{p}contrast_ink"] = (
        dark_ink if contrast_ratio(bg, dark_ink) >= contrast_ratio(bg, light_ink) else light_ink
    )
    return palette


__all__ = [
    "build_depth_plane_colors",
    "build_material_ramp",
    "build_semantic_flat_palette",
    "lineless_flat_profile",
]
