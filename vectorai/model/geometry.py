"""Core 2D vector geometry, affine transforms, bounding boxes, and path builders."""

from __future__ import annotations

import math
import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from typing import Any


def fmt_num(value: float, precision: int = 3) -> str:
    """Format a finite float deterministically without trailing zeros or '-0'."""
    if not math.isfinite(value):
        raise ValueError(f"Expected a finite number, got {value!r}")
    rounded = round(float(value), precision)
    if rounded == 0.0:
        return "0"
    if float(rounded).is_integer():
        return str(int(rounded))
    text = f"{rounded:.{precision}f}".rstrip("0").rstrip(".")
    return "0" if text in ("", "-0") else text


@dataclass(frozen=True, slots=True)
class Point2D:
    """Immutable 2D Cartesian point."""

    x: float
    y: float

    def __post_init__(self) -> None:
        if not (math.isfinite(self.x) and math.isfinite(self.y)):
            raise ValueError(f"Point2D requires finite coordinates, got ({self.x}, {self.y})")

    def to_list(self) -> list[float]:
        return [float(self.x), float(self.y)]

    def __iter__(self):
        yield self.x
        yield self.y

    def __len__(self) -> int:
        return 2

    def __getitem__(self, index: int) -> float:
        if index == 0:
            return self.x
        if index == 1:
            return self.y
        raise IndexError(f"Point2D index out of range: {index} (expected 0 for x or 1 for y)")

    @classmethod
    def from_any(cls, value: Point2D | Sequence[float] | dict[str, Any]) -> Point2D:
        if isinstance(value, Point2D):
            return value
        if isinstance(value, dict):
            if "x" not in value or "y" not in value:
                raise ValueError(
                    f"Invalid point dict {value!r}: expected keys 'x' and 'y' "
                    "(or pass a Point2D(x, y) or a 2-tuple (x, y))."
                )
            return cls(float(value["x"]), float(value["y"]))
        if isinstance(value, (list, tuple)) and len(value) == 2:
            return cls(float(value[0]), float(value[1]))
        raise ValueError(
            f"Invalid point specification: {value!r}. "
            "Expected Point2D(x, y), a 2-element tuple/list (x, y), or {'x': x, 'y': y}."
        )

    def distance_to(self, other: Point2D | Sequence[float] | dict[str, Any]) -> float:
        target = Point2D.from_any(other)
        return math.hypot(self.x - target.x, self.y - target.y)


def normalize_point(value: Point2D | Sequence[float] | dict[str, Any]) -> Point2D:
    """Normalize a Point2D, (x, y) tuple/list, or {'x': x, 'y': y} dict into a Point2D."""
    return Point2D.from_any(value)


def normalize_points(values: Iterable[Point2D | Sequence[float] | dict[str, Any]]) -> list[Point2D]:
    """Normalize an iterable of point specifications into a list of Point2D instances."""
    return [Point2D.from_any(v) for v in values]


@dataclass(frozen=True, slots=True)
class BBox:
    """Axis-aligned 2D bounding box."""

    min_x: float
    min_y: float
    max_x: float
    max_y: float

    @property
    def width(self) -> float:
        return max(0.0, self.max_x - self.min_x)

    @property
    def height(self) -> float:
        return max(0.0, self.max_y - self.min_y)

    @property
    def cx(self) -> float:
        return (self.min_x + self.max_x) / 2.0

    @property
    def cy(self) -> float:
        return (self.min_y + self.max_y) / 2.0

    def is_empty(self) -> bool:
        return self.width == 0.0 and self.height == 0.0

    def corners(self) -> tuple[Point2D, Point2D, Point2D, Point2D]:
        return (
            Point2D(self.min_x, self.min_y),
            Point2D(self.max_x, self.min_y),
            Point2D(self.max_x, self.max_y),
            Point2D(self.min_x, self.max_y),
        )

    def expand(self, padding: float) -> BBox:
        return BBox(
            self.min_x - padding,
            self.min_y - padding,
            self.max_x + padding,
            self.max_y + padding,
        )

    def union(self, other: BBox | None) -> BBox:
        if other is None:
            return self
        return BBox(
            min(self.min_x, other.min_x),
            min(self.min_y, other.min_y),
            max(self.max_x, other.max_x),
            max(self.max_y, other.max_y),
        )

    def contains_bbox(self, other: BBox, tolerance: float = 1e-6) -> bool:
        return (
            other.min_x >= self.min_x - tolerance
            and other.min_y >= self.min_y - tolerance
            and other.max_x <= self.max_x + tolerance
            and other.max_y <= self.max_y + tolerance
        )

    def intersects(self, other: BBox) -> bool:
        return not (
            self.max_x < other.min_x
            or other.max_x < self.min_x
            or self.max_y < other.min_y
            or other.max_y < self.min_y
        )

    def to_dict(self, precision: int = 3) -> dict[str, float]:
        return {
            "x": round(self.min_x, precision),
            "y": round(self.min_y, precision),
            "width": round(self.width, precision),
            "height": round(self.height, precision),
            "min_x": round(self.min_x, precision),
            "min_y": round(self.min_y, precision),
            "max_x": round(self.max_x, precision),
            "max_y": round(self.max_y, precision),
        }

    @classmethod
    def from_points(cls, points: Iterable[Point2D]) -> BBox | None:
        pts = list(points)
        if not pts:
            return None
        return cls(
            min(p.x for p in pts),
            min(p.y for p in pts),
            max(p.x for p in pts),
            max(p.y for p in pts),
        )


@dataclass(frozen=True, slots=True)
class Transform2D:
    """2D affine transformation matching SVG matrix(a b c d e f).

    Maps (x, y) -> (a*x + c*y + e, b*x + d*y + f).
    """

    a: float = 1.0
    b: float = 0.0
    c: float = 0.0
    d: float = 1.0
    e: float = 0.0
    f: float = 0.0

    def __post_init__(self) -> None:
        for val in (self.a, self.b, self.c, self.d, self.e, self.f):
            if not math.isfinite(val):
                raise ValueError(f"Transform2D requires finite coefficients, got {self}")

    @classmethod
    def identity(cls) -> Transform2D:
        return cls()

    @classmethod
    def translate(cls, tx: float, ty: float = 0.0) -> Transform2D:
        return cls(1.0, 0.0, 0.0, 1.0, float(tx), float(ty))

    @classmethod
    def scale(
        cls,
        sx: float,
        sy: float | None = None,
        cx: float = 0.0,
        cy: float = 0.0,
    ) -> Transform2D:
        sy_val = float(sx if sy is None else sy)
        sx_val = float(sx)
        base = cls(sx_val, 0.0, 0.0, sy_val, 0.0, 0.0)
        if cx != 0.0 or cy != 0.0:
            return cls.translate(cx, cy).compose(base).compose(cls.translate(-cx, -cy))
        return base

    @classmethod
    def rotate(cls, angle_deg: float, cx: float = 0.0, cy: float = 0.0) -> Transform2D:
        rad = math.radians(float(angle_deg))
        cos_a = math.cos(rad)
        sin_a = math.sin(rad)
        base = cls(cos_a, sin_a, -sin_a, cos_a, 0.0, 0.0)
        if cx != 0.0 or cy != 0.0:
            return cls.translate(cx, cy).compose(base).compose(cls.translate(-cx, -cy))
        return base

    @classmethod
    def skew_x(cls, angle_deg: float) -> Transform2D:
        return cls(1.0, 0.0, math.tan(math.radians(float(angle_deg))), 1.0, 0.0, 0.0)

    @classmethod
    def skew_y(cls, angle_deg: float) -> Transform2D:
        return cls(1.0, math.tan(math.radians(float(angle_deg))), 0.0, 1.0, 0.0, 0.0)

    def compose(self, other: Transform2D) -> Transform2D:
        """Return self followed by applying other first: (self * other)(p) = self(other(p))."""
        return Transform2D(
            a=self.a * other.a + self.c * other.b,
            b=self.b * other.a + self.d * other.b,
            c=self.a * other.c + self.c * other.d,
            d=self.b * other.c + self.d * other.d,
            e=self.a * other.e + self.c * other.f + self.e,
            f=self.b * other.e + self.d * other.f + self.f,
        )

    def apply(self, point: Point2D) -> Point2D:
        return Point2D(
            self.a * point.x + self.c * point.y + self.e,
            self.b * point.x + self.d * point.y + self.f,
        )

    def apply_bbox(self, bbox: BBox) -> BBox:
        transformed = [self.apply(corner) for corner in bbox.corners()]
        result = BBox.from_points(transformed)
        assert result is not None
        return result

    def is_identity(self, tol: float = 1e-9) -> bool:
        return (
            abs(self.a - 1.0) <= tol
            and abs(self.b) <= tol
            and abs(self.c) <= tol
            and abs(self.d - 1.0) <= tol
            and abs(self.e) <= tol
            and abs(self.f) <= tol
        )

    def to_svg(self, precision: int = 4) -> str | None:
        if self.is_identity():
            return None
        # Emit clean translate(...) when only translation is present
        if (
            abs(self.a - 1.0) <= 1e-9
            and abs(self.b) <= 1e-9
            and abs(self.c) <= 1e-9
            and abs(self.d - 1.0) <= 1e-9
        ):
            tx = fmt_num(self.e, precision)
            ty = fmt_num(self.f, precision)
            return f"translate({tx} {ty})" if ty != "0" else f"translate({tx})"
        vals = " ".join(
            fmt_num(v, precision) for v in (self.a, self.b, self.c, self.d, self.e, self.f)
        )
        return f"matrix({vals})"

    def to_dict(self) -> dict[str, Any]:
        return {"matrix": [self.a, self.b, self.c, self.d, self.e, self.f]}

    def inverse(self) -> Transform2D:
        """Return the inverse 2D affine transformation, or raise ValueError if singular."""
        det = self.a * self.d - self.b * self.c
        if abs(det) <= 1e-12:
            raise ValueError("Cannot invert singular Transform2D (determinant is 0)")
        inv_det = 1.0 / det
        a = self.d * inv_det
        b = -self.b * inv_det
        c = -self.c * inv_det
        d = self.a * inv_det
        e = -(a * self.e + c * self.f)
        f = -(b * self.e + d * self.f)
        return Transform2D(a, b, c, d, e, f)

    @classmethod
    def from_svg(cls, text: str | None) -> Transform2D:
        """Parse a standard SVG transform attribute string into a composed Transform2D."""
        if not text or not text.strip():
            return cls.identity()
        t = cls.identity()
        for match in re.finditer(r"([a-zA-Z]+)\s*\(([^)]*)\)", text):
            fn = match.group(1)
            nums = [
                float(x)
                for x in re.findall(r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?", match.group(2))
            ]
            if fn == "matrix" and len(nums) == 6:
                step = cls(*nums)
            elif fn == "translate" and len(nums) in (1, 2):
                step = cls.translate(nums[0], nums[1] if len(nums) == 2 else 0.0)
            elif fn == "scale" and len(nums) in (1, 2):
                step = cls.scale(nums[0], nums[1] if len(nums) == 2 else nums[0])
            elif fn == "rotate" and len(nums) in (1, 3):
                step = (
                    cls.rotate(nums[0], nums[1], nums[2])
                    if len(nums) == 3
                    else cls.rotate(nums[0])
                )
            elif fn == "skewX" and len(nums) == 1:
                step = cls.skew_x(nums[0])
            elif fn == "skewY" and len(nums) == 1:
                step = cls.skew_y(nums[0])
            else:
                raise ValueError(f"Unsupported SVG transform function: {match.group(0)!r}")
            t = t.compose(step)
        return t

    @classmethod
    def from_any(cls, data: Transform2D | dict[str, Any] | Sequence[float] | str | None) -> Transform2D:
        """Parse a Transform2D from a matrix list, SVG string, or structured transform dictionary.

        Supported dict keys (composed in intuitive order: translate -> pivot -> rotate -> skew -> scale):
        - matrix: [a, b, c, d, e, f]
        - translate: [tx, ty]
        - pivot: [cx, cy] (optional center for rotate and scale)
        - rotate: angle_deg or [angle_deg, cx, cy]
        - scale: s or [sx, sy]
        - skew_x: angle_deg
        - skew_y: angle_deg
        """
        if data is None:
            return cls.identity()
        if isinstance(data, Transform2D):
            return data
        if isinstance(data, str):
            return cls.from_svg(data)
        if isinstance(data, (list, tuple)):
            if len(data) != 6:
                raise ValueError(f"Transform matrix must have 6 numbers, got {len(data)}")
            return cls(*(float(v) for v in data))
        if not isinstance(data, dict):
            raise ValueError(f"Invalid transform specification: {data!r}")

        if "matrix" in data:
            return cls.from_any(data["matrix"])

        t = cls.identity()
        pivot = data.get("pivot", [0.0, 0.0])
        px, py = float(pivot[0]), float(pivot[1])

        if "translate" in data:
            tr = data["translate"]
            if isinstance(tr, (list, tuple)) and len(tr) == 2:
                t = t.compose(cls.translate(float(tr[0]), float(tr[1])))
            else:
                raise ValueError(f"transform.translate must be [tx, ty], got {tr!r}")

        if "rotate" in data:
            rot = data["rotate"]
            if isinstance(rot, (list, tuple)) and len(rot) == 3:
                t = t.compose(cls.rotate(float(rot[0]), float(rot[1]), float(rot[2])))
            else:
                t = t.compose(cls.rotate(float(rot), px, py))

        if "skew_x" in data:
            t = t.compose(cls.skew_x(float(data["skew_x"])))

        if "skew_y" in data:
            t = t.compose(cls.skew_y(float(data["skew_y"])))

        if "scale" in data:
            sc = data["scale"]
            if isinstance(sc, (list, tuple)) and len(sc) == 2:
                t = t.compose(cls.scale(float(sc[0]), float(sc[1]), px, py))
            else:
                t = t.compose(cls.scale(float(sc), float(sc), px, py))

        return t


# ---------------------------------------------------------------------------
# High-level deterministic geometric path builders
# ---------------------------------------------------------------------------


def regular_polygon_points(
    cx: float,
    cy: float,
    radius: float,
    sides: int,
    rotation_deg: float = -90.0,
) -> list[Point2D]:
    """Generate vertices of a regular n-gon centered at (cx, cy)."""
    if sides < 3:
        raise ValueError(f"Regular polygon requires at least 3 sides, got {sides}")
    if radius <= 0:
        raise ValueError(f"Regular polygon radius must be positive, got {radius}")
    step = 2.0 * math.pi / sides
    base = math.radians(rotation_deg)
    return [
        Point2D(cx + radius * math.cos(base + i * step), cy + radius * math.sin(base + i * step))
        for i in range(sides)
    ]


def star_points(
    cx: float,
    cy: float,
    outer_radius: float,
    inner_radius: float,
    points: int = 5,
    rotation_deg: float = -90.0,
) -> list[Point2D]:
    """Generate alternating outer/inner vertices of a star polygon."""
    if points < 2:
        raise ValueError(f"Star requires at least 2 points, got {points}")
    if outer_radius <= 0 or inner_radius <= 0:
        raise ValueError("Star outer_radius and inner_radius must be positive")
    total = points * 2
    step = 2.0 * math.pi / total
    base = math.radians(rotation_deg)
    result: list[Point2D] = []
    for i in range(total):
        r = outer_radius if i % 2 == 0 else inner_radius
        angle = base + i * step
        result.append(Point2D(cx + r * math.cos(angle), cy + r * math.sin(angle)))
    return result


def points_to_path_d(points: Sequence[Point2D], closed: bool = True, precision: int = 3) -> str:
    """Convert a sequence of 2D points into an SVG path `d` string."""
    if not points:
        return ""
    parts = [f"M {fmt_num(points[0].x, precision)} {fmt_num(points[0].y, precision)}"]
    for pt in points[1:]:
        parts.append(f"L {fmt_num(pt.x, precision)} {fmt_num(pt.y, precision)}")
    if closed:
        parts.append("Z")
    return " ".join(parts)


def arc_path_d(
    cx: float,
    cy: float,
    rx: float,
    ry: float,
    start_deg: float,
    end_deg: float,
    close: str = "none",
    precision: int = 3,
) -> str:
    """Build an SVG elliptical arc path (`close`: 'none', 'chord', or 'pie')."""
    if rx <= 0 or ry <= 0:
        raise ValueError("Arc radii rx and ry must be positive")
    if close not in ("none", "chord", "pie"):
        raise ValueError(f"Invalid arc close mode {close!r}; expected 'none', 'chord', or 'pie'")

    sweep_deg = end_deg - start_deg
    if abs(sweep_deg) >= 360.0:
        # Full ellipse represented as two 180-degree arcs
        x0 = cx + rx * math.cos(math.radians(start_deg))
        y0 = cy + ry * math.sin(math.radians(start_deg))
        x1 = cx + rx * math.cos(math.radians(start_deg + 180.0))
        y1 = cy + ry * math.sin(math.radians(start_deg + 180.0))
        frx, fry = fmt_num(rx, precision), fmt_num(ry, precision)
        return (
            f"M {fmt_num(x0, precision)} {fmt_num(y0, precision)} "
            f"A {frx} {fry} 0 1 1 {fmt_num(x1, precision)} {fmt_num(y1, precision)} "
            f"A {frx} {fry} 0 1 1 {fmt_num(x0, precision)} {fmt_num(y0, precision)} Z"
        )

    start_rad = math.radians(start_deg)
    end_rad = math.radians(end_deg)
    x0 = cx + rx * math.cos(start_rad)
    y0 = cy + ry * math.sin(start_rad)
    x1 = cx + rx * math.cos(end_rad)
    y1 = cy + ry * math.sin(end_rad)
    large_arc = 1 if abs(sweep_deg) > 180.0 else 0
    sweep_flag = 1 if sweep_deg >= 0.0 else 0

    frx, fry = fmt_num(rx, precision), fmt_num(ry, precision)
    if close == "pie":
        return (
            f"M {fmt_num(cx, precision)} {fmt_num(cy, precision)} "
            f"L {fmt_num(x0, precision)} {fmt_num(y0, precision)} "
            f"A {frx} {fry} 0 {large_arc} {sweep_flag} {fmt_num(x1, precision)} {fmt_num(y1, precision)} Z"
        )
    suffix = " Z" if close == "chord" else ""
    return (
        f"M {fmt_num(x0, precision)} {fmt_num(y0, precision)} "
        f"A {frx} {fry} 0 {large_arc} {sweep_flag} {fmt_num(x1, precision)} {fmt_num(y1, precision)}"
        f"{suffix}"
    )


def smooth_curve_path_d(
    points: Sequence[Point2D],
    closed: bool = False,
    tension: float = 0.25,
    precision: int = 3,
) -> str:
    """Convert waypoints into a smooth Catmull-Rom cubic Bezier SVG path."""
    n = len(points)
    if n < 2:
        raise ValueError(f"Smooth curve requires at least 2 points, got {n}")
    if n == 2:
        return points_to_path_d(points, closed=closed, precision=precision)

    parts = [f"M {fmt_num(points[0].x, precision)} {fmt_num(points[0].y, precision)}"]
    count = n if closed else n - 1
    for i in range(count):
        p0 = points[(i - 1) % n] if closed else points[max(0, i - 1)]
        p1 = points[i]
        p2 = points[(i + 1) % n]
        p3 = points[(i + 2) % n] if closed else points[min(n - 1, i + 2)]

        c1x = p1.x + (p2.x - p0.x) * tension
        c1y = p1.y + (p2.y - p0.y) * tension
        c2x = p2.x - (p3.x - p1.x) * tension
        c2y = p2.y - (p3.y - p1.y) * tension

        parts.append(
            f"C {fmt_num(c1x, precision)} {fmt_num(c1y, precision)} "
            f"{fmt_num(c2x, precision)} {fmt_num(c2y, precision)} "
            f"{fmt_num(p2.x, precision)} {fmt_num(p2.y, precision)}"
        )
    if closed:
        parts.append("Z")
    return " ".join(parts)


# ---------------------------------------------------------------------------
# SVG Path `d` bounding-box parser (pure stdlib)
# ---------------------------------------------------------------------------

_PATH_TOKEN_RE = re.compile(
    r"[MmLlHhVvCcSsQqTtAaZz]|[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?"
)


def _sample_cubic(
    p0: Point2D, p1: Point2D, p2: Point2D, p3: Point2D, steps: int = 12
) -> list[Point2D]:
    pts: list[Point2D] = []
    for i in range(1, steps + 1):
        t = i / steps
        mt = 1.0 - t
        x = (
            mt * mt * mt * p0.x
            + 3.0 * mt * mt * t * p1.x
            + 3.0 * mt * t * t * p2.x
            + t * t * t * p3.x
        )
        y = (
            mt * mt * mt * p0.y
            + 3.0 * mt * mt * t * p1.y
            + 3.0 * mt * t * t * p2.y
            + t * t * t * p3.y
        )
        pts.append(Point2D(x, y))
    return pts


def _sample_quad(p0: Point2D, p1: Point2D, p2: Point2D, steps: int = 10) -> list[Point2D]:
    pts: list[Point2D] = []
    for i in range(1, steps + 1):
        t = i / steps
        mt = 1.0 - t
        x = mt * mt * p0.x + 2.0 * mt * t * p1.x + t * t * p2.x
        y = mt * mt * p0.y + 2.0 * mt * t * p1.y + t * t * p2.y
        pts.append(Point2D(x, y))
    return pts


def parse_path_bounds(d: str) -> BBox | None:
    """Compute an accurate bounding box for an SVG path `d` string."""
    tokens = _PATH_TOKEN_RE.findall(d)
    if not tokens:
        return None

    idx = 0
    n = len(tokens)
    cmd = ""
    cx, cy = 0.0, 0.0
    sx, sy = 0.0, 0.0
    last_ctrl: Point2D | None = None
    last_cmd = ""
    collected: list[Point2D] = []

    def is_cmd(tok: str) -> bool:
        return len(tok) == 1 and tok.isalpha()

    def next_float() -> float:
        nonlocal idx
        if idx >= n or is_cmd(tokens[idx]):
            raise ValueError(f"Unexpected end of parameters for SVG path command {cmd!r}")
        val = float(tokens[idx])
        idx += 1
        return val

    while idx < n:
        if is_cmd(tokens[idx]):
            cmd = tokens[idx]
            idx += 1
        elif not cmd:
            raise ValueError(f"SVG path must start with a command, got {tokens[idx]!r}")

        if cmd in ("Z", "z"):
            cx, cy = sx, sy
            last_ctrl = None
            last_cmd = cmd
            continue

        rel = cmd.islower()
        upper = cmd.upper()

        if upper == "M":
            x, y = next_float(), next_float()
            cx, cy = (cx + x, cy + y) if rel else (x, y)
            sx, sy = cx, cy
            collected.append(Point2D(cx, cy))
            last_ctrl = None
            last_cmd = cmd
            # Subsequent implicit coordinate pairs after M/m are treated as L/l
            cmd = "l" if rel else "L"
        elif upper == "L":
            x, y = next_float(), next_float()
            cx, cy = (cx + x, cy + y) if rel else (x, y)
            collected.append(Point2D(cx, cy))
            last_ctrl = None
            last_cmd = cmd
        elif upper == "H":
            x = next_float()
            cx = cx + x if rel else x
            collected.append(Point2D(cx, cy))
            last_ctrl = None
            last_cmd = cmd
        elif upper == "V":
            y = next_float()
            cy = cy + y if rel else y
            collected.append(Point2D(cx, cy))
            last_ctrl = None
            last_cmd = cmd
        elif upper == "C":
            x1, y1 = next_float(), next_float()
            x2, y2 = next_float(), next_float()
            x, y = next_float(), next_float()
            p0 = Point2D(cx, cy)
            if rel:
                p1 = Point2D(cx + x1, cy + y1)
                p2 = Point2D(cx + x2, cy + y2)
                p3 = Point2D(cx + x, cy + y)
            else:
                p1, p2, p3 = Point2D(x1, y1), Point2D(x2, y2), Point2D(x, y)
            collected.extend(_sample_cubic(p0, p1, p2, p3))
            cx, cy = p3.x, p3.y
            last_ctrl = p2
            last_cmd = cmd
        elif upper == "S":
            x2, y2 = next_float(), next_float()
            x, y = next_float(), next_float()
            p0 = Point2D(cx, cy)
            if last_cmd.upper() in ("C", "S") and last_ctrl is not None:
                p1 = Point2D(2 * cx - last_ctrl.x, 2 * cy - last_ctrl.y)
            else:
                p1 = p0
            if rel:
                p2 = Point2D(cx + x2, cy + y2)
                p3 = Point2D(cx + x, cy + y)
            else:
                p2, p3 = Point2D(x2, y2), Point2D(x, y)
            collected.extend(_sample_cubic(p0, p1, p2, p3))
            cx, cy = p3.x, p3.y
            last_ctrl = p2
            last_cmd = cmd
        elif upper == "Q":
            x1, y1 = next_float(), next_float()
            x, y = next_float(), next_float()
            p0 = Point2D(cx, cy)
            if rel:
                p1 = Point2D(cx + x1, cy + y1)
                p2 = Point2D(cx + x, cy + y)
            else:
                p1, p2 = Point2D(x1, y1), Point2D(x, y)
            collected.extend(_sample_quad(p0, p1, p2))
            cx, cy = p2.x, p2.y
            last_ctrl = p1
            last_cmd = cmd
        elif upper == "T":
            x, y = next_float(), next_float()
            p0 = Point2D(cx, cy)
            if last_cmd.upper() in ("Q", "T") and last_ctrl is not None:
                p1 = Point2D(2 * cx - last_ctrl.x, 2 * cy - last_ctrl.y)
            else:
                p1 = p0
            p2 = Point2D(cx + x, cy + y) if rel else Point2D(x, y)
            collected.extend(_sample_quad(p0, p1, p2))
            cx, cy = p2.x, p2.y
            last_ctrl = p1
            last_cmd = cmd
        elif upper == "A":
            rx, ry = abs(next_float()), abs(next_float())
            _rot = next_float()
            _large = next_float()
            _sweep = next_float()
            x, y = next_float(), next_float()
            nx, ny = (cx + x, cy + y) if rel else (x, y)
            # Conservative inclusion of endpoints plus arc midpoint radius envelope
            collected.append(Point2D(cx, cy))
            collected.append(Point2D(nx, ny))
            if rx > 0 and ry > 0:
                mx, my = (cx + nx) / 2.0, (cy + ny) / 2.0
                dx, dy = nx - cx, ny - cy
                chord = math.hypot(dx, dy)
                if chord <= 2.0 * max(rx, ry):
                    # Include midpoint conservatively bounded by radii
                    collected.append(Point2D(mx, my))
            cx, cy = nx, ny
            last_ctrl = None
            last_cmd = cmd
        else:
            raise ValueError(f"Unsupported SVG path command: {cmd!r}")

    return BBox.from_points(collected)


def calligraphic_stroke_d(
    points: Sequence[Point2D],
    widths: Sequence[float] | float,
    *,
    closed: bool = False,
    precision: int = 3,
) -> str:
    """Build a closed SVG path `d` representing a variable-width calligraphic stroke."""
    n = len(points)
    if n < 2:
        raise ValueError(f"calligraphic_stroke requires at least 2 points, got {n}")
    if isinstance(widths, (int, float)):
        w_list = [float(widths)] * n
    else:
        w_list = [float(w) for w in widths]
        if len(w_list) != n:
            raise ValueError(f"widths length ({len(w_list)}) must match points length ({n})")
    if any(w < 0 for w in w_list):
        raise ValueError("calligraphic_stroke widths must be >= 0")

    left_pts: list[Point2D] = []
    right_pts: list[Point2D] = []

    for i in range(n):
        if closed:
            p_prev = points[(i - 1) % n]
            p_next = points[(i + 1) % n]
        else:
            p_prev = points[max(0, i - 1)]
            p_next = points[min(n - 1, i + 1)]

        tx = p_next.x - p_prev.x
        ty = p_next.y - p_prev.y
        length = math.hypot(tx, ty)
        if length <= 1e-9:
            nx, ny = 0.0, 1.0
        else:
            nx, ny = -ty / length, tx / length

        half_w = w_list[i] * 0.5
        left_pts.append(Point2D(points[i].x + nx * half_w, points[i].y + ny * half_w))
        right_pts.append(Point2D(points[i].x - nx * half_w, points[i].y - ny * half_w))

    if closed:
        outer = points_to_path_d(left_pts, closed=True, precision=precision)
        inner = points_to_path_d(list(reversed(right_pts)), closed=True, precision=precision)
        return f"{outer} {inner}"

    combined = left_pts + list(reversed(right_pts))
    return points_to_path_d(combined, closed=True, precision=precision)

