"""Tests for the animation frame reviewer and contact-sheet generator."""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw

from vectorai.preview.animation_review import (
    build_animation_contact_sheet,
    extract_gif_frames,
    review_animation_frames,
)


def test_animation_reviewer_detects_frozen_and_builds_contact_sheet(tmp_path: Path) -> None:
    frames = []
    for i in range(6):
        img = Image.new("RGBA", (64, 64), (255, 255, 255, 255))
        draw = ImageDraw.Draw(img)
        # Keep frames 2 and 3 identical to test frozen detection
        x = 16 + (2 if i == 3 else i) * 6
        draw.ellipse([x, 20, x + 16, 36], fill=(165, 110, 255, 255))
        frames.append(img)

    gif_path = tmp_path / "sample.gif"
    frames[0].save(gif_path, save_all=True, append_images=frames[1:], duration=80, loop=0)

    extracted = extract_gif_frames(gif_path)
    assert len(extracted) >= 5

    sheet_path = tmp_path / "sheet.png"
    report = review_animation_frames(frames, contact_sheet_path=sheet_path, columns=3)
    assert report["frame_count"] == 6
    assert (2, 3) in report["frozen_frame_pairs"]
    assert sheet_path.exists()
    assert build_animation_contact_sheet(frames, tmp_path / "sheet2.png").exists()
