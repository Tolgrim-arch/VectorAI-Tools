"""Real Headless-Browser vs Python Visual Parity Comparator for HyperFrames HTML.

Renders equivalent frames at representative timestamps using:
1. Python `resvg_py` (`evaluate_storyboard_scene`)
2. Real headless Chromium / Google Chrome (`--headless=new --screenshot`) loading `index.html?t=<t>`

Computes honest pixel-level MAE, differing-pixel ratio, and saves side-by-side
diff images so parity claims are backed by real rendered evidence.
"""

from __future__ import annotations

import io
import shutil
import subprocess
from pathlib import Path
from typing import Any

from vectorai.art.storyboard import (
    HYPERFRAMES_PARITY_MATRIX,
    Storyboard,
    evaluate_storyboard_scene,
)
from vectorai.svg.exporter import export_svg


def _find_chrome() -> str | None:
    for name in ("google-chrome", "chromium", "chromium-browser"):
        p = shutil.which(name)
        if p:
            return p
    return None


def compare_python_vs_hyperframes(
    storyboard: Storyboard,
    html_path: str | Path,
    timestamps: list[float],
    output_dir: str | Path,
    *,
    tolerance_mae: float = 0.08,
) -> dict[str, Any]:
    """Capture and compare real Python vs headless Chrome HyperFrames renders at `timestamps`."""
    import resvg_py
    from PIL import Image, ImageChops

    chrome = _find_chrome()
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    html_abs = Path(html_path).resolve()
    w, h = int(round(storyboard.width)), int(round(storyboard.height))

    if chrome is None:
        return {
            "ok": False,
            "reason": "no_headless_browser_installed",
            "parity_matrix": HYPERFRAMES_PARITY_MATRIX,
            "comparisons": [],
        }

    comparisons: list[dict[str, Any]] = []
    for idx, t in enumerate(timestamps):
        # 1. Python resvg_py render
        ev = evaluate_storyboard_scene(storyboard, t)
        svg_str = export_svg(ev, precision=2, pretty=False)
        py_bytes = resvg_py.svg_to_bytes(svg_string=svg_str, zoom=1.0)
        py_img = Image.open(io.BytesIO(py_bytes)).convert("RGB").resize((w, h))
        py_png = out_dir / f"py_t{idx}_{t:.2f}s.png"
        py_img.save(py_png)

        # 2. Real headless Chrome render of HyperFrames HTML at ?t=<t>
        hf_png = out_dir / f"hf_t{idx}_{t:.2f}s.png"
        url = f"file://{html_abs}?t={t:.4f}"
        cmd = [
            chrome,
            "--headless=new",
            "--disable-gpu",
            "--no-sandbox",
            "--hide-scrollbars",
            f"--window-size={w},{h}",
            f"--screenshot={hf_png}",
            url,
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=20, check=False)
        if proc.returncode != 0 or not hf_png.exists():
            comparisons.append(
                {
                    "t": t,
                    "ok": False,
                    "error": proc.stderr.strip()[:240] or "chrome_screenshot_failed",
                }
            )
            continue

        hf_img = Image.open(hf_png).convert("RGB").resize((w, h))
        diff = ImageChops.difference(py_img, hf_img)
        diff_gray = diff.convert("L")
        hist = diff_gray.histogram()
        total_px = max(1, w * h)
        mae = sum(val * count for val, count in enumerate(hist)) / (total_px * 255.0)
        diff_ratio = sum(count for val, count in enumerate(hist) if val > 16) / total_px

        # Save side-by-side comparison strip (Python | HyperFrames | 3x Diff)
        strip = Image.new("RGB", (w * 3, h))
        strip.paste(py_img, (0, 0))
        strip.paste(hf_img, (w, 0))
        strip.paste(diff.point(lambda p: min(255, p * 3)), (w * 2, 0))
        strip_png = out_dir / f"parity_t{idx}_{t:.2f}s.png"
        strip.save(strip_png)

        comparisons.append(
            {
                "t": round(t, 4),
                "ok": mae <= tolerance_mae,
                "mae": round(mae, 4),
                "diff_pixel_ratio": round(diff_ratio, 4),
                "tolerance_mae": tolerance_mae,
                "strip_png": str(strip_png),
            }
        )

    all_ok = bool(comparisons) and all(c.get("ok", False) for c in comparisons)
    return {
        "ok": all_ok,
        "browser": chrome,
        "tolerance_mae": tolerance_mae,
        "parity_matrix": HYPERFRAMES_PARITY_MATRIX,
        "comparisons": comparisons,
    }
