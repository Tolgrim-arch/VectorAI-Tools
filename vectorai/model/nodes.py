"""Vector scene graph nodes (primitives, groups, and layers)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from vectorai.model.geometry import BBox, Point2D, Transform2D, parse_path_bounds
from vectorai.model.style import Style


@dataclass(slots=True)
class VectorNode:
    """Base class for all nodes in a vector scene tree."""

    id: str
    style: Style = field(default_factory=Style)
    transform: Transform2D = field(default_factory=Transform2D)
    visible: bool = True
    name: str | None = None
    tags: list[str] = field(default_factory=list)
    pivot: Point2D | None = None
    anchors: dict[str, Point2D] = field(default_factory=dict)
    metadata: dict[str, Any] = field(default_factory=dict)

    kind: str = field(init=False, default="node")

    def local_bbox(self) -> BBox | None:
        return None

    def world_bbox(self, parent_transform: Transform2D | None = None) -> BBox | None:
        if not self.visible:
            return None
        combined = (
            parent_transform.compose(self.transform)
            if parent_transform is not None
            else self.transform
        )
        local = self.local_bbox()
        if local is None:
            return None
        return combined.apply_bbox(local)

    def _base_dict(self) -> dict[str, Any]:
        out: dict[str, Any] = {"kind": self.kind, "id": self.id}
        if self.name is not None:
            out["name"] = self.name
        if self.tags:
            out["tags"] = list(self.tags)
        if self.pivot is not None:
            out["pivot"] = self.pivot.to_list()
        if self.anchors:
            out["anchors"] = {k: v.to_list() for k, v in sorted(self.anchors.items())}
        if not self.visible:
            out["visible"] = False
        style_dict = self.style.to_dict()
        if style_dict:
            out["style"] = style_dict
        if not self.transform.is_identity():
            out["transform"] = self.transform.to_dict()
        if self.metadata:
            out["metadata"] = dict(self.metadata)
        return out

    def to_dict(self) -> dict[str, Any]:
        raise NotImplementedError


@dataclass(slots=True)
class RectNode(VectorNode):
    x: float = 0.0
    y: float = 0.0
    width: float = 0.0
    height: float = 0.0
    rx: float | None = None
    ry: float | None = None

    def __post_init__(self) -> None:
        self.kind = "rect"
        self.x = float(self.x)
        self.y = float(self.y)
        self.width = float(self.width)
        self.height = float(self.height)
        if self.rx is not None:
            self.rx = float(self.rx)
        if self.ry is not None:
            self.ry = float(self.ry)
        if self.width < 0 or self.height < 0:
            raise ValueError(f"Rect width and height must be >= 0, got ({self.width}, {self.height})")

    def local_bbox(self) -> BBox | None:
        return BBox(self.x, self.y, self.x + self.width, self.y + self.height)

    def to_dict(self) -> dict[str, Any]:
        out = self._base_dict()
        out.update({"x": self.x, "y": self.y, "width": self.width, "height": self.height})
        if self.rx is not None:
            out["rx"] = self.rx
        if self.ry is not None:
            out["ry"] = self.ry
        return out


@dataclass(slots=True)
class CircleNode(VectorNode):
    cx: float = 0.0
    cy: float = 0.0
    r: float = 0.0

    def __post_init__(self) -> None:
        self.kind = "circle"
        self.cx = float(self.cx)
        self.cy = float(self.cy)
        self.r = float(self.r)
        if self.r < 0:
            raise ValueError(f"Circle radius must be >= 0, got {self.r}")

    def local_bbox(self) -> BBox | None:
        return BBox(self.cx - self.r, self.cy - self.r, self.cx + self.r, self.cy + self.r)

    def to_dict(self) -> dict[str, Any]:
        out = self._base_dict()
        out.update({"cx": self.cx, "cy": self.cy, "r": self.r})
        return out


@dataclass(slots=True)
class EllipseNode(VectorNode):
    cx: float = 0.0
    cy: float = 0.0
    rx: float = 0.0
    ry: float = 0.0

    def __post_init__(self) -> None:
        self.kind = "ellipse"
        self.cx = float(self.cx)
        self.cy = float(self.cy)
        self.rx = float(self.rx)
        self.ry = float(self.ry)
        if self.rx < 0 or self.ry < 0:
            raise ValueError(f"Ellipse radii must be >= 0, got ({self.rx}, {self.ry})")

    def local_bbox(self) -> BBox | None:
        return BBox(self.cx - self.rx, self.cy - self.ry, self.cx + self.rx, self.cy + self.ry)

    def to_dict(self) -> dict[str, Any]:
        out = self._base_dict()
        out.update({"cx": self.cx, "cy": self.cy, "rx": self.rx, "ry": self.ry})
        return out


@dataclass(slots=True)
class LineNode(VectorNode):
    x1: float = 0.0
    y1: float = 0.0
    x2: float = 0.0
    y2: float = 0.0

    def __post_init__(self) -> None:
        self.kind = "line"
        self.x1 = float(self.x1)
        self.y1 = float(self.y1)
        self.x2 = float(self.x2)
        self.y2 = float(self.y2)

    def local_bbox(self) -> BBox | None:
        return BBox(
            min(self.x1, self.x2),
            min(self.y1, self.y2),
            max(self.x1, self.x2),
            max(self.y1, self.y2),
        )

    def to_dict(self) -> dict[str, Any]:
        out = self._base_dict()
        out.update({"x1": self.x1, "y1": self.y1, "x2": self.x2, "y2": self.y2})
        return out


@dataclass(slots=True)
class PolylineNode(VectorNode):
    points: list[Point2D] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.kind = "polyline"

    def local_bbox(self) -> BBox | None:
        return BBox.from_points(self.points)

    def to_dict(self) -> dict[str, Any]:
        out = self._base_dict()
        out["points"] = [p.to_list() for p in self.points]
        return out


@dataclass(slots=True)
class PolygonNode(VectorNode):
    points: list[Point2D] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.kind = "polygon"

    def local_bbox(self) -> BBox | None:
        return BBox.from_points(self.points)

    def to_dict(self) -> dict[str, Any]:
        out = self._base_dict()
        out["points"] = [p.to_list() for p in self.points]
        return out


@dataclass(slots=True)
class PathNode(VectorNode):
    d: str = ""

    def __post_init__(self) -> None:
        self.kind = "path"

    def local_bbox(self) -> BBox | None:
        if not self.d.strip():
            return None
        return parse_path_bounds(self.d)

    def to_dict(self) -> dict[str, Any]:
        out = self._base_dict()
        out["d"] = self.d
        return out


@dataclass(slots=True)
class TextNode(VectorNode):
    x: float = 0.0
    y: float = 0.0
    text: str = ""

    def __post_init__(self) -> None:
        self.kind = "text"
        self.x = float(self.x)
        self.y = float(self.y)

    def local_bbox(self) -> BBox | None:
        if not self.text:
            return None
        font_size = float(self.style.font_size or 16.0)
        est_width = max(font_size * 0.6 * len(self.text), font_size * 0.5)
        anchor = self.style.text_anchor or "start"
        if anchor == "middle":
            min_x = self.x - est_width / 2.0
        elif anchor == "end":
            min_x = self.x - est_width
        else:
            min_x = self.x
        # SVG text baseline is y; approximate ascent 0.8em and descent 0.2em
        return BBox(min_x, self.y - font_size * 0.8, min_x + est_width, self.y + font_size * 0.2)

    def to_dict(self) -> dict[str, Any]:
        out = self._base_dict()
        out.update({"x": self.x, "y": self.y, "text": self.text})
        return out


@dataclass(slots=True)
class GroupNode(VectorNode):
    children: list[VectorNode] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.kind = "group"

    def world_bbox(self, parent_transform: Transform2D | None = None) -> BBox | None:
        if not self.visible:
            return None
        combined = (
            parent_transform.compose(self.transform)
            if parent_transform is not None
            else self.transform
        )
        acc: BBox | None = None
        for child in self.children:
            cb = child.world_bbox(combined)
            if cb is not None:
                acc = cb if acc is None else acc.union(cb)
        return acc

    def to_dict(self) -> dict[str, Any]:
        out = self._base_dict()
        out["children"] = [c.to_dict() for c in self.children]
        return out


@dataclass(slots=True)
class UseNode(VectorNode):
    """Explicit SVG <use> reference reusing another node by id with optional offset."""

    href: str = ""
    x: float = 0.0
    y: float = 0.0

    def __post_init__(self) -> None:
        self.kind = "use"
        self.x = float(self.x)
        self.y = float(self.y)
        self.href = self.href.lstrip("#")

    def to_dict(self) -> dict[str, Any]:
        out = self._base_dict()
        out["href"] = self.href
        if self.x != 0.0:
            out["x"] = self.x
        if self.y != 0.0:
            out["y"] = self.y
        return out


@dataclass(slots=True)
class LayerNode(GroupNode):
    """Top-level semantic layer in a vector scene."""

    def __post_init__(self) -> None:
        self.kind = "layer"


def node_from_dict(data: dict[str, Any]) -> VectorNode:
    """Deserialize any VectorNode subclass from a dictionary."""
    kind = data.get("kind")
    if not isinstance(kind, str):
        raise ValueError(f"Node is missing string 'kind': {data!r}")
    node_id = str(data["id"])
    raw_anchors = data.get("anchors") or {}
    common = {
        "id": node_id,
        "name": data.get("name"),
        "tags": [str(t) for t in data.get("tags", [])],
        "pivot": Point2D.from_any(data["pivot"]) if data.get("pivot") is not None else None,
        "anchors": {str(k): Point2D.from_any(v) for k, v in raw_anchors.items()},
        "visible": bool(data.get("visible", True)),
        "style": Style.from_dict(data.get("style")),
        "transform": Transform2D.from_any(data.get("transform")),
        "metadata": dict(data.get("metadata", {})),
    }

    if kind == "rect":
        return RectNode(
            **common,
            x=float(data.get("x", 0.0)),
            y=float(data.get("y", 0.0)),
            width=float(data["width"]),
            height=float(data["height"]),
            rx=float(data["rx"]) if data.get("rx") is not None else None,
            ry=float(data["ry"]) if data.get("ry") is not None else None,
        )
    if kind == "circle":
        return CircleNode(
            **common,
            cx=float(data["cx"]),
            cy=float(data["cy"]),
            r=float(data["r"]),
        )
    if kind == "ellipse":
        return EllipseNode(
            **common,
            cx=float(data["cx"]),
            cy=float(data["cy"]),
            rx=float(data["rx"]),
            ry=float(data["ry"]),
        )
    if kind == "line":
        return LineNode(
            **common,
            x1=float(data["x1"]),
            y1=float(data["y1"]),
            x2=float(data["x2"]),
            y2=float(data["y2"]),
        )
    if kind == "polyline":
        return PolylineNode(
            **common,
            points=[Point2D.from_any(p) for p in data.get("points", [])],
        )
    if kind == "polygon":
        return PolygonNode(
            **common,
            points=[Point2D.from_any(p) for p in data.get("points", [])],
        )
    if kind == "path":
        return PathNode(**common, d=str(data.get("d", "")))
    if kind == "text":
        return TextNode(
            **common,
            x=float(data["x"]),
            y=float(data["y"]),
            text=str(data.get("text", "")),
        )
    if kind == "use":
        return UseNode(
            **common,
            href=str(data["href"]),
            x=float(data.get("x", 0.0)),
            y=float(data.get("y", 0.0)),
        )
    if kind == "group":
        return GroupNode(
            **common,
            children=[node_from_dict(c) for c in data.get("children", [])],
        )
    if kind == "layer":
        return LayerNode(
            **common,
            children=[node_from_dict(c) for c in data.get("children", [])],
        )
    raise ValueError(f"Unsupported node kind: {kind!r}")
