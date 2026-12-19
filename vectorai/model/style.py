"""Style properties, paint tokens, gradients, and clip paths for vector scenes."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from vectorai.model.geometry import fmt_num

VALID_LINECAPS = frozenset({"butt", "round", "square"})
VALID_LINEJOINS = frozenset({"miter", "round", "bevel"})
VALID_FILL_RULES = frozenset({"nonzero", "evenodd"})
VALID_TEXT_ANCHORS = frozenset({"start", "middle", "end"})


def resolve_paint(value: str | None, palette: dict[str, str]) -> str | None:
    """Resolve a color token (`$token` or bare palette key) to an SVG paint string."""
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValueError(f"Paint value must be a string or None, got {value!r}")
    if value.startswith("$"):
        token = value[1:]
        if token not in palette:
            raise ValueError(f"Unknown palette token {value!r}")
        return palette[token]
    if value in palette:
        return palette[value]
    return value


@dataclass(slots=True)
class Style:
    """Presentation attributes for vector nodes."""

    fill: str | None = None
    fill_opacity: float | None = None
    fill_rule: str | None = None
    stroke: str | None = None
    stroke_width: float | None = None
    stroke_opacity: float | None = None
    stroke_linecap: str | None = None
    stroke_linejoin: str | None = None
    stroke_dasharray: str | list[float] | None = None
    opacity: float | None = None
    font_family: str | None = None
    font_size: float | None = None
    font_weight: str | int | None = None
    text_anchor: str | None = None
    letter_spacing: float | None = None
    dominant_baseline: str | None = None
    clip_path: str | None = None
    mask: str | None = None
    filter: str | None = None

    def __post_init__(self) -> None:
        if self.stroke_linecap is not None and self.stroke_linecap not in VALID_LINECAPS:
            raise ValueError(
                f"Invalid stroke_linecap {self.stroke_linecap!r}; expected one of {sorted(VALID_LINECAPS)}"
            )
        if self.stroke_linejoin is not None and self.stroke_linejoin not in VALID_LINEJOINS:
            raise ValueError(
                f"Invalid stroke_linejoin {self.stroke_linejoin!r}; expected one of {sorted(VALID_LINEJOINS)}"
            )
        if self.fill_rule is not None and self.fill_rule not in VALID_FILL_RULES:
            raise ValueError(
                f"Invalid fill_rule {self.fill_rule!r}; expected one of {sorted(VALID_FILL_RULES)}"
            )
        if self.text_anchor is not None and self.text_anchor not in VALID_TEXT_ANCHORS:
            raise ValueError(
                f"Invalid text_anchor {self.text_anchor!r}; expected one of {sorted(VALID_TEXT_ANCHORS)}"
            )
        for attr in ("opacity", "fill_opacity", "stroke_opacity"):
            val = getattr(self, attr)
            if val is not None and not (0.0 <= float(val) <= 1.0):
                raise ValueError(f"{attr} must be between 0 and 1, got {val!r}")
        if self.stroke_width is not None and float(self.stroke_width) < 0.0:
            raise ValueError(f"stroke_width must be >= 0, got {self.stroke_width!r}")

    def merged_with(self, updates: dict[str, Any]) -> Style:
        data = self.to_dict()
        for key, value in updates.items():
            if value is None:
                data.pop(key, None)
            else:
                data[key] = value
        return Style.from_dict(data)

    def to_svg_attrs(self, palette: dict[str, str], precision: int = 3) -> dict[str, str]:
        attrs: dict[str, str] = {}
        if self.fill is not None:
            resolved = resolve_paint(self.fill, palette)
            assert resolved is not None
            attrs["fill"] = resolved
        if self.fill_opacity is not None:
            attrs["fill-opacity"] = fmt_num(self.fill_opacity, precision)
        if self.fill_rule is not None:
            attrs["fill-rule"] = self.fill_rule
        if self.stroke is not None:
            resolved = resolve_paint(self.stroke, palette)
            assert resolved is not None
            attrs["stroke"] = resolved
        if self.stroke_width is not None:
            attrs["stroke-width"] = fmt_num(self.stroke_width, precision)
        if self.stroke_opacity is not None:
            attrs["stroke-opacity"] = fmt_num(self.stroke_opacity, precision)
        if self.stroke_linecap is not None:
            attrs["stroke-linecap"] = self.stroke_linecap
        if self.stroke_linejoin is not None:
            attrs["stroke-linejoin"] = self.stroke_linejoin
        if self.stroke_dasharray is not None:
            if isinstance(self.stroke_dasharray, list):
                attrs["stroke-dasharray"] = " ".join(
                    fmt_num(float(v), precision) for v in self.stroke_dasharray
                )
            else:
                attrs["stroke-dasharray"] = str(self.stroke_dasharray)
        if self.opacity is not None:
            attrs["opacity"] = fmt_num(self.opacity, precision)
        if self.font_family is not None:
            attrs["font-family"] = self.font_family
        if self.font_size is not None:
            attrs["font-size"] = fmt_num(self.font_size, precision)
        if self.font_weight is not None:
            attrs["font-weight"] = str(self.font_weight)
        if self.text_anchor is not None:
            attrs["text-anchor"] = self.text_anchor
        if self.letter_spacing is not None:
            attrs["letter-spacing"] = fmt_num(self.letter_spacing, precision)
        if self.dominant_baseline is not None:
            attrs["dominant-baseline"] = self.dominant_baseline
        if self.clip_path is not None:
            cp = self.clip_path
            attrs["clip-path"] = cp if cp.startswith("url(") else f"url(#{cp})"
        if self.mask is not None:
            mk = self.mask
            attrs["mask"] = mk if mk.startswith("url(") else f"url(#{mk})"
        if self.filter is not None:
            flt = self.filter
            attrs["filter"] = flt if flt.startswith("url(") else f"url(#{flt})"
        return attrs

    def to_dict(self) -> dict[str, Any]:
        result: dict[str, Any] = {}
        for name in (
            "fill",
            "fill_opacity",
            "fill_rule",
            "stroke",
            "stroke_width",
            "stroke_opacity",
            "stroke_linecap",
            "stroke_linejoin",
            "stroke_dasharray",
            "opacity",
            "font_family",
            "font_size",
            "font_weight",
            "text_anchor",
            "letter_spacing",
            "dominant_baseline",
            "clip_path",
            "mask",
            "filter",
        ):
            val = getattr(self, name)
            if val is not None:
                result[name] = val
        return result

    @classmethod
    def from_dict(cls, data: dict[str, Any] | Style | None) -> Style:
        if data is None:
            return cls()
        if isinstance(data, Style):
            return Style.from_dict(data.to_dict())
        allowed = {
            "fill",
            "fill_opacity",
            "fill_rule",
            "stroke",
            "stroke_width",
            "stroke_opacity",
            "stroke_linecap",
            "stroke_linejoin",
            "stroke_dasharray",
            "opacity",
            "font_family",
            "font_size",
            "font_weight",
            "text_anchor",
            "letter_spacing",
            "dominant_baseline",
            "clip_path",
            "mask",
            "filter",
        }
        unknown = set(data) - allowed
        if unknown:
            raise ValueError(f"Unknown style field(s): {', '.join(sorted(unknown))}")
        return cls(**data)


@dataclass(slots=True)
class GradientStop:
    offset: float
    color: str
    opacity: float | None = None

    def __post_init__(self) -> None:
        if not (0.0 <= float(self.offset) <= 1.0):
            raise ValueError(f"Gradient stop offset must be in [0, 1], got {self.offset!r}")
        if self.opacity is not None and not (0.0 <= float(self.opacity) <= 1.0):
            raise ValueError(f"Gradient stop opacity must be in [0, 1], got {self.opacity!r}")

    def to_dict(self) -> dict[str, Any]:
        out: dict[str, Any] = {"offset": self.offset, "color": self.color}
        if self.opacity is not None:
            out["opacity"] = self.opacity
        return out

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> GradientStop:
        return cls(
            offset=float(data["offset"]),
            color=str(data["color"]),
            opacity=float(data["opacity"]) if data.get("opacity") is not None else None,
        )


@dataclass(slots=True)
class LinearGradientDef:
    id: str
    stops: list[GradientStop]
    x1: float = 0.0
    y1: float = 0.0
    x2: float = 1.0
    y2: float = 0.0
    units: str = "objectBoundingBox"

    def to_dict(self) -> dict[str, Any]:
        return {
            "kind": "linear_gradient",
            "id": self.id,
            "x1": self.x1,
            "y1": self.y1,
            "x2": self.x2,
            "y2": self.y2,
            "units": self.units,
            "stops": [s.to_dict() for s in self.stops],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> LinearGradientDef:
        return cls(
            id=str(data["id"]),
            x1=float(data.get("x1", 0.0)),
            y1=float(data.get("y1", 0.0)),
            x2=float(data.get("x2", 1.0)),
            y2=float(data.get("y2", 0.0)),
            units=str(data.get("units", "objectBoundingBox")),
            stops=[GradientStop.from_dict(s) for s in data["stops"]],
        )


@dataclass(slots=True)
class RadialGradientDef:
    id: str
    stops: list[GradientStop]
    cx: float = 0.5
    cy: float = 0.5
    r: float = 0.5
    fx: float | None = None
    fy: float | None = None
    units: str = "objectBoundingBox"

    def to_dict(self) -> dict[str, Any]:
        out: dict[str, Any] = {
            "kind": "radial_gradient",
            "id": self.id,
            "cx": self.cx,
            "cy": self.cy,
            "r": self.r,
            "units": self.units,
            "stops": [s.to_dict() for s in self.stops],
        }
        if self.fx is not None:
            out["fx"] = self.fx
        if self.fy is not None:
            out["fy"] = self.fy
        return out

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> RadialGradientDef:
        return cls(
            id=str(data["id"]),
            cx=float(data.get("cx", 0.5)),
            cy=float(data.get("cy", 0.5)),
            r=float(data.get("r", 0.5)),
            fx=float(data["fx"]) if data.get("fx") is not None else None,
            fy=float(data["fy"]) if data.get("fy") is not None else None,
            units=str(data.get("units", "objectBoundingBox")),
            stops=[GradientStop.from_dict(s) for s in data["stops"]],
        )


@dataclass(slots=True)
class ClipPathDef:
    id: str
    children: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "kind": "clip_path",
            "id": self.id,
            "children": list(self.children),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ClipPathDef:
        return cls(
            id=str(data["id"]),
            children=list(data.get("children", [])),
        )


@dataclass(slots=True)
class PatternDef:
    id: str
    width: float
    height: float
    x: float = 0.0
    y: float = 0.0
    units: str = "userSpaceOnUse"
    children: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "kind": "pattern",
            "id": self.id,
            "x": self.x,
            "y": self.y,
            "width": self.width,
            "height": self.height,
            "units": self.units,
            "children": list(self.children),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> PatternDef:
        return cls(
            id=str(data["id"]),
            x=float(data.get("x", 0.0)),
            y=float(data.get("y", 0.0)),
            width=float(data["width"]),
            height=float(data["height"]),
            units=str(data.get("units", "userSpaceOnUse")),
            children=list(data.get("children", [])),
        )


@dataclass(slots=True)
class MaskDef:
    id: str
    children: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "kind": "mask",
            "id": self.id,
            "children": list(self.children),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> MaskDef:
        return cls(
            id=str(data["id"]),
            children=list(data.get("children", [])),
        )


VALID_FILTER_EFFECTS = frozenset({"blur", "drop_shadow", "glow", "neon_glow", "hard_shadow", "chromatic_split"})


@dataclass(slots=True)
class FilterDef:
    """Deterministic SVG filter preset ('blur', 'drop_shadow', 'glow', 'neon_glow', 'hard_shadow', 'chromatic_split')."""

    id: str
    effect: str = "drop_shadow"
    std_deviation: float = 4.0
    dx: float = 0.0
    dy: float = 4.0
    flood_color: str = "#000000"
    flood_opacity: float = 0.35

    def __post_init__(self) -> None:
        if self.effect not in VALID_FILTER_EFFECTS:
            raise ValueError(
                f"Unsupported filter effect {self.effect!r}; expected one of {sorted(VALID_FILTER_EFFECTS)}"
            )
        if self.std_deviation < 0:
            raise ValueError(f"std_deviation must be >= 0, got {self.std_deviation}")
        if not (0.0 <= self.flood_opacity <= 1.0):
            raise ValueError(f"flood_opacity must be in [0, 1], got {self.flood_opacity}")

    def to_dict(self) -> dict[str, Any]:
        out: dict[str, Any] = {
            "kind": "filter",
            "id": self.id,
            "effect": self.effect,
            "std_deviation": self.std_deviation,
        }
        if self.effect in ("drop_shadow", "hard_shadow", "chromatic_split"):
            out.update(
                {
                    "dx": self.dx,
                    "dy": self.dy,
                    "flood_color": self.flood_color,
                    "flood_opacity": self.flood_opacity,
                }
            )
        return out

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> FilterDef:
        return cls(
            id=str(data["id"]),
            effect=str(data.get("effect", "drop_shadow")),
            std_deviation=float(data.get("std_deviation", 4.0)),
            dx=float(data.get("dx", 0.0)),
            dy=float(data.get("dy", 4.0)),
            flood_color=str(data.get("flood_color", "#000000")),
            flood_opacity=float(data.get("flood_opacity", 0.35)),
        )


DefItem = LinearGradientDef | RadialGradientDef | ClipPathDef | PatternDef | MaskDef | FilterDef


def def_from_dict(data: dict[str, Any]) -> DefItem:
    kind = data.get("kind")
    if kind == "linear_gradient":
        return LinearGradientDef.from_dict(data)
    if kind == "radial_gradient":
        return RadialGradientDef.from_dict(data)
    if kind == "clip_path":
        return ClipPathDef.from_dict(data)
    if kind == "pattern":
        return PatternDef.from_dict(data)
    if kind == "mask":
        return MaskDef.from_dict(data)
    if kind == "filter":
        return FilterDef.from_dict(data)
    raise ValueError(f"Unsupported def kind: {kind!r}")
