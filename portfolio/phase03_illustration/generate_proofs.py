"""Generate the 4 Phase 03 intentional-geometry visual proofs + 2-column Phase 02 vs Phase 03 contact sheet.

Uses strictly public ``vectorai`` APIs (PathBuilder, axial_profile_d, deform_path_d,
add_clipped_shadow_plane, build_material_ramp, build_depth_plane_colors).
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw

import vectorai as va

OUT_DIR = Path(__file__).resolve().parent
PHASE02_DIR = OUT_DIR.parent / "phase02_lineless"


def build_a_japanese_dessert() -> va.Scene:
    """A. Matcha daifuku mochi with structured pillowy silhouette, conical strawberry, calyx, and ceramic plate."""
    mochi = va.build_material_ramp("#84a975")
    berry = va.build_material_ramp("#d1495b")
    leaf = va.build_material_ramp("#3f6a45")
    plate = va.build_material_ramp("#2f3b4a")
    cream = "#f5efe4"

    scene = va.Scene(width=512, height=512, background="#f6f1e7", title="A: Japanese Matcha Daifuku (Phase 03)")
    scene.add_layer("plate")
    scene.add_layer("mochi")
    scene.add_layer("berry")

    # Ceramic plate: cast shadow, foot, outer rim, recessed well
    scene.add_node(va.EllipseNode(id="plate_cast", cx=266, cy=396, rx=176, ry=38, style=va.Style(fill="#e0d5c3")), layer_id="plate")
    scene.add_node(va.EllipseNode(id="plate_foot", cx=256, cy=386, rx=118, ry=24, style=va.Style(fill=plate["shadow_secondary"])), layer_id="plate")
    scene.add_node(va.EllipseNode(id="plate_rim", cx=256, cy=366, rx=178, ry=46, style=va.Style(fill=plate["base"])), layer_id="plate")
    scene.add_node(va.EllipseNode(id="plate_well", cx=256, cy=364, rx=142, ry=32, style=va.Style(fill=plate["shadow_primary"])), layer_id="plate")
    scene.add_node(va.EllipseNode(id="mochi_contact", cx=258, cy=358, rx=104, ry=22, style=va.Style(fill=plate["contact_shadow"])), layer_id="plate")

    # Pillowy mochi cushion built with PathBuilder (flat resting base, soft bulging cheeks, slight top valley)
    mochi_d = (
        va.PathBuilder()
        .move_to((154, 344))
        .cubic_to((138, 305), (146, 248), (192, 232))
        .cubic_to((222, 222), (238, 236), (256, 236))
        .cubic_to((274, 236), (290, 222), (320, 232))
        .cubic_to((366, 248), (374, 305), (358, 344))
        .cubic_to((344, 366), (168, 366), (154, 344))
        .close()
        .to_d()
    )
    scene.add_node(va.PathNode(id="mochi_body", d=mochi_d, style=va.Style(fill=mochi["base"])), layer_id="mochi")

    # Structure-dependent clipped shadow & warm light planes
    under_shadow_d = (
        va.PathBuilder()
        .move_to((130, 312))
        .cubic_to((195, 342), (310, 336), (382, 286))
        .line_to((382, 380))
        .line_to((130, 380))
        .close()
        .to_d()
    )
    va.add_clipped_shadow_plane(scene, "mochi_body", under_shadow_d, fill=mochi["shadow_primary"], layer_id="mochi")
    top_light_d = (
        va.PathBuilder()
        .move_to((150, 252))
        .cubic_to((185, 226), (242, 236), (252, 258))
        .cubic_to((220, 274), (176, 286), (148, 280))
        .close()
        .to_d()
    )
    va.add_clipped_shadow_plane(scene, "mochi_body", top_light_d, fill=mochi["highlight_flat"], opacity=0.75, layer_id="mochi")

    # Cream collar peeking from cut top
    cream_d = (
        va.PathBuilder()
        .move_to((206, 238))
        .cubic_to((226, 256), (286, 256), (306, 238))
        .cubic_to((296, 224), (216, 224), (206, 238))
        .close()
        .to_d()
    )
    scene.add_node(va.PathNode(id="mochi_cream", d=cream_d, style=va.Style(fill=cream)), layer_id="mochi")

    # Conical strawberry built with axial_profile_d (broad base, tapered apex)
    berry_d = va.axial_profile_d(
        spine=[(258, 126), (257, 162), (256, 204), (256, 240)],
        widths=[2, 28, 42, 30],
        cap_start="pointed",
        cap_end="pointed",
    )
    scene.add_node(va.PathNode(id="strawberry_body", d=berry_d, style=va.Style(fill=berry["base"])), layer_id="berry")
    berry_sh_d = va.PathBuilder().move_to((262, 120)).cubic_to((280, 170), (274, 215), (244, 248)).line_to((315, 248)).line_to((315, 120)).close().to_d()
    va.add_clipped_shadow_plane(scene, "strawberry_body", berry_sh_d, fill=berry["shadow_primary"], layer_id="berry")

    # Achene seeds (small oriented ellipses)
    for idx, (sx, sy) in enumerate([(240, 168), (262, 162), (232, 196), (254, 192), (276, 198), (244, 220), (268, 222)]):
        scene.add_node(va.EllipseNode(id=f"seed_{idx}", cx=sx, cy=sy, rx=2.6, ry=4.0, style=va.Style(fill="#f4d58d")), layer_id="berry")

    # Calyx leaves around strawberry base using axial_profile_d
    calyx_spines = [
        ([(246, 234), (218, 226), (192, 234)], [4, 10, 2]),
        ([(266, 234), (294, 224), (320, 232)], [4, 10, 2]),
        ([(256, 236), (256, 250), (256, 264)], [5, 9, 2]),
    ]
    for idx, (sp, ws) in enumerate(calyx_spines):
        scene.add_node(
            va.PathNode(id=f"calyx_{idx}", d=va.axial_profile_d(sp, ws), style=va.Style(fill=leaf["base"] if idx != 2 else leaf["highlight_flat"])),
            layer_id="berry",
        )
    return scene


def build_b_stylized_character() -> va.Scene:
    """B. Stylized lineless character with structured torso, lapel jacket, jawline, and layered axial hair strands."""
    skin = va.build_material_ramp("#f0b596")
    hair = va.build_material_ramp("#242e3e")
    coat = va.build_material_ramp("#c85a3a")
    shirt = va.build_material_ramp("#f2ece1")

    scene = va.Scene(width=512, height=512, background="#f4efe6", title="B: Stylized Character (Phase 03)")
    scene.add_layer("backdrop")
    scene.add_layer("torso")
    scene.add_layer("head")
    scene.add_layer("hair")

    # Structured geometric arch backdrop
    arch_d = va.rounded_polygon_d([(84, 72), (428, 72), (428, 456), (84, 456)], radius=48)
    scene.add_node(va.PathNode(id="bg_arch", d=arch_d, style=va.Style(fill="#e7decb")), layer_id="backdrop")

    # Structured shoulders & coat torso (PathBuilder: crisp shoulders + tapered waist)
    torso_d = (
        va.PathBuilder()
        .move_to((116, 456))
        .cubic_to((122, 376), (154, 342), (208, 332))
        .line_to((304, 332))
        .cubic_to((358, 342), (390, 376), (396, 456))
        .close()
        .to_d()
    )
    scene.add_node(va.PathNode(id="coat_torso", d=torso_d, style=va.Style(fill=coat["base"])), layer_id="torso")
    coat_sh_d = va.PathBuilder().move_to((266, 330)).line_to((410, 330)).line_to((410, 460)).line_to((284, 460)).close().to_d()
    va.add_clipped_shadow_plane(scene, "coat_torso", coat_sh_d, fill=coat["shadow_primary"], layer_id="torso")

    # Inner shirt V + crisp jacket lapels
    shirt_d = va.PathBuilder().move_to((216, 332)).line_to((296, 332)).line_to((256, 412)).close().to_d()
    scene.add_node(va.PathNode(id="shirt_v", d=shirt_d, style=va.Style(fill=shirt["base"])), layer_id="torso")
    lapel_l = va.PathBuilder().move_to((212, 330)).line_to((254, 412)).line_to((206, 400)).line_to((186, 344)).close().to_d()
    lapel_r = va.PathBuilder().move_to((300, 330)).line_to((258, 412)).line_to((306, 400)).line_to((326, 344)).close().to_d()
    scene.add_node(va.PathNode(id="lapel_left", d=lapel_l, style=va.Style(fill=coat["highlight_flat"])), layer_id="torso")
    scene.add_node(va.PathNode(id="lapel_right", d=lapel_r, style=va.Style(fill=coat["shadow_secondary"])), layer_id="torso")

    # Back hair volume
    back_hair_d = (
        va.PathBuilder()
        .move_to((166, 220))
        .cubic_to((158, 124), (206, 90), (262, 92))
        .cubic_to((328, 94), (358, 146), (346, 232))
        .cubic_to((336, 272), (176, 272), (166, 220))
        .close()
        .to_d()
    )
    scene.add_node(va.PathNode(id="hair_back", d=back_hair_d, style=va.Style(fill=hair["shadow_primary"])), layer_id="head")

    # Neck + cast jaw shadow
    neck_d = va.rounded_polygon_d([(230, 278), (282, 278), (286, 342), (226, 342)], radius=12)
    scene.add_node(va.PathNode(id="neck", d=neck_d, style=va.Style(fill=skin["base"])), layer_id="head")
    neck_sh_d = va.PathBuilder().move_to((224, 276)).line_to((288, 276)).line_to((288, 314)).cubic_to((262, 326), (236, 318), (224, 304)).close().to_d()
    va.add_clipped_shadow_plane(scene, "neck", neck_sh_d, fill=skin["shadow_primary"], layer_id="head")

    # Ears + sculpted head with defined cheekbones and chin
    scene.add_node(va.EllipseNode(id="ear_left", cx=180, cy=224, rx=14, ry=20, style=va.Style(fill=skin["shadow_primary"])), layer_id="head")
    scene.add_node(va.EllipseNode(id="ear_right", cx=332, cy=224, rx=14, ry=20, style=va.Style(fill=skin["shadow_primary"])), layer_id="head")
    head_d = (
        va.PathBuilder()
        .move_to((186, 186))
        .cubic_to((184, 134), (214, 114), (256, 114))
        .cubic_to((298, 114), (328, 134), (326, 186))
        .cubic_to((324, 236), (312, 268), (286, 286))
        .cubic_to((268, 298), (244, 298), (226, 286))
        .cubic_to((200, 268), (188, 236), (186, 186))
        .close()
        .to_d()
    )
    scene.add_node(va.PathNode(id="head_shape", d=head_d, style=va.Style(fill=skin["base"])), layer_id="head")
    jaw_sh_d = va.PathBuilder().move_to((290, 120)).cubic_to((302, 185), (294, 250), (246, 302)).line_to((340, 302)).line_to((340, 120)).close().to_d()
    va.add_clipped_shadow_plane(scene, "head_shape", jaw_sh_d, fill=skin["shadow_primary"], opacity=0.65, layer_id="head")

    # Nose plane + expressive eyes, brows, and confident smile
    nose_d = va.PathBuilder().move_to((256, 206)).line_to((265, 234)).line_to((250, 238)).close().to_d()
    scene.add_node(va.PathNode(id="nose_plane", d=nose_d, style=va.Style(fill=skin["shadow_primary"])), layer_id="head")
    for side, cx in (("left", 224), ("right", 288)):
        scene.add_node(va.EllipseNode(id=f"sclera_{side}", cx=cx, cy=210, rx=13, ry=10, style=va.Style(fill="#ffffff")), layer_id="head")
        scene.add_node(va.CircleNode(id=f"iris_{side}", cx=cx + 2, cy=210, r=7.5, style=va.Style(fill="#242e3e")), layer_id="head")
        scene.add_node(va.CircleNode(id=f"catchlight_{side}", cx=cx + 4.5, cy=207, r=2.2, style=va.Style(fill="#ffffff")), layer_id="head")
        brow_d = va.axial_profile_d([(cx - 18, 192), (cx, 186), (cx + 18, 191)], [1.5, 3.8, 1.5])
        scene.add_node(va.PathNode(id=f"brow_{side}", d=brow_d, style=va.Style(fill=hair["base"])), layer_id="head")
    smile_d = va.PathBuilder().move_to((236, 254)).quad_to((258, 270), (280, 252)).to_d()
    scene.add_node(va.PathNode(id="mouth_smile", d=smile_d, style=va.Style(fill="none", stroke="#7c362c", stroke_width=4.0, stroke_linecap="round")), layer_id="head")

    # Layered sweeping hair strands built with axial_profile_d (distinct silhouettes, NOT a rock!)
    strands = [
        ("bang_main", [(256, 102), (218, 130), (186, 178)], [(18, 24), (24, 30), (4, 6)], hair["base"]),
        ("bang_sweep", [(252, 104), (294, 128), (330, 174)], [(22, 16), (26, 20), (4, 6)], hair["base"]),
        ("bang_accent", [(246, 114), (268, 146), (260, 176)], [(10, 14), (12, 14), (2, 3)], hair["highlight_flat"]),
    ]
    for sid, sp, ws, col in strands:
        scene.add_node(va.PathNode(id=sid, d=va.axial_profile_d(sp, ws), style=va.Style(fill=col)), layer_id="hair")
    return scene


def build_c_layered_scene() -> va.Scene:
    """C. Structured natural landscape with faceted sunlit/shaded peaks, river, and branching axial tree."""
    planes = va.build_depth_plane_colors("#234955", atmosphere_hex="#f4e6cf", planes=4)
    trunk_ramp = va.build_material_ramp("#4d3a30")
    foliage = va.build_material_ramp("#2b5c4f")

    scene = va.Scene(width=512, height=512, background="#f4e6cf", title="C: Layered Natural Scene (Phase 03)")
    scene.add_layer("sky")
    scene.add_layer("mountains")
    scene.add_layer("midground")
    scene.add_layer("foreground")

    # Sun + layered clouds
    scene.add_node(va.CircleNode(id="sun", cx=364, cy=118, r=48, style=va.Style(fill="#ebb34b")), layer_id="sky")
    cloud_d = va.PathBuilder().move_to((72, 140)).line_to((220, 140)).cubic_to((220, 114), (186, 112), (174, 124)).cubic_to((162, 98), (118, 100), (110, 122)).cubic_to((92, 118), (72, 126), (72, 140)).close().to_d()
    scene.add_node(va.PathNode(id="cloud_1", d=cloud_d, style=va.Style(fill="#fbf4e6")), layer_id="sky")

    # Crisp faceted mountain range (light vs shadow facets via PathBuilder)
    peak_far = va.PathBuilder().move_to((0, 320)).line_to((118, 182)).line_to((236, 276)).line_to((352, 168)).line_to((512, 286)).line_to((512, 512)).line_to((0, 512)).close().to_d()
    scene.add_node(va.PathNode(id="mountain_far", d=peak_far, style=va.Style(fill=planes[3])), layer_id="mountains")
    facet_sun = va.PathBuilder().move_to((352, 168)).line_to((334, 246)).line_to((278, 290)).line_to((236, 276)).close().to_d()
    scene.add_node(va.PathNode(id="mountain_facet_light", d=facet_sun, style=va.Style(fill="#c8d2c6")), layer_id="mountains")

    # Midground rolling hill + winding river
    mid_hill = va.PathBuilder().move_to((0, 344)).cubic_to((150, 296), (330, 356), (512, 314)).line_to((512, 512)).line_to((0, 512)).close().to_d()
    scene.add_node(va.PathNode(id="hill_mid", d=mid_hill, style=va.Style(fill=planes[2])), layer_id="midground")
    river_d = va.axial_profile_d([(296, 334), (242, 386), (318, 444), (274, 512)], [4, 14, 28, 52], cap_start="pointed", cap_end="flat")
    scene.add_node(va.PathNode(id="river", d=river_d, style=va.Style(fill="#d9e6df")), layer_id="midground")

    # Foreground bank
    near_bank = va.PathBuilder().move_to((0, 412)).cubic_to((110, 384), (195, 424), (244, 512)).line_to((0, 512)).close().to_d()
    scene.add_node(va.PathNode(id="bank_near", d=near_bank, style=va.Style(fill=planes[1])), layer_id="foreground")

    # Foreground branching tree: tapered axial trunk + 2 angled boughs + layered foliage canopies
    trunk_d = va.axial_profile_d([(108, 488), (112, 405), (104, 318)], [16, 10, 5], cap_start="flat", cap_end="pointed")
    bough_l = va.axial_profile_d([(108, 378), (78, 342), (62, 326)], [6, 4, 2])
    bough_r = va.axial_profile_d([(108, 360), (144, 330), (164, 314)], [6, 4, 2])
    for tid, td in (("trunk", trunk_d), ("bough_l", bough_l), ("bough_r", bough_r)):
        scene.add_node(va.PathNode(id=tid, d=td, style=va.Style(fill=trunk_ramp["base"])), layer_id="foreground")

    # Layered foliage crowns (back shadow cluster, main crown, sunlit upper crown)
    crowns = [
        ("crown_back", [(62, 318), (112, 304), (168, 310)], [34, 48, 32], foliage["shadow_primary"]),
        ("crown_mid", [(76, 294), (114, 272), (156, 290)], [32, 46, 30], foliage["base"]),
        ("crown_top", [(94, 260), (118, 246), (146, 258)], [24, 32, 22], foliage["highlight_flat"]),
    ]
    for cid, sp, ws, col in crowns:
        scene.add_node(va.PathNode(id=cid, d=va.axial_profile_d(sp, ws), style=va.Style(fill=col)), layer_id="foreground")
    return scene


def build_d_complex_object() -> va.Scene:
    """D. Multi-material ceramic teapot with axial vessel profile, S-curved spout, riveted brass arch, and wooden lid."""
    ceramic = va.build_material_ramp("#356578")
    wood = va.build_material_ramp("#8c583a")
    brass = va.build_material_ramp("#d49e42")

    scene = va.Scene(width=512, height=512, background="#f5f0e6", title="D: Multi-Material Teapot (Phase 03)")
    scene.add_layer("table")
    scene.add_layer("teapot")

    # Table plane + cast shadow
    scene.add_node(va.RectNode(id="table_top", x=0, y=362, width=512, height=150, style=va.Style(fill="#e4d9c7")), layer_id="table")
    scene.add_node(va.EllipseNode(id="pot_cast", cx=272, cy=386, rx=142, ry=26, style=va.Style(fill="#c8b79d")), layer_id="table")

    # Brass arch handle (outer arch + inner highlight strip + mounting brackets)
    handle_d = va.PathBuilder().move_to((182, 226)).cubic_to((178, 108), (334, 108), (330, 226)).to_d()
    scene.add_node(va.PathNode(id="brass_handle", d=handle_d, style=va.Style(fill="none", stroke=brass["base"], stroke_width=13, stroke_linecap="round")), layer_id="teapot")
    handle_hi_d = va.PathBuilder().move_to((192, 182)).cubic_to((208, 126), (272, 120), (304, 146)).to_d()
    scene.add_node(va.PathNode(id="brass_handle_hi", d=handle_hi_d, style=va.Style(fill="none", stroke=brass["highlight_flat"], stroke_width=4, stroke_linecap="round")), layer_id="teapot")
    for side, bx in (("left", 174), ("right", 322)):
        scene.add_node(va.RectNode(id=f"bracket_{side}", x=bx, y=214, width=16, height=22, rx=4, style=va.Style(fill=brass["shadow_primary"])), layer_id="teapot")

    # S-curved ceramic spout built with axial_profile_d
    spout_d = va.axial_profile_d([(342, 274), (382, 260), (414, 226), (432, 198)], [24, 16, 10, 7], cap_start="flat", cap_end="flat")
    scene.add_node(va.PathNode(id="ceramic_spout", d=spout_d, style=va.Style(fill=ceramic["shadow_primary"])), layer_id="teapot")

    # Foot ring + lathe-like ceramic vessel silhouette via axial_profile_d
    scene.add_node(va.RectNode(id="foot_ring", x=188, y=362, width=136, height=18, rx=6, style=va.Style(fill=ceramic["shadow_secondary"])), layer_id="teapot")
    pot_d = va.axial_profile_d(
        spine=[(256, 214), (256, 242), (256, 294), (256, 344), (256, 368)],
        widths=[66, 98, 118, 104, 72],
        cap_start="flat",
        cap_end="flat",
    )
    scene.add_node(va.PathNode(id="ceramic_body", d=pot_d, style=va.Style(fill=ceramic["base"])), layer_id="teapot")

    # Structure-dependent ceramic glaze planes (crisp shadow core + vertical glaze reflection band)
    core_sh_d = va.PathBuilder().move_to((296, 206)).cubic_to((320, 268), (312, 336), (264, 376)).line_to((388, 376)).line_to((388, 206)).close().to_d()
    va.add_clipped_shadow_plane(scene, "ceramic_body", core_sh_d, fill=ceramic["shadow_primary"], layer_id="teapot")
    glaze_band_d = va.axial_profile_d([(206, 234), (192, 290), (206, 344)], [8, 14, 7])
    va.add_clipped_shadow_plane(scene, "ceramic_body", glaze_band_d, fill=ceramic["highlight_flat"], opacity=0.72, layer_id="teapot")

    # Ceramic collar rim + turned wooden lid + knob
    scene.add_node(va.RectNode(id="collar_rim", x=186, y=208, width=140, height=16, rx=8, style=va.Style(fill=ceramic["shadow_primary"])), layer_id="teapot")
    lid_d = va.PathBuilder().move_to((192, 210)).cubic_to((206, 188), (306, 188), (320, 210)).close().to_d()
    scene.add_node(va.PathNode(id="wood_lid", d=lid_d, style=va.Style(fill=wood["base"])), layer_id="teapot")
    lid_sh_d = va.PathBuilder().move_to((268, 184)).line_to((324, 184)).line_to((324, 214)).line_to((276, 214)).close().to_d()
    va.add_clipped_shadow_plane(scene, "wood_lid", lid_sh_d, fill=wood["shadow_primary"], layer_id="teapot")
    scene.add_node(va.EllipseNode(id="wood_knob", cx=256, cy=182, rx=16, ry=11, style=va.Style(fill=wood["highlight_flat"])), layer_id="teapot")
    return scene


def main() -> None:
    builders = [
        ("a_japanese_dessert", "A: Japanese Matcha Daifuku", build_a_japanese_dessert),
        ("b_expressive_character", "B: Stylized Character", build_b_stylized_character),
        ("c_layered_scene", "C: Layered Natural Scene", build_c_layered_scene),
        ("d_complex_object", "D: Multi-Material Teapot", build_d_complex_object),
    ]
    rows: list[tuple[str, Path, Path]] = []
    for name, label, fn in builders:
        scene = fn()
        audit = va.audit_lineless_coherence(scene)
        assert audit["ok"], f"{name} failed lineless audit: {audit['objective_violations']}"
        svg_path = OUT_DIR / f"{name}.svg"
        png_path = OUT_DIR / f"{name}.png"
        va.export_svg(scene, svg_path)
        subprocess.run(
            [sys.executable, "-m", "vectorai", "preview", str(svg_path), "-o", str(png_path), "--width", "512"],
            check=True,
            capture_output=True,
        )
        rows.append((label, PHASE02_DIR / f"{name}.png", png_path))
        print(f"OK {name}: audit=PASS, svg={svg_path.name}, png={png_path.name}")

    # Build 2-column comparative contact sheet: PHASE 02 (left) vs PHASE 03 (right)
    tile = 384
    pad = 20
    header = 34
    col_header = 40
    sheet_w = tile * 2 + pad * 3
    sheet_h = col_header + (tile + header + pad) * len(rows) + pad
    sheet = Image.new("RGB", (sheet_w, sheet_h), "#1c222a")
    draw = ImageDraw.Draw(sheet)

    draw.text((pad + 8, 12), "PHASE 02 (Baseline Lineless)", fill="#cbd5e1")
    draw.text((pad * 2 + tile + 8, 12), "PHASE 03 (Intentional Geometry & Flat Planes)", fill="#f8fafc")

    for r_idx, (label, p02_path, p03_path) in enumerate(rows):
        y0 = col_header + pad + r_idx * (tile + header + pad)
        draw.text((pad + 8, y0 + 8), f"{label} — Phase 02", fill="#94a3b8")
        draw.text((pad * 2 + tile + 8, y0 + 8), f"{label} — Phase 03", fill="#f8fafc")
        img02 = Image.open(p02_path).convert("RGB").resize((tile, tile))
        img03 = Image.open(p03_path).convert("RGB").resize((tile, tile))
        sheet.paste(img02, (pad, y0 + header))
        sheet.paste(img03, (pad * 2 + tile, y0 + header))

    comp_path = OUT_DIR / "phase02_vs_phase03_comparison.png"
    sheet.save(comp_path)
    print(f"OK comparison_sheet: {comp_path}")


if __name__ == "__main__":
    main()
