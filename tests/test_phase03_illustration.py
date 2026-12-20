"""Phase 03 deterministic tests: PathBuilder, axial_profile_d, deform_path_d, clipped shadow planes, and CLI discovery."""

from __future__ import annotations

import json
import subprocess
import sys

import pytest

import vectorai as va


def test_path_builder_curves_sharp_corners_holes_and_transform() -> None:
    pb = (
        va.PathBuilder()
        .move_to((0, 0))
        .line_to((100, 0))
        .cubic_to((120, 40), (120, 80), (100, 100))
        .smooth_cubic_to((40, 120), (0, 100))
        .close()
        .add_hole_polygon([(30, 30), (70, 30), (70, 70), (30, 70)])
    )
    node = pb.to_node("vessel_cut", style=va.Style(fill="#3d6b7d"), fill_rule="evenodd")
    assert node.id == "vessel_cut"
    assert node.style.fill_rule == "evenodd"
    analysis = va.analyze_path(va.parse_svg_path(node.d))
    assert analysis["subpath_count"] == 2
    assert analysis["segment_count"] >= 7

    # Transform preserves subpath structure deterministically
    pb.transform(va.Transform2D.translate(50, 25))
    ep = pb.to_editable_path()
    bbox = ep.bbox()
    assert bbox is not None
    assert bbox.min_x >= 49.0 and bbox.min_y >= 24.0


def test_path_builder_degenerate_errors_are_actionable() -> None:
    with pytest.raises(ValueError, match="move_to"):
        va.PathBuilder().line_to((10, 10))
    with pytest.raises(ValueError, match="at least 3 points"):
        va.PathBuilder().add_hole_polygon([(0, 0), (10, 10)])


def test_axial_profile_d_symmetric_and_asymmetric() -> None:
    d_sym = va.axial_profile_d(
        spine=[(200, 100), (200, 180), (200, 260)],
        widths=[10, 42, 18],
        cap_start="pointed",
        cap_end="pointed",
    )
    ep = va.parse_svg_path(d_sym)
    assert len(ep.subpaths) == 1
    assert ep.subpaths[0].closed is True

    # Asymmetric profile (e.g. hair strand or curved leaf)
    d_asym = va.axial_profile_d(
        spine=[(100, 100), (130, 160), (110, 230)],
        widths=[(8, 16), (14, 38), (4, 10)],
    )
    assert d_asym != d_sym
    assert va.parse_svg_path(d_asym).bbox() is not None


def test_deform_path_d_taper_and_bend_deterministic() -> None:
    base_d = va.rounded_polygon_d([(100, 100), (200, 100), (200, 220), (100, 220)], radius=12)
    tapered_1 = va.deform_path_d(base_d, "taper", strength=0.35, axis="y")
    tapered_2 = va.deform_path_d(base_d, "taper", strength=0.35, axis="y")
    assert tapered_1 == tapered_2
    assert tapered_1 != base_d


def test_add_clipped_shadow_plane_and_geometry_validation() -> None:
    scene = va.Scene(width=400, height=400, background="#f6f1e7")
    scene.add_layer("main")
    body_d = va.axial_profile_d([(200, 100), (200, 200), (200, 300)], [24, 90, 40])
    scene.add_node(va.PathNode(id="ceramic", d=body_d, style=va.Style(fill="#3d6b7d")), layer_id="main")
    plane_d = va.PathBuilder().move_to((200, 90)).line_to((320, 90)).line_to((320, 320)).line_to((180, 320)).close().to_d()
    grp = va.add_clipped_shadow_plane(scene, "ceramic", plane_d, fill="#244452", layer_id="main")
    assert grp.style.clip_path == "url(#clip_ceramic)"
    assert va.audit_lineless_coherence(scene)["ok"] is True
    issues = va.validate_scene_geometry(scene)
    assert isinstance(issues, list)


def test_cli_api_discovers_illustration_category() -> None:
    proc = subprocess.run(
        [sys.executable, "-m", "vectorai", "api", "--category", "illustration", "--json", "--compact"],
        capture_output=True,
        text=True,
        check=True,
    )
    payload = json.loads(proc.stdout)
    assert payload["ok"] is True
    symbols = {item["symbol"] for item in payload["categories"]["illustration"]}
    assert {"PathBuilder", "axial_profile_d", "deform_path_d", "fillet_polygon_d", "rounded_polygon_d"} <= symbols
