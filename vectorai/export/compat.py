"""Export integrity audit, perceptual optimization verification, and external renderer compatibility probes."""

from __future__ import annotations

import io
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any
from xml.etree import ElementTree as ET

from vectorai.export.profiles import EXPORT_PROFILES
from vectorai.model.nodes import GroupNode, TextNode, UseNode, VectorNode
from vectorai.model.scene import Scene
from vectorai.model.style import (
    FilterDef,
    LinearGradientDef,
    MaskDef,
    PatternDef,
    RadialGradientDef,
)

_REMOTE_URL_RE = re.compile(r"https?://", re.IGNORECASE)
_URL_REF_RE = re.compile(r"url\(#([^)]+)\)")


def _local_tag(tag: str) -> str:
    return tag.split("}", 1)[1] if "}" in tag else tag


def audit_export_compatibility(
    scene: Scene,
    svg_text: str,
    *,
    profile: str | None = None,
    target_format: str = "svg",
) -> dict[str, Any]:
    """Audit an SVG/scene for broken refs, remote URLs, embedded rasters, missing fonts, and renderer caveats."""
    errors: list[dict[str, Any]] = []
    warnings: list[dict[str, Any]] = []
    alternatives: list[str] = []

    try:
        root = ET.fromstring(svg_text)
    except ET.ParseError as exc:
        return {
            "compatible": False,
            "errors": [{"code": "invalid_svg_xml", "message": str(exc)}],
            "warnings": [],
            "compatibility_notes": [],
            "alternatives": ["Fix XML/SVG syntax errors before exporting."],
        }

    # 1. Forbid embedded raster <image> elements & external remote references
    defined_ids: set[str] = set()
    referenced_ids: set[str] = set()
    has_text = False
    has_smil = False
    has_css_anim = False

    for el in root.iter():
        tag = _local_tag(el.tag)
        el_id = el.attrib.get("id")
        if el_id:
            defined_ids.add(el_id)
        if tag == "image":
            errors.append(
                {
                    "code": "embedded_raster_forbidden",
                    "node_id": el_id,
                    "message": "Embedded raster <image> element detected; vector illustrations must remain pure vectors.",
                }
            )
        if tag == "text":
            has_text = True
        if tag in ("animate", "animateTransform", "animateMotion", "set"):
            has_smil = True
        if tag == "style" and el.text and "@keyframes" in el.text:
            has_css_anim = True

        for attr_k, attr_v in el.attrib.items():
            if attr_k.endswith("xmlns") or attr_k.startswith("{http://www.w3.org/2000/xmlns/}"):
                continue
            if _REMOTE_URL_RE.search(attr_v) and "w3.org" not in attr_v and "inkscape.org" not in attr_v:
                errors.append(
                    {
                        "code": "external_remote_resource",
                        "node_id": el_id,
                        "message": f"External remote URL in {attr_k}={attr_v!r} breaks offline portability.",
                    }
                )
            for match in _URL_REF_RE.findall(attr_v):
                referenced_ids.add(match)
            if attr_k in ("href", "{http://www.w3.org/1999/xlink}href") and attr_v.startswith("#"):
                referenced_ids.add(attr_v[1:])

    # 2. Broken internal references
    missing_refs = sorted(referenced_ids - defined_ids)
    for ref in missing_refs:
        errors.append(
            {
                "code": "broken_internal_ref",
                "message": f"Reference '#{ref}' does not exist in SVG definitions or nodes.",
            }
        )

    # 3. Walk scene for feature compatibility warnings
    def _walk(node: VectorNode) -> None:
        if isinstance(node, TextNode) and node.visible:
            pass
        elif isinstance(node, UseNode) and node.href not in scene.all_ids():
            errors.append(
                {
                    "code": "broken_use_ref",
                    "node_id": node.id,
                    "message": f"<use> references missing node #{node.href}.",
                }
            )
        if isinstance(node, GroupNode):
            for c in node.children:
                _walk(c)

    for layer in scene.layers:
        _walk(layer)

    has_filters = any(isinstance(d, FilterDef) for d in scene.defs)
    has_masks = any(isinstance(d, MaskDef) for d in scene.defs)
    has_patterns = any(isinstance(d, PatternDef) for d in scene.defs)
    has_gradients = any(isinstance(d, (LinearGradientDef, RadialGradientDef)) for d in scene.defs)

    if has_text:
        warnings.append(
            {
                "code": "font_dependency",
                "message": "SVG contains live <text> elements that rely on system fonts across renderers.",
            }
        )
        alternatives.append("Pass --text-to-paths to convert text to portable vector outlines.")

    if has_filters:
        warnings.append(
            {
                "code": "partial_filter_support",
                "message": "SVG <filter> effects render differently across browsers, Inkscape, and print/PDF tools.",
            }
        )
        if target_format == "pdf" or profile in ("print", "game"):
            alternatives.append("Replace filters with vector shading/gradients or export high-DPI transparent PNG.")

    if has_smil:
        warnings.append(
            {
                "code": "smil_compatibility",
                "message": "SMIL animations (<animate>/<animateTransform>) are ignored by print tools, game engines, and some editors.",
            }
        )
        alternatives.append("Use --anim-mode css for web browsers, or export PNG frame sequences / sprite sheets for games.")

    if target_format == "pdf":
        if has_gradients or has_masks or has_patterns or has_filters:
            warnings.append(
                {
                    "code": "pdf_partial_feature_fallback",
                    "message": "Native vector PDF supports solid fills/strokes, opacity, curves, and transforms; gradients/masks/patterns/filters are approximated or omitted.",
                }
            )
            alternatives.append("For full SVG filter/gradient fidelity in PDF, convert the exported SVG via Inkscape or CairoSVG.")
        if has_smil or has_css_anim:
            warnings.append(
                {
                    "code": "pdf_static_only",
                    "message": "PDF is static; SVG animations will not play in PDF viewers.",
                }
            )

    notes = list(EXPORT_PROFILES[profile].compatibility_notes) if profile in EXPORT_PROFILES else []
    return {
        "compatible": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
        "compatibility_notes": notes,
        "alternatives": list(dict.fromkeys(alternatives)),
    }


def verify_optimization_equivalence(
    raw_svg: str,
    optimized_svg: str,
    *,
    width: int = 256,
    max_diff_ratio: float = 0.002,
) -> dict[str, Any]:
    """Verify via raster comparison that SVG optimization does not perceptually alter appearance."""
    try:
        from PIL import Image

        from vectorai.preview.rasterizer import rasterize_svg
        from vectorai.preview.views import compute_diff_map_image

        b_raw, backend = rasterize_svg(raw_svg, width=width)
        b_opt, _ = rasterize_svg(optimized_svg, width=width)
        img_raw = Image.open(io.BytesIO(b_raw)).convert("RGBA")
        img_opt = Image.open(io.BytesIO(b_opt)).convert("RGBA")
        _, ratio, changed = compute_diff_map_image(img_raw, img_opt)
        return {
            "verified": ratio <= max_diff_ratio,
            "perceptually_equivalent": ratio <= max_diff_ratio,
            "changed_pixel_ratio": ratio,
            "changed_pixels": changed,
            "threshold": max_diff_ratio,
            "backend": backend,
        }
    except Exception as exc:
        return {
            "verified": None,
            "perceptually_equivalent": None,
            "reason": f"Raster verification unavailable: {exc}",
        }


def probe_external_renderers(svg_path: str | Path) -> dict[str, Any]:
    """Probe external browser (Chrome/Chromium) and Inkscape compatibility when installed locally."""
    src = Path(svg_path).resolve()
    if not src.exists():
        raise FileNotFoundError(f"SVG file not found: {src}")

    results: dict[str, Any] = {}

    # 1. Inkscape probe
    inkscape = shutil.which("inkscape")
    if inkscape:
        with tempfile.TemporaryDirectory() as td:
            out_png = Path(td) / "inkscape_check.png"
            proc = subprocess.run(
                [inkscape, str(src), "--export-type=png", f"--export-filename={out_png}", "--export-width=128"],
                capture_output=True,
                text=True,
                timeout=20,
                check=False,
            )
            results["inkscape"] = {
                "installed": True,
                "ok": proc.returncode == 0 and out_png.exists() and out_png.stat().st_size > 0,
                "returncode": proc.returncode,
            }
    else:
        results["inkscape"] = {"installed": False, "ok": None, "reason": "inkscape not found on PATH"}

    # 2. Headless Chrome / Chromium probe
    chrome = shutil.which("google-chrome") or shutil.which("chromium") or shutil.which("chromium-browser")
    if chrome:
        with tempfile.TemporaryDirectory() as td:
            out_png = Path(td) / "chrome_check.png"
            proc = subprocess.run(
                [
                    chrome,
                    "--headless=new",
                    "--no-sandbox",
                    "--disable-gpu",
                    f"--screenshot={out_png}",
                    "--window-size=256,256",
                    src.as_uri(),
                ],
                capture_output=True,
                text=True,
                timeout=20,
                check=False,
            )
            results["browser_chromium"] = {
                "installed": True,
                "binary": Path(chrome).name,
                "ok": proc.returncode == 0 and out_png.exists() and out_png.stat().st_size > 0,
                "returncode": proc.returncode,
            }
    else:
        results["browser_chromium"] = {"installed": False, "ok": None, "reason": "chrome/chromium not found on PATH"}

    return results


# --------------------------------------------------------------------------- #
# PHASE 09: delivery-bundle portability (HTML/JS/CSS/JSON/SVG folders)
# --------------------------------------------------------------------------- #
_TEXT_SUFFIXES = {".html", ".htm", ".svg", ".css", ".js", ".mjs", ".json", ".md", ".txt"}
_NAMESPACE_PREFIXES = (
    "http://www.w3.org/",
    "https://www.w3.org/",
    "http://www.inkscape.org/namespaces/",
    "http://sodipodi.sourceforge.net/",
    "http://purl.org/dc/",
    "http://creativecommons.org/ns",
    "http://www.w3.org/1999/02/22-rdf-syntax-ns",
)
_TOOL_STATE_DIRS = {".hyperframes", "__pycache__", ".pytest_cache", ".ruff_cache", "node_modules", ".DS_Store"}


def audit_bundle_portability(
    root: str | Path,
    *,
    allow_urls: tuple[str, ...] = (),
    git_tracked_only: bool = False,
) -> dict[str, Any]:
    """Check that a delivery folder works offline on another machine.

    Objective errors: remote resources loaded by HTML/CSS/JS (`src=`, `href=` on
    link/script, `url(...)`, `@import`), web fonts, absolute local paths
    (`/home/…`, `/root/…`, `/Users/…`, `C:\\…`, `file://`), and tool-state folders
    shipped by accident. Plain hyperlinks in Markdown/text are warnings only.
    """
    base = Path(root)
    if not base.exists():
        raise FileNotFoundError(str(base))
    if base.is_file():
        files = [base]
    elif git_tracked_only:
        # only what would actually ship from the repository (ignores local caches covered by .gitignore)
        out = subprocess.run(["git", "ls-files", "-z", "--", "."], cwd=base, capture_output=True, check=True).stdout
        files = sorted(base / p for p in out.decode("utf-8").split("\0") if p and (base / p).is_file())
    else:
        files = sorted(p for p in base.rglob("*") if p.is_file())
    errors: list[dict[str, Any]] = []
    warnings: list[dict[str, Any]] = []
    load_re = re.compile(r"""(?:\bsrc\s*=\s*|<link[^>]*\bhref\s*=\s*|url\(\s*|@import\s+(?:url\()?)["']?(https?:)?//([^"')\s>]+)""", re.I)
    url_re = re.compile(r"""https?://[^\s"'<>()]+""")
    abs_re = re.compile(r"""(?:file://|(?<![\w.])/(?:home|root|Users|tmp)/[\w.\-]+|\b[A-Za-z]:\\\\?(?:Users|Documents)\b)""")
    font_re = re.compile(r"""@font-face|fonts\.googleapis\.com|fonts\.gstatic\.com|use\.typekit\.net""", re.I)

    for f in files:
        rel = f.relative_to(base).as_posix() if base.is_dir() else f.name
        parts = set(Path(rel).parts)
        state = parts & _TOOL_STATE_DIRS
        if state:
            errors.append({"code": "tool_state_in_bundle", "file": rel, "message": f"Tool/cache state ({', '.join(sorted(state))}) should not ship; add it to .gitignore."})
            continue
        if f.suffix.lower() not in _TEXT_SUFFIXES or f.stat().st_size > 8_000_000:
            continue
        text = f.read_text(encoding="utf-8", errors="replace")
        loaded = set()
        if f.suffix.lower() in {".html", ".htm", ".css", ".js", ".mjs", ".svg"}:
            for m in load_re.finditer(text):
                url = ("https:" if m.group(1) is None else m.group(1)) + "//" + m.group(2)
                if url.startswith(_NAMESPACE_PREFIXES) or url.startswith(allow_urls):
                    continue
                loaded.add(url)
                errors.append({"code": "remote_resource", "file": rel, "url": url, "message": f"{rel} loads {url}; bundle it locally for offline use."})
            if font_re.search(text):
                errors.append({"code": "web_font", "file": rel, "message": f"{rel} depends on a web font; outline text or ship the font file."})
        for m in abs_re.finditer(text):
            finding = {"code": "absolute_local_path", "file": rel, "path": m.group(0), "message": f"{rel} contains machine-specific path {m.group(0)!r}; use paths relative to the bundle."}
            # prose (Markdown/text) may legitimately describe a path; only data/code files break portability
            (warnings if f.suffix.lower() in {".md", ".txt"} else errors).append(finding)
            break  # one per file is enough to act on
        for u in url_re.findall(text):
            if u.startswith(_NAMESPACE_PREFIXES) or u.startswith(allow_urls) or any(u.startswith(x) for x in loaded):
                continue
            warnings.append({"code": "url_reference", "file": rel, "url": u, "message": f"{rel} mentions {u} (not loaded; check it is only a link)."})
    return {
        "ok": not errors,
        "root": base.name,
        "files_scanned": len(files),
        "errors": errors,
        "warnings": warnings,
    }
