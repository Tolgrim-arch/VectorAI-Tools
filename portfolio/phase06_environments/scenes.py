"""PHASE 06 validation: four lineless environments built with `vectorai.art.environment`.

Scenes reuse the PHASE 05 characters (imported, not copied) and are grounded with
`va.ground_node` at `Perspective.scale_at(foot_y)`. Validation material, not templates.
"""

from __future__ import annotations

import importlib.util
import math
from pathlib import Path

import vectorai as va

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("p05chars", HERE.parent / "phase05_characters" / "v2" / "characters.py")
chars = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(chars)

S = va.Style
W, H = 960, 540
FOOT = (256.0, chars.GROUND)  # character feet anchor in its 512 canvas


def P(i, d, fill, **kw):
    return va.PathNode(id=i, d=d, style=S(fill=fill, **kw))


def R(i, x, y, w, h, fill, rx=0, **kw):
    return va.RectNode(id=i, x=x, y=y, width=w, height=h, rx=rx, style=S(fill=fill, **kw))


def E(i, cx, cy, rx, ry, fill, **kw):
    return va.EllipseNode(id=i, cx=cx, cy=cy, rx=rx, ry=ry, style=S(fill=fill, **kw))


def F(i, pts, fill, **kw):
    return va.face_node(i, pts, fill, **kw)


def new_scene(title, bg):
    sc = va.Scene(width=W, height=H, background=bg, title=title, metadata={"art_direction": "lineless_flat_art"})
    return sc


def put(sc, layer, node):
    sc.add_layer(layer)
    sc.add_node(node, layer_id=layer)


def actor(sc, layer, model, persp, x, y, gid, *, flip=False, shadow=70):
    g = model.build_group()
    put(sc, layer, va.ground_node(g, foot=(x, y), anchor=FOOT, scale=persp.scale_at(y), group_id=gid, shadow_rx=shadow, flip=flip, namespace=gid))


# --------------------------------------------------------------------------- #
# 1. Japanese café interior (one-point)
# --------------------------------------------------------------------------- #
def cafe() -> va.Scene:
    sc = new_scene("Kissa Hoshi — Japanese café interior", "#2b2230")
    p = va.Perspective(horizon_y=250, vp_x=430, ref_y=500, ref_scale=0.62)
    back = (250, 120, 640, 330)
    planes = p.room(W, H, back)
    put(sc, "room", P("ceiling", planes["ceiling"], "#4a3426"))
    put(sc, "room", P("wall_left", planes["left"], "#e8d6b8"))
    put(sc, "room", P("wall_right", planes["right"], "#dcc7a4"))
    put(sc, "room", P("wall_back", planes["back"], "#f1e2c6"))
    put(sc, "room", P("floor", planes["floor"], "#9a6a44"))
    # ceiling beams receding
    for i, t in enumerate((0.0, 0.35, 0.6, 0.78)):
        y0 = 0 + (back[1] - 0) * t
        xl = 0 + (back[0] - 0) * t
        xr = W + (back[2] - W) * t
        put(sc, "room", R(f"beam_{i}", xl, y0, xr - xl, 10 * (1 - t) + 4, "#33241b"))
    # floor boards: receding lines
    for i, (a, b) in enumerate(p.floor_grid(H, back[3], (-220, 1080), columns=14, rows=0)[:15]):
        put(sc, "room", P(f"board_{i}", va.polygon_d([a, b], close=False), "none", stroke="#86593a", stroke_width=2))
    # back wall: window with evening street + shoji grid
    wx0, wy0, wx1, wy1 = 330, 150, 560, 270
    put(sc, "back", R("window_sky", wx0, wy0, wx1 - wx0, wy1 - wy0, "#f2a46b"))
    put(sc, "back", R("window_sun", wx0, wy0 + 70, wx1 - wx0, 50, "#e57b5c"))
    for i, (x, h) in enumerate([(340, 60), (372, 85), (410, 50), (445, 95), (488, 66), (522, 80)]):
        put(sc, "back", R(f"city_{i}", x, wy1 - h, 30, h, "#8c4a5a"))
        put(sc, "back", R(f"city_win_{i}", x + 9, wy1 - h + 12, 6, 6, "#ffd27a"))
    for i in range(1, 4):
        put(sc, "back", R(f"shoji_v{i}", wx0 + (wx1 - wx0) * i / 4 - 2, wy0, 4, wy1 - wy0, "#5b3d2a"))
    put(sc, "back", R("shoji_h", wx0, wy0 + 40, wx1 - wx0, 4, "#5b3d2a"))
    put(sc, "back", P("window_frame", va.polygon_d([(wx0 - 8, wy0 - 8), (wx1 + 8, wy0 - 8), (wx1 + 8, wy1 + 8), (wx0 - 8, wy1 + 8)]) + " " + va.polygon_d([(wx0, wy0), (wx0, wy1), (wx1, wy1), (wx1, wy0)]), "#5b3d2a", fill_rule="evenodd"))
    # noren curtain on the back door (right)
    for i in range(3):
        put(sc, "back", R(f"noren_{i}", 582 + i * 17, 140, 15, 70, "#2f6f7a"))
    put(sc, "back", E("noren_mark", 607, 172, 9, 9, "#f1e2c6"))
    # left wall shelf in perspective with cups
    shelf_near, shelf_far = (0, 210), (back[0], 200)
    put(sc, "props", F("shelf", [(0, 200), shelf_far, (back[0], 206), (0, 222)], "#6b4630"))
    for i, t in enumerate((0.15, 0.35, 0.55, 0.72, 0.86)):
        x, y = shelf_near[0] + (shelf_far[0] - shelf_near[0]) * t, 200.0
        s = 1.0 - 0.55 * t
        col = ["#c9553f", "#2f6f7a", "#e9b24a", "#f4efe4", "#6b8f5a"][i]
        put(sc, "props", R(f"cup_{i}", x, y - 22 * s, 18 * s, 22 * s, col, rx=3 * s))
    # pendant lamps (scale with depth)
    for i, (x, y, s) in enumerate([(300, 140, 0.55), (560, 130, 0.6), (180, 190, 1.0), (760, 200, 1.1)]):
        put(sc, "lamps", R(f"lamp_cord_{i}", x - 1, 0, 2, y, "#1f1712"))
        put(sc, "lamps", P(f"lamp_{i}", f"M{x - 26 * s} {y + 22 * s} Q{x} {y - 16 * s} {x + 26 * s} {y + 22 * s} Z", "#f6c35b"))
        put(sc, "lamps", E(f"lamp_glow_{i}", x, y + 22 * s, 26 * s, 6 * s, "#fff1c4"))
    # counter (one-point box along the right)
    cy_near, cy_far = 420, 330
    top_near = [(600, cy_near), (W, cy_near + 20)]
    put(sc, "counter", F("counter_top", [(560, 300), (640, 300), (W, 360), (W, 400), (600, 380)], "#7a4b30"))
    put(sc, "counter", F("counter_front", [(600, 380), (W, 400), (W, H), (600, H)], "#5a3624"))
    put(sc, "counter", F("counter_side", [(560, 300), (600, 380), (600, H), (560, 420)], "#4a2c1d"))
    put(sc, "counter", F("counter_lip", [(560, 300), (640, 300), (W, 360), (W, 368), (600, 388), (560, 308)], "#9a6a44"))
    _ = (top_near, cy_far)
    # coffee siphon + cups on the counter
    put(sc, "counter", E("siphon_base", 720, 350, 20, 6, "#2b2230"))
    put(sc, "counter", E("siphon_globe", 720, 330, 18, 18, "#c9e3e3", opacity=0.9))
    put(sc, "counter", R("siphon_neck", 714, 290, 12, 30, "#c9e3e3", opacity=0.9))
    put(sc, "counter", E("siphon_coffee", 720, 336, 14, 9, "#5a3624"))
    # stools near camera (left)
    for i, (x, y) in enumerate([(160, 470), (290, 430)]):
        s = p.scale_at(y)
        put(sc, "stools", E(f"stool_shadow_{i}", x, y, 60 * s, 10 * s, "#5e3f29"))
        put(sc, "stools", R(f"stool_leg_{i}", x - 6 * s, y - 120 * s, 12 * s, 120 * s, "#3a2a20"))
        put(sc, "stools", E(f"stool_seat_{i}", x, y - 120 * s, 48 * s, 14 * s, "#c9553f"))
    # characters: Puff behind counter (serving), Mina on floor
    # Puff floats: hover height lifts the feet above the floor, scale comes from its true floor point
    puff = chars.build_puff("joy", "serve", 0.0).build_group()
    put(sc, "actors_back", va.ground_node(puff, foot=(800, 300), anchor=FOOT, scale=p.scale_at(470), group_id="puff_in_cafe", namespace="puff_in_cafe"))
    # re-layer counter in front of puff
    counter = sc.get_layer("counter")
    sc.layers.remove(counter)
    sc.layers.append(counter)
    actor(sc, "actors_front", chars.build_mina("joy", "idle", 0.0), p, 430, 500, "mina_in_cafe", flip=True)
    # steam curls (organic)
    for i, x in enumerate((700, 712)):
        put(sc, "fx", P(f"steam_{i}", f"M{x} 280 q-8 -14 0 -26 q8 -12 0 -26", "none", stroke="#fff6e4", stroke_width=3, opacity=0.6, stroke_linecap="round"))
    return sc


# --------------------------------------------------------------------------- #
# 2. Cozy fantasy village at dusk (two-point + depth stage)
# --------------------------------------------------------------------------- #
def house(sc, layer, p, hid, corner, h, ll, rl, wall, wall_dark, roof, roof_dark, door="#5a3624", win="#ffd27a"):
    f = p.box(corner, h, ll, rl)
    put(sc, layer, F(f"{hid}_left", f["left"], wall_dark))
    put(sc, layer, F(f"{hid}_right", f["right"], wall))
    # gable roof over the right face: ridge rises from mid of left face
    b0, bl, tl, t0 = f["left"]
    _, br, tr, _ = f["right"]
    ridge_n = ((t0[0] + tl[0]) / 2, (t0[1] + tl[1]) / 2 - h * 0.55)
    # far ridge: mid of far-left edge shifted toward right vp
    far_mid = ((tr[0] + (tl[0] - t0[0]) / 2), tr[1] + (tl[1] - t0[1]) / 2 - h * 0.55)
    put(sc, layer, F(f"{hid}_gable", [t0, tl, ridge_n], wall_dark))
    put(sc, layer, F(f"{hid}_roof", [ridge_n, far_mid, (tr[0] + 6, tr[1] + 4), (t0[0] + 6, t0[1] + 6)], roof))
    put(sc, layer, F(f"{hid}_roof_edge", [(t0[0] + 6, t0[1] + 6), (tr[0] + 6, tr[1] + 4), (tr[0] + 6, tr[1] + 10), (t0[0] + 6, t0[1] + 13)], roof_dark))
    face = f["right"]
    for k, u in enumerate((0.25, 0.7)):
        q = [p.face_point_proj(face, uu, vv, p.vp_right) for uu, vv in ((u - 0.09, 0.45), (u + 0.09, 0.45), (u + 0.09, 0.8), (u - 0.09, 0.8))]
        put(sc, layer, F(f"{hid}_win{k}", q, win))
    q = [p.face_point_proj(f["left"], uu, vv, p.vp_left) for uu, vv in ((0.35, 0.0), (0.65, 0.0), (0.65, 0.62), (0.35, 0.62))]
    put(sc, layer, F(f"{hid}_door", q, door))
    _ = (bl, br)
    return f


def tree(sc, layer, tid, x, y, s, leaf, leaf_dark, trunk="#4a3426"):
    put(sc, layer, R(f"{tid}_trunk", x - 5 * s, y - 40 * s, 10 * s, 40 * s, trunk))
    put(sc, layer, P(f"{tid}_crown", va.organic_blob_d(x, y - 75 * s, 42 * s, seed=int(x)), leaf))
    put(sc, layer, P(f"{tid}_crown_shade", va.organic_blob_d(x + 10 * s, y - 62 * s, 26 * s, seed=int(y)), leaf_dark))


def village() -> va.Scene:
    sc = new_scene("Lanternbrook — cozy fantasy village at dusk", "#f3b88a")
    p = va.Perspective(horizon_y=250, vp_left_x=-520, vp_right_x=1500, ref_y=500, ref_scale=0.55)
    layers, cols = va.build_depth_stage(["far_hills", "mid_hills", "near_ground"], base_hex="#3f6b4f", atmosphere_hex="#f3b88a")
    sc.layers.extend(layers)
    put(sc, "sky", E("sun", 700, 240, 60, 60, "#ffd98f"))
    sc.layers.insert(0, sc.layers.pop(sc.layers.index(sc.get_layer("sky"))))
    for i, (cx, r) in enumerate([(120, 160), (420, 210), (820, 180)]):
        put(sc, "far_hills", P(f"far_hill_{i}", f"M{cx - r * 1.8} 270 Q{cx} {270 - r * 0.7} {cx + r * 1.8} 270 Z", cols["far_hills"]))
    put(sc, "mid_hills", P("mid_hill", "M-20 300 Q250 220 520 280 T980 260 L980 330 L-20 330 Z", cols["mid_hills"]))
    put(sc, "near_ground", R("ground", 0, 290, W, H - 290, cols["near_ground"]))
    # winding path in perspective toward horizon
    put(sc, "near_ground", P("path", "M380 540 C420 460 520 430 500 380 S460 320 520 290 L540 290 C500 330 540 360 560 390 S520 470 620 540 Z", "#d9b27c"))
    # distant trees on mid hills (small, atmospheric)
    for i, (x, y) in enumerate(va.scatter_points((0, 280, W, 300), 14, seed=5, min_dist=40, avoid=[(470, 270, 580, 320)])):
        tree(sc, "mid_hills", f"ftree_{i}", x, y, p.scale_at(y) * 0.9, cols["mid_hills"], cols["far_hills"])
    # houses
    house(sc, "houses", p, "h1", (260, 360), 70, 0.12, 0.1, "#f1e2c6", "#d6bf9b", "#b8544a", "#8c3a35")
    house(sc, "houses", p, "h2", (700, 340), 60, 0.1, 0.09, "#e9d3e6", "#c9b0c4", "#3f6b7a", "#2c4f5c")
    house(sc, "houses", p, "h3", (110, 430), 95, 0.12, 0.08, "#f6ddb0", "#ddbf8c", "#6b4f8a", "#4f3a6b")
    # near trees scattered in front, avoiding path & characters
    for i, (x, y) in enumerate(va.scatter_points((0, 380, W, 520), 6, seed=11, min_dist=120, avoid=[(330, 380, 660, 540), (60, 330, 260, 440)])):
        tree(sc, "near_trees", f"ntree_{i}", x, y, p.scale_at(y), "#2f5d43", "#244a35")
    # lantern posts along the path (repeat with variation, perspective scale)
    for i, (x, y) in enumerate([(470, 330), (450, 390), (640, 470)]):
        s = p.scale_at(y)
        put(sc, "props", R(f"post_{i}", x - 3 * s, y - 110 * s, 6 * s, 110 * s, "#3a2a20"))
        put(sc, "props", R(f"lantern_{i}", x - 10 * s, y - 130 * s, 20 * s, 24 * s, "#ffd27a", rx=4 * s))
    actor(sc, "actors", chars.build_mina("joy", "lantern", 0.0), p, 520, 470, "mina_village")
    actor(sc, "actors", chars.build_mossling("curious", "sniff", 0.75), p, 340, 500, "moss_village")
    # fireflies (particles, deterministic)
    for i, (x, y) in enumerate(va.scatter_points((0, 260, W, 480), 22, seed=2, min_dist=25)):
        put(sc, "fx", E(f"firefly_{i}", x, y, 2.5, 2.5, "#fff1a8", opacity=0.85))
    return sc


# --------------------------------------------------------------------------- #
# 3. Tech workshop (two-point interior corner)
# --------------------------------------------------------------------------- #
def workshop() -> va.Scene:
    sc = new_scene("Plotter Lab — tech workshop", "#1d2b34")
    p = va.Perspective(horizon_y=230, vp_left_x=-250, vp_right_x=1300, ref_y=500, ref_scale=0.6)
    corner_top, corner_bot = (440, 0), (440, 360)
    # walls: corner at x=440, receding to both vps
    put(sc, "room", F("wall_l", [(0, 0), corner_top, corner_bot, (0, corner_bot[1] + (0 - 440) * (230 - 360) / (-250 - 440) * -1)], "#24414f"))
    put(sc, "room", F("wall_r", [corner_top, (W, 0), (W, 360 + (W - 440) * (230 - 360) / (1300 - 440)), corner_bot], "#2c5263"))
    yl = 360 - 440 * (360 - 230) / (440 + 250)
    yr = 360 + (W - 440) * (230 - 360) / (1300 - 440)
    put(sc, "room", F("floor", [(0, yl), corner_bot, (W, yr), (W, H), (0, H)], "#3a4b55"))
    # floor tiles toward right vp
    for i in range(1, 9):
        a = (440 - i * 90, 360 + i * 50)
        put(sc, "room", P(f"tile_r{i}", va.polygon_d([a, p.vp_right], close=False), "none", stroke="#33434c", stroke_width=2))
        b = (440 + i * 110, 360 + i * 48)
        put(sc, "room", P(f"tile_l{i}", va.polygon_d([b, p.vp_left], close=False), "none", stroke="#33434c", stroke_width=2))
    sc.add_layer("room")
    # wall screens on right wall (projectively placed)
    rw = [corner_bot, (W, yr), (W, 0), corner_top]
    for k, (u0, u1, v0, v1, col) in enumerate([(0.05, 0.4, 0.45, 0.85, "#7ef0d8"), (0.48, 0.85, 0.5, 0.82, "#f2683c")]):
        q = [p.face_point_proj(rw, u, v, p.vp_right) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]
        put(sc, "screens", F(f"screen_{k}_frame", q, "#13202a"))
        inner = [p.face_point_proj(rw, u, v, p.vp_right) for u, v in ((u0 + 0.02, v0 + 0.03), (u1 - 0.02, v0 + 0.03), (u1 - 0.02, v1 - 0.03), (u0 + 0.02, v1 - 0.03))]
        put(sc, "screens", F(f"screen_{k}", inner, col, opacity=0.9))
        for j in range(3):
            v = v0 + 0.1 + j * 0.08
            ln = [p.face_point_proj(rw, u, vv, p.vp_right) for u, vv in ((u0 + 0.05, v), (u0 + 0.05 + (u1 - u0) * (0.6 - 0.15 * j), v), (u0 + 0.05 + (u1 - u0) * (0.6 - 0.15 * j), v + 0.02), (u0 + 0.05, v + 0.02))]
            put(sc, "screens", F(f"screen_{k}_line{j}", ln, "#13202a", opacity=0.55))
    # pegboard with tools on left wall
    lw = [corner_bot, (0, yl), (0, 0), corner_top]
    pb = [p.face_point_proj(lw, u, v, p.vp_left) for u, v in ((0.15, 0.4), (0.7, 0.4), (0.7, 0.8), (0.15, 0.8))]
    put(sc, "screens", F("pegboard", pb, "#c9a36b"))
    for j, u in enumerate((0.25, 0.38, 0.5, 0.6)):
        a = p.face_point_proj(lw, u, 0.72, p.vp_left)
        b = p.face_point_proj(lw, u, 0.5, p.vp_left)
        put(sc, "screens", P(f"tool_{j}", va.polygon_d([a, b], close=False), "none", stroke=["#2d3f4c", "#f2683c", "#ffcf4a", "#7ef0d8"][j], stroke_width=6, stroke_linecap="round"))
    # workbenches as two-point boxes
    bench = p.box((560, 430), 70, 0.12, 0.25)
    put(sc, "benches", F("bench_l", bench["left"], "#5a3a2a"))
    put(sc, "benches", F("bench_r", bench["right"], "#7a4f37"))
    put(sc, "benches", F("bench_top", bench["top"], "#c08a5a"))
    # plotter on bench: small box
    t0 = bench["edges"][3]
    plot = p.box((t0[0] + 70, t0[1] - 10), 26, 0.04, 0.12)
    put(sc, "benches", F("plotter_l", plot["left"], "#c9482a"))
    put(sc, "benches", F("plotter_r", plot["right"], "#f2683c"))
    put(sc, "benches", F("plotter_t", plot["top"], "#ff9a6b"))
    # crates scattered
    for i, (x, y) in enumerate([(120, 470), (200, 505)]):
        c = p.box((x, y), 110 * p.scale_at(y), 0.09, 0.08)
        put(sc, "benches", F(f"crate_{i}_l", c["left"], "#8a5a3c"))
        put(sc, "benches", F(f"crate_{i}_r", c["right"], "#a8714b"))
        put(sc, "benches", F(f"crate_{i}_t", c["top"], "#c99466"))
    actor(sc, "actors", chars.build_nibs("joy", "wave", 0.0), p, 330, 470, "nibs_lab")
    # ceiling light pools on floor
    for i, x in enumerate((250, 650)):
        put(sc, "fx", E(f"light_pool_{i}", x, 470, 160, 30, "#7ef0d8", opacity=0.07))
    # move actors above light pools
    sc.layers.append(sc.layers.pop(sc.layers.index(sc.get_layer("actors"))))
    return sc


# --------------------------------------------------------------------------- #
# 4. Nature + architecture: lake tower at morning (depth stage)
# --------------------------------------------------------------------------- #
def pine(sc, layer, tid, x, y, s, col):
    put(sc, layer, P(tid, f"M{x} {y - 120 * s} L{x + 28 * s} {y - 50 * s} L{x + 16 * s} {y - 50 * s} L{x + 34 * s} {y} L{x - 34 * s} {y} L{x - 16 * s} {y - 50 * s} L{x - 28 * s} {y - 50 * s} Z", col))


def lake() -> va.Scene:
    sc = new_scene("Stillwater Tower — nature and architecture", "#cfe6ea")
    p = va.Perspective(horizon_y=300, vp_x=480, ref_y=520, ref_scale=0.55)
    planes = ["mountains_far", "mountains_mid", "forest_far", "forest_near"]
    layers, cols = va.build_depth_stage(planes, base_hex="#2f5446", atmosphere_hex="#cfe6ea", depths=[0.1, 0.3, 0.6, 0.85])
    sc.layers.extend(layers)
    put(sc, "mountains_far", P("mtn_far", "M0 300 L140 170 L230 240 L360 120 L470 230 L560 160 L700 260 L820 150 L960 280 L960 300 Z", cols["mountains_far"]))
    put(sc, "mountains_far", P("snow_cap", "M360 120 L392 150 L370 146 L350 158 L335 145 Z", "#f4fbfb"))
    put(sc, "mountains_mid", P("mtn_mid", "M0 300 L90 230 L200 290 L300 220 L420 300 Z M600 300 L720 210 L820 270 L960 220 L960 300 Z", cols["mountains_mid"]))
    # lake with reflection band
    put(sc, "forest_far", R("lake", 0, 300, W, 120, "#9fcfd6"))
    put(sc, "forest_far", R("lake_ref", 640, 326, 220, 4, "#e6f5f6"))
    put(sc, "forest_far", R("lake_ref2", 60, 340, 180, 3, "#e6f5f6"))
    for i, (x, y) in enumerate(va.scatter_points((0, 296, W, 304), 26, seed=9, min_dist=28, avoid=[(520, 280, 640, 320)])):
        pine(sc, "forest_far", f"fpine_{i}", x, y, p.scale_at(y) * 3.2 + 0.1, cols["forest_far"])
    # tower on island (cylinder-ish built from rects + ellipses)
    tx, ty = 580, 315
    put(sc, "forest_far", E("island", tx, ty + 4, 70, 9, "#6b7f5a"))
    put(sc, "forest_far", R("tower_body", tx - 22, ty - 150, 44, 150, "#e9dcc6"))
    put(sc, "forest_far", R("tower_shade", tx + 6, ty - 150, 16, 150, "#cbbba1"))
    put(sc, "forest_far", P("tower_roof", f"M{tx - 34} {ty - 150} L{tx} {ty - 205} L{tx + 34} {ty - 150} Z", "#b8544a"))
    for k in range(3):
        put(sc, "forest_far", R(f"tower_win_{k}", tx - 6, ty - 130 + k * 38, 10, 16, "#3a4b55", rx=5))
    put(sc, "forest_far", R("tower_ref", tx - 20, ty + 10, 40, 60, "#e9dcc6", opacity=0.35))
    # near shore + stone path toward the viewer
    put(sc, "forest_near", P("shore", "M0 410 Q300 395 480 420 T960 405 L960 540 L0 540 Z", "#8fb36a"))
    put(sc, "forest_near", P("shore_dark", "M0 470 Q300 450 520 480 T960 470 L960 540 L0 540 Z", "#79a058"))
    for i, (x, y) in enumerate([(470, 430), (455, 452), (480, 478), (450, 508)]):
        s = p.scale_at(y)
        put(sc, "forest_near", E(f"stone_{i}", x, y, 30 * s, 9 * s, "#d7cbb5"))
    for i, (x, y) in enumerate(va.scatter_points((0, 420, W, 540), 7, seed=21, min_dist=140, avoid=[(260, 400, 700, 540)])):
        pine(sc, "trees_front", f"npine_{i}", x, y, p.scale_at(y) * 1.6, "#2f5446")
    actor(sc, "actors", chars.build_mossling("joy", "stand", 0.75), p, 400, 500, "moss_lake", flip=True)
    actor(sc, "actors", chars.build_mina("joy", "cheer", 0.0), p, 560, 470, "mina_lake")
    return sc


SCENES = {"01_cafe_interior": cafe, "02_fantasy_village": village, "03_tech_workshop": workshop, "04_lake_tower": lake}


def main() -> None:
    import io
    import json

    import resvg_py
    from PIL import Image, ImageDraw

    report = {}
    imgs = []
    for name, fn in SCENES.items():
        sc = fn()
        sc.save_svg(HERE / f"{name}.svg")
        png = resvg_py.svg_to_bytes(svg_string=sc.to_svg())
        img = Image.open(io.BytesIO(png)).convert("RGB")
        img.save(HERE / f"{name}.png")
        imgs.append((name, img))
        report[name] = {"layers": [layer.id for layer in sc.layers], "nodes": sum(1 for _ in sc.iter_nodes())}
    sheet = Image.new("RGB", (2 * 480 + 36, 2 * 270 + 36 + 40), "#1b1d24")
    dr = ImageDraw.Draw(sheet)
    dr.text((12, 12), "PHASE 06 — environments (lineless flat)", fill="#f4f1ea")
    for i, (name, img) in enumerate(imgs):
        x, y = 12 + (i % 2) * 492, 40 + (i // 2) * 282
        sheet.paste(img.resize((480, 270), Image.LANCZOS), (x, y))
        dr.text((x + 6, y + 4), name, fill="#ffffff")
    sheet.save(HERE / "contact_sheet.png")
    (HERE / "report.json").write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")
    _ = math


if __name__ == "__main__":
    main()
