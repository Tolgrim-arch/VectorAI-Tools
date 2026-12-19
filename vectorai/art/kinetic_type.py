"""Kinetic Typography & Masked Reveal Engine for VectorAI-Tools & HyperFrames.

Splits text strings into individually riggable character or word TextNodes with
deterministic proportional glyph advance layout, per-glyph pivots, optional
baseline clip-mask (for clean agency-style slide-up reveals), and optional
rounded highlight pills behind text.
"""

from __future__ import annotations

import math
from typing import Any

from vectorai.model.nodes import GroupNode, RectNode, TextNode
from vectorai.model.style import ClipPathDef, Style

# Deterministic proportional character advance ratios (relative to font_size)
# calibrated for modern geometric sans-serif fonts (Inter / Plus Jakarta / Arial / DejaVu Sans).
_CHAR_ADVANCE: dict[str, float] = {
    " ": 0.30,
    "!": 0.30,
    ".": 0.28,
    ",": 0.28,
    ":": 0.28,
    ";": 0.28,
    "'": 0.24,
    '"': 0.38,
    "|": 0.26,
    "i": 0.26,
    "l": 0.26,
    "I": 0.30,
    "j": 0.28,
    "t": 0.38,
    "f": 0.36,
    "r": 0.38,
    "1": 0.50,
    "-": 0.38,
    "/": 0.40,
    "(": 0.34,
    ")": 0.34,
    "[": 0.34,
    "]": 0.34,
    "m": 0.84,
    "w": 0.78,
    "M": 0.86,
    "W": 0.92,
    "@": 0.92,
    "#": 0.68,
    "%": 0.84,
    "&": 0.72,
    "A": 0.68,
    "B": 0.66,
    "C": 0.68,
    "D": 0.70,
    "E": 0.60,
    "F": 0.56,
    "G": 0.72,
    "H": 0.70,
    "J": 0.50,
    "K": 0.66,
    "L": 0.54,
    "N": 0.70,
    "O": 0.74,
    "P": 0.62,
    "Q": 0.74,
    "R": 0.66,
    "S": 0.62,
    "T": 0.60,
    "U": 0.70,
    "V": 0.66,
    "X": 0.64,
    "Y": 0.62,
    "Z": 0.60,
}


def estimate_char_width(ch: str, font_size: float, font_weight: str | int | None = None) -> float:
    """Estimate deterministic horizontal advance width for a single character."""
    base = _CHAR_ADVANCE.get(ch, 0.56 if ch.islower() or ch.isdigit() else 0.64)
    bold_boost = 1.06 if str(font_weight or "").lower() in ("bold", "700", "800", "900") else 1.0
    return float(font_size) * base * bold_boost


def estimate_text_width(
    text: str,
    font_size: float,
    *,
    letter_spacing: float = 0.0,
    font_weight: str | int | None = None,
) -> float:
    """Estimate total deterministic advance width of a string."""
    if not text:
        return 0.0
    total = sum(estimate_char_width(ch, font_size, font_weight) for ch in text)
    if len(text) > 1:
        total += float(letter_spacing) * (len(text) - 1)
    return total


def build_kinetic_text_group(
    group_id: str,
    text: str,
    x: float,
    y: float,
    *,
    mode: str = "chars",  # "chars" | "words"
    font_size: float = 64.0,
    font_family: str = "DejaVu Sans, Inter, sans-serif",
    font_weight: str | int = "900",
    fill: str = "#ffffff",
    stroke: str | None = None,
    stroke_width: float | None = None,
    letter_spacing: float = 0.0,
    align: str = "middle",  # "start" | "middle" | "end"
    masked: bool = False,
    highlight_pill: dict[str, Any] | None = None,
    filter_id: str | None = None,
) -> dict[str, Any]:
    """Build a riggable kinetic typography GroupNode + optional ClipPathDef and glyph ID list.

    Returns:
        {
            "group": GroupNode,
            "item_ids": list[str],
            "clip_def": ClipPathDef | None,
            "pill_id": str | None,
            "bounds": {"x": float, "y": float, "width": float, "height": float},
        }
    """
    m = mode.strip().lower()
    if m not in ("chars", "words"):
        raise ValueError(f"mode must be 'chars' or 'words', got {mode!r}")

    total_w = estimate_text_width(text, font_size, letter_spacing=letter_spacing, font_weight=font_weight)
    if align == "middle":
        start_x = float(x) - total_w * 0.5
    elif align == "end":
        start_x = float(x) - total_w
    else:
        start_x = float(x)

    ascent = font_size * 0.86
    descent = font_size * 0.24
    box_y = float(y) - ascent
    box_h = ascent + descent

    clip_def: ClipPathDef | None = None
    clip_id: str | None = None
    if masked:
        pad_x = max(12.0, font_size * 0.25)
        pad_y = max(6.0, font_size * 0.10)
        clip_id = f"{group_id}_mask_clip"
        clip_def = ClipPathDef(
            id=clip_id,
            children=[
                {
                    "kind": "rect",
                    "id": f"{clip_id}_rect",
                    "x": round(start_x - pad_x, 2),
                    "y": round(box_y - pad_y, 2),
                    "width": round(total_w + pad_x * 2.0, 2),
                    "height": round(box_h + pad_y * 2.0, 2),
                }
            ],
        )

    children: list[Any] = []
    pill_id: str | None = None
    if highlight_pill:
        pill_id = f"{group_id}_pill"
        px_pad = float(highlight_pill.get("pad_x", font_size * 0.35))
        py_pad = float(highlight_pill.get("pad_y", font_size * 0.20))
        rx = float(highlight_pill.get("rx", (box_h + py_pad * 2.0) * 0.45))
        pill_x = start_x - px_pad
        pill_y = box_y - py_pad
        pill_w = total_w + px_pad * 2.0
        pill_h = box_h + py_pad * 2.0
        pill_node = RectNode(
            id=pill_id,
            x=round(pill_x, 2),
            y=round(pill_y, 2),
            width=round(pill_w, 2),
            height=round(pill_h, 2),
            rx=round(rx, 2),
            ry=round(rx, 2),
            style=Style(
                fill=str(highlight_pill.get("fill", "#38bdf8")),
                opacity=float(highlight_pill.get("opacity", 1.0)),
            ),
            metadata={"pivot": [round(pill_x + pill_w * 0.5, 2), round(pill_y + pill_h * 0.5, 2)]},
            tags=["kinetic_pill"],
        )
        children.append(pill_node)

    glyph_nodes: list[TextNode] = []
    item_ids: list[str] = []
    cur_x = start_x

    if m == "chars":
        idx = 0
        for ch in text:
            cw = estimate_char_width(ch, font_size, font_weight)
            if ch != " ":
                nid = f"{group_id}_c{idx}"
                cx = cur_x + cw * 0.5
                cy = float(y) - font_size * 0.34
                glyph_nodes.append(
                    TextNode(
                        id=nid,
                        text=ch,
                        x=round(cx, 2),
                        y=round(float(y), 2),
                        style=Style(
                            fill=fill,
                            stroke=stroke,
                            stroke_width=stroke_width,
                            font_family=font_family,
                            font_size=font_size,
                            font_weight=font_weight,
                            text_anchor="middle",
                            filter=filter_id,
                        ),
                        metadata={"pivot": [round(cx, 2), round(cy, 2)], "glyph_index": idx},
                        tags=["kinetic_glyph"],
                    )
                )
                item_ids.append(nid)
                idx += 1
            cur_x += cw + float(letter_spacing)
    else:
        words = text.split(" ")
        space_w = estimate_char_width(" ", font_size, font_weight) + float(letter_spacing)
        for idx, word in enumerate(words):
            if not word:
                cur_x += space_w
                continue
            ww = estimate_text_width(word, font_size, letter_spacing=letter_spacing, font_weight=font_weight)
            nid = f"{group_id}_w{idx}"
            cx = cur_x + ww * 0.5
            cy = float(y) - font_size * 0.34
            glyph_nodes.append(
                TextNode(
                    id=nid,
                    text=word,
                    x=round(cx, 2),
                    y=round(float(y), 2),
                    style=Style(
                        fill=fill,
                        stroke=stroke,
                        stroke_width=stroke_width,
                        font_family=font_family,
                        font_size=font_size,
                        font_weight=font_weight,
                        text_anchor="middle",
                        letter_spacing=letter_spacing if letter_spacing != 0.0 else None,
                        filter=filter_id,
                    ),
                    metadata={"pivot": [round(cx, 2), round(cy, 2)], "word_index": idx},
                    tags=["kinetic_word"],
                )
            )
            item_ids.append(nid)
            cur_x += ww + space_w

    if masked and clip_id is not None:
        text_container = GroupNode(
            id=f"{group_id}_masked",
            children=glyph_nodes,
            style=Style(clip_path=clip_id),
            metadata={"pivot": [round(start_x + total_w * 0.5, 2), round(float(y) - font_size * 0.34, 2)]},
            tags=["kinetic_mask_group"],
        )
        children.append(text_container)
    else:
        children.extend(glyph_nodes)

    root_group = GroupNode(
        id=group_id,
        children=children,
        metadata={"pivot": [round(start_x + total_w * 0.5, 2), round(float(y) - font_size * 0.34, 2)]},
        tags=["kinetic_text"],
    )
    return {
        "group": root_group,
        "item_ids": item_ids,
        "clip_def": clip_def,
        "pill_id": pill_id,
        "bounds": {
            "x": round(start_x, 2),
            "y": round(box_y, 2),
            "width": round(total_w, 2),
            "height": round(box_h, 2),
        },
    }


def kinetic_pop_tracks(
    item_ids: list[str],
    *,
    start: float = 0.0,
    stagger: float = 0.045,
    duration: float = 0.38,
    drop_y: float = 28.0,
    stiffness: float = 240.0,
    damping: float = 14.0,
) -> list[Any]:
    """Generate spring-pop + opacity + vertical rise tracks for kinetic letters/words."""
    from vectorai.art.motion_engine import Keyframe, Track

    tracks: list[Track] = []
    for idx, tid in enumerate(item_ids):
        t0 = start + idx * stagger
        t1 = t0 + duration
        tracks.append(
            Track(
                target=tid,
                prop="opacity",
                keyframes=[Keyframe(t=0.0, value=0.0, easing="hold"), Keyframe(t=t0, value=0.0, easing="linear"), Keyframe(t=t0 + min(0.12, duration * 0.4), value=1.0, easing="ease_out")],
            )
        )
        tracks.append(
            Track(
                target=tid,
                prop="scale_x",
                keyframes=[Keyframe(t=t0, value=0.25, easing="linear"), Keyframe(t=t1, value=1.0, easing="spring", stiffness=stiffness, damping=damping)],
            )
        )
        tracks.append(
            Track(
                target=tid,
                prop="scale_y",
                keyframes=[Keyframe(t=t0, value=0.25, easing="linear"), Keyframe(t=t1, value=1.0, easing="spring", stiffness=stiffness, damping=damping)],
            )
        )
        if abs(drop_y) > 1e-4:
            tracks.append(
                Track(
                    target=tid,
                    prop="ty",
                    keyframes=[Keyframe(t=t0, value=drop_y, easing="linear"), Keyframe(t=t1, value=0.0, easing="spring", stiffness=stiffness, damping=damping)],
                )
            )
    return tracks


def kinetic_mask_reveal_tracks(
    item_ids: list[str],
    *,
    start: float = 0.0,
    stagger: float = 0.05,
    duration: float = 0.42,
    slide_y: float = 84.0,
    easing: str = "anticipation_overshoot",
) -> list[Any]:
    """Generate clean agency-style masked slide-up reveal tracks."""
    from vectorai.art.motion_engine import Keyframe, Track

    tracks: list[Track] = []
    for idx, tid in enumerate(item_ids):
        t0 = start + idx * stagger
        t1 = t0 + duration
        tracks.append(
            Track(
                target=tid,
                prop="ty",
                keyframes=[Keyframe(t=0.0, value=slide_y, easing="hold"), Keyframe(t=t0, value=slide_y, easing="linear"), Keyframe(t=t1, value=0.0, easing=easing)],
            )
        )
        tracks.append(
            Track(
                target=tid,
                prop="opacity",
                keyframes=[Keyframe(t=0.0, value=0.0, easing="hold"), Keyframe(t=t0, value=1.0, easing="hold")],
            )
        )
    return tracks


def kinetic_wave_tracks(
    item_ids: list[str],
    *,
    start: float = 0.0,
    duration: float = 2.0,
    amplitude_y: float = 10.0,
    cycles: float = 2.0,
    phase_step: float = 0.45,
    samples: int = 16,
) -> list[Any]:
    """Generate smooth travelling wave bounce tracks across kinetic letters/words."""
    from vectorai.art.motion_engine import Keyframe, Track

    tracks: list[Track] = []
    steps = max(4, int(samples))
    for idx, tid in enumerate(item_ids):
        kfs: list[Keyframe] = []
        for s in range(steps + 1):
            u = s / steps
            t = start + u * duration
            val = math.sin(u * math.tau * cycles - idx * phase_step) * amplitude_y
            kfs.append(Keyframe(t=round(t, 4), value=round(val, 3), easing="linear"))
        tracks.append(Track(target=tid, prop="ty", keyframes=kfs))
    return tracks


def kinetic_typewriter_tracks(
    item_ids: list[str],
    *,
    start: float = 0.0,
    char_step: float = 0.055,
) -> list[Any]:
    """Generate crisp typewriter reveal tracks (instant pop-in per character)."""
    from vectorai.art.motion_engine import Keyframe, Track

    tracks: list[Track] = []
    for idx, tid in enumerate(item_ids):
        t0 = start + idx * char_step
        tracks.append(
            Track(
                target=tid,
                prop="opacity",
                keyframes=[Keyframe(t=0.0, value=0.0, easing="hold"), Keyframe(t=round(t0, 4), value=1.0, easing="hold")],
            )
        )
    return tracks
