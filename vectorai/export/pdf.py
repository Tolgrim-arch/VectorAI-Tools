"""Pure-Python native Vector PDF 1.4 exporter for compatible VectorAI-Tools scenes."""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any

from vectorai.color.spaces import parse_hex
from vectorai.export.text_outlines import convert_scene_text_to_paths
from vectorai.geometry.deform import node_to_editable_path
from vectorai.geometry.path_ir import CubicBezier, LineSegment, QuadBezier
from vectorai.model.geometry import Transform2D, fmt_num
from vectorai.model.nodes import GroupNode, TextNode, VectorNode
from vectorai.model.scene import Scene
from vectorai.model.style import (
    FilterDef,
    LinearGradientDef,
    MaskDef,
    PatternDef,
    RadialGradientDef,
    resolve_paint,
)


def _resolve_rgb01(paint: str | None, palette: dict[str, str]) -> tuple[float, float, float] | None:
    if not paint or paint == "none":
        return None
    resolved = resolve_paint(paint, palette)
    if not resolved or resolved == "none" or resolved.startswith("url("):
        return None
    named = {
        "black": "#000000",
        "white": "#ffffff",
        "red": "#ff0000",
        "green": "#008000",
        "blue": "#0000ff",
        "yellow": "#ffff00",
        "cyan": "#00ffff",
        "magenta": "#ff00ff",
        "gray": "#808080",
        "grey": "#808080",
    }
    hx = named.get(resolved.lower(), resolved)
    if not hx.startswith("#"):
        return None
    try:
        r, g, b = parse_hex(hx)
        return (r, g, b)
    except ValueError:
        return None


def _pdf_num(v: float) -> str:
    return fmt_num(v, 4)


def export_vector_pdf(
    scene: Scene,
    output_path: str | Path,
    *,
    text_to_paths: bool = True,
    strict: bool = False,
) -> dict[str, Any]:
    """Export a Scene as a real vector PDF 1.4 file (no embedded rasters).

    Reports any SVG features that cannot be represented faithfully in native PDF 1.4
    (gradients, filters, masks, patterns, un-outlined text).
    """
    active = scene
    outlined_text_count = 0
    if text_to_paths:
        active, outlined_text_count = convert_scene_text_to_paths(scene, precision=4)

    incompatible: list[str] = []
    if any(isinstance(d, (LinearGradientDef, RadialGradientDef)) for d in active.defs):
        incompatible.append("gradients (linearGradient/radialGradient)")
    if any(isinstance(d, FilterDef) for d in active.defs):
        incompatible.append("filters (<filter>)")
    if any(isinstance(d, MaskDef) for d in active.defs):
        incompatible.append("masks (<mask>)")
    if any(isinstance(d, PatternDef) for d in active.defs):
        incompatible.append("patterns (<pattern>)")

    has_live_text = False

    def _scan_text(node: VectorNode) -> None:
        nonlocal has_live_text
        if isinstance(node, TextNode) and node.visible:
            has_live_text = True
        elif isinstance(node, GroupNode):
            for c in node.children:
                _scan_text(c)

    for layer in active.layers:
        _scan_text(layer)
    if has_live_text:
        incompatible.append("live <text> (enable text_to_paths=True)")

    if strict and incompatible:
        raise ValueError(
            "Scene contains features not natively supported by pure vector PDF: "
            + ", ".join(incompatible)
            + ". Convert text to paths, simplify effects, or export SVG/PNG."
        )

    vx, vy, vw, vh = active.view_box
    width_pt = max(1.0, float(vw))
    height_pt = max(1.0, float(vh))

    # Flip Y-axis so SVG (top-left origin, y down) maps cleanly to PDF (bottom-left origin, y up)
    ops: list[str] = [
        "q",
        f"1 0 0 -1 {_pdf_num(-vx)} {_pdf_num(vh + vy)} cm",
    ]
    ext_gstates: dict[str, tuple[float, float]] = {}

    def _get_gs(fill_alpha: float, stroke_alpha: float) -> str | None:
        fa = max(0.0, min(1.0, round(fill_alpha, 3)))
        sa = max(0.0, min(1.0, round(stroke_alpha, 3)))
        if fa >= 0.999 and sa >= 0.999:
            return None
        key = f"GS{len(ext_gstates) + 1}"
        for existing_k, val in ext_gstates.items():
            if val == (fa, sa):
                return existing_k
        ext_gstates[key] = (fa, sa)
        return key

    # Background rect if defined
    if active.background:
        bg_rgb = _resolve_rgb01(active.background, active.palette)
        if bg_rgb is not None:
            ops.append(f"{_pdf_num(bg_rgb[0])} {_pdf_num(bg_rgb[1])} {_pdf_num(bg_rgb[2])} rg")
            ops.append(f"{_pdf_num(vx)} {_pdf_num(vy)} {_pdf_num(vw)} {_pdf_num(vh)} re f")

    linecap_map = {"butt": 0, "round": 1, "square": 2}
    linejoin_map = {"miter": 0, "round": 1, "bevel": 2}
    drawn_paths = 0

    def _emit_node(node: VectorNode, parent_world: Transform2D) -> None:
        nonlocal drawn_paths
        if not node.visible:
            return
        world = parent_world.compose(node.transform)
        if isinstance(node, GroupNode):
            for c in node.children:
                _emit_node(c, world)
            return
        try:
            ep = node_to_editable_path(node)
        except ValueError:
            return

        fill_rgb = _resolve_rgb01(node.style.fill, active.palette)
        stroke_rgb = _resolve_rgb01(node.style.stroke, active.palette)
        if fill_rgb is None and stroke_rgb is None:
            return

        base_op = 1.0 if node.style.opacity is None else float(node.style.opacity)
        fa = base_op * (1.0 if node.style.fill_opacity is None else float(node.style.fill_opacity))
        sa = base_op * (1.0 if node.style.stroke_opacity is None else float(node.style.stroke_opacity))
        gs_name = _get_gs(fa, sa)

        ops.append("q")
        if gs_name:
            ops.append(f"/{gs_name} gs")
        if fill_rgb is not None:
            ops.append(f"{_pdf_num(fill_rgb[0])} {_pdf_num(fill_rgb[1])} {_pdf_num(fill_rgb[2])} rg")
        if stroke_rgb is not None:
            ops.append(f"{_pdf_num(stroke_rgb[0])} {_pdf_num(stroke_rgb[1])} {_pdf_num(stroke_rgb[2])} RG")
            sw = 1.0 if node.style.stroke_width is None else float(node.style.stroke_width)
            ops.append(f"{_pdf_num(max(0.05, sw))} w")
            if node.style.stroke_linecap in linecap_map:
                ops.append(f"{linecap_map[node.style.stroke_linecap]} J")
            if node.style.stroke_linejoin in linejoin_map:
                ops.append(f"{linejoin_map[node.style.stroke_linejoin]} j")

        for sp in ep.subpaths:
            if not sp.segments:
                continue
            start = world.apply(sp.segments[0].p0)
            ops.append(f"{_pdf_num(start.x)} {_pdf_num(start.y)} m")
            for seg in sp.segments:
                if isinstance(seg, LineSegment):
                    p1 = world.apply(seg.p1)
                    ops.append(f"{_pdf_num(p1.x)} {_pdf_num(p1.y)} l")
                elif isinstance(seg, CubicBezier):
                    c1 = world.apply(seg.p1)
                    c2 = world.apply(seg.p2)
                    p3 = world.apply(seg.p3)
                    ops.append(
                        f"{_pdf_num(c1.x)} {_pdf_num(c1.y)} {_pdf_num(c2.x)} {_pdf_num(c2.y)} {_pdf_num(p3.x)} {_pdf_num(p3.y)} c"
                    )
                elif isinstance(seg, QuadBezier):
                    # Exact degree elevation: quadratic (p0, p1, p2) -> cubic
                    q0 = world.apply(seg.p0)
                    q1 = world.apply(seg.p1)
                    q2 = world.apply(seg.p2)
                    c1x = q0.x + (2.0 / 3.0) * (q1.x - q0.x)
                    c1y = q0.y + (2.0 / 3.0) * (q1.y - q0.y)
                    c2x = q2.x + (2.0 / 3.0) * (q1.x - q2.x)
                    c2y = q2.y + (2.0 / 3.0) * (q1.y - q2.y)
                    ops.append(
                        f"{_pdf_num(c1x)} {_pdf_num(c1y)} {_pdf_num(c2x)} {_pdf_num(c2y)} {_pdf_num(q2.x)} {_pdf_num(q2.y)} c"
                    )
            if sp.closed:
                ops.append("h")

        even_odd = (node.style.fill_rule or "nonzero") == "evenodd"
        if fill_rgb is not None and stroke_rgb is not None:
            ops.append("B*" if even_odd else "B")
        elif fill_rgb is not None:
            ops.append("f*" if even_odd else "f")
        else:
            ops.append("S")
        ops.append("Q")
        drawn_paths += 1

    identity = Transform2D.identity()
    for layer in active.layers:
        _emit_node(layer, identity)
    ops.append("Q")

    stream_bytes = ("\n".join(ops) + "\n").encode("ascii")

    # Assemble minimal, spec-compliant PDF 1.4 object table
    objects: list[bytes] = []
    # 1: Catalog, 2: Pages, 3: Page, 4: Content stream, 5..: ExtGStates
    gs_entries: list[str] = []
    gs_objects: list[bytes] = []
    for idx, (gs_key, (fa, sa)) in enumerate(ext_gstates.items(), start=5):
        gs_entries.append(f"/{gs_key} {idx} 0 R")
        gs_objects.append(f"<< /Type /ExtGState /ca {_pdf_num(fa)} /CA {_pdf_num(sa)} >>".encode("ascii"))

    resources = f"<< /ExtGState << {' '.join(gs_entries)} >> >>" if gs_entries else "<< >>"
    objects.append(b"<< /Type /Catalog /Pages 2 0 R >>")
    objects.append(b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>")
    objects.append(
        (
            f"<< /Type /Page /Parent 2 0 R "
            f"/MediaBox [0 0 {_pdf_num(width_pt)} {_pdf_num(height_pt)}] "
            f"/Resources {resources} /Contents 4 0 R >>"
        ).encode("ascii")
    )
    objects.append(
        f"<< /Length {len(stream_bytes)} >>\nstream\n".encode("ascii") + stream_bytes + b"endstream"
    )
    objects.extend(gs_objects)

    buf = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets: list[int] = [0]
    for obj_num, body in enumerate(objects, start=1):
        offsets.append(len(buf))
        buf.extend(f"{obj_num} 0 obj\n".encode("ascii"))
        buf.extend(body)
        buf.extend(b"\nendobj\n")

    xref_pos = len(buf)
    buf.extend(f"xref\n0 {len(objects) + 1}\n".encode("ascii"))
    buf.extend(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        buf.extend(f"{off:010d} 00000 n \n".encode("ascii"))
    buf.extend(
        (
            f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
            f"startxref\n{xref_pos}\n%%EOF\n"
        ).encode("ascii")
    )

    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    pdf_bytes = bytes(buf)
    out.write_bytes(pdf_bytes)

    warnings: list[str] = []
    if incompatible:
        warnings.append(
            "Native PDF 1.4 partial compatibility for: "
            + ", ".join(incompatible)
            + ". For full SVG effects, convert the exported SVG via Inkscape or CairoSVG."
        )

    return {
        "output": str(out.resolve()),
        "format": "pdf",
        "width_pt": width_pt,
        "height_pt": height_pt,
        "drawn_paths": drawn_paths,
        "outlined_text_count": outlined_text_count,
        "incompatible_features": incompatible,
        "warnings": warnings,
        "bytes": len(pdf_bytes),
        "sha256": hashlib.sha256(pdf_bytes).hexdigest(),
    }
