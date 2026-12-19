"""Portable visual identity profiles, palette importers, and OKLab perceptual color remapping."""

from __future__ import annotations

import json
import math
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from vectorai.color.spaces import (
    format_hex,
    oklab_to_oklch,
    oklab_to_rgb_unclamped,
    parse_hex,
    rgb_to_oklab,
)
from vectorai.model.scene import Scene

_HEX_RE = re.compile(r"#(?:[0-9a-fA-F]{6}|[0-9a-fA-F]{3})\b")
_IMAGE_EXTS = frozenset({".png", ".jpg", ".jpeg", ".webp", ".jfif", ".bmp", ".gif"})
DEFAULT_PRESERVE_TAGS = frozenset({"brand", "logo", "preserve_color", "official_color"})


def normalize_hex(color: str) -> str:
    """Normalize a #RGB or #RRGGBB string to lowercase #rrggbb."""
    return format_hex(parse_hex(color))


def oklab_distance(hex_a: str, hex_b: str) -> float:
    """Perceptual Euclidean distance between two hex colors in OKLab space."""
    la, aa, ba = rgb_to_oklab(parse_hex(hex_a))
    lb, ab, bb = rgb_to_oklab(parse_hex(hex_b))
    return math.sqrt((la - lb) ** 2 + (aa - ab) ** 2 + (ba - bb) ** 2)


def nearest_palette_color(color_hex: str, palette: list[str]) -> str:
    """Return the perceptually closest color in palette using OKLab distance."""
    if not palette:
        raise ValueError("palette must contain at least one color")
    target_lab = rgb_to_oklab(parse_hex(color_hex))
    best_hex = normalize_hex(palette[0])
    best_dist = float("inf")
    for cand in palette:
        norm = normalize_hex(cand)
        clab = rgb_to_oklab(parse_hex(norm))
        dist = (target_lab[0] - clab[0]) ** 2 + (target_lab[1] - clab[1]) ** 2 + (target_lab[2] - clab[2]) ** 2
        if dist < best_dist:
            best_dist = dist
            best_hex = norm
    return best_hex


def clamp_chroma_oklch(color_hex: str, *, min_chroma: float = 0.0, max_chroma: float = 0.4) -> str:
    """Clamp a color's OKLCH chroma within [min_chroma, max_chroma] while preserving lightness and hue."""
    lab = rgb_to_oklab(parse_hex(color_hex))
    L, C, h_deg = oklab_to_oklch(lab)
    new_c = max(float(min_chroma), min(float(max_chroma), C))
    h_rad = math.radians(h_deg)
    new_lab = (L, new_c * math.cos(h_rad), new_c * math.sin(h_rad))
    return format_hex(oklab_to_rgb_unclamped(new_lab))


def cluster_colors_oklab(colors_hex: list[str], *, k: int = 6, max_iter: int = 15) -> list[str]:
    """Deterministic perceptual color clustering in OKLab using farthest-point seeding + k-means."""
    if not colors_hex:
        return []
    unique_norm = sorted({normalize_hex(c) for c in colors_hex})
    k_eff = max(1, min(int(k), len(unique_norm)))
    if len(unique_norm) <= k_eff:
        return sorted(unique_norm, key=lambda c: rgb_to_oklab(parse_hex(c))[0])

    labs = [rgb_to_oklab(parse_hex(c)) for c in unique_norm]

    # Deterministic farthest-point seeding starting from the darkest color
    first_idx = min(range(len(labs)), key=lambda i: (labs[i][0], unique_norm[i]))
    centers = [labs[first_idx]]
    while len(centers) < k_eff:
        best_i = 0
        best_min_d = -1.0
        for i, lab in enumerate(labs):
            min_d = min(
                (lab[0] - c[0]) ** 2 + (lab[1] - c[1]) ** 2 + (lab[2] - c[2]) ** 2
                for c in centers
            )
            if min_d > best_min_d:
                best_min_d = min_d
                best_i = i
        centers.append(labs[best_i])

    # Deterministic k-means iterations in OKLab
    for _ in range(max_iter):
        buckets: list[list[tuple[float, float, float]]] = [[] for _ in range(k_eff)]
        for lab in labs:
            ci = min(
                range(k_eff),
                key=lambda j: (lab[0] - centers[j][0]) ** 2
                + (lab[1] - centers[j][1]) ** 2
                + (lab[2] - centers[j][2]) ** 2,
            )
            buckets[ci].append(lab)
        new_centers: list[tuple[float, float, float]] = []
        changed = False
        for j, bucket in enumerate(buckets):
            if not bucket:
                new_centers.append(centers[j])
                continue
            n = len(bucket)
            mean = (
                sum(p[0] for p in bucket) / n,
                sum(p[1] for p in bucket) / n,
                sum(p[2] for p in bucket) / n,
            )
            if any(abs(mean[d] - centers[j][d]) > 1e-5 for d in range(3)):
                changed = True
            new_centers.append(mean)
        centers = new_centers
        if not changed:
            break

    centers.sort(key=lambda lab: lab[0])
    return [format_hex(oklab_to_rgb_unclamped(c)) for c in centers]


def import_palette_from_image(image_path: str | Path, *, max_colors: int = 8) -> list[str]:
    """Deterministically extract a perceptual OKLab palette from a local image file."""
    try:
        from PIL import Image
    except ImportError as exc:
        raise RuntimeError("Pillow is required to import palettes from local images") from exc

    path = Path(image_path)
    if not path.exists():
        raise FileNotFoundError(f"Image file not found: {path}")

    with Image.open(path) as img:
        rgba = img.convert("RGBA")
        # Deterministic downsample for fast, reproducible extraction
        w, h = rgba.size
        scale = min(1.0, 64.0 / max(1, max(w, h)))
        nw, nh = max(1, round(w * scale)), max(1, round(h * scale))
        small = rgba.resize((nw, nh), Image.Resampling.NEAREST)
        pixels = list(small.getdata())

    sampled_hex: list[str] = []
    for r, g, b, a in pixels:
        if a < 128:
            continue
        sampled_hex.append(f"#{r:02x}{g:02x}{b:02x}")
    return cluster_colors_oklab(sampled_hex, k=max_colors)


def import_palette(source: str | Path | list[str], *, max_colors: int = 8) -> list[str]:
    """Import a normalized HEX palette from a list, HEX text, JSON, .gpl, .pal, .hex, or local image."""
    if isinstance(source, list):
        return [normalize_hex(c) for c in source]

    src_str = str(source).strip()
    path = Path(src_str)
    if path.exists() and path.is_file():
        ext = path.suffix.lower()
        if ext in _IMAGE_EXTS:
            return import_palette_from_image(path, max_colors=max_colors)
        text = path.read_text(encoding="utf-8")
        if ext == ".json":
            data = json.loads(text)
            if isinstance(data, list):
                return [normalize_hex(str(c)) for c in data]
            if isinstance(data, dict):
                for key in ("colors", "palette", "primary_palette"):
                    if isinstance(data.get(key), list):
                        return [normalize_hex(str(c)) for c in data[key]]
                return [normalize_hex(str(v)) for v in data.values() if isinstance(v, str) and v.strip().startswith("#")]
        if ext == ".gpl":
            colors: list[str] = []
            for line in text.splitlines():
                s = line.strip()
                if not s or s.startswith("#") or s.startswith(("GIMP", "Name:", "Columns:")):
                    continue
                parts = s.split()
                if len(parts) >= 3 and all(p.isdigit() for p in parts[:3]):
                    r, g, b = (max(0, min(255, int(p))) for p in parts[:3])
                    colors.append(f"#{r:02x}{g:02x}{b:02x}")
            return colors
        if ext == ".pal":
            lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
            colors = []
            start = 3 if lines and lines[0].upper() == "JASC-PAL" else 0
            for ln in lines[start:]:
                parts = ln.split()
                if len(parts) >= 3 and all(p.isdigit() for p in parts[:3]):
                    r, g, b = (max(0, min(255, int(p))) for p in parts[:3])
                    colors.append(f"#{r:02x}{g:02x}{b:02x}")
            return colors
        # .hex / .txt / CSS fallback
        found = _HEX_RE.findall(text)
        if not found:
            # Bare 6-digit hex lines (e.g. Lospec .hex files without '#')
            for ln in text.splitlines():
                s = ln.strip().lstrip("#")
                if len(s) == 6 and all(ch in "0123456789abcdefABCDEF" for ch in s):
                    found.append(f"#{s}")
        return [normalize_hex(c) for c in found]

    # Raw string containing HEX codes
    found = _HEX_RE.findall(src_str)
    if found:
        return [normalize_hex(c) for c in found]
    raise ValueError(f"Could not import palette from {source!r}")


@dataclass
class VisualIdentityProfile:
    """Portable, user-editable visual identity profile for coherent multi-illustration generation."""

    name: str
    description: str = ""
    primary_palette: list[str] = field(default_factory=list)
    secondary_palettes: dict[str, list[str]] = field(default_factory=dict)
    semantic_colors: dict[str, str] = field(default_factory=dict)
    outline_colors: list[str] = field(default_factory=list)
    shadow_and_highlight_colors: dict[str, str] = field(default_factory=dict)
    contrast_rules: dict[str, Any] = field(default_factory=dict)
    saturation_limits: dict[str, float] = field(default_factory=dict)
    target_color_count: int = 8
    shape_style: dict[str, Any] = field(default_factory=dict)
    stroke_width: dict[str, float] = field(default_factory=dict)
    irregularity: dict[str, Any] = field(default_factory=dict)
    detail_level: str = "medium"
    shading_techniques: list[str] = field(default_factory=list)
    material_treatment: dict[str, Any] = field(default_factory=dict)
    composition_rules: dict[str, Any] = field(default_factory=dict)
    constraints_and_exceptions: dict[str, Any] = field(default_factory=dict)

    def all_palette_colors(self) -> list[str]:
        """Return deduplicated normalized HEX colors across primary, semantic, outline, and shading palettes."""
        seen: list[str] = []
        raw: list[str] = list(self.primary_palette)
        for pal in self.secondary_palettes.values():
            raw.extend(pal)
        raw.extend(self.semantic_colors.values())
        raw.extend(self.outline_colors)
        raw.extend(self.shadow_and_highlight_colors.values())
        for c in raw:
            if isinstance(c, str) and c.strip().startswith("#"):
                norm = normalize_hex(c)
                if norm not in seen:
                    seen.append(norm)
        return seen

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "description": self.description,
            "primary_palette": self.primary_palette,
            "secondary_palettes": self.secondary_palettes,
            "semantic_colors": self.semantic_colors,
            "outline_colors": self.outline_colors,
            "shadow_and_highlight_colors": self.shadow_and_highlight_colors,
            "contrast_rules": self.contrast_rules,
            "saturation_limits": self.saturation_limits,
            "target_color_count": self.target_color_count,
            "shape_style": self.shape_style,
            "stroke_width": self.stroke_width,
            "irregularity": self.irregularity,
            "detail_level": self.detail_level,
            "shading_techniques": self.shading_techniques,
            "material_treatment": self.material_treatment,
            "composition_rules": self.composition_rules,
            "constraints_and_exceptions": self.constraints_and_exceptions,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> VisualIdentityProfile:
        return cls(
            name=str(data.get("name", "unnamed_profile")),
            description=str(data.get("description", "")),
            primary_palette=[normalize_hex(c) for c in data.get("primary_palette", [])],
            secondary_palettes={
                str(k): [normalize_hex(c) for c in v]
                for k, v in data.get("secondary_palettes", {}).items()
            },
            semantic_colors={str(k): normalize_hex(v) for k, v in data.get("semantic_colors", {}).items()},
            outline_colors=[normalize_hex(c) for c in data.get("outline_colors", [])],
            shadow_and_highlight_colors={
                str(k): normalize_hex(v) for k, v in data.get("shadow_and_highlight_colors", {}).items()
            },
            contrast_rules=dict(data.get("contrast_rules", {})),
            saturation_limits={str(k): float(v) for k, v in data.get("saturation_limits", {}).items()},
            target_color_count=int(data.get("target_color_count", 8)),
            shape_style=dict(data.get("shape_style", {})),
            stroke_width={str(k): float(v) for k, v in data.get("stroke_width", {}).items()},
            irregularity=dict(data.get("irregularity", {})),
            detail_level=str(data.get("detail_level", "medium")),
            shading_techniques=[str(s) for s in data.get("shading_techniques", [])],
            material_treatment=dict(data.get("material_treatment", {})),
            composition_rules=dict(data.get("composition_rules", {})),
            constraints_and_exceptions=dict(data.get("constraints_and_exceptions", {})),
        )


def load_identity_profile(path: str | Path) -> VisualIdentityProfile:
    """Load a portable VisualIdentityProfile from a JSON file."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return VisualIdentityProfile.from_dict(data)


def save_identity_profile(profile: VisualIdentityProfile, path: str | Path) -> Path:
    """Save a VisualIdentityProfile to a portable JSON file."""
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(profile.to_dict(), indent=2), encoding="utf-8")
    return out


def remap_scene_to_palette(
    scene: Scene,
    palette: list[str],
    *,
    preserve_colors: list[str] | None = None,
    preserve_tags: list[str] | set[str] | None = None,
    preserve_ids: list[str] | set[str] | None = None,
) -> dict[str, Any]:
    """Remap all non-preserved hex fills/strokes in a scene to the closest OKLab color in palette."""
    norm_palette = [normalize_hex(c) for c in palette]
    if not norm_palette:
        raise ValueError("palette must not be empty")

    keep_colors = {normalize_hex(c) for c in (preserve_colors or [])}
    keep_tags = set(DEFAULT_PRESERVE_TAGS) | {str(t) for t in (preserve_tags or [])}
    keep_ids = {str(i) for i in (preserve_ids or [])}

    remapped_count = 0
    preserved_nodes: list[str] = []

    def _remap_paint(paint: str | None) -> str | None:
        nonlocal remapped_count
        if not paint or not isinstance(paint, str) or not paint.strip().startswith("#"):
            return paint
        norm = normalize_hex(paint)
        if norm in keep_colors:
            return paint
        mapped = nearest_palette_color(norm, norm_palette)
        if mapped != norm:
            remapped_count += 1
        return mapped

    if scene.background and scene.background.strip().startswith("#"):
        scene.background = _remap_paint(scene.background)

    for node in scene.iter_nodes():
        if node.id in keep_ids or any(t in keep_tags for t in node.tags):
            preserved_nodes.append(node.id)
            continue
        node.style.fill = _remap_paint(node.style.fill)
        node.style.stroke = _remap_paint(node.style.stroke)

    return {
        "remapped_count": remapped_count,
        "preserved_nodes": preserved_nodes,
        "palette_size": len(norm_palette),
    }


def apply_identity_profile(
    scene: Scene,
    profile: VisualIdentityProfile,
    *,
    remap_colors: bool = True,
    preserve_colors: list[str] | None = None,
    preserve_tags: list[str] | None = None,
    preserve_ids: list[str] | None = None,
) -> dict[str, Any]:
    """Attach a VisualIdentityProfile to a scene, register semantic colors, and optionally remap to its palette."""
    for name, hex_val in profile.semantic_colors.items():
        scene.palette[name] = hex_val
    for name, hex_val in profile.shadow_and_highlight_colors.items():
        scene.palette[name] = hex_val

    scene.metadata["identity_profile"] = {
        "name": profile.name,
        "detail_level": profile.detail_level,
        "shape_style": profile.shape_style,
        "stroke_width": profile.stroke_width,
        "irregularity": profile.irregularity,
        "shading_techniques": profile.shading_techniques,
        "composition_rules": profile.composition_rules,
    }

    report: dict[str, Any] = {"profile": profile.name, "remapped_count": 0, "preserved_nodes": []}
    if remap_colors:
        exc = profile.constraints_and_exceptions
        merged_keep_colors = list(exc.get("preserve_colors", [])) + list(preserve_colors or [])
        merged_keep_tags = list(exc.get("preserve_tags", [])) + list(preserve_tags or [])
        merged_keep_ids = list(exc.get("preserve_ids", [])) + list(preserve_ids or [])
        pal = profile.all_palette_colors()
        if pal:
            remap_res = remap_scene_to_palette(
                scene,
                pal,
                preserve_colors=merged_keep_colors,
                preserve_tags=merged_keep_tags,
                preserve_ids=merged_keep_ids,
            )
            report.update(remap_res)
    return report
