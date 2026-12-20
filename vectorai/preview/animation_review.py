"""Animation frame reviewer: contact sheet generator and automated frame-by-frame diagnostics."""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

from PIL import Image, ImageChops, ImageDraw


def extract_gif_frames(gif_path: str | Path) -> list[Image.Image]:
    """Extract all frames from an animated GIF as RGBA PIL Images."""
    path = Path(gif_path)
    if not path.exists():
        raise FileNotFoundError(f"GIF not found: {path}")
    frames: list[Image.Image] = []
    with Image.open(path) as img:
        n = getattr(img, "n_frames", 1)
        for i in range(n):
            img.seek(i)
            frames.append(img.convert("RGBA").copy())
    return frames


def build_animation_contact_sheet(
    frames: list[Image.Image],
    output_png: str | Path,
    *,
    columns: int = 4,
    max_frames: int = 16,
    pad: int = 10,
) -> Path:
    """Render a labeled contact sheet of sampled animation frames for visual agent inspection."""
    if not frames:
        raise ValueError("frames must not be empty")
    n = len(frames)
    if n <= max_frames:
        indices = list(range(n))
    else:
        indices = [round(i * (n - 1) / (max_frames - 1)) for i in range(max_frames)]

    fw, fh = frames[0].size
    cols = max(1, min(columns, len(indices)))
    rows = math.ceil(len(indices) / cols)
    label_h = 20
    sheet_w = cols * (fw + pad) + pad
    sheet_h = rows * (fh + label_h + pad) + pad

    sheet = Image.new("RGBA", (sheet_w, sheet_h), (241, 245, 249, 255))
    draw = ImageDraw.Draw(sheet)

    for slot, idx in enumerate(indices):
        r, c = divmod(slot, cols)
        x = pad + c * (fw + pad)
        y = pad + r * (fh + label_h + pad)
        draw.rectangle([x - 1, y - 1, x + fw, y + fh + label_h], outline=(148, 163, 184, 255), width=1)
        sheet.paste(frames[idx], (x, y + label_h), frames[idx])
        draw.text((x + 6, y + 4), f"F{idx:02d}/{n - 1:02d}", fill=(15, 23, 42, 255))

    out = Path(output_png)
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out)
    return out


def review_animation_frames(
    source: str | Path | list[Image.Image],
    *,
    contact_sheet_path: str | Path | None = None,
    columns: int = 4,
    max_sheet_frames: int = 16,
) -> dict[str, Any]:
    """Analyze animation frames for frozen segments, sudden jumps, edge clipping, and render a contact sheet."""
    frames = extract_gif_frames(source) if isinstance(source, (str, Path)) else list(source)
    if not frames:
        raise ValueError("No frames to review")

    w, h = frames[0].size
    total_px = max(1, w * h)
    deltas: list[float] = []
    frozen_pairs: list[tuple[int, int]] = []

    for i in range(len(frames) - 1):
        diff = ImageChops.difference(frames[i], frames[i + 1]).convert("L")
        changed = sum(1 for v in diff.getdata() if v > 4)
        ratio = changed / total_px
        deltas.append(round(ratio, 5))
        if ratio == 0.0:
            frozen_pairs.append((i, i + 1))

    non_zero = sorted(d for d in deltas if d > 0.0)
    median_delta = non_zero[len(non_zero) // 2] if non_zero else 0.0
    sudden_jumps = [
        {"from": i, "to": i + 1, "delta": d}
        for i, d in enumerate(deltas)
        if median_delta > 0 and d > max(0.08, median_delta * 3.5)
    ]

    # Edge clipping (heuristic). A uniform border means a solid background: any non-background
    # pixel on the border is content touching the edge. A non-uniform border (gradient or full-bleed
    # illustration) cannot be judged against one colour, so we flag only partial border changes
    # between frames (something crossing the edge); whole-border changes are camera motion.
    def _border(fr: Image.Image) -> list[tuple[int, ...]]:
        px = fr.load()
        pts = [px[x, 0] for x in range(w)] + [px[x, h - 1] for x in range(w)]
        pts += [px[0, y] for y in range(h)] + [px[w - 1, y] for y in range(h)]
        return [p if isinstance(p, tuple) else (p,) for p in pts]

    def _close(a: tuple[int, ...], b: tuple[int, ...], tol: int = 6) -> bool:
        return all(abs(int(x) - int(y)) <= tol for x, y in zip(a[:3], b[:3], strict=False))

    border0 = _border(frames[0])
    bg_sample = border0[0]
    uniform = sum(1 for p in border0 if _close(p, bg_sample)) / len(border0) >= 0.98
    edge_clipping: list[int] = []
    prev = border0
    for idx, fr in enumerate(frames):
        cur = border0 if idx == 0 else _border(fr)
        if uniform:
            if any(not _close(p, bg_sample) for p in cur):
                edge_clipping.append(idx)
        elif idx > 0:
            changed = sum(1 for a, b in zip(prev, cur, strict=False) if not _close(a, b, 10)) / len(cur)
            if 0.004 < changed < 0.6:
                edge_clipping.append(idx)
        prev = cur

    sheet_out: str | None = None
    if contact_sheet_path is not None:
        sheet_out = str(
            build_animation_contact_sheet(
                frames,
                contact_sheet_path,
                columns=columns,
                max_frames=max_sheet_frames,
            )
        )

    return {
        "frame_count": len(frames),
        "size": [w, h],
        "median_delta": round(median_delta, 5),
        "frozen_frame_pairs": frozen_pairs,
        "sudden_jumps": sudden_jumps,
        "edge_clipping_frames": edge_clipping,
        "edge_clipping_mode": "uniform_background" if uniform else "full_bleed_motion",
        "contact_sheet_path": sheet_out,
    }
