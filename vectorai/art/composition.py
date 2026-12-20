"""Semantic graphic composition, configurable safe zones, framing, typography, and aspect adaptation.

Reuses ``LayoutBox``, ``CompositionGrid``, ``estimate_text_width``, ``BBox``,
``Transform2D``, and ``Scene`` without duplicating layout engines or imposing
rigid visual templates.
"""

from __future__ import annotations

import copy
from dataclasses import dataclass, field
from typing import Any

from vectorai.art.kinetic_type import estimate_text_width
from vectorai.art.layout_grid import LayoutBox
from vectorai.model.geometry import BBox, Transform2D
from vectorai.model.nodes import GroupNode, LayerNode, TextNode, VectorNode
from vectorai.model.scene import Scene
from vectorai.model.style import Style

ESSENTIAL_INFO_ROLES: frozenset[str] = frozenset(
    {"headline", "subhead", "body", "brand", "cta", "essential_info"}
)
FULL_BLEED_ART_ROLES: frozenset[str] = frozenset(
    {"background", "environment", "hero", "secondary", "focal", "support", "decoration", "negative_space"}
)
SEMANTIC_ROLES: frozenset[str] = ESSENTIAL_INFO_ROLES | FULL_BLEED_ART_ROLES


@dataclass(frozen=True)
class SafeZoneProfile:
    """Configurable safe-zone contract separating full-bleed artwork from essential info."""

    name: str
    width: float
    height: float
    info_margins: dict[str, float]  # top, right, bottom, left ratios of width/height
    bleed_px: float = 0.0
    spec_status: str = "guidance_preset"  # "guidance_preset" | "verified_platform_spec" | "custom"
    notes: str = ""
    platform_chrome_zones: list[dict[str, Any]] = field(default_factory=list)

    @property
    def canvas_box(self) -> BBox:
        return BBox(0.0, 0.0, self.width, self.height)

    @property
    def art_full_bleed_box(self) -> BBox:
        b = self.bleed_px
        return BBox(-b, -b, self.width + b, self.height + b)

    @property
    def info_safe_box(self) -> BBox:
        m = self.info_margins
        left = self.width * float(m.get("left", 0.06))
        right = self.width * (1.0 - float(m.get("right", 0.06)))
        top = self.height * float(m.get("top", 0.08))
        bottom = self.height * (1.0 - float(m.get("bottom", 0.08)))
        return BBox(left, top, right, bottom)

    def to_dict(self) -> dict[str, Any]:
        sb = self.info_safe_box
        return {
            "name": self.name,
            "width": self.width,
            "height": self.height,
            "spec_status": self.spec_status,
            "bleed_px": self.bleed_px,
            "canvas_box": [0.0, 0.0, self.width, self.height],
            "info_safe_box": [round(sb.min_x, 1), round(sb.min_y, 1), round(sb.max_x, 1), round(sb.max_y, 1)],
            "notes": self.notes,
        }


def safe_zone_profile(
    preset: str = "vertical_9_16",
    *,
    width: float | None = None,
    height: float | None = None,
    info_margins: dict[str, float] | None = None,
    bleed_px: float = 0.0,
    spec_status: str = "guidance_preset",
) -> SafeZoneProfile:
    """Create a configurable SafeZoneProfile for vertical, square, landscape, or print/poster formats."""
    presets: dict[str, tuple[float, float, dict[str, float], str]] = {
        "vertical_9_16": (
            1080.0,
            1920.0,
            {"top": 0.10, "right": 0.08, "bottom": 0.14, "left": 0.08},
            "Guidance preset for vertical 9:16 posters/reels; artwork is full-bleed, essential text stays inside info_safe_box.",
        ),
        "vertical_9_16_social": (
            1080.0,
            1920.0,
            {"top": 0.14, "right": 0.15, "bottom": 0.20, "left": 0.06},
            "Guidance preset accounting for right-side social icons and bottom captions; artwork remains full-bleed.",
        ),
        "square_1_1": (
            1080.0,
            1080.0,
            {"top": 0.07, "right": 0.07, "bottom": 0.07, "left": 0.07},
            "Guidance preset for 1:1 square format.",
        ),
        "landscape_16_9": (
            1920.0,
            1080.0,
            {"top": 0.06, "right": 0.06, "bottom": 0.10, "left": 0.06},
            "Guidance preset for 16:9 widescreen format.",
        ),
        "portrait_4_5": (
            1080.0,
            1350.0,
            {"top": 0.07, "right": 0.07, "bottom": 0.08, "left": 0.07},
            "Guidance preset for 4:5 editorial/social portrait.",
        ),
        "poster_3_4": (
            1200.0,
            1600.0,
            {"top": 0.06, "right": 0.06, "bottom": 0.06, "left": 0.06},
            "Guidance preset for 3:4 editorial poster.",
        ),
    }
    if preset not in presets:
        raise ValueError(f"Unknown safe-zone preset {preset!r}. Available: {sorted(presets.keys())}")
    pw, ph, pm, notes = presets[preset]
    return SafeZoneProfile(
        name=preset,
        width=float(width or pw),
        height=float(height or ph),
        info_margins=dict(info_margins or pm),
        bleed_px=float(bleed_px),
        spec_status=spec_status,
        notes=notes,
    )


def tag_composition_role(
    node: VectorNode,
    role: str,
    *,
    intentional_crop: bool = False,
) -> VectorNode:
    """Attach a semantic composition role tag (and optional intentional_crop flag) to a node."""
    if role not in SEMANTIC_ROLES:
        raise ValueError(f"Unknown composition role {role!r}. Expected one of {sorted(SEMANTIC_ROLES)}.")
    tag = f"role:{role}"
    if tag not in node.tags:
        node.tags.append(tag)
    if intentional_crop and "intentional_crop" not in node.tags:
        node.tags.append("intentional_crop")
    return node


def get_node_role(node: VectorNode) -> str | None:
    """Return the semantic composition role of a node if tagged."""
    for t in node.tags:
        if t.startswith("role:"):
            return t.split(":", 1)[1]
    return None


def _to_bbox(region: BBox | LayoutBox | tuple[float, float, float, float]) -> BBox:
    if isinstance(region, BBox):
        return region
    if isinstance(region, LayoutBox):
        return BBox(region.x, region.y, region.x + region.width, region.y + region.height)
    x, y, w, h = region
    return BBox(float(x), float(y), float(x) + float(w), float(y) + float(h))


def fit_node_to_region(
    scene: Scene,
    node_id: str,
    region: BBox | LayoutBox | tuple[float, float, float, float],
    *,
    mode: str = "contain",
    anchor: str = "center",
    padding: float = 0.0,
) -> Transform2D:
    """Scale and position ``node_id`` into ``region`` (contain, cover, width, or height)."""
    node = scene.find_node(node_id)
    if node is None:
        raise ValueError(f"Node {node_id!r} not found in scene.")
    cur_box = scene.visual_bbox(node_id)
    if cur_box is None or cur_box.width <= 1e-6 or cur_box.height <= 1e-6:
        raise ValueError(f"Node {node_id!r} has an empty bounding box and cannot be framed.")

    target = _to_bbox(region)
    tw = max(1.0, target.width - 2.0 * padding)
    th = max(1.0, target.height - 2.0 * padding)
    sx = tw / cur_box.width
    sy = th / cur_box.height
    if mode == "contain":
        s = min(sx, sy)
    elif mode == "cover":
        s = max(sx, sy)
    elif mode == "width":
        s = sx
    elif mode == "height":
        s = sy
    else:
        raise ValueError(f"Unsupported fit mode {mode!r}; expected 'contain', 'cover', 'width', or 'height'.")

    new_w = cur_box.width * s
    new_h = cur_box.height * s
    inner_x = target.min_x + padding
    inner_y = target.min_y + padding

    if "left" in anchor:
        dst_x = inner_x
    elif "right" in anchor:
        dst_x = inner_x + tw - new_w
    else:
        dst_x = inner_x + (tw - new_w) / 2.0

    if "top" in anchor:
        dst_y = inner_y
    elif "bottom" in anchor:
        dst_y = inner_y + th - new_h
    else:
        dst_y = inner_y + (th - new_h) / 2.0

    delta = (
        Transform2D.translate(dst_x, dst_y)
        .compose(Transform2D.scale(s, s))
        .compose(Transform2D.translate(-cur_box.min_x, -cur_box.min_y))
    )
    node.transform = delta.compose(node.transform)
    return node.transform


def place_multiline_text(
    scene: Scene,
    group_id: str,
    text: str,
    region: BBox | LayoutBox | tuple[float, float, float, float],
    *,
    font_size: float = 48.0,
    line_height: float = 1.18,
    fill: str = "#1e242b",
    font_family: str = "DejaVu Sans, Inter, sans-serif",
    font_weight: str | int = "700",
    letter_spacing: float = 0.0,
    align: str = "left",
    role: str = "headline",
    layer_id: str = "typography",
) -> dict[str, Any]:
    """Wrap and place a multiline text block inside ``region`` without silently shrinking font size.

    Uses ``estimate_text_width`` (marked honestly as ``estimated_metrics``) and
    reports ``overflow_x`` / ``overflow_y`` so the agent can choose how to adapt.
    """
    box = _to_bbox(region)
    paragraphs = text.splitlines() or [""]
    lines: list[str] = []
    max_line_w = 0.0

    for para in paragraphs:
        words = para.split()
        if not words:
            lines.append("")
            continue
        cur = words[0]
        for w in words[1:]:
            candidate = f"{cur} {w}"
            est = estimate_text_width(candidate, font_size, font_weight=font_weight, letter_spacing=letter_spacing)
            if est <= box.width:
                cur = candidate
            else:
                lines.append(cur)
                cur = w
        lines.append(cur)

    for ln in lines:
        est = estimate_text_width(ln, font_size, font_weight=font_weight, letter_spacing=letter_spacing)
        if est > max_line_w:
            max_line_w = est

    step_y = font_size * line_height
    total_h = font_size + max(0, len(lines) - 1) * step_y

    if align == "center":
        anchor = "middle"
        tx = box.cx
    elif align == "right":
        anchor = "end"
        tx = box.max_x
    else:
        anchor = "start"
        tx = box.min_x

    grp = GroupNode(id=group_id)
    tag_composition_role(grp, role)
    for idx, ln in enumerate(lines):
        ty = box.min_y + font_size * 0.85 + idx * step_y
        style = Style(
            fill=fill,
            font_family=font_family,
            font_size=font_size,
            font_weight=str(font_weight),
            text_anchor=anchor,
        )
        if letter_spacing:
            style = style.merged_with({"letter_spacing": letter_spacing})
        grp.children.append(TextNode(id=f"{group_id}_line_{idx}", x=tx, y=ty, text=ln, style=style))

    scene.add_node(grp, layer_id=layer_id)
    return {
        "group_id": group_id,
        "lines": lines,
        "line_count": len(lines),
        "measurement_mode": "estimated_metrics",
        "estimated_width": round(max_line_w, 2),
        "estimated_height": round(total_h, 2),
        "overflow_x": max_line_w > box.width + 1.0,
        "overflow_y": total_h > box.height + 1.0,
    }


def adapt_composition_aspect(
    scene: Scene,
    target_width: float,
    target_height: float,
    *,
    role_regions: dict[str, BBox | LayoutBox | tuple[float, float, float, float]] | None = None,
    fit_modes: dict[str, str] | None = None,
) -> Scene:
    """Adapt a Scene to a new aspect ratio by reorganizing tagged nodes into role-specific regions.

    Unlike naive uniform scaling, each semantic role (hero, headline, brand, cta,
    background, etc.) is framed into its target region independently.
    """
    adapted = copy.deepcopy(scene)
    adapted.width = float(target_width)
    adapted.height = float(target_height)
    adapted.view_box = (0.0, 0.0, float(target_width), float(target_height))

    regions = role_regions or {}
    modes = fit_modes or {}
    for node in list(adapted.iter_nodes()):
        if isinstance(node, LayerNode):
            continue
        role = get_node_role(node)
        if role is None:
            continue
        if role in regions:
            fit_mode = modes.get(role, "cover" if role in ("background", "environment") else "contain")
            try:
                fit_node_to_region(adapted, node.id, regions[role], mode=fit_mode)
            except ValueError:
                continue
    return adapted


def audit_composition_safe_zones(
    scene: Scene,
    *,
    profile: SafeZoneProfile | None = None,
) -> dict[str, Any]:
    """Audit a Scene's composition separating objective errors, heuristic warnings, and intentional decisions.

    - Essential info roles (headline, subhead, body, brand, cta) must stay inside ``profile.info_safe_box``.
    - Full-bleed art roles (background, environment, hero, decoration) extending to or beyond
      canvas edges are recorded as ``intentional_decisions``, NOT errors.
    """
    prof = profile or SafeZoneProfile(
        name="canvas_default",
        width=scene.width,
        height=scene.height,
        info_margins={"top": 0.08, "right": 0.08, "bottom": 0.10, "left": 0.08},
    )
    safe_box = prof.info_safe_box
    canvas_box = prof.canvas_box

    objective_errors: list[dict[str, Any]] = []
    heuristic_warnings: list[dict[str, Any]] = []
    intentional_decisions: list[dict[str, Any]] = []
    essential_boxes: list[tuple[str, BBox]] = []

    for node in scene.iter_nodes():
        if isinstance(node, LayerNode):
            continue
        role = get_node_role(node)
        if role is None:
            continue
        bbox = scene.visual_bbox(node.id)
        if bbox is None:
            continue

        if role in ESSENTIAL_INFO_ROLES:
            essential_boxes.append((node.id, bbox))
            if not safe_box.contains_bbox(bbox, tolerance=1.5):
                objective_errors.append(
                    {
                        "code": "essential_info_outside_safe_zone",
                        "node_id": node.id,
                        "role": role,
                        "bbox": [round(bbox.min_x, 1), round(bbox.min_y, 1), round(bbox.max_x, 1), round(bbox.max_y, 1)],
                        "info_safe_box": [round(safe_box.min_x, 1), round(safe_box.min_y, 1), round(safe_box.max_x, 1), round(safe_box.max_y, 1)],
                        "hint": "Reposition or re-frame this essential element inside profile.info_safe_box.",
                    }
                )
        elif role in FULL_BLEED_ART_ROLES:
            if not canvas_box.contains_bbox(bbox, tolerance=1.0):
                if "intentional_crop" in node.tags or role in ("background", "environment", "decoration"):
                    intentional_decisions.append(
                        {
                            "code": "full_bleed_or_intentional_crop",
                            "node_id": node.id,
                            "role": role,
                            "reason": "Full-bleed artwork or intentional edge crop is permitted by semantic role.",
                        }
                    )
                else:
                    heuristic_warnings.append(
                        {
                            "code": "untagged_edge_crop",
                            "node_id": node.id,
                            "role": role,
                            "message": f"Node {node.id!r} ({role}) extends past canvas edges; tag intentional_crop=True if deliberate.",
                        }
                    )

    # Check pairwise collisions between essential info blocks
    for i in range(len(essential_boxes)):
        id_a, box_a = essential_boxes[i]
        for j in range(i + 1, len(essential_boxes)):
            id_b, box_b = essential_boxes[j]
            if box_a.intersects(box_b):
                heuristic_warnings.append(
                    {
                        "code": "essential_info_overlap",
                        "nodes": [id_a, id_b],
                        "message": f"Essential info blocks {id_a!r} and {id_b!r} have overlapping bounding boxes.",
                    }
                )

    return {
        "ok": len(objective_errors) == 0,
        "profile": prof.to_dict(),
        "objective_errors": objective_errors,
        "heuristic_warnings": heuristic_warnings,
        "intentional_decisions": intentional_decisions,
    }


__all__ = [
    "ESSENTIAL_INFO_ROLES",
    "FULL_BLEED_ART_ROLES",
    "SEMANTIC_ROLES",
    "SafeZoneProfile",
    "adapt_composition_aspect",
    "audit_composition_safe_zones",
    "fit_node_to_region",
    "get_node_role",
    "place_multiline_text",
    "safe_zone_profile",
    "tag_composition_role",
]
