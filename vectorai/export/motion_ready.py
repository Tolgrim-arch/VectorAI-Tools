"""Motion-ready export profile for HyperFrames, HTML/CSS, GSAP, JS, and WebGL pipelines.

Exports DOM-safe inline SVGs with prefixed IDs, explicit transform-origin and pivot
attributes, independent semantic groups, joint metadata, expression variant
correspondence, morph-compatibility checks, transparent PNG previews, and a
machine-readable motion_manifest.json.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any
from xml.etree import ElementTree as ET

from vectorai.geometry.path_ir import parse_svg_path
from vectorai.model.geometry import fmt_num
from vectorai.model.nodes import GroupNode, LayerNode, PathNode, VectorNode
from vectorai.model.scene import Scene
from vectorai.svg.exporter import export_svg

_ID_ATTR_RE = re.compile(r'\bid="([^"]+)"')
_URL_REF_RE = re.compile(r'url\(#([^)]+)\)')
_HREF_REF_RE = re.compile(r'(\b(?:xlink:)?href=")#([^"]+)"')


def prefix_svg_ids(svg_text: str, id_prefix: str) -> str:
    """Prefix all id attributes and internal #id references to prevent DOM collisions."""
    if not id_prefix:
        return svg_text

    found_ids = set(_ID_ATTR_RE.findall(svg_text))
    if not found_ids:
        return svg_text

    def _pref(raw_id: str) -> str:
        return raw_id if raw_id.startswith(id_prefix) else f"{id_prefix}{raw_id}"

    out = _ID_ATTR_RE.sub(lambda m: f'id="{_pref(m.group(1))}"', svg_text)
    out = _URL_REF_RE.sub(
        lambda m: f"url(#{_pref(m.group(1))})" if m.group(1) in found_ids else m.group(0),
        out,
    )
    out = _HREF_REF_RE.sub(
        lambda m: f'{m.group(1)}#{_pref(m.group(2))}"' if m.group(2) in found_ids else m.group(0),
        out,
    )
    return out


def check_morph_compatibility(path_d_a: str, path_d_b: str) -> dict[str, Any]:
    """Check whether two SVG path strings share identical subpath & segment-type topology for morphing."""
    try:
        ep_a = parse_svg_path(path_d_a)
        ep_b = parse_svg_path(path_d_b)
    except Exception:
        return {"compatible": False, "reason": "parse_error"}

    sig_a = [[type(seg).__name__ for seg in sp.segments] for sp in ep_a.subpaths]
    sig_b = [[type(seg).__name__ for seg in sp.segments] for sp in ep_b.subpaths]
    compatible = sig_a == sig_b and len(sig_a) > 0
    return {
        "compatible": compatible,
        "subpath_counts": [len(sig_a), len(sig_b)],
        "segment_counts": [sum(len(s) for s in sig_a), sum(len(s) for s in sig_b)],
    }


def _node_anchors_and_bounds(node: VectorNode) -> tuple[dict[str, float] | None, dict[str, list[float]] | None]:
    bb = node.world_bbox()
    if bb is None:
        return (None, None)
    w = max(0.0, bb.max_x - bb.min_x)
    h = max(0.0, bb.max_y - bb.min_y)
    cx = (bb.min_x + bb.max_x) * 0.5
    cy = (bb.min_y + bb.max_y) * 0.5
    bounds = {
        "min_x": round(bb.min_x, 3),
        "min_y": round(bb.min_y, 3),
        "width": round(w, 3),
        "height": round(h, 3),
    }
    anchors = {
        "center": [round(cx, 3), round(cy, 3)],
        "top": [round(cx, 3), round(bb.min_y, 3)],
        "bottom": [round(cx, 3), round(bb.max_y, 3)],
        "left": [round(bb.min_x, 3), round(cy, 3)],
        "right": [round(bb.max_x, 3), round(cy, 3)],
    }
    return (bounds, anchors)


def to_dom_inline_svg(scene: Scene, *, id_prefix: str = "", precision: int = 3) -> str:
    """Serialize a Scene as a DOM-ready inline <svg> with prefixed IDs, data-pivot-*, and transform-origin."""
    raw_svg = export_svg(scene, precision=precision, pretty=True)
    # Strip XML declaration for direct HTML DOM embedding
    if raw_svg.startswith("<?xml"):
        raw_svg = raw_svg.split("\n", 1)[1] if "\n" in raw_svg else raw_svg

    # Inject pivot/transform-origin/tag data attributes on matching nodes
    ET.register_namespace("", "http://www.w3.org/2000/svg")
    root = ET.fromstring(raw_svg)
    node_lookup = {n.id: n for n in scene.iter_nodes()}

    for el in root.iter():
        # HyperFrames reserves data-layer (deprecated alias of data-track-index); keep our marker under a private name
        if el.get("data-layer") is not None:
            el.set("data-vai-layer", el.attrib.pop("data-layer"))
        nid = el.get("id")
        if not nid or nid not in node_lookup:
            continue
        node = node_lookup[nid]
        if node.tags:
            el.set("data-tags", " ".join(node.tags))
        depth = node.metadata.get("depth")
        if depth is not None:
            el.set("data-depth", fmt_num(float(depth), 3))
        pv = node.metadata.get("pivot")
        if isinstance(pv, list) and len(pv) == 2:
            px, py = float(pv[0]), float(pv[1])
        else:
            bb = node.world_bbox()
            if bb is not None:
                px, py = (bb.min_x + bb.max_x) * 0.5, (bb.min_y + bb.max_y) * 0.5
            else:
                px, py = None, None
        if px is not None and py is not None:
            el.set("data-pivot-x", fmt_num(px, 2))
            el.set("data-pivot-y", fmt_num(py, 2))
            existing_style = el.get("style", "").strip()
            origin_css = f"transform-box: view-box; transform-origin: {fmt_num(px, 2)}px {fmt_num(py, 2)}px;"
            # CSS transform-origin also re-centres an element's own SVG `transform` attribute in browsers,
            # which would rotate/scale static parts around the wrong point; only add it where no attribute exists.
            if el.get("transform") is None:
                el.set("style", f"{existing_style} {origin_css}".strip() if existing_style else origin_css)

    ET.indent(root, space="  ")
    inline_svg = ET.tostring(root, encoding="unicode") + "\n"
    return prefix_svg_ids(inline_svg, id_prefix)


def _render_transparent_png(svg_text: str, out_png: Path, *, scale: float = 1.0) -> str | None:
    try:
        import resvg_py
    except ImportError:
        return None
    png_bytes = resvg_py.svg_to_bytes(svg_string=svg_text, zoom=max(0.25, float(scale)))
    out_png.write_bytes(png_bytes)
    return str(out_png)


def _collect_parts_and_joints(
    scene: Scene,
    id_prefix: str,
) -> tuple[list[dict[str, Any]], dict[str, dict[str, Any]], list[dict[str, Any]]]:
    animatable_parts: list[dict[str, Any]] = []
    joints: dict[str, dict[str, Any]] = {}
    layers_info: list[dict[str, Any]] = []

    def _pref(nid: str) -> str:
        return f"{id_prefix}{nid}" if id_prefix and not nid.startswith(id_prefix) else nid

    def _walk(node: VectorNode, parent_id: str | None) -> None:
        bounds, anchors = _node_anchors_and_bounds(node)
        pv = node.metadata.get("pivot")
        if not (isinstance(pv, list) and len(pv) == 2) and anchors:
            pv = anchors["center"]
        transform_origin = (
            f"{fmt_num(float(pv[0]), 2)}px {fmt_num(float(pv[1]), 2)}px"
            if isinstance(pv, list) and len(pv) == 2
            else None
        )
        part_entry: dict[str, Any] = {
            "id": node.id,
            "prefixed_id": _pref(node.id),
            "parent_id": parent_id,
            "kind": node.kind,
            "tags": list(node.tags),
            "pivot": pv,
            "transform_origin": transform_origin,
            "anchors": anchors,
            "visual_bounds": bounds,
        }
        animatable_parts.append(part_entry)

        if "limb" in node.tags or "end_point" in node.metadata or isinstance(node.metadata.get("pivot"), list):
            joints[node.id] = {
                "prefixed_id": _pref(node.id),
                "parent_id": parent_id,
                "pivot": pv,
                "end_point": node.metadata.get("end_point"),
                "tags": list(node.tags),
            }

        if isinstance(node, (GroupNode, LayerNode)):
            for child in node.children:
                _walk(child, node.id)

    for layer in scene.layers:
        l_bounds, _ = _node_anchors_and_bounds(layer)
        layers_info.append(
            {
                "id": layer.id,
                "prefixed_id": _pref(layer.id),
                "child_count": len(layer.children),
                "visual_bounds": l_bounds,
            }
        )
        for child in layer.children:
            _walk(child, layer.id)

    return (animatable_parts, joints, layers_info)


def export_motion_ready(
    scene: Scene,
    output_dir: str | Path,
    *,
    id_prefix: str = "",
    variants: dict[str, Scene] | None = None,
    export_groups: bool = True,
    render_png: bool = True,
    png_scale: float = 1.0,
) -> dict[str, Any]:
    """Export a motion-ready asset bundle (inline SVG, groups, variants, PNG preview, and motion_manifest.json)."""
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    inline_svg = to_dom_inline_svg(scene, id_prefix=id_prefix)
    inline_path = out_dir / f"{id_prefix}inline.svg"
    inline_path.write_text(inline_svg, encoding="utf-8")

    preview_png_path: str | None = None
    if render_png:
        preview_png_path = _render_transparent_png(
            inline_svg,
            out_dir / f"{id_prefix}preview.png",
            scale=png_scale,
        )

    animatable_parts, joints, layers_info = _collect_parts_and_joints(scene, id_prefix)

    # Individual group exports (without flattening the main scene)
    exported_groups: dict[str, str] = {}
    if export_groups:
        groups_dir = out_dir / "groups"
        groups_dir.mkdir(parents=True, exist_ok=True)
        for node in scene.iter_nodes():
            if isinstance(node, GroupNode):
                sub_scene = Scene(
                    width=scene.width,
                    height=scene.height,
                    view_box=scene.view_box,
                    palette=dict(scene.palette),
                    defs=list(scene.defs),
                    layers=[LayerNode(id="layer_0", children=[node])],
                )
                g_svg = to_dom_inline_svg(sub_scene, id_prefix=id_prefix)
                g_path = groups_dir / f"{node.id}.svg"
                g_path.write_text(g_svg, encoding="utf-8")
                exported_groups[node.id] = str(g_path)

    # Variant correspondence & morph compatibility
    base_nodes = {n.id: n for n in scene.iter_nodes()}
    base_paths = {n.id: n.d for n in scene.iter_nodes() if isinstance(n, PathNode)}
    variants_manifest: dict[str, Any] = {}
    if variants:
        var_dir = out_dir / "variants"
        var_dir.mkdir(parents=True, exist_ok=True)
        for v_name, v_scene in variants.items():
            v_svg = to_dom_inline_svg(v_scene, id_prefix=id_prefix)
            v_path = var_dir / f"{v_name}.svg"
            v_path.write_text(v_svg, encoding="utf-8")

            v_nodes = {n.id: n for n in v_scene.iter_nodes()}
            v_paths = {n.id: n.d for n in v_scene.iter_nodes() if isinstance(n, PathNode)}
            shared_ids = sorted(set(base_nodes) & set(v_nodes))
            added_ids = sorted(set(v_nodes) - set(base_nodes))
            removed_ids = sorted(set(base_nodes) - set(v_nodes))

            morph_map: dict[str, Any] = {}
            for pid in sorted(set(base_paths) & set(v_paths)):
                if base_paths[pid] != v_paths[pid]:
                    morph_map[pid] = check_morph_compatibility(base_paths[pid], v_paths[pid])

            variants_manifest[v_name] = {
                "svg_path": str(v_path),
                "correspondence": {
                    "shared_ids": shared_ids,
                    "added_ids": added_ids,
                    "removed_ids": removed_ids,
                },
                "morph_compatibility": morph_map,
            }

    manifest: dict[str, Any] = {
        "schema_version": 1,
        "profile": "motion-ready",
        "id_prefix": id_prefix,
        "width": scene.width,
        "height": scene.height,
        "view_box": list(scene.view_box),
        "inline_svg_path": str(inline_path),
        "preview_png_path": preview_png_path,
        "layers": layers_info,
        "animatable_parts": animatable_parts,
        "joints": joints,
        "exported_groups": exported_groups,
        "variants": variants_manifest,
    }
    manifest_path = out_dir / "motion_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    manifest["manifest_path"] = str(manifest_path)
    return manifest
