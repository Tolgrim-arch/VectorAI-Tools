"""PHASE 05 corrective revision: four original lineless characters built with public engine APIs.

Every character is a function `build_<name>(expr, pose, turn)` returning a `va.CharacterModel`.
Limbs are posed with IK targets (`va.limb_volume_d`) instead of rotating rigid pieces, faces use
`va.build_face` with a per-character `va.FaceStyle`, and silhouettes come from
`CharacterModel.to_silhouette_scene`. These characters are validation material, not engine templates.
"""

from __future__ import annotations

import math

import vectorai as va

S = va.Style
GROUND = 462.0


def P(node_id: str, d: str, fill: str, **kw) -> va.PathNode:
    return va.PathNode(id=node_id, d=d, style=S(fill=fill, **kw))


def shadow(cx: float, rx: float, cid: str, y: float = GROUND, color: str = "#2a2140", opacity: float = 0.12) -> va.EllipseNode:
    return va.EllipseNode(id=cid, cx=cx, cy=y, rx=rx, ry=rx * 0.13, style=S(fill=color, opacity=opacity))


def rot(x: float, y: float, cx: float, cy: float, deg: float) -> tuple[float, float]:
    a = math.radians(deg)
    dx, dy = x - cx, y - cy
    return (cx + dx * math.cos(a) - dy * math.sin(a), cy + dx * math.sin(a) + dy * math.cos(a))


def mitten(hid: str, x: float, y: float, r: float, ang: float, fill: str, thumb: bool = True) -> va.GroupNode:
    """Rounded lineless mitten hand at (x, y) pointing along `ang` degrees."""
    g = va.GroupNode(id=hid)
    a = math.radians(ang)
    cx, cy = x + math.cos(a) * r * 0.55, y + math.sin(a) * r * 0.55
    g.children.append(va.EllipseNode(id=f"{hid}_palm", cx=cx, cy=cy, rx=r, ry=r * 0.86, style=S(fill=fill)))
    if thumb:
        tx, ty = cx + math.cos(a - 1.3) * r * 0.85, cy + math.sin(a - 1.3) * r * 0.85
        g.children.append(va.EllipseNode(id=f"{hid}_thumb", cx=tx, cy=ty, rx=r * 0.42, ry=r * 0.34, style=S(fill=fill)))
    return g


# --------------------------------------------------------------------------- #
# A. NIBS — commercial vector-plotter robot mascot
# --------------------------------------------------------------------------- #
NIBS_PAL = {
    "shell": "#f2683c",
    "shell_shadow": "#c9482a",
    "shell_light": "#ff9a6b",
    "face": "#fff4e2",
    "screen": "#1d2b34",
    "led": "#7ef0d8",
    "limb": "#2d3f4c",
    "limb_shadow": "#22303a",
    "nib": "#ffcf4a",
    "nib_shadow": "#e0a020",
    "accent": "#7ef0d8",
}
NIBS_FACE = va.FaceStyle(
    eye_shape="led",
    eye_spacing=24,
    eye_rx=8.5,
    eye_ry=12,
    sclera=False,
    iris_color=NIBS_PAL["led"],
    highlight=False,
    lid_color=NIBS_PAL["screen"],
    brow_style="block",
    brow_color=NIBS_PAL["led"],
    brow_width=15,
    brow_thickness=3.5,
    brow_gap=6,
    mouth_y=24,
    mouth_width=20,
    mouth_color=NIBS_PAL["led"],
    tongue_color="#ff8a7a",
    teeth_color=None,
    cheek_color="#ff7a6a",
    cheek_rx=6,
    cheek_ry=4,
    cheek_offset=(34, 12),
    extras={"screen_color": NIBS_PAL["screen"]},
)

NIBS_POSES = {
    # hand targets (l, r), lean deg, hip shift, head tilt extra, prop
    "idle": {"hl": (176, 330), "hr": (338, 330), "lean": 0, "squash": 0.0, "head": 0, "prop": None, "lift": 0},
    "wave": {"hl": (170, 336), "hr": (372, 196), "lean": -4, "squash": 0.0, "head": 6, "prop": None, "lift": 0},
    "draw": {"hl": (196, 300), "hr": (378, 304), "lean": 8, "squash": 0.04, "head": -4, "prop": "pen", "lift": 0},
    "leap": {"hl": (150, 210), "hr": (362, 206), "lean": -6, "squash": -0.08, "head": 10, "prop": None, "lift": 54},
}


def build_nibs(expr: str = "joy", pose: str = "idle", turn: float = 0.0) -> va.CharacterModel:
    p = NIBS_PAL
    ps = NIBS_POSES[pose]
    ident = va.CharacterIdentity(
        name="Nibs",
        archetype="commercial_mascot_robot",
        personality=["eager", "curious", "a little clumsy", "proud of its pen nib"],
        narrative_role="Guide that draws the brand's Bezier curves live on screen",
        shape_language="Soft rounded-square shell (friendly) + one sharp pen-nib antenna (precision); bottom-heavy bean body",
        proportions={"heads_tall": 2.1},
        palette=dict(p),
        distinctive_traits=["pen-nib antenna", "orange shell with cream face ring", "mint LED face on dark screen", "slate limbs"],
        invariant_parts=["head", "torso", "antenna_nib", "face_ring", "screen", "chest_glyph"],
    )
    m = va.CharacterModel(ident)
    lift = ps["lift"]
    lean = ps["lean"]
    sq = ps["squash"]
    hip = (256.0, 372.0 - lift)
    # legs (IK to ground unless leaping)
    for side, fx in (("l", 222), ("r", 290)):
        root = (hip[0] + (fx - 256) * 0.55, hip[1] + 6)
        if lift:  # tucked legs in the air
            tgt = (root[0] + (-14 if side == "l" else 22), root[1] + 52)
        else:
            tgt = (fx, GROUND - 6)
        d, ik = va.limb_volume_d(root, tgt, 40, 38, radii=(13, 11, 10), bend_dir=1 if side == "l" else -1)
        leg = va.GroupNode(id=f"leg_{side}")
        leg.children.append(P(f"leg_{side}_vol", d, p["limb"]))
        ex, ey = ik["effector"]
        leg.children.append(P(f"foot_{side}", f"M {ex-20} {ey+6} C {ex-20} {ey-12} {ex+18} {ey-14} {ex+22} {ey+2} C {ex+22} {ey+8} {ex-18} {ey+10} {ex-20} {ey+6} Z", p["shell_shadow"]))
        m.add_part(f"leg_{side}", leg, z_index=1)

    # torso: bean shape, squash/stretch, lean around hip
    bh = 118 * (1 - sq)
    bw = 128 * (1 + sq * 0.8)
    cx, top = 256.0, hip[1] - bh + 18
    body_d = (
        va.PathBuilder()
        .move_to((cx - bw * 0.42, top + bh * 0.18))
        .cubic_to((cx - bw * 0.40, top - bh * 0.06), (cx + bw * 0.38, top - bh * 0.08), (cx + bw * 0.44, top + bh * 0.16))
        .cubic_to((cx + bw * 0.58, top + bh * 0.55), (cx + bw * 0.46, top + bh * 0.98), (cx, top + bh))
        .cubic_to((cx - bw * 0.50, top + bh * 0.98), (cx - bw * 0.56, top + bh * 0.55), (cx - bw * 0.42, top + bh * 0.18))
        .close()
        .to_d()
    )
    torso = va.GroupNode(id="torso")
    torso.children.append(P("torso_shell", body_d, p["shell"]))
    # flat shadow plane on the lower-right, clipped by construction (crescent)
    torso.children.append(
        P(
            "torso_shadow",
            f"M {cx + bw*0.46} {top + bh*0.30} C {cx + bw*0.54} {top + bh*0.62} {cx + bw*0.40} {top + bh*0.98} {cx} {top + bh} "
            f"C {cx - bw*0.28} {top + bh} {cx - bw*0.40} {top + bh*0.92} {cx - bw*0.44} {top + bh*0.82} "
            f"C {cx - bw*0.10} {top + bh*0.92} {cx + bw*0.34} {top + bh*0.78} {cx + bw*0.46} {top + bh*0.30} Z",
            p["shell_shadow"],
        )
    )
    # chest port: a cream badge with a mint Bezier glyph (brand mark, not a card)
    torso.children.append(va.EllipseNode(id="chest_port", cx=cx + 4, cy=top + bh * 0.48, rx=22, ry=20, style=S(fill=p["face"])))
    torso.children.append(
        P("chest_glyph", f"M {cx-10} {top+bh*0.55} C {cx-6} {top+bh*0.30} {cx+12} {top+bh*0.66} {cx+16} {top+bh*0.40} L {cx+19} {top+bh*0.42} C {cx+14} {top+bh*0.72} {cx-4} {top+bh*0.38} {cx-6} {top+bh*0.57} Z", p["limb"])
    )
    torso.children.append(va.EllipseNode(id="chest_glyph_dot", cx=cx + 18, cy=top + bh * 0.40, rx=3.6, ry=3.6, style=S(fill=p["shell"])))
    m.add_part("torso", torso, pivot=hip, z_index=2)

    # arms: shoulders sit inside the torso silhouette so the joint reads as connected
    sh_y = top + bh * 0.34
    for side, sx in (("l", cx - bw * 0.40), ("r", cx + bw * 0.40)):
        tgt = ps["hl"] if side == "l" else ps["hr"]
        tgt = (tgt[0], tgt[1] - lift)
        d, ik = va.limb_volume_d((sx, sh_y), tgt, 44, 42, radii=(12, 9.5, 9), bend_dir=1 if side == "r" else -1)
        arm = va.GroupNode(id=f"arm_{side}")
        arm.children.append(P(f"arm_{side}_vol", d, p["limb"]))
        jx, jy = ik["joint"]
        ex, ey = ik["effector"]
        ang = math.degrees(math.atan2(ey - jy, ex - jx))
        arm.children.append(mitten(f"hand_{side}", ex, ey, 15, ang, p["shell"]))
        arm.children.append(va.EllipseNode(id=f"shoulder_{side}", cx=sx, cy=sh_y, rx=15, ry=15, style=S(fill=p["shell_shadow"] if side == "r" else p["shell"])))
        m.add_part(f"arm_{side}", arm, z_index=4 if side == "r" else 0)
        m.add_anchor(f"grip_{side}", f"arm_{side}", (ex + math.cos(math.radians(ang)) * 9, ey + math.sin(math.radians(ang)) * 9))

    # head: rounded-square shell + cream face ring + dark screen + LED face
    hx, hy = cx + lean * 1.4 + turn * 10, top - 50
    tilt = (va.EXPRESSION_PRESETS[expr].head_tilt_deg if expr in va.EXPRESSION_PRESETS else 0) + ps["head"]
    head = va.GroupNode(id="head")
    hw, hh = 124.0, 100.0
    r = 42.0
    # neck: short slate column tucked into the torso so the head never floats
    head.children.append(P("neck", f"M {hx-14} {hy+hh/2-12} L {hx+14} {hy+hh/2-12} L {hx+17} {hy+hh/2+22} L {hx-17} {hy+hh/2+22} Z", p["limb"]))

    def rrect(x, y, w, h, rr):
        return f"M {x+rr} {y} L {x+w-rr} {y} Q {x+w} {y} {x+w} {y+rr} L {x+w} {y+h-rr} Q {x+w} {y+h} {x+w-rr} {y+h} L {x+rr} {y+h} Q {x} {y+h} {x} {y+h-rr} L {x} {y+rr} Q {x} {y} {x+rr} {y} Z"

    # antenna: stem + pen nib (the signature silhouette feature)
    ax, ay = hx - 14 - turn * 16, hy - hh / 2
    head.children.append(P("antenna_stem", f"M {ax-4} {ay+4} C {ax-8} {ay-18} {ax+6} {ay-30} {ax+10} {ay-40} L {ax+16} {ay-37} C {ax+12} {ay-26} {ax+2} {ay-14} {ax+4} {ay+4} Z", p["limb"]))
    nx, ny = ax + 14, ay - 44
    head.children.append(P("antenna_nib", f"M {nx-10} {ny+6} C {nx-12} {ny-8} {nx-2} {ny-20} {nx+12} {ny-34} C {nx+16} {ny-18} {nx+14} {ny-4} {nx+8} {ny+8} Z", p["nib"]))
    head.children.append(P("antenna_nib_shadow", f"M {nx+2} {ny+7} C {nx+10} {ny-6} {nx+13} {ny-18} {nx+12} {ny-34} C {nx+16} {ny-18} {nx+14} {ny-4} {nx+8} {ny+8} Z", p["nib_shadow"]))
    head.children.append(va.EllipseNode(id="antenna_nib_hole", cx=nx + 3, cy=ny - 6, rx=2.6, ry=2.6, style=S(fill=p["limb"])))
    # ear bolts
    for side in (-1, 1):
        head.children.append(va.EllipseNode(id=f"ear_{'l' if side < 0 else 'r'}", cx=hx + side * (hw / 2 + 5) + turn * 6, cy=hy + 4, rx=11 * (1 - 0.3 * abs(turn) if side * turn < 0 else 1), ry=15, style=S(fill=p["limb"])))
    head.children.append(P("head_shell", rrect(hx - hw / 2, hy - hh / 2, hw, hh, r), p["shell"]))
    head.children.append(P("head_shell_light", f"M {hx-hw/2+10} {hy-hh/2+22} Q {hx-hw/2+12} {hy-hh/2+6} {hx-hw/2+32} {hy-hh/2+4} L {hx-hw/2+46} {hy-hh/2+4} Q {hx-hw/2+24} {hy-hh/2+10} {hx-hw/2+10} {hy-hh/2+22} Z", p["shell_light"]))
    fx = hx + turn * 14
    head.children.append(P("face_ring", rrect(fx - 50, hy - 37, 100, 76, 30), p["face"]))
    head.children.append(P("screen", rrect(fx - 43, hy - 30, 86, 62, 25), p["screen"]))
    face = va.build_face("face", fx, hy - 6, expr, NIBS_FACE, scale=1.0, turn=turn)
    head.children.append(face)
    head.transform = va.Transform2D.rotate(tilt, hx, hy + hh / 2)
    m.add_part("head", head, pivot=(hx, hy + hh / 2), z_index=3)
    m.add_anchor("hat_mount", "head", (hx, hy - hh / 2))

    m.extras_shadow = shadow(cx, 92 - lift * 0.5, "ground_shadow")  # type: ignore[attr-defined]
    if ps["prop"] == "pen":
        gx, gy = m.anchors["grip_r"].offset
        pen = va.GroupNode(id="prop_pen")
        pen.children.append(P("pen_body", f"M {gx-6} {gy-40} L {gx+6} {gy-40} L {gx+6} {gy+14} L {gx} {gy+30} L {gx-6} {gy+14} Z", p["nib"]))
        pen.children.append(P("pen_band", f"M {gx-6} {gy-12} L {gx+6} {gy-12} L {gx+6} {gy-4} L {gx-6} {gy-4} Z", p["limb"]))
        # the curve it is drawing (lineless: a filled ribbon)
        pen.children.append(P("drawn_curve", va.axial_profile_d([(gx, gy + 34), (gx + 24, gy + 70), (gx + 62, gy + 56), (gx + 88, gy + 92)], [1.5, 4.5, 4.5, 1.0], cap_start="round", cap_end="pointed"), p["accent"]))
        m.attach_prop(pen, "grip_r", layer_order="front")
        m.anchors["grip_r"].offset = va.Point2D(0, 0)
    return m


# --------------------------------------------------------------------------- #
# Shared rendering helpers
# --------------------------------------------------------------------------- #


def scene_of(model: va.CharacterModel, *, bg: str, size: int = 512, ground: str | None = None) -> va.Scene:
    sc = model.to_scene(width=size, height=size, background=bg)
    layer = sc.add_layer("ground")
    if ground:
        layer.children.append(va.RectNode(id="ground_plane", x=0, y=GROUND + 4, width=size, height=size - GROUND, style=S(fill=ground)))
    sh = getattr(model, "extras_shadow", None)
    if sh is not None:
        layer.children.append(sh)
    # ground behind the character
    sc.layers.insert(0, sc.layers.pop(sc.layers.index(layer)))
    return sc


# --------------------------------------------------------------------------- #
# B. MINA — young cozy-game adventurer (lantern keeper)
# --------------------------------------------------------------------------- #
MINA_PAL = {
    "skin": "#f3c6a2",
    "skin_shadow": "#e2a582",
    "hair": "#3b2440",
    "hair_light": "#5a3a5e",
    "coat": "#e9a93a",
    "coat_shadow": "#c98622",
    "scarf": "#2f7f7a",
    "scarf_shadow": "#21605c",
    "pack": "#8a5a3c",
    "pack_shadow": "#6c432c",
    "bedroll": "#c8513f",
    "pants": "#3e4a6b",
    "boot": "#5b3a2a",
    "lantern": "#f6d36b",
    "glow": "#fff1b8",
    "metal": "#4a4038",
}
MINA_FACE = va.FaceStyle(
    eye_shape="oval",
    eye_spacing=20,
    eye_rx=7.5,
    eye_ry=10,
    iris_color="#7a4b2a",
    pupil_color="#1f140f",
    iris_ratio=0.78,
    lid_color=MINA_PAL["skin"],
    brow_style="tapered",
    brow_color=MINA_PAL["hair"],
    brow_width=14,
    brow_thickness=3.6,
    brow_gap=6,
    mouth_y=26,
    mouth_width=16,
    mouth_color="#6b2a2e",
    cheek_color="#ee8f7c",
    cheek_rx=7,
    cheek_ry=4.5,
    cheek_offset=(26, 15),
    nose="dot",
    nose_color=MINA_PAL["skin_shadow"],
)
MINA_POSES = {
    "idle": {"hl": (170, 344), "hr": (342, 342), "lean": 0, "head": 0, "stance": 4, "prop": None},
    "lantern": {"hl": (190, 350), "hr": (330, 196), "lean": -3, "head": -6, "stance": 6, "prop": "lantern"},
    "trek": {"hl": (196, 306), "hr": (318, 300), "lean": 7, "head": 4, "stance": 18, "prop": "stick"},
    "cheer": {"hl": (164, 178), "hr": (348, 172), "lean": 0, "head": 8, "stance": 14, "prop": None},
}


def build_mina(expr: str = "joy", pose: str = "idle", turn: float = 0.0) -> va.CharacterModel:
    p = MINA_PAL
    ps = MINA_POSES[pose]
    ident = va.CharacterIdentity(
        name="Mina",
        archetype="cozy_game_adventurer",
        personality=["brave in small doses", "warm", "easily delighted", "stubborn"],
        narrative_role="Lantern keeper who walks the night roads of a cozy village game",
        shape_language="Rounded triangles: A-line coat and bob haircut; one sharp cowlick for spirit",
        proportions={"heads_tall": 3.0},
        palette=dict(p),
        distinctive_traits=["cowlick", "long teal scarf tail", "oversized backpack with red bedroll"],
        invariant_parts=["scarf", "coat", "cowlick", "backpack", "bedroll"],
    )
    m = va.CharacterModel(ident)
    lean, st = ps["lean"], ps["stance"]
    cx = 256.0
    hip_y = 376.0

    # backpack (behind everything)
    pack = va.GroupNode(id="backpack")
    bx = cx - 6 + lean * 0.6
    pack.children.append(P("pack_body", f"M {bx-62} {hip_y-112} C {bx-70} {hip_y-150} {bx+70} {hip_y-152} {bx+64} {hip_y-110} L {bx+60} {hip_y-30} C {bx+40} {hip_y-14} {bx-40} {hip_y-14} {bx-58} {hip_y-30} Z", p["pack"]))
    pack.children.append(P("pack_shadow", f"M {bx+20} {hip_y-140} C {bx+50} {hip_y-140} {bx+66} {hip_y-128} {bx+64} {hip_y-110} L {bx+60} {hip_y-30} C {bx+50} {hip_y-22} {bx+38} {hip_y-18} {bx+28} {hip_y-16} Z", p["pack_shadow"]))
    pack.children.append(P("bedroll", va.axial_profile_d([(bx - 66, hip_y - 152), (bx + 66, hip_y - 156)], [17, 17], cap_start="round", cap_end="round"), p["bedroll"]))
    m.add_part("backpack", pack, z_index=0)

    # legs
    for side, fx in (("l", cx - 22 - st), ("r", cx + 22 + st)):
        root = (cx + (-14 if side == "l" else 14), hip_y - 10)
        d, ik = va.limb_volume_d(root, (fx, GROUND - 14), 40, 40, radii=(12, 9, 8), bend_dir=1 if side == "r" else -1)
        leg = va.GroupNode(id=f"leg_{side}")
        leg.children.append(P(f"leg_{side}_vol", d, p["pants"]))
        ex, ey = ik["effector"]
        k = -1 if side == "l" else 1
        leg.children.append(P(f"boot_{side}", f"M {ex-12} {ey-12} L {ex+12} {ey-12} L {ex+13} {ey+2} C {ex+13+k*14} {ey+2} {ex+12+k*16} {ey+14} {ex+k*8} {ey+14} L {ex-14} {ey+14} C {ex-16} {ey+6} {ex-14} {ey} {ex-12} {ey-12} Z" if side == "r" else f"M {ex+12} {ey-12} L {ex-12} {ey-12} L {ex-13} {ey+2} C {ex-27} {ey+2} {ex-28} {ey+14} {ex-8} {ey+14} L {ex+14} {ey+14} C {ex+16} {ey+6} {ex+14} {ey} {ex+12} {ey-12} Z", p["boot"]))
        m.add_part(f"leg_{side}", leg, z_index=1)

    # coat: A-line with flared hem, lean via skew of top
    top = hip_y - 132
    sx = lean * 1.2
    coat = va.GroupNode(id="coat")
    coat_d = (
        f"M {cx-34+sx} {top} C {cx-12+sx} {top-8} {cx+12+sx} {top-8} {cx+34+sx} {top} "
        f"C {cx+46+sx*0.6} {top+40} {cx+58} {top+92} {cx+70} {hip_y+8} "
        f"C {cx+40} {hip_y+20} {cx-40} {hip_y+20} {cx-70} {hip_y+8} "
        f"C {cx-58} {top+92} {cx-46+sx*0.6} {top+40} {cx-34+sx} {top} Z"
    )
    coat.children.append(P("coat_body", coat_d, p["coat"]))
    coat.children.append(P("coat_shadow", f"M {cx+14+sx} {top+14} C {cx+40+sx*0.6} {top+40} {cx+56} {top+92} {cx+70} {hip_y+8} C {cx+52} {hip_y+16} {cx+30} {hip_y+18} {cx+14} {hip_y+18} C {cx+20} {top+90} {cx+20} {top+50} {cx+14+sx} {top+14} Z", p["coat_shadow"]))
    for i, ty in enumerate((top + 46, top + 74, top + 102)):
        coat.children.append(P(f"toggle_{i}", f"M {cx-6+sx*0.4} {ty-3} L {cx+6+sx*0.4} {ty-3} L {cx+6+sx*0.4} {ty+3} L {cx-6+sx*0.4} {ty+3} Z", p["pack_shadow"]))
    coat.children.append(P("pocket", f"M {cx-50} {hip_y-34} L {cx-22} {hip_y-34} L {cx-22} {hip_y-16} Q {cx-36} {hip_y-10} {cx-50} {hip_y-16} Z", p["coat_shadow"]))
    m.add_part("coat", coat, pivot=(cx, hip_y), z_index=2)

    # arms (sleeves) + hands
    sh_y = top + 12
    for side, shx in (("l", cx - 36 + sx), ("r", cx + 36 + sx)):
        tgt = ps["hl"] if side == "l" else ps["hr"]
        d, ik = va.limb_volume_d((shx, sh_y), tgt, 40, 38, radii=(13, 10.5, 10), bend_dir=1 if side == "r" else -1)
        arm = va.GroupNode(id=f"arm_{side}")
        arm.children.append(P(f"sleeve_{side}", d, p["coat"] if side == "l" else p["coat_shadow"]))
        jx, jy = ik["joint"]
        ex, ey = ik["effector"]
        ang = math.degrees(math.atan2(ey - jy, ex - jx))
        arm.children.append(mitten(f"hand_{side}", ex, ey, 9.5, ang, p["skin"]))
        m.add_part(f"arm_{side}", arm, z_index=5 if side == "r" else 3)
        m.add_anchor(f"grip_{side}", f"arm_{side}", (ex + math.cos(math.radians(ang)) * 7, ey + math.sin(math.radians(ang)) * 7))

    # backpack straps over the coat
    straps = va.GroupNode(id="straps")
    for k in (-1, 1):
        straps.children.append(P(f"strap_{'l' if k < 0 else 'r'}", va.axial_profile_d([(cx + k * 24 + sx, top + 2), (cx + k * 30, top + 60), (cx + k * 34, top + 104)], [5, 5, 4.5], cap_start="round", cap_end="round"), p["pack_shadow"]))
    m.add_part("straps", straps, z_index=4)

    # head
    hx, hy = cx + sx * 1.5 + turn * 6, top - 54
    tilt = (va.EXPRESSION_PRESETS[expr].head_tilt_deg if expr in va.EXPRESSION_PRESETS else 0) + ps["head"]
    head = va.GroupNode(id="head")
    # hair back mass (bob)
    head.children.append(P("hair_back", f"M {hx-60} {hy+4} C {hx-66} {hy-66} {hx+66} {hy-66} {hx+60} {hy+4} C {hx+62} {hy+34} {hx+54} {hy+50} {hx+44} {hy+52} L {hx-44} {hy+52} C {hx-54} {hy+50} {hx-62} {hy+34} {hx-60} {hy+4} Z", p["hair"]))
    head.children.append(P("neck", f"M {hx-9} {hy+38} L {hx+9} {hy+38} L {hx+10} {hy+60} L {hx-10} {hy+60} Z", p["skin_shadow"]))
    # face shape: soft egg with small chin
    fx = hx + turn * 8
    head.children.append(P("face_shape", f"M {fx-46} {hy-6} C {fx-48} {hy-50} {fx+48} {hy-50} {fx+46} {hy-6} C {fx+46} {hy+26} {fx+22} {hy+48} {fx} {hy+48} C {fx-22} {hy+48} {fx-46} {hy+26} {fx-46} {hy-6} Z", p["skin"]))
    for k in (-1, 1):
        head.children.append(va.EllipseNode(id=f"ear_{'l' if k < 0 else 'r'}", cx=fx + k * 46 - turn * 4, cy=hy + 6, rx=7, ry=9, style=S(fill=p["skin_shadow"])))
    face = va.build_face("face", fx, hy + 2, expr, MINA_FACE, scale=1.0, turn=turn)
    head.children.append(face)
    # fringe: three locks of different widths (asymmetric part), plus cowlick
    locks = [
        ([(hx - 50, hy - 2), (hx - 38, hy - 34), (hx - 6, hy - 50)], [2, 14, 4]),
        ([(hx - 18, hy - 14), (hx + 4, hy - 38), (hx + 40, hy - 46)], [2, 15, 5]),
        ([(hx + 52, hy + 4), (hx + 44, hy - 30), (hx + 14, hy - 50)], [2, 13, 5]),
    ]
    head.children.append(P("hair_cap", f"M {hx-52} {hy-18} C {hx-50} {hy-62} {hx+50} {hy-62} {hx+52} {hy-18} C {hx+20} {hy-36} {hx-20} {hy-36} {hx-52} {hy-18} Z", p["hair"]))
    for i, (sp, w) in enumerate(locks):
        head.children.append(P(f"hair_lock_{i}", va.axial_profile_d(sp, w, cap_start="pointed", cap_end="round"), p["hair"]))
    head.children.append(P("hair_shine", va.axial_profile_d([(hx - 30, hy - 42), (hx - 8, hy - 50), (hx + 14, hy - 50)], [1, 3.5, 1]), p["hair_light"]))
    head.children.append(P("cowlick", va.axial_profile_d([(hx + 4, hy - 50), (hx + 2, hy - 70), (hx + 16, hy - 82)], [5, 3, 0.8], cap_start="round"), p["hair"]))
    head.transform = va.Transform2D.rotate(tilt, hx, hy + 44)
    m.add_part("head", head, pivot=(hx, hy + 44), z_index=6)

    # scarf: wrap + flowing tail (over coat, under head)
    scarf = va.GroupNode(id="scarf")
    scarf.children.append(P("scarf_wrap", f"M {hx-36} {top-6} C {hx-30} {top-22} {hx+30} {top-22} {hx+36} {top-6} C {hx+38} {top+10} {hx-38} {top+10} {hx-36} {top-6} Z", p["scarf"]))
    tail_dx = -16 - lean * 2
    scarf.children.append(P("scarf_tail", va.axial_profile_d([(hx - 18, top - 2), (hx - 30 + tail_dx * 0.4, top + 30), (hx - 24 + tail_dx, top + 66)], [11, 10, 9], cap_start="round", cap_end="round"), p["scarf_shadow"]))
    scarf.children.append(P("scarf_fringe", f"M {hx-34+tail_dx} {top+70} L {hx-14+tail_dx} {top+70} L {hx-17+tail_dx} {top+80} L {hx-22+tail_dx} {top+72} L {hx-26+tail_dx} {top+80} L {hx-30+tail_dx} {top+72} Z", p["scarf_shadow"]))
    m.add_part("scarf", scarf, z_index=7)

    m.extras_shadow = shadow(cx, 84, "ground_shadow")  # type: ignore[attr-defined]
    gx, gy = m.anchors["grip_r"].offset
    if ps["prop"] == "lantern":
        lan = va.GroupNode(id="prop_lantern")
        lan.children.append(va.EllipseNode(id="lantern_glow", cx=gx, cy=gy + 46, rx=46, ry=46, style=S(fill=p["glow"], opacity=0.55)))
        lan.children.append(P("lantern_handle", f"M {gx-10} {gy+18} C {gx-10} {gy-6} {gx+10} {gy-6} {gx+10} {gy+18} L {gx+6} {gy+18} C {gx+6} {gy} {gx-6} {gy} {gx-6} {gy+18} Z", p["metal"]))
        lan.children.append(P("lantern_cap", f"M {gx-16} {gy+24} L {gx+16} {gy+24} L {gx+10} {gy+16} L {gx-10} {gy+16} Z", p["metal"]))
        lan.children.append(P("lantern_body", f"M {gx-14} {gy+24} L {gx+14} {gy+24} L {gx+16} {gy+62} L {gx-16} {gy+62} Z", p["lantern"]))
        lan.children.append(va.EllipseNode(id="lantern_flame", cx=gx, cy=gy + 44, rx=5, ry=9, style=S(fill="#ff9e3d")))
        lan.children.append(P("lantern_base", f"M {gx-18} {gy+62} L {gx+18} {gy+62} L {gx+16} {gy+68} L {gx-16} {gy+68} Z", p["metal"]))
        m.attach_prop(lan, "grip_r", layer_order="front")
        m.anchors["grip_r"].offset = va.Point2D(0, 0)
    elif ps["prop"] == "stick":
        stick = va.GroupNode(id="prop_stick")
        stick.children.append(P("stick", va.axial_profile_d([(gx - 6, gy - 34), (gx + 4, gy + 40), (gx + 14, GROUND - 2)], [5, 4.5, 4], cap_start="round", cap_end="round"), p["pack"]))
        stick.children.append(va.EllipseNode(id="stick_knob", cx=gx - 6, cy=gy - 36, rx=8, ry=7, style=S(fill=p["pack_shadow"])))
        m.attach_prop(stick, "grip_r", layer_order="back")
        m.anchors["grip_r"].offset = va.Point2D(0, 0)
    return m


# --------------------------------------------------------------------------- #
# C. MOSSLING — quadruped forest creature (side view)
# --------------------------------------------------------------------------- #
MOSS_PAL = {
    "body": "#86a97c",
    "body_shadow": "#678a62",
    "far": "#5c7d58",
    "belly": "#ece4c6",
    "mane": "#4d7647",
    "mane_light": "#6b9561",
    "antler": "#d9a441",
    "antler_shadow": "#b9842b",
    "nose": "#e07a6a",
    "hoof": "#3d4a3a",
    "flower": "#f2b8c6",
    "flower_core": "#f6d36b",
    "stem": "#4d7647",
}
MOSS_FACE = va.FaceStyle(
    eye_shape="round",
    eye_spacing=15,
    eye_rx=9,
    eye_ry=10,
    iris_color="#2f2a24",
    pupil_color="#120f0c",
    iris_ratio=0.8,
    lid_color=MOSS_PAL["body"],
    brow_style="tapered",
    brow_color=MOSS_PAL["mane"],
    brow_width=12,
    brow_thickness=3.4,
    brow_gap=5,
    mouth_y=24,
    mouth_width=13,
    mouth_color="#3a2b28",
    cheek_color="#f09a86",
    cheek_rx=6,
    cheek_ry=4,
    cheek_offset=(20, 13),
)
MOSS_POSES = {
    # front/rear body height, head drop, tail lift, leg offsets (front, back), prop
    "stand": {"front_y": 0, "rear_y": 0, "head_dx": 0, "head_dy": 0, "tail": 0, "fl": 0, "bl": 0, "rear_up": False, "prop": None},
    "sniff": {"front_y": 14, "rear_y": 0, "head_dx": 22, "head_dy": 70, "tail": 16, "fl": 6, "bl": -4, "rear_up": False, "prop": "flower"},
    "playbow": {"front_y": 46, "rear_y": -6, "head_dx": 18, "head_dy": 40, "tail": 34, "fl": 34, "bl": -8, "rear_up": False, "prop": None},
    "startle": {"front_y": -54, "rear_y": 8, "head_dx": -12, "head_dy": -30, "tail": -18, "fl": 0, "bl": 10, "rear_up": True, "prop": None},
}


def build_mossling(expr: str = "joy", pose: str = "stand", turn: float = 0.75) -> va.CharacterModel:
    p = MOSS_PAL
    ps = MOSS_POSES[pose]
    ident = va.CharacterIdentity(
        name="Mossling",
        archetype="fantasy_quadruped",
        personality=["shy", "playful", "nosy about flowers"],
        narrative_role="Forest guardian sprout that follows the hero and finds hidden paths",
        shape_language="Round soft body and paws (gentle) + angular leaf antlers and leaf-tip tail (wild)",
        proportions={"head_to_body": 0.55},
        palette=dict(p),
        distinctive_traits=["scalloped moss mane down the spine", "ochre leaf antlers", "leaf-tipped tail"],
        invariant_parts=["mane_base", "antler_0", "antler_1", "belly", "nose", "tail_leaf"],
    )
    m = va.CharacterModel(ident)
    base = 360.0
    fy, ry = base - 18 + ps["front_y"], base - 10 + ps["rear_y"]
    rear = (190.0, ry)
    chest = (300.0, fy)
    mid = ((rear[0] + chest[0]) / 2, (rear[1] + chest[1]) / 2 - 6)
    neck = (chest[0] + 26 + ps["head_dx"] * 0.4, chest[1] - 42 + ps["head_dy"] * 0.5)
    head_c = (chest[0] + 52 + ps["head_dx"], chest[1] - 86 + ps["head_dy"])

    # far legs (behind body, darker)
    def leg(lid: str, root, foot, fill, bend):
        d, ik = va.limb_volume_d(root, foot, 34, 36, radii=(15, 10, 9), bend_dir=bend)
        g = va.GroupNode(id=lid)
        g.children.append(P(f"{lid}_vol", d, fill))
        ex, ey = ik["effector"]
        g.children.append(va.EllipseNode(id=f"{lid}_paw", cx=ex + 4, cy=ey + 2, rx=12, ry=8, style=S(fill=p["hoof"])))
        return g

    front_foot_x = chest[0] + 6 + ps["fl"]
    if ps["rear_up"]:
        far_front = leg("leg_front_far", (chest[0] - 6, chest[1] + 10), (chest[0] + 40, chest[1] + 30), p["far"], 1)
        near_front = leg("leg_front_near", (chest[0] + 6, chest[1] + 14), (chest[0] + 48, chest[1] + 44), p["body"], 1)
    else:
        far_front = leg("leg_front_far", (chest[0] - 4, chest[1] + 8), (front_foot_x + 18, GROUND - 8), p["far"], -1)
        near_front = leg("leg_front_near", (chest[0] + 4, chest[1] + 14), (front_foot_x - 4, GROUND - 8), p["body"], -1)
    far_back = leg("leg_back_far", (rear[0] + 10, rear[1] + 8), (rear[0] + 22 + ps["bl"], GROUND - 8), p["far"], 1)
    near_back = leg("leg_back_near", (rear[0], rear[1] + 14), (rear[0] - 2 + ps["bl"], GROUND - 8), p["body"], 1)
    m.add_part("leg_front_far", far_front, z_index=0)
    m.add_part("leg_back_far", far_back, z_index=0)

    # tail: fluffy tapering volume curling up, with a leaf tip
    tl = ps["tail"]
    tail_pts = [[rear[0] - 20, rear[1] - 18, 15], [rear[0] - 50, rear[1] - 30 - tl * 0.4, 17], [rear[0] - 70, rear[1] - 66 - tl, 13], [rear[0] - 58, rear[1] - 96 - tl * 1.2, 8]]
    tail = va.GroupNode(id="tail")
    tail.children.append(P("tail_vol", va.spine_volume_d(tail_pts), p["body"]))
    tx, ty = tail_pts[-1][0], tail_pts[-1][1]
    tail.children.append(P("tail_leaf", va.axial_profile_d([(tx, ty + 6), (tx + 10, ty - 14), (tx + 30, ty - 30)], [6, 12, 0.5], cap_start="round", cap_end="pointed"), p["mane"]))
    m.add_part("tail", tail, pivot=(rear[0] - 20, rear[1] - 18), z_index=1)

    # body: continuous spine volume rump -> chest -> neck
    body = va.GroupNode(id="body")
    spine = [[rear[0] - 10, rear[1] - 10, 40], [mid[0], mid[1], 44], [chest[0], chest[1] - 8, 42], [neck[0], neck[1], 24]]
    body.children.append(P("body_vol", va.spine_volume_d(spine), p["body"]))
    # belly plane (lighter, lineless) and lower shadow
    body.children.append(P("belly", va.axial_profile_d([(rear[0] + 10, rear[1] + 22), (mid[0], mid[1] + 34), (chest[0] + 6, chest[1] + 22)], [6, 13, 8], cap_start="round", cap_end="round"), p["belly"]))
    body.children.append(P("chest_tuft", va.axial_profile_d([(chest[0] + 10, chest[1] - 22), (chest[0] + 34, chest[1] - 2), (chest[0] + 22, chest[1] + 20)], [4, 14, 2], cap_start="round", cap_end="pointed"), p["belly"]))
    # scalloped moss mane down the spine: continuous base ribbon + overlapping lobes
    body.children.append(P("mane_base", va.axial_profile_d([(neck[0] + 4, neck[1] - 14), (mid[0], mid[1] - 40), (rear[0] - 4, rear[1] - 40)], [10, 14, 6], cap_start="round", cap_end="round"), p["mane"]))
    for i in range(7):
        u = i / 6
        x = neck[0] - 6 + (rear[0] - neck[0] + 6) * u
        y = (neck[1] - 18) + ((rear[1] - 44) - (neck[1] - 18)) * u - math.sin(u * math.pi) * 12
        r = 18 - 6 * u
        body.children.append(va.EllipseNode(id=f"mane_{i}", cx=x, cy=y, rx=r * 1.25, ry=r, style=S(fill=p["mane"] if i % 2 == 0 else p["mane_light"])))
    for i, (fx, fyy) in enumerate(((0.3, -8), (0.72, -2))):
        x = neck[0] + (rear[0] - neck[0]) * fx
        y = neck[1] - 30 + ((rear[1] - 50) - (neck[1] - 30)) * fx + fyy
        body.children.append(va.EllipseNode(id=f"mane_flower_{i}", cx=x, cy=y, rx=5, ry=5, style=S(fill=p["flower"])))
        body.children.append(va.EllipseNode(id=f"mane_flower_core_{i}", cx=x, cy=y, rx=2, ry=2, style=S(fill=p["flower_core"])))
    m.add_part("body", body, pivot=mid, z_index=2)
    m.add_part("leg_back_near", near_back, z_index=3)
    m.add_part("leg_front_near", near_front, z_index=3)

    # head: soft rounded skull + muzzle, leaf ears, antlers, 3/4 face
    hx, hy = head_c
    tilt = (va.EXPRESSION_PRESETS[expr].head_tilt_deg if expr in va.EXPRESSION_PRESETS else 0) + (12 if ps["head_dy"] > 50 else 0)
    head = va.GroupNode(id="head")
    for k, (ang, fill) in enumerate(((-150, p["far"]), (-30, p["body_shadow"]))):
        a = math.radians(ang)
        ex0, ey0 = hx + math.cos(a) * 30, hy - 26
        tip = (ex0 + math.cos(a) * 34, ey0 + math.sin(a) * 22 - 10)
        head.children.append(P(f"ear_{k}", va.axial_profile_d([(ex0, ey0 + 6), ((ex0 + tip[0]) / 2, (ey0 + tip[1]) / 2 - 4), tip], [8, 11, 0.5], cap_start="round", cap_end="pointed"), fill))
    for k, sx_ in enumerate((-12, 14)):
        bx, by = hx + sx_, hy - 40
        fill = p["antler_shadow"] if k == 0 else p["antler"]
        head.children.append(P(f"antler_{k}", va.axial_profile_d([(bx, by + 8), (bx + sx_ * 0.2, by - 18), (bx + sx_ * 0.6, by - 38)], [4, 3.5, 1.5], cap_start="round", cap_end="round"), fill))
        head.children.append(P(f"antler_leaf_{k}", va.axial_profile_d([(bx + sx_ * 0.6, by - 36), (bx + sx_ * 0.6 + 8 * (1 if sx_ > 0 else -1), by - 52), (bx + sx_ * 0.6 + 4 * (1 if sx_ > 0 else -1), by - 68)], [2, 8, 0.5], cap_start="round", cap_end="pointed"), fill))
        head.children.append(P(f"antler_twig_{k}", va.axial_profile_d([(bx + sx_ * 0.15, by - 14), (bx + sx_ * 0.15 + 12 * (1 if sx_ > 0 else -1), by - 24)], [2.5, 1.2], cap_start="round", cap_end="round"), fill))
    head.children.append(va.EllipseNode(id="skull", cx=hx, cy=hy, rx=44, ry=38, style=S(fill=p["body"])))
    head.children.append(va.EllipseNode(id="muzzle", cx=hx + 20, cy=hy + 18, rx=26, ry=18, style=S(fill=p["belly"])))
    head.children.append(va.EllipseNode(id="nose", cx=hx + 40, cy=hy + 10, rx=7, ry=5.5, style=S(fill=p["nose"])))
    head.children.append(va.build_face("face", hx + 10, hy - 6, expr, MOSS_FACE, scale=1.0, turn=turn))
    head.children.append(P("forelock", va.axial_profile_d([(hx - 26, hy - 34), (hx - 4, hy - 42), (hx + 12, hy - 30)], [3, 9, 1], cap_start="round"), p["mane"]))
    head.transform = va.Transform2D.rotate(tilt, neck[0], neck[1])
    m.add_part("head", head, pivot=neck, z_index=4)
    m.add_anchor("mouth", "head", (hx + 34, hy + 28))

    m.extras_shadow = shadow(250, 118, "ground_shadow")  # type: ignore[attr-defined]
    if ps["prop"] == "flower":
        nx_, ny_ = rot(hx + 40, hy + 14, neck[0], neck[1], tilt)
        fx_, fy_ = nx_ + 2, ny_ + 66
        fl = va.GroupNode(id="prop_flower")
        fl.children.append(P("flower_stem", va.axial_profile_d([(fx_, fy_), (fx_ - 4, fy_ - 30), (fx_ + 2, fy_ - 58)], [2.5, 2.5, 2], cap_start="round", cap_end="round"), p["stem"]))
        fl.children.append(P("flower_leaf", va.axial_profile_d([(fx_ - 2, fy_ - 24), (fx_ + 12, fy_ - 34), (fx_ + 26, fy_ - 32)], [1, 6, 0.5]), p["stem"]))
        for i in range(5):
            a = math.tau * i / 5
            fl.children.append(va.EllipseNode(id=f"petal_{i}", cx=fx_ + 2 + math.cos(a) * 9, cy=fy_ - 60 + math.sin(a) * 9, rx=7, ry=7, style=S(fill=p["flower"])))
        fl.children.append(va.EllipseNode(id="flower_core", cx=fx_ + 2, cy=fy_ - 60, rx=5, ry=5, style=S(fill=p["flower_core"])))
        m.add_part("prop_flower", fl, z_index=5)
    return m


# --------------------------------------------------------------------------- #
# D. PUFF — tiny pastry-chef ghost
# --------------------------------------------------------------------------- #
PUFF_PAL = {
    "body": "#fbf4ec",
    "body_shadow": "#e6d9ea",
    "hat": "#ffffff",
    "hat_shadow": "#dcd6ea",
    "band": "#f06c84",
    "apron": "#f06c84",
    "apron_shadow": "#d14f6a",
    "cream": "#fff7e8",
    "cake": "#d9965b",
    "cake_shadow": "#b8743e",
    "berry": "#e2475f",
    "tray": "#b9b3c9",
    "whisk": "#9aa0b4",
    "bowl": "#7fb8c9",
    "bowl_shadow": "#5f98aa",
}
PUFF_FACE = va.FaceStyle(
    eye_shape="bead",
    eye_spacing=22,
    eye_rx=10,
    eye_ry=10,
    sclera=False,
    pupil_color="#2a2236",
    lid_color=PUFF_PAL["body"],
    brow_style="tapered",
    brow_color="#b9a9c9",
    brow_width=12,
    brow_thickness=3.2,
    brow_gap=7,
    mouth_y=22,
    mouth_width=16,
    mouth_color="#5a2a3e",
    tongue_color="#f58aa0",
    cheek_color="#f7a6b8",
    cheek_rx=9,
    cheek_ry=5.5,
    cheek_offset=(32, 12),
)
PUFF_POSES = {
    "float": {"hl": (150, 300), "hr": (362, 296), "lean": 0, "bob": 0, "tail": 0, "prop": None, "hat": -8},
    "whisk": {"hl": (220, 338), "hr": (286, 330), "lean": 6, "bob": 6, "tail": 10, "prop": "whisk", "hat": -14},
    "serve": {"hl": (196, 248), "hr": (330, 236), "lean": -6, "bob": -12, "tail": -12, "prop": "tray", "hat": -4},
    "boo": {"hl": (150, 190), "hr": (362, 186), "lean": 0, "bob": -20, "tail": 18, "prop": None, "hat": 10},
}


def build_puff(expr: str = "joy", pose: str = "float", turn: float = 0.0) -> va.CharacterModel:
    p = PUFF_PAL
    ps = PUFF_POSES[pose]
    ident = va.CharacterIdentity(
        name="Puff",
        archetype="pastry_chef_ghost",
        personality=["fussy perfectionist", "sweet", "gets flustered when a cake fails"],
        narrative_role="Runs a café at night; the player's first customer-friend",
        shape_language="Soft teardrop body with a curling scalloped tail (whimsy) + tall leaning toque (pride)",
        proportions={"hat_to_body": 0.45},
        palette=dict(p),
        distinctive_traits=["tall toque worn askew", "curling scalloped tail", "pink apron"],
        invariant_parts=["hat", "apron", "apron_heart", "ghost_body"],
    )
    m = va.CharacterModel(ident)
    lean, bob, tl = ps["lean"], ps["bob"], ps["tail"]
    cx, top = 256.0 + lean, 178.0 + bob
    body_d = (
        va.PathBuilder()
        .move_to((cx - 82, top + 92))
        .cubic_to((cx - 88, top - 6), (cx + 88, top - 6), (cx + 82, top + 92))
        .cubic_to((cx + 80, top + 160), (cx + 70, top + 200), (cx + 40, top + 216))
        .quad_to((cx + 28, top + 236 + tl * 0.3), (cx + 10, top + 214))
        .quad_to((cx - 6, top + 238 + tl * 0.4), (cx - 22, top + 216))
        .quad_to((cx - 40, top + 238 + tl * 0.5), (cx - 54, top + 214))
        .cubic_to((cx - 76, top + 232 + tl), (cx - 112, top + 232 + tl), (cx - 122, top + 200 + tl))
        .cubic_to((cx - 104, top + 206 + tl), (cx - 88, top + 190), (cx - 84, top + 160))
        .cubic_to((cx - 82, top + 140), (cx - 82, top + 112), (cx - 82, top + 92))
        .close()
        .to_d()
    )
    body = va.GroupNode(id="body")
    body.children.append(P("ghost_body", body_d, p["body"]))
    body.children.append(
        P(
            "ghost_shadow",
            f"M {cx+50} {top+40} C {cx+78} {top+70} {cx+84} {top+130} {cx+76} {top+170} C {cx+68} {top+200} {cx+52} {top+212} {cx+40} {top+216} "
            f"Q {cx+28} {top+236+tl*0.3} {cx+10} {top+214} C {cx+46} {top+190} {cx+64} {top+120} {cx+50} {top+40} Z",
            p["body_shadow"],
        )
    )
    # apron: bib + skirt shape, with a heart
    ay = top + 136
    body.children.append(P("apron", f"M {cx-24} {ay} L {cx+24} {ay} L {cx+27} {ay+22} C {cx+44} {ay+26} {cx+48} {ay+52} {cx+40} {ay+62} C {cx+14} {ay+68} {cx-14} {ay+68} {cx-40} {ay+62} C {cx-48} {ay+52} {cx-44} {ay+26} {cx-27} {ay+22} Z", p["apron"]))
    body.children.append(P("apron_shadow", f"M {cx+14} {ay+22} L {cx+27} {ay+22} C {cx+44} {ay+26} {cx+48} {ay+52} {cx+40} {ay+62} C {cx+32} {ay+64} {cx+26} {ay+65} {cx+20} {ay+66} C {cx+26} {ay+50} {cx+22} {ay+34} {cx+14} {ay+22} Z", p["apron_shadow"]))
    body.children.append(P("apron_heart", f"M {cx} {ay+26} C {cx-3} {ay+18} {cx-12} {ay+18} {cx-11} {ay+28} C {cx-9} {ay+34} {cx-3} {ay+37} {cx} {ay+40} C {cx+3} {ay+37} {cx+9} {ay+34} {cx+11} {ay+28} C {cx+12} {ay+18} {cx+3} {ay+18} {cx} {ay+26} Z", p["cream"]))
    body.children.append(va.build_face("face", cx + turn * 14, top + 84, expr, PUFF_FACE, scale=1.3, turn=turn))
    m.add_part("body", body, pivot=(cx, top + 120), z_index=2)

    # stubby noodle arms grown from the body
    for side, shx in (("l", cx - 70), ("r", cx + 70)):
        tgt = ps["hl"] if side == "l" else ps["hr"]
        tgt = (tgt[0] + lean, tgt[1] + bob)
        d, ik = va.limb_volume_d((shx, top + 112), tgt, 30, 28, radii=(14, 10, 10), bend_dir=1 if side == "r" else -1)
        arm = va.GroupNode(id=f"arm_{side}")
        arm.children.append(P(f"arm_{side}_vol", d, p["body"] if side == "l" else p["body_shadow"]))
        ex, ey = ik["effector"]
        arm.children.append(va.EllipseNode(id=f"hand_{side}", cx=ex, cy=ey, rx=12, ry=11, style=S(fill=p["body"])))
        m.add_part(f"arm_{side}", arm, z_index=3 if side == "r" else 1)
        m.add_anchor(f"grip_{side}", f"arm_{side}", (ex, ey))

    # toque: puffy crown (three lobes) + band, worn askew
    hx, hy = cx + 10, top + 36
    hat = va.GroupNode(id="hat")
    hat.children.append(P("hat_band", f"M {hx-40} {hy} L {hx+40} {hy} L {hx+38} {hy-24} L {hx-38} {hy-24} Z", p["hat"]))
    for i, (dx, dy, r) in enumerate(((-28, -46, 30), (26, -48, 30), (0, -74, 34))):
        hat.children.append(va.EllipseNode(id=f"hat_puff_{i}", cx=hx + dx, cy=hy + dy, rx=r, ry=r * 0.9, style=S(fill=p["hat"])))
    hat.children.append(P("hat_pleat_shadow", f"M {hx+10} {hy-24} C {hx+40} {hy-30} {hx+60} {hy-50} {hx+50} {hy-72} C {hx+46} {hy-50} {hx+30} {hy-34} {hx+10} {hy-24} Z", p["hat_shadow"]))
    hat.children.append(P("hat_stripe", f"M {hx-40} {hy-4} L {hx+40} {hy-4} L {hx+40} {hy-12} L {hx-40} {hy-12} Z", p["band"]))
    hat.transform = va.Transform2D.rotate(ps["hat"], hx, hy)
    m.add_part("hat", hat, pivot=(hx, hy), z_index=4)

    m.extras_shadow = shadow(cx, 70, "ground_shadow", opacity=0.08)  # type: ignore[attr-defined]
    if ps["prop"] == "tray":
        gx, gy = m.anchors["grip_r"].offset
        tray = va.GroupNode(id="prop_tray")
        tray.children.append(P("tray", f"M {gx-46} {gy-6} L {gx+46} {gy-6} L {gx+40} {gy+4} L {gx-40} {gy+4} Z", p["tray"]))
        tray.children.append(P("cupcake_cup", f"M {gx-20} {gy-6} L {gx+20} {gy-6} L {gx+24} {gy-32} L {gx-24} {gy-32} Z", p["cake"]))
        tray.children.append(P("cupcake_cup_shadow", f"M {gx+6} {gy-6} L {gx+20} {gy-6} L {gx+24} {gy-32} L {gx+10} {gy-32} Z", p["cake_shadow"]))
        tray.children.append(P("cupcake_cream", f"M {gx-28} {gy-30} C {gx-34} {gy-52} {gx-10} {gy-56} {gx-6} {gy-60} C {gx+2} {gy-76} {gx+22} {gy-64} {gx+18} {gy-54} C {gx+34} {gy-52} {gx+32} {gy-32} {gx+28} {gy-30} Z", p["cream"]))
        tray.children.append(va.EllipseNode(id="cupcake_berry", cx=gx + 6, cy=gy - 70, rx=8, ry=7, style=S(fill=p["berry"])))
        m.attach_prop(tray, "grip_r", layer_order="front")
        m.anchors["grip_r"].offset = va.Point2D(0, 0)
    elif ps["prop"] == "whisk":
        lx, ly = m.anchors["grip_l"].offset
        rx_, ry_ = m.anchors["grip_r"].offset
        bowl = va.GroupNode(id="prop_bowl")
        bx, by = (lx + rx_) / 2, max(ly, ry_) + 10
        whisk = va.GroupNode(id="prop_whisk")
        whisk.children.append(P("whisk_handle", va.axial_profile_d([(rx_ + 4, ry_ - 6), (rx_ - 10, ry_ + 24)], [4, 4], cap_start="round", cap_end="round"), p["whisk"]))
        for i in range(3):
            whisk.children.append(P(f"whisk_loop_{i}", va.axial_profile_d([(rx_ - 10, ry_ + 22), (rx_ - 24 + i * 7, ry_ + 44), (rx_ - 16 + i * 4, ry_ + 56)], [1.4, 2.2, 1.4], cap_start="round", cap_end="round"), p["whisk"]))
        bowl.children.append(P("bowl", f"M {bx-50} {by+18} L {bx+50} {by+18} C {bx+48} {by+62} {bx-48} {by+62} {bx-50} {by+18} Z", p["bowl"]))
        bowl.children.append(P("bowl_shadow", f"M {bx+18} {by+18} L {bx+50} {by+18} C {bx+48} {by+50} {bx+30} {by+60} {bx+6} {by+61} C {bx+22} {by+50} {bx+24} {by+32} {bx+18} {by+18} Z", p["bowl_shadow"]))
        bowl.children.append(va.EllipseNode(id="batter", cx=bx, cy=by + 18, rx=46, ry=8, style=S(fill=p["cream"])))
        m.add_part("prop_whisk", whisk, z_index=5)
        m.add_part("prop_bowl", bowl, z_index=6)
    return m


# --------------------------------------------------------------------------- #
# Validation sheet generation
# --------------------------------------------------------------------------- #

CAST = {
    "a_nibs": {
        "title": "A. Nibs - commercial vector-plotter robot",
        "fn": build_nibs,
        "bg": ("#f6efe2", "#eadfcb"),
        "main": ("joy", "idle", 0.0),
        "expressions": ["joy", "surprise", "determination"],
        "expr_pose": "idle",
        "poses": [("joy", "wave", 0.0), ("determination", "draw", 0.0), ("joy", "leap", 0.0)],
        "alt": ("curious", "idle", 0.6),
    },
    "b_mina": {
        "title": "B. Mina - cozy game adventurer",
        "fn": build_mina,
        "bg": ("#e9eef2", "#d5dde3"),
        "main": ("joy", "idle", 0.0),
        "expressions": ["joy", "sadness", "determination"],
        "expr_pose": "idle",
        "poses": [("surprise", "lantern", 0.0), ("determination", "trek", 0.0), ("joy", "cheer", 0.0)],
        "alt": ("curious", "idle", 0.6),
    },
    "c_mossling": {
        "title": "C. Mossling - quadruped forest creature",
        "fn": build_mossling,
        "bg": ("#f3efe0", "#e2dcc4"),
        "main": ("joy", "stand", 0.75),
        "expressions": ["curious", "shy", "surprise"],
        "expr_pose": "stand",
        "poses": [("curious", "sniff", 0.75), ("joy", "playbow", 0.75), ("surprise", "startle", 0.75)],
        "alt": None,
    },
    "d_puff": {
        "title": "D. Puff - pastry-chef ghost",
        "fn": build_puff,
        "bg": ("#2e2440", "#3d3052"),
        "main": ("joy", "float", 0.0),
        "expressions": ["joy", "sadness", "determination"],
        "expr_pose": "float",
        "poses": [("determination", "whisk", 0.0), ("joy", "serve", 0.0), ("surprise", "boo", 0.0)],
        "alt": ("curious", "float", 0.5),
    },
}


def main() -> None:
    import io
    import json
    from pathlib import Path

    import resvg_py
    from PIL import Image, ImageDraw

    out = Path(__file__).resolve().parent
    tile = 384
    report: dict[str, dict] = {}
    sheets: list[tuple[str, Image.Image]] = []

    def raster(sc: va.Scene) -> Image.Image:
        img = Image.open(io.BytesIO(resvg_py.svg_to_bytes(svg_string=sc.to_svg()))).convert("RGB")
        return img.resize((tile, tile), Image.LANCZOS)

    for key, spec in CAST.items():
        cdir = out / key
        cdir.mkdir(parents=True, exist_ok=True)
        fn, (bg, ground) = spec["fn"], spec["bg"]
        tiles: list[tuple[str, Image.Image]] = []

        def emit(name: str, label: str, model: va.CharacterModel, *, silhouette: bool = False, bg=bg, ground=ground, cdir=cdir, tiles=tiles) -> None:
            sc = model.to_silhouette_scene(width=512, height=512, background="#f4f1ea") if silhouette else scene_of(model, bg=bg, ground=ground)
            sc.save_svg(cdir / f"{name}.svg")
            img = raster(sc)
            img.save(cdir / f"{name}.png")
            tiles.append((label, img))

        e, p, t = spec["main"]
        main_model = fn(e, p, t)
        emit("01_main", "main", main_model)
        emit("02_silhouette", "silhouette", main_model, silhouette=True)
        for i, ex in enumerate(spec["expressions"]):
            emit(f"03_expr_{i}_{ex}", f"expr: {ex}", fn(ex, spec["expr_pose"], spec["main"][2]))
        for i, (ex, pose, tt) in enumerate(spec["poses"]):
            emit(f"04_pose_{i}_{pose}", f"pose: {pose}", fn(ex, pose, tt))
        if spec["alt"]:
            ex, pose, tt = spec["alt"]
            emit("05_alt_view_three_quarter", "alt view (3/4)", fn(ex, pose, tt))
        audit = va.audit_character_structure(main_model)
        (cdir / "identity.json").write_text(json.dumps(main_model.identity.to_dict(), indent=2), encoding="utf-8")
        report[key] = {"tiles": len(tiles), "objective_errors": len(audit.get("objective_errors", [])), "heuristic_warnings": len(audit.get("heuristic_warnings", []))}

        cols = 5
        rows = (len(tiles) + cols - 1) // cols
        sheet = Image.new("RGB", (cols * tile + (cols + 1) * 12, rows * (tile + 28) + 60 + 12), "#1b1d24")
        dr = ImageDraw.Draw(sheet)
        dr.text((14, 18), spec["title"], fill="#f4f1ea")
        for i, (label, img) in enumerate(tiles):
            x = 12 + (i % cols) * (tile + 12)
            y = 60 + (i // cols) * (tile + 28)
            sheet.paste(img, (x, y))
            dr.text((x + 4, y + tile + 6), label, fill="#c9c6d6")
        sheet.save(out / f"sheet_{key}.png")
        sheets.append((spec["title"], tiles[0][1]))

    # overview: main view of each character
    ov = Image.new("RGB", (4 * tile + 5 * 12, tile + 100), "#1b1d24")
    dr = ImageDraw.Draw(ov)
    dr.text((14, 18), "PHASE 05 (corrective revision) - four original lineless characters", fill="#f4f1ea")
    for i, (title, img) in enumerate(sheets):
        x = 12 + i * (tile + 12)
        ov.paste(img, (x, 56))
        dr.text((x + 4, 56 + tile + 8), title, fill="#c9c6d6")
    ov.save(out / "master_contact_sheet.png")
    (out / "audit_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report))


if __name__ == "__main__":
    main()
