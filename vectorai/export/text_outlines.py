"""Deterministic pure-Python vector text-to-outlines converter (zero external font dependencies)."""

from __future__ import annotations

from vectorai.model.geometry import fmt_num
from vectorai.model.nodes import GroupNode, PathNode, TextNode, VectorNode
from vectorai.model.scene import Scene
from vectorai.model.style import Style

# Normalized stroke-vector glyph paths on a 0..10 (width) x 0..14 (cap-height, y=0 top, y=14 baseline) grid.
# Each glyph is a tuple of polylines: ((x, y), ...).
_GLYPHS: dict[str, tuple[tuple[tuple[float, float], ...], ...]] = {
    " ": (),
    "A": (((0, 14), (5, 0), (10, 14)), ((2, 9.5), (8, 9.5))),
    "B": (((0, 14), (0, 0), (6.5, 0), (8.5, 2), (8.5, 5), (6.5, 7), (0, 7)), ((6.5, 7), (9, 9), (9, 12), (6.5, 14), (0, 14))),
    "C": (((9.5, 2.5), (7, 0), (2.5, 0), (0, 3), (0, 11), (2.5, 14), (7, 14), (9.5, 11.5)),),
    "D": (((0, 14), (0, 0), (6, 0), (9.5, 3.5), (9.5, 10.5), (6, 14), (0, 14)),),
    "E": (((9, 0), (0, 0), (0, 14), (9, 14)), ((0, 7), (7, 7))),
    "F": (((9, 0), (0, 0), (0, 14)), ((0, 7), (7, 7))),
    "G": (((9.5, 2.5), (7, 0), (2.5, 0), (0, 3), (0, 11), (2.5, 14), (7.5, 14), (9.5, 11.5), (9.5, 7.5), (5.5, 7.5)),),
    "H": (((0, 0), (0, 14)), ((9.5, 0), (9.5, 14)), ((0, 7), (9.5, 7))),
    "I": (((2, 0), (8, 0)), ((5, 0), (5, 14)), ((2, 14), (8, 14))),
    "J": (((8.5, 0), (8.5, 11), (6, 14), (2.5, 14), (0.5, 11.5)),),
    "K": (((0, 0), (0, 14)), ((9.5, 0), (0, 8)), ((3, 5.5), (9.5, 14))),
    "L": (((0, 0), (0, 14), (9, 14)),),
    "M": (((0, 14), (0, 0), (5, 8.5), (10, 0), (10, 14)),),
    "N": (((0, 14), (0, 0), (9.5, 14), (9.5, 0)),),
    "O": (((2.5, 0), (7.5, 0), (10, 3), (10, 11), (7.5, 14), (2.5, 14), (0, 11), (0, 3), (2.5, 0)),),
    "P": (((0, 14), (0, 0), (6.5, 0), (9.5, 2.5), (9.5, 5.5), (6.5, 8), (0, 8)),),
    "Q": (((2.5, 0), (7.5, 0), (10, 3), (10, 11), (7.5, 14), (2.5, 14), (0, 11), (0, 3), (2.5, 0)), ((6, 10), (10, 14.5))),
    "R": (((0, 14), (0, 0), (6.5, 0), (9.5, 2.5), (9.5, 5.5), (6.5, 7.5), (0, 7.5)), ((5.5, 7.5), (9.5, 14))),
    "S": (((9, 2), (6.5, 0), (2.5, 0), (0.5, 2), (0.5, 5), (2.5, 6.5), (7.5, 7.5), (9.5, 9.5), (9.5, 12), (7, 14), (2.5, 14), (0, 12)),),
    "T": (((0, 0), (10, 0)), ((5, 0), (5, 14))),
    "U": (((0, 0), (0, 11), (2.5, 14), (7.5, 14), (10, 11), (10, 0)),),
    "V": (((0, 0), (5, 14), (10, 0)),),
    "W": (((0, 0), (2.5, 14), (5, 5.5), (7.5, 14), (10, 0)),),
    "X": (((0, 0), (10, 14)), ((10, 0), (0, 14))),
    "Y": (((0, 0), (5, 7), (10, 0)), ((5, 7), (5, 14))),
    "Z": (((0, 0), (10, 0), (0, 14), (10, 14)),),
    "0": (((2.5, 0), (7.5, 0), (9.5, 3), (9.5, 11), (7.5, 14), (2.5, 14), (0.5, 11), (0.5, 3), (2.5, 0)), ((1.5, 11), (8.5, 3))),
    "1": (((2, 3), (5, 0), (5, 14)), ((2, 14), (8.5, 14))),
    "2": (((0.5, 3), (2.5, 0), (7.5, 0), (9.5, 2.5), (9.5, 5.5), (0.5, 14), (9.5, 14)),),
    "3": (((0.5, 2), (2.5, 0), (7.5, 0), (9.5, 2.5), (9.5, 5), (7, 6.8), (4, 6.8)), ((7, 6.8), (9.5, 9), (9.5, 12), (7.5, 14), (2.5, 14), (0.5, 12))),
    "4": (((7.5, 14), (7.5, 0), (0.5, 9.5), (9.5, 9.5)),),
    "5": (((9, 0), (1, 0), (1, 6), (7, 6), (9.5, 8.5), (9.5, 11.5), (7, 14), (2.5, 14), (0.5, 12)),),
    "6": (((8.5, 1.5), (6.5, 0), (3, 0), (0.5, 3), (0.5, 11), (3, 14), (7, 14), (9.5, 11.5), (9.5, 8.5), (7, 6.5), (0.5, 6.5)),),
    "7": (((0.5, 0), (9.5, 0), (3.5, 14)),),
    "8": (((2.5, 0), (7.5, 0), (9.5, 2.5), (9.5, 5), (7.5, 6.8), (2.5, 6.8), (0.5, 5), (0.5, 2.5), (2.5, 0)), ((2.5, 6.8), (0.5, 9), (0.5, 12), (2.5, 14), (7.5, 14), (9.5, 12), (9.5, 9), (7.5, 6.8))),
    "9": (((9.5, 7.5), (3, 7.5), (0.5, 5.5), (0.5, 2.5), (3, 0), (7, 0), (9.5, 2.5), (9.5, 11), (7, 14), (2.5, 14), (1, 12.5)),),
    "-": (((1.5, 7), (8.5, 7)),),
    "_": (((0, 14), (10, 14)),),
    ".": (((4.5, 13), (5.5, 13), (5.5, 14), (4.5, 14), (4.5, 13)),),
    ",": (((5, 13), (5, 14.5), (3.5, 16)),),
    ":": (((4.5, 4.5), (5.5, 4.5)), ((4.5, 12.5), (5.5, 12.5))),
    "!": (((5, 0), (5, 9.5)), ((5, 13), (5, 14))),
    "?": (((1.5, 3), (3.5, 0), (7, 0), (9, 2.5), (9, 5), (5, 7.5), (5, 10)), ((5, 13), (5, 14))),
    "/": (((1, 14), (9, 0)),),
    "+": (((5, 3), (5, 11)), ((1, 7), (9, 7))),
    "=": (((1, 5), (9, 5)), ((1, 9), (9, 9))),
    "(": (((7, 0), (4, 3.5), (4, 10.5), (7, 14)),),
    ")": (((3, 0), (6, 3.5), (6, 10.5), (3, 14)),),
    "%": (((1, 14), (9, 0)), ((1.5, 1.5), (3, 1.5), (3, 3), (1.5, 3), (1.5, 1.5)), ((7, 11), (8.5, 11), (8.5, 12.5), (7, 12.5), (7, 11))),
    "#": (((3, 1), (2, 13)), ((8, 1), (7, 13)), ((0.5, 5), (9.5, 5)), ((0.5, 9.5), (9.5, 9.5))),
    "&": (((9.5, 14), (2, 5.5), (2, 2), (4, 0), (6.5, 0), (8, 2), (8, 4), (1, 9.5), (1, 12.5), (3.5, 14), (6.5, 14), (9.5, 10)),),
    "Ñ": (((0, 14), (0, 0), (9.5, 14), (9.5, 0)), ((1.5, -2.5), (4, -3.5), (6, -1.5), (8.5, -2.5))),
    "Á": (((0, 14), (5, 0), (10, 14)), ((2, 9.5), (8, 9.5)), ((4.5, -1.5), (7, -3.5))),
    "É": (((9, 0), (0, 0), (0, 14), (9, 14)), ((0, 7), (7, 7)), ((4.5, -1.5), (7, -3.5))),
    "Í": (((2, 0), (8, 0)), ((5, 0), (5, 14)), ((2, 14), (8, 14)), ((4.5, -1.5), (7, -3.5))),
    "Ó": (((2.5, 0), (7.5, 0), (10, 3), (10, 11), (7.5, 14), (2.5, 14), (0, 11), (0, 3), (2.5, 0)), ((4.5, -1.5), (7, -3.5))),
    "Ú": (((0, 0), (0, 11), (2.5, 14), (7.5, 14), (10, 11), (10, 0)), ((4.5, -1.5), (7, -3.5))),
    "Ü": (((0, 0), (0, 11), (2.5, 14), (7.5, 14), (10, 11), (10, 0)), ((3, -2.5), (3.5, -2.5)), ((6.5, -2.5), (7, -2.5))),
}


def text_node_to_outline_group(node: TextNode, *, precision: int = 3) -> GroupNode:
    """Convert a TextNode into a deterministic vector GroupNode of PathNode glyph strokes."""
    text = node.text or ""
    font_size = max(1.0, float(node.style.font_size or 16.0))
    scale_y = font_size / 14.0
    scale_x = font_size * 0.062
    advance = 12.2 * scale_x
    total_w = max(0.0, len(text) * advance - 2.2 * scale_x) if text else 0.0

    anchor = (node.style.text_anchor or "start").lower()
    if anchor == "middle":
        origin_x = node.x - total_w / 2.0
    elif anchor == "end":
        origin_x = node.x - total_w
    else:
        origin_x = node.x
    # SVG text y is the baseline; our glyph grid baseline is y=14
    origin_y = node.y - 14.0 * scale_y

    weight = str(node.style.font_weight or "normal").lower()
    bold_factor = 1.45 if weight in ("bold", "700", "800", "900") else 1.0
    stroke_w = max(0.6, font_size * 0.095 * bold_factor)

    ink = node.style.fill if node.style.fill and node.style.fill != "none" else (node.style.stroke or "#000000")
    path_style = Style(
        fill="none",
        stroke=ink,
        stroke_width=round(stroke_w, precision),
        stroke_linecap="round",
        stroke_linejoin="round",
        opacity=node.style.opacity,
        stroke_opacity=node.style.fill_opacity if node.style.fill_opacity is not None else node.style.stroke_opacity,
        clip_path=node.style.clip_path,
        mask=node.style.mask,
        filter=node.style.filter,
    )

    segments: list[str] = []
    for idx, ch in enumerate(text):
        key = ch.upper()
        is_lower = ch.islower()
        glyph = _GLYPHS.get(key)
        if glyph is None:
            # Unknown symbol fallback: clean small box
            glyph = (((1.5, 3), (8.5, 3), (8.5, 13), (1.5, 13), (1.5, 3)),)
        gx_off = origin_x + idx * advance
        l_scale = 0.78 if is_lower else 1.0
        l_y_shift = (14.0 * (1.0 - l_scale)) * scale_y
        for poly in glyph:
            if not poly:
                continue
            pts = [
                (
                    gx_off + px * scale_x * l_scale,
                    origin_y + l_y_shift + py * scale_y * l_scale,
                )
                for px, py in poly
            ]
            head = f"M {fmt_num(pts[0][0], precision)} {fmt_num(pts[0][1], precision)}"
            if len(pts) == 1:
                segments.append(f"{head} L {fmt_num(pts[0][0] + 0.01, precision)} {fmt_num(pts[0][1], precision)}")
            else:
                tail = " ".join(f"L {fmt_num(x, precision)} {fmt_num(y, precision)}" for x, y in pts[1:])
                segments.append(f"{head} {tail}")

    group = GroupNode(
        id=node.id,
        name=node.name or f"outlined_text:{text[:24]}",
        tags=list(dict.fromkeys([*node.tags, "outlined-text"])),
        transform=node.transform,
        visible=node.visible,
    )
    if segments:
        group.children.append(
            PathNode(
                id=f"{node.id}_glyphs",
                name=f"{node.id} glyphs",
                d=" ".join(segments),
                style=path_style,
            )
        )
    return group


def convert_scene_text_to_paths(scene: Scene, *, precision: int = 3) -> tuple[Scene, int]:
    """Return a cloned Scene with all TextNode elements converted into pure vector glyph paths."""
    cloned = Scene.from_dict(scene.to_dict())
    converted_count = 0

    def _rewrite(children: list[VectorNode]) -> list[VectorNode]:
        nonlocal converted_count
        out: list[VectorNode] = []
        for child in children:
            if isinstance(child, TextNode):
                out.append(text_node_to_outline_group(child, precision=precision))
                converted_count += 1
            elif isinstance(child, GroupNode):
                child.children = _rewrite(child.children)
                out.append(child)
            else:
                out.append(child)
        return out

    for layer in cloned.layers:
        layer.children = _rewrite(layer.children)
    return cloned, converted_count
