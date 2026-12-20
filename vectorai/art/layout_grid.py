"""Art-Direction Layout Grids, Spatial Blueprints, Typographic Scales, and 60-30-10 OKLCH Palette Roles.

Replaces blind coordinate guessing with deterministic editorial & motion-design layout math:
- `CompositionGrid`: Swiss modular columns/rows, Rule of Thirds, Golden Ratio (phi), and 9:16/16:9 safe zones
- `spatial_blueprint(...)`: Pure coordinate-zone calculators (NOT prefabricated art templates) for dynamic layouts
- `type_scale(...)`: Modular typographic hierarchy with optimal line-height and letter-spacing
- `allocate_palette_roles(...)`: OKLCH 60-30-10 Ground / Secondary / Accent allocator with WCAG-safe inks
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from vectorai.color.spaces import contrast_ratio, parse_hex, rgb_to_oklch

PHI = 1.618033988749895

TYPE_SCALE_RATIOS: dict[str, float] = {
    "major_third": 1.25,
    "perfect_fourth": 1.333,
    "augmented_fourth": 1.414,
    "perfect_fifth": 1.5,
    "golden": PHI,
    "poster": 1.75,
}

SAFE_ZONE_MARGINS: dict[str, dict[str, float]] = {
    "vertical_9_16": {"top": 0.12, "bottom": 0.20, "left": 0.06, "right": 0.12},
    "landscape_16_9": {"top": 0.07, "bottom": 0.10, "left": 0.06, "right": 0.06},
    "square_1_1": {"top": 0.08, "bottom": 0.08, "left": 0.08, "right": 0.08},
}


@dataclass(frozen=True)
class LayoutBox:
    """Axis-aligned layout zone in scene coordinates."""

    x: float
    y: float
    width: float
    height: float

    @property
    def cx(self) -> float:
        return round(self.x + self.width * 0.5, 2)

    @property
    def cy(self) -> float:
        return round(self.y + self.height * 0.5, 2)

    @property
    def right(self) -> float:
        return round(self.x + self.width, 2)

    @property
    def bottom(self) -> float:
        return round(self.y + self.height, 2)

    def to_dict(self) -> dict[str, float]:
        return {
            "x": round(self.x, 2),
            "y": round(self.y, 2),
            "width": round(self.width, 2),
            "height": round(self.height, 2),
            "cx": self.cx,
            "cy": self.cy,
        }


class CompositionGrid:
    """Swiss modular grid + Rule of Thirds + Golden Ratio + mobile safe-zone calculator."""

    def __init__(
        self,
        width: float = 540.0,
        height: float = 960.0,
        *,
        columns: int = 6,
        rows: int = 12,
        margin_x: float | None = None,
        margin_y: float | None = None,
        gutter: float = 16.0,
    ) -> None:
        self.width = max(16.0, float(width))
        self.height = max(16.0, float(height))
        self.columns = max(1, int(columns))
        self.rows = max(1, int(rows))
        self.margin_x = float(margin_x) if margin_x is not None else round(self.width * 0.075, 2)
        self.margin_y = float(margin_y) if margin_y is not None else round(self.height * 0.065, 2)
        self.gutter = max(0.0, float(gutter))

    def safe_zone(self, profile: str = "auto") -> LayoutBox:
        """Return safe content box avoiding mobile social chrome or broadcast overscan."""
        p = profile.strip().lower()
        if p == "auto":
            ratio = self.width / self.height
            if ratio < 0.8:
                p = "vertical_9_16"
            elif ratio > 1.25:
                p = "landscape_16_9"
            else:
                p = "square_1_1"
        m = SAFE_ZONE_MARGINS.get(p, SAFE_ZONE_MARGINS["square_1_1"])
        x = self.width * m["left"]
        y = self.height * m["top"]
        w = self.width * (1.0 - m["left"] - m["right"])
        h = self.height * (1.0 - m["top"] - m["bottom"])
        return LayoutBox(round(x, 2), round(y, 2), round(w, 2), round(h, 2))

    def thirds_lines(self) -> dict[str, list[float]]:
        """Return Rule of Thirds x and y coordinates (1:2 split rather than dead-center 50/50)."""
        return {
            "x": [round(self.width / 3.0, 2), round(self.width * 2.0 / 3.0, 2)],
            "y": [round(self.height / 3.0, 2), round(self.height * 2.0 / 3.0, 2)],
        }

    def thirds_points(self) -> list[dict[str, Any]]:
        """Return the 4 Rule of Thirds focal power points."""
        lines = self.thirds_lines()
        names = ["top_left", "top_right", "bottom_left", "bottom_right"]
        pts: list[dict[str, Any]] = []
        idx = 0
        for y in lines["y"]:
            for x in lines["x"]:
                pts.append({"name": names[idx], "x": x, "y": y})
                idx += 1
        return pts

    def golden_lines(self) -> dict[str, list[float]]:
        """Return Golden Ratio (0.382 / 0.618) power lines."""
        inv = 1.0 / PHI
        comp = 1.0 - inv
        return {
            "x": [round(self.width * comp, 2), round(self.width * inv, 2)],
            "y": [round(self.height * comp, 2), round(self.height * inv, 2)],
        }

    def cell(self, col: int, row: int, col_span: int = 1, row_span: int = 1) -> LayoutBox:
        """Return exact coordinates of a modular Swiss grid cell span (0-indexed)."""
        inner_w = max(1.0, self.width - 2.0 * self.margin_x)
        inner_h = max(1.0, self.height - 2.0 * self.margin_y)
        col_w = (inner_w - self.gutter * (self.columns - 1)) / self.columns
        row_h = (inner_h - self.gutter * (self.rows - 1)) / self.rows
        c0 = max(0, min(self.columns - 1, int(col)))
        r0 = max(0, min(self.rows - 1, int(row)))
        cs = max(1, min(self.columns - c0, int(col_span)))
        rs = max(1, min(self.rows - r0, int(row_span)))
        x = self.margin_x + c0 * (col_w + self.gutter)
        y = self.margin_y + r0 * (row_h + self.gutter)
        w = cs * col_w + (cs - 1) * self.gutter
        h = rs * row_h + (rs - 1) * self.gutter
        return LayoutBox(round(x, 2), round(y, 2), round(w, 2), round(h, 2))

    def to_dict(self) -> dict[str, Any]:
        return {
            "width": self.width,
            "height": self.height,
            "columns": self.columns,
            "rows": self.rows,
            "margin_x": self.margin_x,
            "margin_y": self.margin_y,
            "gutter": self.gutter,
            "safe_zone": self.safe_zone("auto").to_dict(),
            "thirds_lines": self.thirds_lines(),
            "thirds_points": self.thirds_points(),
            "golden_lines": self.golden_lines(),
        }


def spatial_blueprint(
    archetype: str,
    width: float = 540.0,
    height: float = 960.0,
) -> dict[str, Any]:
    """Return non-template spatial anchor zones for a proven editorial/motion layout archetype.

    Archetypes:
    - `asymmetric_editorial`: left-aligned bold display type + offset focal card + generous negative space
    - `rule_of_thirds_hero`: upper-third hero focal zone + lower-third supporting copy (with headroom & gaze room)
    - `split_screen_tension`: 38.2% / 61.8% golden split (never flat 50/50) with opposing color planes
    - `diagonal_dynamic`: diagonal energy axis from lower-left to upper-right with edge-bleed accent
    - `framing_depth`: layered foreground/midground/background depth bands for 2.5D parallax
    """
    grid = CompositionGrid(width, height)
    sz = grid.safe_zone("auto")
    key = archetype.strip().lower()

    if key == "asymmetric_editorial":
        zones = {
            "headline": LayoutBox(sz.x, sz.y, sz.width * 0.88, sz.height * 0.28).to_dict(),
            "focal": LayoutBox(sz.x + sz.width * 0.08, sz.y + sz.height * 0.34, sz.width * 0.92, sz.height * 0.38).to_dict(),
            "support": LayoutBox(sz.x, sz.y + sz.height * 0.78, sz.width * 0.72, sz.height * 0.14).to_dict(),
            "negative_space": LayoutBox(sz.x + sz.width * 0.75, sz.y + sz.height * 0.76, sz.width * 0.25, sz.height * 0.20).to_dict(),
        }
        guidance = "Align display headline left; offset focal card slightly right with -2 to -4 deg tilt; leave breathing room bottom-right."
    elif key == "rule_of_thirds_hero":
        zones = {
            "focal": LayoutBox(sz.x + sz.width * 0.06, sz.y + sz.height * 0.06, sz.width * 0.88, sz.height * 0.44).to_dict(),
            "eye_line_y": round(height / 3.0, 2),
            "headline": LayoutBox(sz.x, sz.y + sz.height * 0.56, sz.width, sz.height * 0.22).to_dict(),
            "cta": LayoutBox(sz.x + sz.width * 0.08, sz.y + sz.height * 0.82, sz.width * 0.84, sz.height * 0.14).to_dict(),
        }
        guidance = "Place character eyes or hero emblem on the upper-third line; leave lead room in the gaze direction."
    elif key == "split_screen_tension":
        split_y = round(height * (1.0 - 1.0 / PHI), 2)  # 38.2% top / 61.8% bottom golden split
        zones = {
            "top_plane": LayoutBox(0.0, 0.0, width, split_y).to_dict(),
            "bottom_plane": LayoutBox(0.0, split_y, width, height - split_y).to_dict(),
            "split_y": split_y,
            "headline": LayoutBox(sz.x, sz.y, sz.width, max(60.0, split_y - sz.y - 16.0)).to_dict(),
            "focal": LayoutBox(sz.x, split_y + 24.0, sz.width, max(120.0, sz.bottom - split_y - 36.0)).to_dict(),
        }
        guidance = "Slide top and bottom color planes from opposing directions; let the hero prop bridge the 38/62 seam for depth."
    elif key == "diagonal_dynamic":
        zones = {
            "bleed_accent": LayoutBox(-width * 0.1, height * 0.55, width * 1.2, height * 0.16).to_dict(),
            "headline": LayoutBox(sz.x, sz.y, sz.width * 0.82, sz.height * 0.26).to_dict(),
            "focal": LayoutBox(sz.x + sz.width * 0.14, sz.y + sz.height * 0.30, sz.width * 0.86, sz.height * 0.44).to_dict(),
            "mascot": LayoutBox(sz.x, sz.y + sz.height * 0.74, sz.width * 0.42, sz.height * 0.24).to_dict(),
        }
        guidance = "Drive eye movement along a diagonal axis from top-left headline through rotated focal prop to bottom-right CTA."
    elif key == "framing_depth":
        zones = {
            "bg_plane_depth": 0.35,
            "mid_plane_depth": 1.0,
            "fg_plane_depth": 1.25,
            "headline": LayoutBox(sz.x, sz.y, sz.width, sz.height * 0.24).to_dict(),
            "focal": LayoutBox(sz.x + sz.width * 0.05, sz.y + sz.height * 0.28, sz.width * 0.90, sz.height * 0.46).to_dict(),
            "fg_stage": LayoutBox(0.0, sz.y + sz.height * 0.78, width, height - (sz.y + sz.height * 0.78)).to_dict(),
        }
        guidance = "Separate backdrop (depth=0.35), hero (depth=1.0), and foreground accents (depth=1.25) so camera pan creates instant 2.5D parallax."
    else:
        raise ValueError(
            f"Unknown layout archetype {archetype!r}; choose from: asymmetric_editorial, rule_of_thirds_hero, split_screen_tension, diagonal_dynamic, framing_depth"
        )

    return {
        "archetype": key,
        "width": width,
        "height": height,
        "safe_zone": sz.to_dict(),
        "zones": zones,
        "guidance": guidance,
    }


def type_scale(
    base_size: float = 20.0,
    *,
    ratio: str | float = "perfect_fourth",
) -> dict[str, dict[str, float]]:
    """Compute a modular typographic hierarchy (display -> caption) with optical line-height and tracking."""
    r = TYPE_SCALE_RATIOS.get(ratio.strip().lower(), 1.333) if isinstance(ratio, str) else max(1.05, float(ratio))
    b = max(8.0, float(base_size))
    tiers = [
        ("caption", b / r, 1.35, 1.2),
        ("body", b, 1.30, 0.2),
        ("h2", b * r, 1.18, 0.0),
        ("h1", b * (r**2), 1.08, -0.5),
        ("display", b * (r**3), 0.96, -1.5),
    ]
    return {
        name: {
            "font_size": round(sz, 1),
            "line_height": round(sz * lh, 1),
            "letter_spacing": round(ls, 2),
        }
        for name, sz, lh, ls in tiers
    }


def allocate_palette_roles(palette_hexes: list[str]) -> dict[str, Any]:
    """Allocate a list of hex colors into 60-30-10 art-direction roles using OKLCH lightness & chroma."""
    clean = [h.strip() for h in palette_hexes if isinstance(h, str) and h.strip().startswith("#")]
    if not clean:
        raise ValueError("palette_hexes must contain at least one #rrggbb hex color")

    analyzed = []
    for hx in clean:
        l_val, c_val, h_val = rgb_to_oklch(parse_hex(hx))
        analyzed.append({"hex": hx, "L": round(l_val, 3), "C": round(c_val, 3), "H": round(h_val, 1)})

    # 60% Ground: lowest chroma (calmest neutral/dark/cream canvas)
    by_calm = sorted(analyzed, key=lambda x: (x["C"], abs(x["L"] - 0.15)))
    ground = by_calm[0]

    # 10% Accent: highest chroma that still contrasts well with ground
    rem = [c for c in analyzed if c["hex"] != ground["hex"]] or [ground]
    by_vivid = sorted(rem, key=lambda x: (x["C"] * (1.0 + 0.25 * contrast_ratio(x["hex"], ground["hex"]))), reverse=True)
    accent = by_vivid[0]

    # 30% Secondary: remaining color with best balance of contrast vs ground and distinctness from accent
    rem2 = [c for c in rem if c["hex"] != accent["hex"]] or rem
    by_sec = sorted(rem2, key=lambda x: contrast_ratio(x["hex"], ground["hex"]), reverse=True)
    secondary = by_sec[0]

    def _best_ink(bg_hex: str) -> str:
        candidates = [c["hex"] for c in analyzed if c["hex"] != bg_hex] + ["#ffffff", "#0f172a"]
        return max(candidates, key=lambda fg: contrast_ratio(fg, bg_hex))

    ink_ground = _best_ink(ground["hex"])
    ink_accent = _best_ink(accent["hex"])

    return {
        "rule": "60-30-10",
        "dominant_ground_60": ground["hex"],
        "structural_secondary_30": secondary["hex"],
        "focal_accent_10": accent["hex"],
        "ink_on_ground": ink_ground,
        "ink_on_ground_contrast": round(contrast_ratio(ink_ground, ground["hex"]), 2),
        "ink_on_accent": ink_accent,
        "ink_on_accent_contrast": round(contrast_ratio(ink_accent, accent["hex"]), 2),
        "analyzed": analyzed,
    }
