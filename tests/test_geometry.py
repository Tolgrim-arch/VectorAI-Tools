"""Tests for 2D geometry, affine transforms, path builders, and SVG path bounds."""

import math

import pytest

from vectorai.model.geometry import (
    BBox,
    Point2D,
    Transform2D,
    arc_path_d,
    fmt_num,
    parse_path_bounds,
    regular_polygon_points,
    smooth_curve_path_d,
    star_points,
)


def test_fmt_num_deterministic():
    assert fmt_num(-0.0) == "0"
    assert fmt_num(12.0) == "12"
    assert fmt_num(3.14159, 3) == "3.142"
    assert fmt_num(2.500, 3) == "2.5"
    with pytest.raises(ValueError):
        fmt_num(float("nan"))


def test_transform_compose_and_apply():
    t = Transform2D.translate(10, 20).compose(Transform2D.rotate(90))
    pt = t.apply(Point2D(1, 0))
    assert math.isclose(pt.x, 10.0, abs_tol=1e-6)
    assert math.isclose(pt.y, 21.0, abs_tol=1e-6)

    t_pivot = Transform2D.from_any({"rotate": 180, "pivot": [50, 50]})
    p2 = t_pivot.apply(Point2D(60, 50))
    assert math.isclose(p2.x, 40.0, abs_tol=1e-6)
    assert math.isclose(p2.y, 50.0, abs_tol=1e-6)


def test_transform_svg_output():
    assert Transform2D.identity().to_svg() is None
    assert Transform2D.translate(12, 0).to_svg() == "translate(12)"
    assert Transform2D.translate(12, 5.5).to_svg() == "translate(12 5.5)"
    assert Transform2D.scale(2, 3).to_svg() == "matrix(2 0 0 3 0 0)"


def test_regular_polygon_and_star_builders():
    hex_pts = regular_polygon_points(100, 100, 50, sides=6)
    assert len(hex_pts) == 6
    assert math.isclose(hex_pts[0].x, 100.0, abs_tol=1e-6)
    assert math.isclose(hex_pts[0].y, 50.0, abs_tol=1e-6)

    s_pts = star_points(100, 100, outer_radius=80, inner_radius=30, points=5)
    assert len(s_pts) == 10
    assert math.isclose(s_pts[0].distance_to(Point2D(100, 100)), 80.0, abs_tol=1e-6)
    assert math.isclose(s_pts[1].distance_to(Point2D(100, 100)), 30.0, abs_tol=1e-6)


def test_arc_and_smooth_curve_paths():
    pie = arc_path_d(100, 100, 50, 50, 0, 90, close="pie")
    assert pie.startswith("M 100 100 L 150 100 A 50 50")
    assert pie.endswith("Z")

    pts = [Point2D(0, 0), Point2D(50, 100), Point2D(100, 0), Point2D(50, -50)]
    curve = smooth_curve_path_d(pts, closed=True)
    assert curve.startswith("M 0 0 C ")
    assert curve.endswith("Z")


def test_parse_path_bounds():
    bbox = parse_path_bounds("M 10 20 L 60 20 V 80 H 10 Z")
    assert bbox == BBox(10, 20, 60, 80)

    rel_bbox = parse_path_bounds("m 10 10 l 20 0 l 0 30 z")
    assert rel_bbox == BBox(10, 10, 30, 40)

    cubic_bbox = parse_path_bounds("M 0 0 C 0 100 100 100 100 0")
    assert cubic_bbox is not None
    assert cubic_bbox.min_x == pytest.approx(0.0)
    assert cubic_bbox.max_x == pytest.approx(100.0)
    assert cubic_bbox.max_y > 70.0
