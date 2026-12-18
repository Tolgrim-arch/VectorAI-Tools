"""Deterministic SVG-to-PNG rasterization with pluggable local backends."""

from __future__ import annotations

import importlib.util
import shutil
import subprocess


def detect_rasterizer() -> str | None:
    """Return the name of the highest-priority available SVG rasterizer backend."""
    if importlib.util.find_spec("resvg_py") is not None:
        return "resvg_py"
    if importlib.util.find_spec("cairosvg") is not None:
        return "cairosvg"
    if shutil.which("rsvg-convert") is not None:
        return "rsvg_convert"
    return None


def rasterize_svg(
    svg_text: str,
    *,
    width: int | None = None,
    height: int | None = None,
    scale: float = 1.0,
    backend: str | None = None,
) -> tuple[bytes, str]:
    """Rasterize standard SVG markup into PNG bytes.

    Returns (png_bytes, backend_name).
    """
    if scale <= 0:
        raise ValueError(f"scale must be positive, got {scale}")
    chosen = backend or detect_rasterizer()
    if chosen is None:
        raise RuntimeError(
            "No SVG rasterizer backend found. Install the preview extra with: "
            "pip install 'vectorai-tools[preview]'"
        )

    if chosen == "resvg_py":
        import resvg_py

        kwargs: dict[str, object] = {"svg_string": svg_text}
        if width is not None:
            kwargs["width"] = int(width)
        if height is not None:
            kwargs["height"] = int(height)
        if width is None and height is None and scale != 1.0:
            kwargs["zoom"] = float(scale)
        png_bytes = resvg_py.svg_to_bytes(**kwargs)
        return bytes(png_bytes), "resvg_py"

    if chosen == "cairosvg":
        import cairosvg

        kwargs = {"bytestring": svg_text.encode("utf-8"), "scale": float(scale)}
        if width is not None:
            kwargs["output_width"] = int(width)
        if height is not None:
            kwargs["output_height"] = int(height)
        png_bytes = cairosvg.svg2png(**kwargs)
        return bytes(png_bytes), "cairosvg"

    if chosen == "rsvg_convert":
        cmd = ["rsvg-convert", "--format=png"]
        if width is not None:
            cmd.extend(["--width", str(int(width))])
        if height is not None:
            cmd.extend(["--height", str(int(height))])
        if width is None and height is None and scale != 1.0:
            cmd.extend(["--zoom", str(float(scale))])
        proc = subprocess.run(
            cmd,
            input=svg_text.encode("utf-8"),
            capture_output=True,
            check=False,
        )
        if proc.returncode != 0:
            raise RuntimeError(f"rsvg-convert failed: {proc.stderr.decode('utf-8', errors='replace')}")
        return proc.stdout, "rsvg_convert"

    raise ValueError(f"Unknown rasterizer backend: {chosen!r}")
