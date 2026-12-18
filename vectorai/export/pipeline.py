"""High-level professional export pipeline: profiles, targets, size/color variants, and batch exports."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any
from xml.etree import ElementTree as ET

from vectorai.export.animation import (
    evaluate_animation_frame_scene,
    export_animated_svg,
    export_animation_frames,
    export_sprite_sheet,
)
from vectorai.export.compat import (
    audit_export_compatibility,
    probe_external_renderers,
    verify_optimization_equivalence,
)
from vectorai.export.pdf import export_vector_pdf
from vectorai.export.profiles import get_export_profile
from vectorai.export.text_outlines import convert_scene_text_to_paths
from vectorai.model.scene import Scene
from vectorai.preview.views import isolate_scene_target, render_view_png
from vectorai.svg.exporter import SVG_NS, export_svg
from vectorai.svg.optimizer import optimize_svg

INKSCAPE_NS = "http://www.inkscape.org/namespaces/inkscape"


def apply_color_variant(scene: Scene, overrides: dict[str, str]) -> Scene:
    """Return a cloned Scene with palette tokens and/or direct hex colors replaced cleanly."""
    data = scene.to_dict()
    palette = dict(data.get("palette", {}))
    direct_map: dict[str, str] = {}
    for k, v in overrides.items():
        if k.startswith("#"):
            direct_map[k.lower()] = v
        else:
            palette[k.lstrip("$")] = v
    data["palette"] = palette

    if direct_map:
        def _swap(obj: Any) -> Any:
            if isinstance(obj, str):
                return direct_map.get(obj.lower(), obj)
            if isinstance(obj, list):
                return [_swap(x) for x in obj]
            if isinstance(obj, dict):
                return {dk: _swap(dv) for dk, dv in obj.items()}
            return obj

        data = _swap(data)
    return Scene.from_dict(data)


def _add_inkscape_labels(svg_text: str) -> str:
    """Attach standard inkscape:label attributes from data-name for Inkscape/editor friendliness."""
    ET.register_namespace("", SVG_NS)
    ET.register_namespace("inkscape", INKSCAPE_NS)
    root = ET.fromstring(svg_text)
    for el in root.iter():
        dname = el.attrib.get("data-name")
        if dname:
            el.set(f"{{{INKSCAPE_NS}}}label", dname)
        if el.attrib.get("data-layer") == "true":
            el.set(f"{{{INKSCAPE_NS}}}groupmode", "layer")
    ET.indent(root, space="  ")
    return f'<?xml version="1.0" encoding="UTF-8"?>\n{ET.tostring(root, encoding="unicode")}\n'


def export_illustration(
    scene: Scene,
    output_path: str | Path,
    *,
    fmt: str = "auto",
    profile: str | None = None,
    optimize: bool | None = None,
    text_to_paths: bool | None = None,
    precision: int | None = None,
    include_hidden: bool = False,
    compact_svg: bool | None = None,
    target_id: str | None = None,
    auto_crop: bool = True,
    crop_pad: float = 8.0,
    width: int | None = None,
    height: int | None = None,
    scale: float = 1.0,
    view: str = "normal",
    background: str = "transparent",
    color_overrides: dict[str, str] | None = None,
    animation_spec: dict[str, Any] | None = None,
    anim_mode: str | None = None,
    fps: int | None = None,
    frame_count: int | None = None,
    columns: int | None = None,
    padding: int = 0,
    verify_optimization: bool = False,
    probe_external: bool = False,
) -> dict[str, Any]:
    """Execute a full professional export with profile defaults, compatibility audit, and optional verification."""
    prof = get_export_profile(profile) if profile else None
    out = Path(output_path)

    eff_fmt = fmt
    if eff_fmt == "auto":
        ext = out.suffix.lower()
        if ext == ".svg":
            eff_fmt = "svg"
        elif ext == ".png":
            eff_fmt = "png"
        elif ext == ".pdf":
            eff_fmt = "pdf"
        elif ext == ".json":
            eff_fmt = "scene"
        elif prof is not None:
            eff_fmt = prof.default_format
        else:
            eff_fmt = "svg"

    eff_optimize = prof.optimize if (optimize is None and prof is not None) else bool(optimize)
    eff_text_to_paths = prof.text_to_paths if (text_to_paths is None and prof is not None) else bool(text_to_paths)
    eff_precision = precision if precision is not None else (prof.precision if prof is not None else 3)
    eff_pretty = (not compact_svg) if compact_svg is not None else (prof.pretty if prof is not None else True)
    eff_strip_meta = prof.strip_metadata if prof is not None else True
    eff_inkscape = prof.inkscape_labels if prof is not None else False
    eff_anim_mode = anim_mode or (prof.animation_mode if prof is not None and prof.animation_mode != "none" else "css")

    active_scene = scene
    if color_overrides:
        active_scene = apply_color_variant(active_scene, color_overrides)
    if target_id is not None:
        active_scene = isolate_scene_target(active_scene, target_id, auto_crop=auto_crop, crop_pad=crop_pad)

    outlined_count = 0
    if eff_text_to_paths and eff_fmt != "pdf":
        active_scene, outlined_count = convert_scene_text_to_paths(active_scene, precision=eff_precision)

    out.parent.mkdir(parents=True, exist_ok=True)
    extra: dict[str, Any] = {}
    svg_for_audit = export_svg(active_scene, precision=eff_precision, pretty=False, include_hidden=include_hidden)

    if eff_fmt == "svg":
        if animation_spec:
            raw_svg = export_animated_svg(
                active_scene,
                animation_spec,
                mode=eff_anim_mode,
                precision=eff_precision,
                pretty=eff_pretty,
            )
            extra["animated"] = True
            extra["animation_mode"] = eff_anim_mode
        else:
            raw_svg = export_svg(
                active_scene,
                precision=eff_precision,
                pretty=eff_pretty,
                include_hidden=include_hidden,
            )
        if eff_inkscape:
            raw_svg = _add_inkscape_labels(raw_svg)
        final_svg = raw_svg
        if eff_optimize:
            final_svg = optimize_svg(raw_svg, strip_metadata=eff_strip_meta, compact=not eff_pretty)
            if verify_optimization:
                extra["optimization_verification"] = verify_optimization_equivalence(raw_svg, final_svg)
        out.write_text(final_svg, encoding="utf-8")
        svg_for_audit = final_svg
        extra["bytes"] = len(final_svg.encode("utf-8"))
        extra["optimized"] = eff_optimize
        if probe_external:
            extra["external_renderers"] = probe_external_renderers(out)
    elif eff_fmt == "png":
        meta = render_view_png(
            active_scene,
            out,
            view=view,
            width=width,
            height=height,
            scale=scale,
            background=background,
        )
        extra.update(meta)
    elif eff_fmt == "pdf":
        meta = export_vector_pdf(active_scene, out, text_to_paths=eff_text_to_paths)
        outlined_count = meta.get("outlined_text_count", 0)
        extra.update(meta)
    elif eff_fmt == "scene":
        text = json.dumps(active_scene.to_dict(), indent=None if not eff_pretty else 2, ensure_ascii=True)
        out.write_text(text + "\n", encoding="utf-8")
        extra["bytes"] = len(text.encode("utf-8"))
    elif eff_fmt == "frames":
        if not animation_spec:
            raise ValueError("Format 'frames' requires an animation specification (--animation)")
        meta = export_animation_frames(
            active_scene,
            animation_spec,
            out,
            fps=fps,
            frame_count=frame_count,
            width=width,
            height=height,
            scale=scale,
            background=background,
        )
        extra.update(meta)
    elif eff_fmt == "spritesheet":
        if not animation_spec:
            raise ValueError("Format 'spritesheet' requires an animation specification (--animation)")
        dur = max(0.05, float(animation_spec.get("duration", 1.0)))
        eff_fps = int(fps or animation_spec.get("fps", 12))
        count = int(frame_count or max(2, round(dur * eff_fps)))
        frame_items = [
            (f"frame_{i:04d}", evaluate_animation_frame_scene(active_scene, animation_spec, i / max(1, count - 1)))
            for i in range(count)
        ]
        meta = export_sprite_sheet(
            frame_items,
            out,
            columns=columns,
            padding=padding,
            width=width,
            height=height,
            scale=scale,
            background=background,
            fps=eff_fps,
            duration=dur,
        )
        extra.update(meta)
    else:
        raise ValueError(f"Unsupported export format {eff_fmt!r}")

    compat = audit_export_compatibility(active_scene, svg_for_audit, profile=profile, target_format=eff_fmt)
    return {
        "ok": compat["compatible"],
        "schema_version": 1,
        "output": str(out.resolve()),
        "format": eff_fmt,
        "profile": profile,
        "target": target_id,
        "text_to_paths": eff_text_to_paths,
        "outlined_text_count": outlined_count,
        "content_hash": active_scene.content_hash(),
        "compatibility": compat,
        "warnings": [w["message"] for w in compat["warnings"]] + list(extra.pop("warnings", [])),
        "errors": compat["errors"],
        **extra,
    }


def export_variants(
    scene: Scene,
    output_dir: str | Path,
    *,
    base_name: str = "asset",
    fmt: str = "png",
    profile: str | None = None,
    sizes: list[int] | None = None,
    color_variants: dict[str, dict[str, str]] | None = None,
    targets: list[str] | None = None,
    background: str = "transparent",
    optimize: bool | None = None,
    text_to_paths: bool | None = None,
) -> dict[str, Any]:
    """Batch-export combinations of targets, sizes, and color variants into output_dir."""
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    target_list: list[str | None] = list(targets) if targets else [None]
    size_list: list[int | None] = list(sizes) if sizes else [None]
    variant_map: dict[str, dict[str, str] | None] = dict(color_variants) if color_variants else {"default": None}

    ext = "svg" if fmt == "svg" else ("pdf" if fmt == "pdf" else ("json" if fmt == "scene" else "png"))
    artifacts: list[dict[str, Any]] = []
    warnings: list[str] = []
    errors: list[dict[str, Any]] = []

    for tgt in target_list:
        for vname, overrides in variant_map.items():
            for sz in size_list:
                parts = [base_name]
                if tgt:
                    parts.append(tgt)
                if len(variant_map) > 1 or vname != "default":
                    parts.append(vname)
                if sz is not None:
                    parts.append(f"{sz}px")
                dest = out_dir / f"{'_'.join(parts)}.{ext}"
                res = export_illustration(
                    scene,
                    dest,
                    fmt=fmt,
                    profile=profile,
                    optimize=optimize,
                    text_to_paths=text_to_paths,
                    target_id=tgt,
                    width=sz,
                    background=background,
                    color_overrides=overrides,
                )
                artifacts.append(
                    {
                        "output": res["output"],
                        "target": tgt,
                        "variant": vname,
                        "size": sz,
                        "format": res["format"],
                        "ok": res["ok"],
                    }
                )
                warnings.extend(res.get("warnings", []))
                errors.extend(res.get("errors", []))

    return {
        "ok": len(errors) == 0,
        "schema_version": 1,
        "output_dir": str(out_dir.resolve()),
        "count": len(artifacts),
        "artifacts": artifacts,
        "warnings": list(dict.fromkeys(warnings)),
        "errors": errors,
    }
