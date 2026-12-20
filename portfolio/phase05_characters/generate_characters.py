"""Generate Phase 05 visual validation: 4 original lineless characters (A: Kiko Robot, B: Mina Adventurer,
C: Mossling Quadruped, D: Puff Pastry Ghost), each with full-body, silhouette, 3 expressions, 3 poses
with prop interaction, alternative views for A & B, individual sheets, and a master overview sheet.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw

import vectorai as va

OUT_DIR = Path(__file__).resolve().parent


def _render_png(scene: va.Scene, svg_path: Path, png_path: Path, width: int = 384) -> None:
    va.export_svg(scene, svg_path)
    subprocess.run(
        [sys.executable, "-m", "vectorai", "preview", str(svg_path), "-o", str(png_path), "--width", str(width)],
        check=True,
        capture_output=True,
    )


def _build_face_group(
    prefix: str,
    cx: float,
    cy: float,
    expr: str,
    *,
    eye_color: str = "#1e2630",
    sclera_color: str | None = "#ffffff",
    mouth_color: str = "#7c362c",
    cheek_color: str = "#e88d7a",
    scale: float = 1.0,
) -> va.GroupNode:
    """Build multi-component facial expression (eyes, eyelids, brows, mouth, cheeks)."""
    grp = va.GroupNode(id=f"{prefix}_face_{expr}")
    dx = 26 * scale
    for side, sx in (("l", cx - dx), ("r", cx + dx)):
        if sclera_color:
            ry = (11 if expr != "surprise" else 14) * scale
            if expr == "determination":
                ry = 8.5 * scale
            grp.children.append(va.EllipseNode(id=f"{prefix}_sc_{side}", cx=sx, cy=cy, rx=12 * scale, ry=ry, style=va.Style(fill=sclera_color)))
        if expr == "joy":
            # Happy curved eyes
            d_eye = va.PathBuilder().move_to((sx - 10 * scale, cy + 2 * scale)).quad_to((sx, cy - 11 * scale), (sx + 10 * scale, cy + 2 * scale)).to_d()
            grp.children.append(va.PathNode(id=f"{prefix}_eye_{side}", d=d_eye, style=va.Style(fill="none", stroke=eye_color, stroke_width=4.5 * scale, stroke_linecap="round")))
        else:
            r_iris = (7.5 if expr != "surprise" else 6.0) * scale
            grp.children.append(va.CircleNode(id=f"{prefix}_eye_{side}", cx=sx, cy=cy, r=r_iris, style=va.Style(fill=eye_color)))
            grp.children.append(va.CircleNode(id=f"{prefix}_hl_{side}", cx=sx + 2.5 * scale, cy=cy - 2.5 * scale, r=2.4 * scale, style=va.Style(fill="#ffffff")))

        # Expressive brows
        by = cy - (18 if expr != "surprise" else 24) * scale
        if expr == "determination":
            tilt = 7 * scale if side == "l" else -7 * scale
        elif expr == "surprise":
            tilt = -4 * scale if side == "l" else 4 * scale
        else:
            tilt = -2 * scale if side == "l" else 2 * scale
        brow_d = va.PathBuilder().move_to((sx - 13 * scale, by - tilt * 0.5)).quad_to((sx, by - 4 * scale), (sx + 13 * scale, by + tilt * 0.5)).to_d()
        grp.children.append(va.PathNode(id=f"{prefix}_brow_{side}", d=brow_d, style=va.Style(fill="none", stroke=eye_color, stroke_width=4.0 * scale, stroke_linecap="round")))

        # Cheeks
        op = 0.55 if expr == "joy" else 0.25
        grp.children.append(va.EllipseNode(id=f"{prefix}_chk_{side}", cx=sx + (-10 if side == "l" else 10) * scale, cy=cy + 16 * scale, rx=10 * scale, ry=6 * scale, style=va.Style(fill=cheek_color, opacity=op)))

    # Mouth
    my = cy + 24 * scale
    if expr == "joy":
        m_d = va.PathBuilder().move_to((cx - 16 * scale, my - 2 * scale)).quad_to((cx, my + 18 * scale), (cx + 16 * scale, my - 2 * scale)).close().to_d()
        grp.children.append(va.PathNode(id=f"{prefix}_mouth", d=m_d, style=va.Style(fill=mouth_color)))
    elif expr == "surprise":
        grp.children.append(va.EllipseNode(id=f"{prefix}_mouth", cx=cx, cy=my + 4 * scale, rx=8 * scale, ry=11 * scale, style=va.Style(fill=mouth_color)))
    else:
        m_d = va.PathBuilder().move_to((cx - 14 * scale, my + 3 * scale)).quad_to((cx, my - 3 * scale), (cx + 14 * scale, my + 1 * scale)).to_d()
        grp.children.append(va.PathNode(id=f"{prefix}_mouth", d=m_d, style=va.Style(fill="none", stroke=mouth_color, stroke_width=4.2 * scale, stroke_linecap="round")))
    return grp


# ---------------------------------------------------------------------------
# A. Kiko — Charismatic Commercial Robot Mascot
# ---------------------------------------------------------------------------
def build_kiko(expr: str = "joy", view: str = "front") -> va.CharacterModel:
    teal = va.build_material_ramp("#2e7d8a")
    coral = va.build_material_ramp("#e86a4a")
    cream = va.build_material_ramp("#f3ede0")
    ident = va.CharacterIdentity(
        name="Kiko",
        archetype="commercial_robot_mascot",
        personality=["energetic", "helpful", "playful"],
        shape_language="tapered_capsule_chassis_with_asymmetric_antenna",
        palette={"teal": teal["base"], "coral": coral["base"], "cream": cream["base"], "visor": "#16222e"},
        distinctive_traits=["LED_visor_face", "asymmetric_fin_antenna", "hover_thruster"],
        invariant_parts=["torso", "head", "arm_l", "arm_r"],
    )
    m = va.CharacterModel(ident)
    vx = 18 if view == "three_quarter" else 0

    # Hover thruster glow + tapered lower chassis
    thruster = va.GroupNode(id="kiko_thruster_g", children=[
        va.EllipseNode(id="kiko_glow", cx=256, cy=426, rx=46, ry=14, style=va.Style(fill="#f4c152", opacity=0.45)),
        va.PathNode(id="kiko_nozzle", d=va.axial_profile_d([(256, 368), (256, 404)], [38, 22], cap_start="flat", cap_end="flat"), style=va.Style(fill="#22313f")),
    ])
    m.add_part("thruster", thruster, pivot=(256, 370), z_index=5)

    # Torso
    torso_d = va.axial_profile_d([(256, 250), (256, 310), (256, 374)], [54, 68, 42], cap_start="flat", cap_end="flat")
    torso_g = va.GroupNode(id="kiko_torso_g", children=[
        va.PathNode(id="kiko_torso", d=torso_d, style=va.Style(fill=cream["base"])),
        va.RectNode(id="kiko_chest_badge", x=226 + vx * 0.4, y=282, width=60, height=34, rx=12, style=va.Style(fill=teal["base"])),
        va.CircleNode(id="kiko_core_dot", cx=256 + vx * 0.4, cy=299, r=9, style=va.Style(fill=coral["base"])),
    ])
    m.add_part("torso", torso_g, pivot=(256, 310), z_index=10)

    # Head with visor & asymmetric antenna
    head_g = va.GroupNode(id="kiko_head_g", children=[
        va.PathNode(id="kiko_ant_stem", d=va.axial_profile_d([(296, 134), (318, 96), (332, 82)], [7, 5, 3]), style=va.Style(fill=coral["base"])),
        va.CircleNode(id="kiko_ant_tip", cx=334, cy=78, r=10, style=va.Style(fill="#f4c152")),
        va.RectNode(id="kiko_ear_l", x=162, y=166, width=20, height=44, rx=10, style=va.Style(fill=coral["base"])),
        va.RectNode(id="kiko_ear_r", x=330, y=166, width=20, height=44, rx=10, style=va.Style(fill=coral["base"])),
        va.RectNode(id="kiko_shell", x=176, y=128, width=160, height=114, rx=42, style=va.Style(fill=teal["base"])),
        va.RectNode(id="kiko_visor", x=192 + vx * 0.5, y=146, width=128, height=78, rx=28, style=va.Style(fill="#16222e")),
        _build_face_group("kiko", 256 + vx * 0.6, 180, expr, eye_color="#5ce1e6", sclera_color=None, mouth_color="#5ce1e6", cheek_color="#e86a4a", scale=0.9),
    ])
    m.add_part("head", head_g, parent_id="torso", pivot=(256, 240), z_index=20)

    # Articulated arms
    arm_l = va.PathNode(id="kiko_arm_l", d=va.axial_profile_d([(196, 276), (156, 306), (144, 344)], [15, 13, 16]), style=va.Style(fill=teal["shadow_primary"]))
    arm_r = va.PathNode(id="kiko_arm_r", d=va.axial_profile_d([(316, 276), (356, 304), (368, 340)], [15, 13, 16]), style=va.Style(fill=teal["base"]))
    m.add_part("arm_l", arm_l, parent_id="torso", pivot=(196, 276), z_index=15)
    m.add_part("arm_r", arm_r, parent_id="torso", pivot=(316, 276), z_index=25)
    m.add_anchor("hand_r", "arm_r", offset=(374, 336))
    return m


# ---------------------------------------------------------------------------
# B. Mina — Cozy Game Young Adventurer
# ---------------------------------------------------------------------------
def build_mina(expr: str = "joy", view: str = "front") -> va.CharacterModel:
    skin = va.build_material_ramp("#f2ba9a")
    hair = va.build_material_ramp("#2b2638")
    poncho = va.build_material_ramp("#d4623f")
    scarf = va.build_material_ramp("#ebb34b")
    boots = va.build_material_ramp("#4e392f")
    ident = va.CharacterIdentity(
        name="Mina",
        archetype="cozy_game_adventurer",
        personality=["warm", "curious", "brave"],
        shape_language="flowing_poncho_triangle_with_sweeping_ponytail",
        palette={"poncho": poncho["base"], "scarf": scarf["base"], "hair": hair["base"], "skin": skin["base"]},
        distinctive_traits=["explorer_poncho", "golden_scarf", "side_ponytail"],
        invariant_parts=["torso", "head", "arm_r", "legs"],
    )
    m = va.CharacterModel(ident)
    vx = 16 if view == "three_quarter" else 0

    # Legs & boots
    legs_g = va.GroupNode(id="mina_legs_g", children=[
        va.PathNode(id="mina_leg_l", d=va.axial_profile_d([(234, 362), (228, 434)], [14, 11], cap_start="flat", cap_end="flat"), style=va.Style(fill="#38495c")),
        va.PathNode(id="mina_leg_r", d=va.axial_profile_d([(278, 362), (284, 434)], [14, 11], cap_start="flat", cap_end="flat"), style=va.Style(fill="#38495c")),
        va.RectNode(id="mina_boot_l", x=208, y=424, width=36, height=24, rx=10, style=va.Style(fill=boots["base"])),
        va.RectNode(id="mina_boot_r", x=268, y=424, width=36, height=24, rx=10, style=va.Style(fill=boots["base"])),
    ])
    m.add_part("legs", legs_g, pivot=(256, 365), z_index=5)

    # Flowing explorer poncho + satchel strap + scarf
    poncho_d = va.PathBuilder().move_to((206, 244)).line_to((306, 244)).cubic_to((336, 294), (350, 344), (344, 376)).quad_to((256, 396), (168, 376)).cubic_to((162, 344), (176, 294), (206, 244)).close().to_d()
    torso_g = va.GroupNode(id="mina_torso_g", children=[
        va.PathNode(id="mina_poncho", d=poncho_d, style=va.Style(fill=poncho["base"])),
        va.PathNode(id="mina_poncho_trim", d=va.PathBuilder().move_to((176, 358)).quad_to((256, 376), (336, 358)).to_d(), style=va.Style(fill="none", stroke=scarf["highlight_flat"], stroke_width=6, stroke_linecap="round")),
        va.RectNode(id="mina_scarf", x=208, y=224, width=96, height=34, rx=16, style=va.Style(fill=scarf["base"])),
        va.PathNode(id="mina_scarf_tail", d=va.axial_profile_d([(282, 244), (308, 286), (322, 326)], [14, 18, 12]), style=va.Style(fill=scarf["shadow_primary"])),
    ])
    m.add_part("torso", torso_g, pivot=(256, 310), z_index=10)

    # Head + elaborated layered hair & ponytail
    head_g = va.GroupNode(id="mina_head_g", children=[
        va.PathNode(id="mina_ponytail", d=va.axial_profile_d([(192, 164), (144, 198), (132, 266)], [(18, 24), (24, 30), (6, 10)]), style=va.Style(fill=hair["shadow_primary"])),
        va.CircleNode(id="mina_hair_back", cx=256, cy=168, r=70, style=va.Style(fill=hair["base"])),
        va.EllipseNode(id="mina_face_base", cx=256 + vx * 0.4, cy=178, rx=56, ry=62, style=va.Style(fill=skin["base"])),
        _build_face_group("mina", 256 + vx * 0.6, 178, expr, scale=0.82),
        va.PathNode(id="mina_bang_l", d=va.axial_profile_d([(254, 110), (218, 134), (194, 174)], [(16, 22), (20, 24), (4, 6)]), style=va.Style(fill=hair["base"])),
        va.PathNode(id="mina_bang_r", d=va.axial_profile_d([(252, 110), (292, 132), (318, 170)], [(20, 14), (22, 18), (4, 6)]), style=va.Style(fill=hair["base"])),
        va.PathNode(id="mina_hair_hi", d=va.axial_profile_d([(230, 120), (264, 126), (292, 142)], [4, 7, 3]), style=va.Style(fill=hair["highlight_flat"])),
    ])
    m.add_part("head", head_g, parent_id="torso", pivot=(256, 232), z_index=20)

    # Right arm (for lantern prop)
    arm_r = va.PathNode(id="mina_arm_r", d=va.axial_profile_d([(314, 268), (348, 302), (366, 336)], [13, 11, 10]), style=va.Style(fill=poncho["shadow_primary"]))
    m.add_part("arm_r", arm_r, parent_id="torso", pivot=(314, 268), z_index=25)
    m.add_anchor("hand_r", "arm_r", offset=(372, 342))
    return m


# ---------------------------------------------------------------------------
# C. Mossling — Quadruped Fantasy Creature
# ---------------------------------------------------------------------------
def build_mossling(expr: str = "joy") -> va.CharacterModel:
    fur = va.build_material_ramp("#6b9080")
    belly = va.build_material_ramp("#d8e2dc")
    horn = va.build_material_ramp("#c98a4b")
    ident = va.CharacterIdentity(
        name="Mossling",
        archetype="quadruped_fantasy_creature",
        personality=["gentle", "wild", "alert"],
        shape_language="arched_quadruped_with_antlers_and_leaf_tail",
        palette={"fur": fur["base"], "belly": belly["base"], "horn": horn["base"]},
        distinctive_traits=["quadruped_stance", "curved_antlers", "leafy_plume_tail"],
        invariant_parts=["torso", "head", "tail", "legs_front", "legs_back"],
    )
    m = va.CharacterModel(ident)

    # Leafy tail
    tail = va.PathNode(id="moss_tail", d=va.axial_profile_d([(142, 280), (96, 238), (84, 178)], [(16, 22), (28, 34), (4, 6)]), style=va.Style(fill=fur["highlight_flat"]))
    m.add_part("tail", tail, pivot=(142, 280), z_index=5)

    # Back & front quadruped legs
    legs_back = va.GroupNode(id="moss_legs_back", children=[
        va.PathNode(id="moss_bl", d=va.axial_profile_d([(166, 314), (154, 376), (148, 424)], [20, 13, 10], cap_start="flat", cap_end="flat"), style=va.Style(fill=fur["shadow_primary"])),
        va.PathNode(id="moss_br", d=va.axial_profile_d([(198, 316), (192, 376), (196, 424)], [20, 13, 10], cap_start="flat", cap_end="flat"), style=va.Style(fill=fur["base"])),
    ])
    legs_front = va.GroupNode(id="moss_legs_front", children=[
        va.PathNode(id="moss_fl", d=va.axial_profile_d([(296, 316), (300, 376), (294, 424)], [18, 12, 10], cap_start="flat", cap_end="flat"), style=va.Style(fill=fur["shadow_primary"])),
        va.PathNode(id="moss_fr", d=va.axial_profile_d([(326, 314), (336, 376), (344, 424)], [18, 12, 10], cap_start="flat", cap_end="flat"), style=va.Style(fill=fur["base"])),
    ])
    m.add_part("legs_back", legs_back, pivot=(180, 316), z_index=8)
    m.add_part("legs_front", legs_front, pivot=(314, 316), z_index=12)

    # Arched quadruped torso + belly patch
    torso_d = va.axial_profile_d([(142, 294), (236, 284), (334, 296)], [(44, 46), (56, 52), (46, 44)])
    torso_g = va.GroupNode(id="moss_torso_g", children=[
        va.PathNode(id="moss_torso", d=torso_d, style=va.Style(fill=fur["base"])),
        va.EllipseNode(id="moss_belly", cx=244, cy=324, rx=72, ry=22, style=va.Style(fill=belly["base"])),
    ])
    m.add_part("torso", torso_g, pivot=(240, 294), z_index=10)

    # Head with pointed ears + curved antlers + expressive face
    head_g = va.GroupNode(id="moss_head_g", children=[
        va.PathNode(id="moss_horn_l", d=va.axial_profile_d([(328, 178), (308, 128), (288, 108)], [8, 5, 2]), style=va.Style(fill=horn["base"])),
        va.PathNode(id="moss_horn_r", d=va.axial_profile_d([(366, 178), (386, 128), (404, 108)], [8, 5, 2]), style=va.Style(fill=horn["base"])),
        va.PathNode(id="moss_ear_l", d=va.axial_profile_d([(306, 198), (274, 178), (254, 174)], [14, 10, 2]), style=va.Style(fill=fur["shadow_primary"])),
        va.PathNode(id="moss_ear_r", d=va.axial_profile_d([(388, 198), (420, 178), (440, 174)], [14, 10, 2]), style=va.Style(fill=fur["shadow_primary"])),
        va.EllipseNode(id="moss_head", cx=348, cy=224, rx=58, ry=50, style=va.Style(fill=fur["base"])),
        _build_face_group("moss", 352, 224, expr, scale=0.78),
    ])
    m.add_part("head", head_g, parent_id="torso", pivot=(332, 266), z_index=20)
    m.add_anchor("mouth_hold", "head", offset=(378, 256))
    return m


# ---------------------------------------------------------------------------
# D. Puff — Expressive Pastry Ghost
# ---------------------------------------------------------------------------
def build_puff(expr: str = "joy") -> va.CharacterModel:
    ghost = va.build_material_ramp("#eef2f6")
    hat = va.build_material_ramp("#ffffff")
    berry = va.build_material_ramp("#d95d70")
    ident = va.CharacterIdentity(
        name="Puff",
        archetype="pastry_ghost_mascot",
        personality=["sweet", "enthusiastic", "mischievous"],
        shape_language="scalloped_floating_sheet_with_chef_toque",
        palette={"ghost": ghost["base"], "hat": hat["base"], "accent": berry["base"]},
        distinctive_traits=["pleated_chef_toque", "scalloped_ghost_hem", "floating_nub_arms"],
        invariant_parts=["body", "hat", "arm_l", "arm_r"],
    )
    m = va.CharacterModel(ident)

    # Scalloped ghost body via PathBuilder
    body_d = (
        va.PathBuilder()
        .move_to((166, 396))
        .cubic_to((162, 264), (176, 186), (256, 186))
        .cubic_to((336, 186), (350, 264), (346, 396))
        .quad_to((326, 422), (304, 398))
        .quad_to((280, 428), (256, 400))
        .quad_to((232, 428), (208, 398))
        .quad_to((186, 422), (166, 396))
        .close()
        .to_d()
    )
    body_g = va.GroupNode(id="puff_body_g", children=[
        va.EllipseNode(id="puff_shadow", cx=256, cy=448, rx=72, ry=14, style=va.Style(fill="#d8d0c2")),
        va.PathNode(id="puff_sheet", d=body_d, style=va.Style(fill=ghost["base"])),
        va.PathNode(id="puff_apron", d=va.rounded_polygon_d([(206, 314), (306, 314), (314, 386), (198, 386)], radius=18), style=va.Style(fill=berry["base"])),
        _build_face_group("puff", 256, 256, expr, scale=0.88),
    ])
    m.add_part("body", body_g, pivot=(256, 300), z_index=10)

    # Pleated chef toque hat
    hat_g = va.GroupNode(id="puff_hat_g", children=[
        va.CircleNode(id="toque_l", cx=222, cy=124, r=32, style=va.Style(fill=hat["base"])),
        va.CircleNode(id="toque_c", cx=256, cy=108, r=38, style=va.Style(fill=hat["base"])),
        va.CircleNode(id="toque_r", cx=290, cy=124, r=32, style=va.Style(fill=hat["base"])),
        va.RectNode(id="toque_band", x=204, y=148, width=104, height=34, rx=10, style=va.Style(fill=ghost["shadow_primary"])),
        va.RectNode(id="toque_ribbon", x=204, y=168, width=104, height=10, rx=4, style=va.Style(fill=berry["base"])),
    ])
    m.add_part("hat", hat_g, parent_id="body", pivot=(256, 182), z_index=20)

    # Stubby floating arms
    arm_l = va.PathNode(id="puff_arm_l", d=va.axial_profile_d([(178, 286), (138, 296)], [18, 14]), style=va.Style(fill=ghost["shadow_primary"]))
    arm_r = va.PathNode(id="puff_arm_r", d=va.axial_profile_d([(334, 286), (374, 296)], [18, 14]), style=va.Style(fill=ghost["base"]))
    m.add_part("arm_l", arm_l, parent_id="body", pivot=(178, 286), z_index=15)
    m.add_part("arm_r", arm_r, parent_id="body", pivot=(334, 286), z_index=25)
    m.add_anchor("hand_r", "arm_r", offset=(378, 296))
    return m


def _make_contact_sheet(title: str, tiles: list[tuple[str, Path]], out_path: Path, cols: int = 4) -> None:
    tile_sz = 280
    pad = 16
    hdr = 28
    top_hdr = 38
    rows = (len(tiles) + cols - 1) // cols
    w = cols * tile_sz + (cols + 1) * pad
    h = top_hdr + rows * (tile_sz + hdr + pad) + pad
    sheet = Image.new("RGB", (w, h), "#181e27")
    draw = ImageDraw.Draw(sheet)
    draw.text((pad, 10), title, fill="#f8fafc")
    for idx, (label, p) in enumerate(tiles):
        r, c = divmod(idx, cols)
        x0 = pad + c * (tile_sz + pad)
        y0 = top_hdr + r * (tile_sz + hdr + pad)
        draw.text((x0 + 4, y0 + 4), label, fill="#cbd5e1")
        img = Image.open(p).convert("RGB").resize((tile_sz, tile_sz))
        sheet.paste(img, (x0, y0 + hdr))
    sheet.save(out_path)


def main() -> None:
    master_tiles: list[tuple[str, Path]] = []

    configs = [
        (
            "a_kiko",
            "A: Kiko — Commercial Robot Mascot",
            build_kiko,
            "hand_r",
            va.RectNode(id="prop_parcel", x=-22, y=-22, width=44, height=44, rx=8, style=va.Style(fill="#e86a4a")),
            [
                va.CharacterPose("idle"),
                va.CharacterPose("wave", line_of_action_deg=-4, part_rotations={"arm_r": -55, "head": 8}),
                va.CharacterPose("deliver", line_of_action_deg=5, part_rotations={"arm_r": -22, "arm_l": 20}),
            ],
            True,
        ),
        (
            "b_mina",
            "B: Mina — Cozy Game Adventurer",
            build_mina,
            "hand_r",
            va.GroupNode(id="prop_lantern", children=[
                va.CircleNode(id="prop_lan_glow", cx=0, cy=14, r=28, style=va.Style(fill="#fce9c8", opacity=0.45)),
                va.RectNode(id="prop_lan_body", x=-14, y=-4, width=28, height=36, rx=8, style=va.Style(fill="#ebb34b")),
            ]),
            [
                va.CharacterPose("idle"),
                va.CharacterPose("explore", line_of_action_deg=4, part_rotations={"arm_r": -42, "head": -6}),
                va.CharacterPose("cheer", root_offset=(0, -14), part_rotations={"arm_r": -70, "head": 6}),
            ],
            True,
        ),
        (
            "c_mossling",
            "C: Mossling — Quadruped Fantasy Creature",
            build_mossling,
            "mouth_hold",
            va.CircleNode(id="prop_berry", cx=0, cy=0, r=14, style=va.Style(fill="#e63946")),
            [
                va.CharacterPose("stand"),
                va.CharacterPose("pounce", line_of_action_deg=-6, part_rotations={"tail": -22, "head": 10}),
                va.CharacterPose("alert", part_rotations={"head": -12, "tail": 18}),
            ],
            False,
        ),
        (
            "d_puff",
            "D: Puff — Expressive Pastry Ghost",
            build_puff,
            "hand_r",
            va.GroupNode(id="prop_whisk", children=[
                va.RectNode(id="whisk_handle", x=-5, y=-4, width=10, height=34, rx=4, style=va.Style(fill="#8c583a")),
                va.EllipseNode(id="whisk_head", cx=0, cy=-18, rx=14, ry=20, style=va.Style(fill="none", stroke="#64748b", stroke_width=4)),
            ]),
            [
                va.CharacterPose("float"),
                va.CharacterPose("bake", line_of_action_deg=5, part_rotations={"arm_r": -45, "hat": 6}),
                va.CharacterPose("serve", root_offset=(0, -12), part_rotations={"arm_r": -25, "arm_l": 25}),
            ],
            False,
        ),
    ]

    for slug, title, builder, anchor_id, prop_node, poses, has_alt_view in configs:
        cdir = OUT_DIR / slug
        cdir.mkdir(parents=True, exist_ok=True)
        tiles: list[tuple[str, Path]] = []

        # 1. Main full-body + audit + silhouette
        model = builder(expr="joy")
        audit = va.audit_character_structure(model, poses=poses)
        assert audit["ok"], f"{slug} failed structural audit: {audit['objective_errors']}"

        main_sc = model.to_scene(pose=poses[0])
        assert va.audit_lineless_coherence(main_sc)["ok"]
        main_png = cdir / "01_main.png"
        _render_png(main_sc, cdir / "01_main.svg", main_png)
        tiles.append(("Full Body", main_png))
        master_tiles.append((title, main_png))

        sil_sc = model.to_silhouette_scene(pose=poses[0])
        sil_png = cdir / "02_silhouette.png"
        _render_png(sil_sc, cdir / "02_silhouette.svg", sil_png)
        tiles.append(("Silhouette", sil_png))

        # 2. Three expressions
        for e_idx, expr_name in enumerate(("joy", "surprise", "determination"), start=3):
            em = builder(expr=expr_name)
            epng = cdir / f"0{e_idx}_expr_{expr_name}.png"
            _render_png(em.to_scene(pose=poses[0]), cdir / f"0{e_idx}_expr_{expr_name}.svg", epng)
            tiles.append((f"Expr: {expr_name}", epng))

        # 3. Two dynamic poses + prop interaction
        for p_idx, pose in enumerate(poses[1:], start=6):
            pm = builder(expr="joy")
            if p_idx == 7:
                pm.attach_prop(prop_node, anchor_id, layer_order="front")
            ppng = cdir / f"0{p_idx}_pose_{pose.name}.png"
            _render_png(pm.to_scene(pose=pose), cdir / f"0{p_idx}_pose_{pose.name}.svg", ppng)
            label = f"Pose: {pose.name}" + (" + prop" if p_idx == 7 else "")
            tiles.append((label, ppng))

        # 4. Alternative 3/4 view for A and B
        if has_alt_view:
            am = builder(expr="joy", view="three_quarter")
            apng = cdir / "08_view_3q.png"
            _render_png(am.to_scene(pose=poses[0]), cdir / "08_view_3q.svg", apng)
            tiles.append(("View: 3/4", apng))

        sheet_path = OUT_DIR / f"sheet_{slug}.png"
        _make_contact_sheet(title, tiles, sheet_path, cols=4)
        print(f"OK {slug}: {len(tiles)} renders, audit=PASS, sheet={sheet_path.name}")

    master_path = OUT_DIR / "master_contact_sheet.png"
    _make_contact_sheet("Phase 05 — Four Original Lineless Characters", master_tiles, master_path, cols=4)
    print(f"OK master_contact_sheet: {master_path}")


if __name__ == "__main__":
    main()
