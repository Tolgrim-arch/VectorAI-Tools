import pytest

import vectorai as va


def test_polygon_d_and_face_node():
    assert va.polygon_d([(0, 0), (10, 0), (10, 5)]) == "M0 0 L10 0 L10 5 Z"
    n = va.face_node("f", [(0, 0), (1, 0), (1, 1)], "#abcdef")
    assert n.style.fill == "#abcdef" and n.style.stroke is None


def test_scale_at_is_linear_below_horizon():
    p = va.Perspective(horizon_y=200, ref_y=400, ref_scale=1.0)
    assert p.scale_at(200) == 0
    assert p.scale_at(400) == pytest.approx(1.0)
    assert p.scale_at(300) == pytest.approx(0.5)


def test_one_point_room_planes_and_grid():
    p = va.Perspective(horizon_y=180, vp_x=256)
    planes = p.room(512, 512, (160, 100, 352, 260))
    assert set(planes) == {"back", "floor", "ceiling", "left", "right"}
    lines = p.floor_grid(512, 260, (-200, 712), columns=4, rows=3)
    assert len(lines) == 9
    # receding lines converge toward the vanishing point
    (a, b) = lines[0]
    assert abs((b[0] - 256) * (a[1] - 180) - (a[0] - 256) * (b[1] - 180)) < 1e-3


def test_two_point_box_verticals_and_top():
    p = va.Perspective(horizon_y=150, vp_left_x=-300, vp_right_x=900)
    f = p.box((300, 420), 120, 0.25, 0.2)
    assert set(f) >= {"left", "right", "top"}
    b0, bl, tl, t0 = f["left"]
    assert tl[0] == pytest.approx(bl[0])  # far vertical edge stays vertical
    # top edges converge to the vanishing points
    vl = (-300, 150)
    cross = (tl[0] - t0[0]) * (vl[1] - t0[1]) - (tl[1] - t0[1]) * (vl[0] - t0[0])
    assert abs(cross) < 1e-3


def test_box_above_horizon_has_bottom():
    p = va.Perspective(horizon_y=400, vp_left_x=-300, vp_right_x=900)
    f = p.box((300, 200), 60, 0.2, 0.2)
    assert "bottom" in f and "top" not in f


def test_face_point_proj_foreshortens():
    p = va.Perspective(horizon_y=150, vp_left_x=-300, vp_right_x=900)
    f = p.box((300, 420), 120, 0.5, 0.5)
    mid_lin = p.face_point(f["right"], 0.5, 0)
    mid_proj = p.face_point_proj(f["right"], 0.5, 0, p.vp_right)
    assert mid_proj[0] > mid_lin[0]  # true midpoint sits farther (toward vp)


def test_depth_stage_colors_and_depth():
    layers, cols = va.build_depth_stage(["far", "mid", "near"], base_hex="#2f5d50", atmosphere_hex="#f3e6d0")
    assert [layer.id for layer in layers] == ["far", "mid", "near"]
    assert layers[0].metadata["depth"] < layers[-1].metadata["depth"]
    assert len(set(cols.values())) == 3
    with pytest.raises(ValueError):
        va.build_depth_stage(["only"], base_hex="#000000", atmosphere_hex="#ffffff")


def test_scatter_deterministic_spaced_sorted_avoid():
    a = va.scatter_points((0, 0, 400, 200), 20, seed=3, min_dist=30, avoid=[(150, 0, 250, 200)])
    b = va.scatter_points((0, 0, 400, 200), 20, seed=3, min_dist=30, avoid=[(150, 0, 250, 200)])
    assert a == b and a
    assert [p[1] for p in a] == sorted(p[1] for p in a)
    assert not any(150 <= p[0] <= 250 for p in a)
    for i, p in enumerate(a):
        for q in a[i + 1 :]:
            assert ((p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2) ** 0.5 >= 30


def test_ground_node_maps_anchor_to_foot():
    rect = va.RectNode(id="r", x=0, y=0, width=10, height=20)
    g = va.ground_node(rect, foot=(100, 300), anchor=(5, 20), scale=0.5, shadow_rx=6)
    t = g.transform
    assert (t.a * 5 + t.e, t.d * 20 + t.f) == pytest.approx((100, 300))
    assert g.children[0].id.endswith("_contact")
    sc = va.Scene(width=400, height=400)
    sc.add_layer("l")
    sc.add_node(g, layer_id="l")
    assert "<svg" in sc.to_svg()
