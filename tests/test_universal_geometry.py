"""Comprehensive tests for the universal geometric engine and extreme edge cases."""

import math

import pytest

from vectorai.geometry.path_ir import analyze_path, parse_svg_path
from vectorai.inspect.diagnostics import inspect_scene
from vectorai.model.geometry import Point2D
from vectorai.model.nodes import GroupNode, PathNode, PolygonNode
from vectorai.model.scene import Scene
from vectorai.recipe.runner import run_recipe


def test_bezier_spline_and_path_ir_handle_editing():
    recipe = {
        "schema_version": 1,
        "canvas": {"width": 400, "height": 400},
        "ops": [
            {
                "op": "bezier",
                "id": "q1",
                "degree": "quadratic",
                "points": [[20, 200], [100, 40], [180, 200]],
                "fill": "none",
                "stroke": "#38bdf8",
                "stroke_width": 4,
            },
            {
                "op": "bezier",
                "id": "c1",
                "degree": "cubic",
                "points": [[20, 300], [80, 200], [140, 360], [200, 280], [260, 200], [320, 360], [380, 280]],
                "fill": "none",
                "stroke": "#22c55e",
                "stroke_width": 4,
            },
            # Exact de Casteljau subdivision preserves curve length and geometry
            {"op": "path_edit", "target": "c1", "action": "insert_anchor", "segment": 0, "t": 0.5},
            # Move middle anchor and enforce C1 tangential continuity
            {"op": "path_edit", "target": "c1", "action": "move_anchor", "anchor": 2, "to": [210, 260]},
            {"op": "path_edit", "target": "c1", "action": "set_handle", "segment": 2, "handle": "out", "to": [270, 220]},
            {"op": "path_edit", "target": "c1", "action": "enforce_tangency", "anchor": 2, "mode": "symmetric"},
            {
                "op": "spline",
                "id": "sp1",
                "mode": "catmull_rom",
                "points": [[40, 120], [120, 60], [220, 150], [320, 90]],
                "fill": "none",
                "stroke": "#facc15",
                "stroke_width": 3,
            },
        ],
    }
    res = run_recipe(recipe)
    assert res.warnings == []

    c1 = res.scene.find_node("c1")
    assert isinstance(c1, PathNode)
    ep = parse_svg_path(c1.d)
    assert len(ep.subpaths[0].segments) == 3

    # Verify enforced tangential continuity at anchor 2 (angle break <= 1 deg)
    t_in = ep.subpaths[0].segments[1].tangent_at(1.0)
    t_out = ep.subpaths[0].segments[2].tangent_at(0.0)
    dot = t_in.x * t_out.x + t_in.y * t_out.y
    assert dot == pytest.approx(1.0, abs=1e-2)


def test_fillet_chamfer_simplify_smooth_extrude_and_clamping():
    recipe = {
        "schema_version": 1,
        "canvas": {"width": 500, "height": 500},
        "ops": [
            # Extreme radius (999) must clamp safely without NaN or inversion
            {
                "op": "fillet",
                "id": "clamped_fillet",
                "points": [[20, 20], [120, 20], [120, 120], [20, 120]],
                "radius": 999.0,
                "fill": "#38bdf8",
            },
            {
                "op": "chamfer",
                "id": "beveled",
                "points": [[160, 20], [260, 20], [260, 120], [160, 120]],
                "distance": 18.0,
                "fill": "#818cf8",
            },
            {
                "op": "simplify",
                "id": "simp",
                "points": [[0, 0], [25, 0.2], [50, -0.1], [75, 0.1], [100, 0], [100, 100]],
                "closed": False,
                "tolerance": 1.0,
                "fill": "none",
                "stroke": "#ffffff",
            },
            {
                "op": "smooth",
                "id": "chaikin",
                "points": [[300, 20], [400, 20], [400, 120], [300, 120]],
                "iterations": 2,
                "fill": "#22c55e",
            },
            {
                "op": "extrude",
                "id": "box3d",
                "points": [[60, 260], [160, 260], [160, 360], [60, 360]],
                "vector": [20, -20],
                "side_fill": "#334155",
                "front_fill": "#f43f5e",
            },
            {
                "op": "variable_stroke",
                "id": "ribbon",
                "points": [[220, 340], [300, 260], [380, 340]],
                "widths": [4, 24, 4],
                "cap": "pointed",
                "fill": "#facc15",
            },
        ],
    }
    res = run_recipe(recipe)
    assert res.warnings == []
    assert "A " in res.scene.find_node("clamped_fillet").d
    # Simplify collapsed the 4 collinear points on y~0 into 2 endpoints + corner
    simp_ep = parse_svg_path(res.scene.find_node("simp").d)
    assert len(simp_ep.subpaths[0].segments) == 2
    box3d = res.scene.find_node("box3d")
    assert isinstance(box3d, GroupNode)
    assert len(box3d.children) == 5  # 4 side faces + 1 front cap


def test_symmetry_repeat_along_path_deform_morph_organic_compound():
    recipe = {
        "schema_version": 1,
        "canvas": {"width": 512, "height": 512},
        "ops": [
            # Custom diagonal symmetry + dihedral symmetry
            {"op": "rect", "id": "mark", "x": 100, "y": 40, "width": 24, "height": 12, "fill": "#38bdf8"},
            {"op": "symmetry", "target": "mark", "mode": "custom", "line": [[0, 0], [512, 512]], "id": "mark_diag"},
            {"op": "symmetry", "target": "mark", "mode": "dihedral", "count": 4, "center": [256, 256], "id_prefix": "dih_"},

            # Repeat along curved trajectory
            {
                "op": "bezier",
                "id": "traj",
                "degree": "cubic",
                "points": [[40, 420], [160, 320], [340, 480], [470, 380]],
                "fill": "none",
                "stroke": "#64748b",
            },
            {"op": "rect", "id": "bead", "x": 0, "y": 0, "width": 12, "height": 6, "fill": "#facc15"},
            {"op": "repeat_along_path", "target": "bead", "path": "traj", "count": 5, "align_tangent": True, "id_prefix": "b_"},

            # Lattice FFD deformation + parametric wave deformation
            {"op": "rect", "id": "grid_box", "x": 200, "y": 200, "width": 100, "height": 100, "fill": "#818cf8"},
            {
                "op": "deform",
                "target": "grid_box",
                "mode": "lattice",
                "rows": 3,
                "cols": 3,
                "offsets": {"0,2": [30, -20], "2,0": [-15, 25]},
                "id": "warped_box",
                "keep_source": True,
            },
            {"op": "deform", "target": "grid_box", "mode": "wave", "amplitude": 10, "frequency": 2, "id": "waved_box"},

            # Shape morphing (square -> circle)
            {"op": "rect", "id": "sq", "x": 50, "y": 200, "width": 80, "height": 80, "fill": "#22c55e"},
            {"op": "circle", "id": "ci", "cx": 90, "cy": 240, "r": 40, "fill": "#22c55e"},
            {"op": "morph", "source_a": "sq", "source_b": "ci", "steps": 2, "samples": 32, "id_prefix": "m_"},

            # Organic procedural shapes (seeded deterministic)
            {"op": "organic_shape", "kind": "blob", "id": "org_blob", "cx": 400, "cy": 120, "r": 45, "seed": 7, "fill": "#10b981"},
            {"op": "organic_shape", "kind": "wave", "id": "org_wave", "x0": 40, "y0": 480, "x1": 460, "y1": 480, "seed": 7, "fill": "none", "stroke": "#38bdf8"},
            {"op": "organic_shape", "kind": "branch", "id": "org_tree", "x": 420, "y": 320, "length": 40, "depth": 3, "seed": 7, "fill": "none", "stroke": "#a8a29e"},

            # Compound path region
            {"op": "circle", "id": "outer_c", "cx": 120, "cy": 120, "r": 40, "fill": "#f43f5e"},
            {"op": "circle", "id": "inner_c", "cx": 120, "cy": 120, "r": 18, "fill": "#000000"},
            {"op": "compound_path", "id": "ring_region", "targets": ["outer_c", "inner_c"], "fill_rule": "evenodd"},
        ],
    }
    res1 = run_recipe(recipe)
    res2 = run_recipe(recipe)
    assert res1.warnings == []
    # Full determinism across procedural organic shapes, lattice warps, morphs, and arrays
    assert res1.scene.content_hash() == res2.scene.content_hash()
    assert res1.scene.find_node("mark_diag") is not None
    assert res1.scene.find_node("dih_m3") is not None
    assert res1.scene.find_node("b_4") is not None
    assert res1.scene.find_node("m_1") is not None and res1.scene.find_node("m_2") is not None
    assert res1.scene.find_node("ring_region").style.fill_rule == "evenodd"


def test_topological_and_defective_geometry_detection():
    # Self-intersecting bowtie polygon, zero-area polygon, nearly-closed gap, degenerate zero-length segment
    scene = Scene(width=200, height=200)
    scene.add_node(
        PolygonNode(
            id="bowtie",
            points=[Point2D(20, 20), Point2D(120, 120), Point2D(120, 20), Point2D(20, 120)],
        )
    )
    scene.add_node(
        PolygonNode(
            id="collinear",
            points=[Point2D(10, 10), Point2D(50, 10), Point2D(90, 10)],
        )
    )
    scene.add_node(
        PathNode(
            id="nearly_closed_and_degen",
            d="M 10 10 L 10 10 L 60 10 L 60 60 L 10.5 10",
        )
    )
    report = inspect_scene(scene)
    codes = {i["code"] for i in report["issues"]}
    assert "self_intersection" in codes
    assert "zero_area_geometry" in codes
    assert "degenerate_segment" in codes
    assert "accidental_discontinuity" in codes

    # Defective disjoint boolean intersection must fail loudly by default
    pytest.importorskip("shapely")
    with pytest.raises(ValueError, match="produced empty geometry"):
        run_recipe(
            {
                "schema_version": 1,
                "ops": [
                    {"op": "rect", "id": "r1", "x": 0, "y": 0, "width": 20, "height": 20},
                    {"op": "rect", "id": "r2", "x": 100, "y": 100, "width": 20, "height": 20},
                    {"op": "boolean", "mode": "intersection", "targets": ["r1", "r2"], "id": "empty"},
                ],
            }
        )


def test_de_casteljau_arc_length_invariance():
    ep = parse_svg_path("M 0 0 C 40 120 120 -40 200 80")
    before_len = ep.total_length()
    ep.insert_anchor(0, 0, t=0.37)
    after_len = ep.total_length()
    assert math.isclose(before_len, after_len, rel_tol=1e-3)
    report = analyze_path(ep)
    assert report["segment_count"] == 2
    assert report["tangent_breaks"] == []
