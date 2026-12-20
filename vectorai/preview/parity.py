"""Adaptive Multi-Point & Region-Masked Visual Parity Comparator (Python vs Headless Chrome).

Renders equivalent frames at adaptively selected critical timestamps (shot entry/mid/exit,
keyframes, transitions, particle peaks, walk-cycle foot contacts, expression changes) and
computes BOTH:
- Global pixel MAE
- Foreground / Region-of-Interest (ROI) MAE (prevents large static backgrounds from masking small errors)
- Foreground Silhouette IoU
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


def select_adaptive_timestamps(storyboard: Storyboard, *, max_samples: int = 16, min_gap: float = 0.08) -> list[dict[str, Any]]:
    """Select critical timestamps across shots: entry/mid/exit, transitions, particles, walk contacts, visemes."""
    candidates: list[tuple[float, str]] = []
    for idx, win in enumerate(storyboard.shot_windows()):
        sh = storyboard.shots[idx]
        t0, d = win["start_t"], win["duration"]
        candidates.append((t0 + d * 0.12, f"{sh.id}:entry"))
        candidates.append((t0 + d * 0.50, f"{sh.id}:mid"))
        candidates.append((t0 + d * 0.88, f"{sh.id}:exit"))
        if sh.transition_out is not None:
            candidates.append((win["end_t"], f"{sh.id}:transition_{sh.transition_out.kind}"))
        for em in sh.timeline.particle_emitters:
            candidates.append((t0 + em.start_t + em.duration * 0.35, f"{sh.id}:particle_{em.kind}"))
        for mt in sh.timeline.morph_tracks:
            candidates.append((t0 + mt.start_t + mt.duration * 0.5, f"{sh.id}:morph_mid"))
        for bh in sh.timeline.behaviors:
            kind = str(bh.get("kind", ""))
            if kind == "walk_cycle":
                cps = max(0.2, float(bh.get("cycles_per_sec", 1.4)))
                for phase in (0.0, 0.25, 0.5, 0.75):
                    pt = phase / cps
                    if pt < d:
                        candidates.append((t0 + pt, f"{sh.id}:walk_phase_{phase:.2f}"))
            elif kind == "viseme_script":
                for item in bh.get("script", [])[:4]:
                    vt = float(item.get("t", 0.0))
                    if vt < d:
                        candidates.append((t0 + vt + 0.02, f"{sh.id}:viseme_{item.get('viseme')}"))

    # Sort and deduplicate within min_gap, respecting total_duration
    total = storyboard.total_duration
    candidates.sort(key=lambda x: x[0])
    picked: list[dict[str, Any]] = []
    for t, reason in candidates:
        ct = max(0.0, min(total, round(t, 4)))
        if not picked or abs(ct - picked[-1]["t"]) >= min_gap:
            picked.append({"t": ct, "reason": reason})

    if len(picked) <= max_samples:
        return picked
    # Uniformly thin while keeping first, last, and transitions
    step = (len(picked) - 1) / max(1, max_samples - 1)
    return [picked[round(i * step)] for i in range(max_samples)]


def _compute_roi_metrics(py_img: Any, hf_img: Any, bg_rgb: tuple[int, int, int]) -> dict[str, float]:
    """Compute global MAE, foreground-only ROI MAE, and foreground silhouette IoU."""
    from PIL import ImageChops

    w, h = py_img.size
    diff = ImageChops.difference(py_img, hf_img).convert("L")
    hist = diff.histogram()
    total_px = max(1, w * h)
    global_mae = sum(val * count for val, count in enumerate(hist)) / (total_px * 255.0)
    diff_ratio = sum(count for val, count in enumerate(hist) if val > 16) / total_px

    # Build foreground masks (pixels differing from canvas background by > 14 in any channel)
    bg_img = py_img.copy()
    bg_img.paste(bg_rgb, (0, 0, w, h))
    py_fg = ImageChops.difference(py_img, bg_img).convert("L").point(lambda v: 255 if v > 14 else 0)
    hf_fg = ImageChops.difference(hf_img, bg_img).convert("L").point(lambda v: 255 if v > 14 else 0)

    union_fg = ImageChops.lighter(py_fg, hf_fg)
    inter_fg = ImageChops.darker(py_fg, hf_fg)

    union_count = union_fg.histogram()[255]
    inter_count = inter_fg.histogram()[255]
    silhouette_iou = (inter_count / union_count) if union_count > 0 else 1.0

    # ROI MAE: average pixel error strictly inside the foreground union mask
    if union_count > 0:
        masked_diff = ImageChops.darker(diff, union_fg)
        m_hist = masked_diff.histogram()
        roi_mae = sum(val * count for val, count in enumerate(m_hist)) / (union_count * 255.0)
    else:
        roi_mae = global_mae

    return {
        "mae": round(global_mae, 4),
        "roi_mae": round(roi_mae, 4),
        "silhouette_iou": round(silhouette_iou, 4),
        "diff_pixel_ratio": round(diff_ratio, 4),
        "foreground_coverage": round(union_count / total_px, 4),
    }


def compare_python_vs_hyperframes(
    storyboard: Storyboard,
    html_path: str | Path,
    timestamps: list[float] | None,
    output_dir: str | Path,
    *,
    tolerance_mae: float = 0.08,
    roi_tolerance_mae: float = 0.14,
    min_silhouette_iou: float = 0.80,
    max_adaptive_samples: int = 12,
) -> dict[str, Any]:
    """Capture and compare real Python vs headless Chrome HyperFrames renders with global + ROI metrics."""
    import resvg_py
    from PIL import Image, ImageChops

    from vectorai.color.spaces import parse_hex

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

    if timestamps is None:
        sample_specs = select_adaptive_timestamps(storyboard, max_samples=max_adaptive_samples)
    else:
        sample_specs = [{"t": float(t), "reason": "explicit"} for t in timestamps]

    comparisons: list[dict[str, Any]] = []
    for idx, spec in enumerate(sample_specs):
        t = float(spec["t"])
        ev = evaluate_storyboard_scene(storyboard, t)
        bg_hex = ev.background if (ev.background and ev.background.startswith("#")) else "#0f172a"
        try:
            r, g, b = parse_hex(bg_hex)
            bg_rgb = (round(r * 255), round(g * 255), round(b * 255))
        except Exception:
            bg_rgb = (15, 23, 42)

        svg_str = export_svg(ev, precision=2, pretty=False)
        py_bytes = resvg_py.svg_to_bytes(svg_string=svg_str, zoom=1.0)
        py_img = Image.open(io.BytesIO(py_bytes)).convert("RGB").resize((w, h))
        py_png = out_dir / f"py_t{idx}_{t:.2f}s.png"
        py_img.save(py_png)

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
                    "reason": spec["reason"],
                    "ok": False,
                    "error": proc.stderr.strip()[:240] or "chrome_screenshot_failed",
                }
            )
            continue

        hf_img = Image.open(hf_png).convert("RGB").resize((w, h))
        metrics = _compute_roi_metrics(py_img, hf_img, bg_rgb)
        diff = ImageChops.difference(py_img, hf_img)

        strip = Image.new("RGB", (w * 3, h))
        strip.paste(py_img, (0, 0))
        strip.paste(hf_img, (w, 0))
        strip.paste(diff.point(lambda p: min(255, p * 3)), (w * 2, 0))
        strip_png = out_dir / f"parity_t{idx}_{t:.2f}s.png"
        strip.save(strip_png)

        passed = (
            metrics["mae"] <= tolerance_mae
            and metrics["roi_mae"] <= roi_tolerance_mae
            and metrics["silhouette_iou"] >= min_silhouette_iou
        )
        comparisons.append(
            {
                "t": round(t, 4),
                "reason": spec["reason"],
                "ok": passed,
                **metrics,
                "strip_png": str(strip_png),
            }
        )

    all_ok = bool(comparisons) and all(c.get("ok", False) for c in comparisons)
    return {
        "ok": all_ok,
        "browser": chrome,
        "sample_count": len(comparisons),
        "tolerances": {"mae": tolerance_mae, "roi_mae": roi_tolerance_mae, "min_silhouette_iou": min_silhouette_iou},
        "parity_matrix": HYPERFRAMES_PARITY_MATRIX,
        "comparisons": comparisons,
    }
