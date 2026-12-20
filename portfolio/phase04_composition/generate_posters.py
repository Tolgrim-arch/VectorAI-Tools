"""Generate Phase 04 controlled visual validation:
- 3 distinct vertical 1080x1920 posters (A: Japanese dessert, B: Cozy game, C: Editorial tech)
- 1 semantic 1080x1080 (1:1) adaptation of Poster A via adapt_composition_aspect
- 4-panel contact sheet + compact technical report JSON.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw

import vectorai as va

OUT_DIR = Path(__file__).resolve().parent


def build_poster_a_dessert() -> va.Scene:
    """A. Artisanal Japanese Dessert Poster (1080x1920) — asymmetric diagonal split + oversized hero."""
    mochi = va.build_material_ramp("#7fa470")
    berry = va.build_material_ramp("#d1495b")
    leaf = va.build_material_ramp("#3b6642")
    plate = va.build_material_ramp("#273240")

    scene = va.Scene(width=1080, height=1920, background="#f6efe3", title="A: Japanese Dessert Poster (9:16)")
    scene.add_layer("background")
    scene.add_layer("hero")
    scene.add_layer("typography")

    # Full-bleed diagonal lower plane extending past canvas edges
    diag_d = va.PathBuilder().move_to((-40, 1260)).line_to((1120, 1080)).line_to((1120, 1960)).line_to((-40, 1960)).close().to_d()
    bg_plane = va.PathNode(id="bg_diagonal", d=diag_d, style=va.Style(fill="#222c38"))
    va.tag_composition_role(bg_plane, "background")
    scene.add_node(bg_plane, layer_id="background")

    # Full-bleed decorative sun disc behind hero
    sun_disc = va.CircleNode(id="bg_sun_disc", cx=820, cy=920, r=360, style=va.Style(fill="#eadbc4"))
    va.tag_composition_role(sun_disc, "decoration", intentional_crop=True)
    scene.add_node(sun_disc, layer_id="background")

    # Hero group: plate + pillowy mochi + conical strawberry + calyx
    hero_grp = va.GroupNode(id="hero_dessert")
    va.tag_composition_role(hero_grp, "hero")
    scene.add_node(hero_grp, layer_id="hero")

    scene.add_node(va.EllipseNode(id="plate_rim", cx=540, cy=1290, rx=340, ry=88, style=va.Style(fill=plate["highlight_flat"])), parent_id="hero_dessert")
    scene.add_node(va.EllipseNode(id="plate_well", cx=540, cy=1284, rx=275, ry=62, style=va.Style(fill=plate["base"])), parent_id="hero_dessert")

    mochi_d = (
        va.PathBuilder()
        .move_to((310, 1246))
        .cubic_to((272, 1150), (294, 1020), (402, 988))
        .cubic_to((464, 968), (502, 996), (540, 996))
        .cubic_to((578, 996), (616, 968), (678, 988))
        .cubic_to((786, 1020), (808, 1150), (770, 1246))
        .cubic_to((732, 1298), (348, 1298), (310, 1246))
        .close()
        .to_d()
    )
    scene.add_node(va.PathNode(id="mochi_body", d=mochi_d, style=va.Style(fill=mochi["base"])), parent_id="hero_dessert")
    sh_d = va.PathBuilder().move_to((260, 1170)).cubic_to((410, 1240), (660, 1228), (820, 1110)).line_to((820, 1340)).line_to((260, 1340)).close().to_d()
    va.add_clipped_shadow_plane(scene, "mochi_body", sh_d, fill=mochi["shadow_primary"], layer_id="hero")

    berry_d = va.axial_profile_d([(544, 738), (542, 822), (540, 920), (540, 1002)], [4, 62, 94, 66])
    scene.add_node(va.PathNode(id="berry_body", d=berry_d, style=va.Style(fill=berry["base"])), parent_id="hero_dessert")
    for idx, (sx, sy) in enumerate([(506, 836), (552, 822), (488, 902), (536, 892), (586, 906), (514, 956), (566, 958)]):
        scene.add_node(va.EllipseNode(id=f"seed_{idx}", cx=sx, cy=sy, rx=5, ry=8, style=va.Style(fill="#f4d58d")), parent_id="hero_dessert")
    for idx, (sp, ws) in enumerate([
        ([(520, 990), (455, 972), (398, 992)], [8, 22, 4]),
        ([(560, 990), (625, 968), (682, 988)], [8, 22, 4]),
    ]):
        scene.add_node(va.PathNode(id=f"calyx_{idx}", d=va.axial_profile_d(sp, ws), style=va.Style(fill=leaf["base"])), parent_id="hero_dessert")

    # Essential typography inside safe zone (x: 86..994, y: 192..1651)
    va.place_multiline_text(
        scene,
        "brand_kicker",
        "KYOTO HANDCRAFTED",
        region=(100, 220, 620, 60),
        font_size=28,
        font_weight="700",
        letter_spacing=4.0,
        fill="#a84432",
        role="brand",
        layer_id="typography",
    )
    va.place_multiline_text(
        scene,
        "headline",
        "MATCHA\nDAIFUKU",
        region=(100, 290, 880, 260),
        font_size=108,
        line_height=1.06,
        fill="#1e2630",
        role="headline",
        layer_id="typography",
    )
    va.place_multiline_text(
        scene,
        "subhead",
        "Stone-milled Uji matcha & fresh spring strawberry",
        region=(100, 1445, 720, 100),
        font_size=34,
        font_weight="500",
        fill="#f0e6d6",
        role="subhead",
        layer_id="typography",
    )
    va.place_multiline_text(
        scene,
        "cta_line",
        "LIMITED SPRING EDITION  •  DAILY AT 10AM",
        region=(100, 1565, 860, 60),
        font_size=24,
        font_weight="700",
        letter_spacing=2.5,
        fill="#e8b85a",
        role="cta",
        layer_id="typography",
    )
    return scene


def build_poster_b_cozy_game() -> va.Scene:
    """B. Cozy Video Game Poster (1080x1920) — full-bleed layered dusk world + foreground traveler."""
    planes = va.build_depth_plane_colors("#234454", atmosphere_hex="#f3cfa2", planes=4)
    cloak = va.build_material_ramp("#d1603d")
    skin = va.build_material_ramp("#f2be9c")
    hair = va.build_material_ramp("#232d3d")

    scene = va.Scene(width=1080, height=1920, background="#f3cfa2", title="B: Cozy Game Poster (9:16)")
    scene.add_layer("world")
    scene.add_layer("hero")
    scene.add_layer("typography")

    # Full-bleed dusk sky + moon + mountain planes
    sky = va.RectNode(id="sky_bg", x=-20, y=-20, width=1120, height=1960, style=va.Style(fill="#f3cfa2"))
    va.tag_composition_role(sky, "background")
    scene.add_node(sky, layer_id="world")
    scene.add_node(va.CircleNode(id="dusk_sun", cx=540, cy=480, r=210, style=va.Style(fill="#fce9c8")), layer_id="world")

    mtn1 = va.PathNode(id="mtn_far", d=va.PathBuilder().move_to((-20, 980)).line_to((240, 640)).line_to((520, 840)).line_to((830, 580)).line_to((1100, 880)).line_to((1100, 1940)).line_to((-20, 1940)).close().to_d(), style=va.Style(fill=planes[3]))
    va.tag_composition_role(mtn1, "environment")
    scene.add_node(mtn1, layer_id="world")

    mtn2 = va.PathNode(id="mtn_mid", d=va.PathBuilder().move_to((-20, 1180)).cubic_to((280, 1020), (740, 1240), (1100, 1060)).line_to((1100, 1940)).line_to((-20, 1940)).close().to_d(), style=va.Style(fill=planes[2]))
    va.tag_composition_role(mtn2, "environment")
    scene.add_node(mtn2, layer_id="world")

    path_d = va.axial_profile_d([(620, 1140), (470, 1340), (660, 1580), (540, 1940)], [10, 32, 64, 120], cap_start="pointed", cap_end="flat")
    scene.add_node(va.PathNode(id="winding_trail", d=path_d, style=va.Style(fill="#e8d6b8")), layer_id="world")

    near_ground = va.PathNode(id="near_hill", d=va.PathBuilder().move_to((-20, 1520)).cubic_to((360, 1430), (720, 1560), (1100, 1460)).line_to((1100, 1940)).line_to((-20, 1940)).close().to_d(), style=va.Style(fill=planes[0]))
    va.tag_composition_role(near_ground, "environment")
    scene.add_node(near_ground, layer_id="world")

    # Foreground stylized traveler + glowing lantern
    traveler = va.GroupNode(id="hero_traveler")
    va.tag_composition_role(traveler, "hero")
    scene.add_node(traveler, layer_id="hero")

    cloak_d = va.PathBuilder().move_to((380, 1490)).cubic_to((392, 1220), (446, 1110), (540, 1105)).cubic_to((634, 1110), (688, 1220), (700, 1490)).close().to_d()
    scene.add_node(va.PathNode(id="traveler_cloak", d=cloak_d, style=va.Style(fill=cloak["base"])), parent_id="hero_traveler")
    scene.add_node(va.PathNode(id="traveler_scarf", d=va.rounded_polygon_d([(448, 1085), (632, 1085), (644, 1145), (436, 1145)], radius=24), style=va.Style(fill="#ebb34b")), parent_id="hero_traveler")
    scene.add_node(va.CircleNode(id="traveler_head", cx=540, cy=1015, r=78, style=va.Style(fill=skin["base"])), parent_id="hero_traveler")
    hair_d = va.axial_profile_d([(540, 912), (470, 960), (454, 1038)], [(30, 44), (36, 48), (6, 10)])
    scene.add_node(va.PathNode(id="traveler_hair_l", d=hair_d, style=va.Style(fill=hair["base"])), parent_id="hero_traveler")
    hair_r = va.axial_profile_d([(536, 912), (610, 956), (626, 1034)], [(44, 30), (48, 36), (10, 6)])
    scene.add_node(va.PathNode(id="traveler_hair_r", d=hair_r, style=va.Style(fill=hair["base"])), parent_id="hero_traveler")
    # Lantern glow (solid concentric flat circles, zero blur!)
    scene.add_node(va.CircleNode(id="lantern_halo", cx=746, cy=1252, r=56, style=va.Style(fill="#fce9c8", opacity=0.38)), parent_id="hero_traveler")
    scene.add_node(va.RectNode(id="lantern_body", x=726, y=1224, width=40, height=56, rx=12, style=va.Style(fill="#f7c85c")), parent_id="hero_traveler")

    # Centered title lockup at bottom + subtle studio credit at top
    va.place_multiline_text(
        scene,
        "studio_brand",
        "SUNLIT STUDIO PRESENTS",
        region=(120, 210, 840, 50),
        font_size=26,
        font_weight="700",
        letter_spacing=4.5,
        align="center",
        fill="#234454",
        role="brand",
        layer_id="typography",
    )
    va.place_multiline_text(
        scene,
        "game_title",
        "VALLEY OF\nLANTERNS",
        region=(110, 1430, 860, 210),
        font_size=92,
        line_height=1.08,
        align="center",
        fill="#fbf2e2",
        role="headline",
        layer_id="typography",
    )
    return scene


def build_poster_c_editorial_tech() -> va.Scene:
    """C. Editorial Technology Poster (1080x1920) — conceptual graphic art + bold Swiss typography (ZERO dashboard!)."""
    scene = va.Scene(width=1080, height=1920, background="#111827", title="C: Editorial Tech Poster (9:16)")
    scene.add_layer("art")
    scene.add_layer("typography")

    # Full-bleed dark backdrop
    bg = va.RectNode(id="editorial_bg", x=-20, y=-20, width=1120, height=1960, style=va.Style(fill="#111827"))
    va.tag_composition_role(bg, "background")
    scene.add_node(bg, layer_id="art")

    # Oversized conceptual optical ribbons sweeping diagonally across the poster (deliberate full-bleed crop)
    ribbon1_d = va.axial_profile_d([(-80, 1480), (340, 1140), (760, 920), (1180, 620)], [130, 165, 120, 80], cap_start="flat", cap_end="flat")
    r1 = va.PathNode(id="optical_ribbon_1", d=ribbon1_d, style=va.Style(fill="#e76f51"))
    va.tag_composition_role(r1, "hero", intentional_crop=True)
    scene.add_node(r1, layer_id="art")

    ribbon2_d = va.axial_profile_d([(-60, 1640), (420, 1280), (820, 1080), (1160, 860)], [72, 110, 96, 56], cap_start="flat", cap_end="flat")
    r2 = va.PathNode(id="optical_ribbon_2", d=ribbon2_d, style=va.Style(fill="#f4a261"))
    va.tag_composition_role(r2, "secondary", intentional_crop=True)
    scene.add_node(r2, layer_id="art")

    # Precision geometric prism focal disc intersecting the waves
    prism = va.CircleNode(id="prism_core", cx=640, cy=1040, r=190, style=va.Style(fill="#2a9d8f"))
    va.tag_composition_role(prism, "focal")
    scene.add_node(prism, layer_id="art")
    prism_cut = va.PathBuilder().move_to((640, 840)).line_to((860, 840)).line_to((860, 1240)).line_to((560, 1240)).close().to_d()
    va.add_clipped_shadow_plane(scene, "prism_core", prism_cut, fill="#1d6f66", layer_id="art")

    # Bold editorial typography inside safe zone
    va.place_multiline_text(
        scene,
        "issue_kicker",
        "ISSUE 04  —  COMPUTATIONAL CRAFT",
        region=(100, 220, 860, 50),
        font_size=26,
        font_weight="700",
        letter_spacing=3.5,
        fill="#f4a261",
        role="brand",
        layer_id="typography",
    )
    va.place_multiline_text(
        scene,
        "editorial_headline",
        "DETERMINISTIC\nIMAGINATION",
        region=(100, 295, 880, 260),
        font_size=86,
        line_height=1.08,
        fill="#f8fafc",
        role="headline",
        layer_id="typography",
    )
    va.place_multiline_text(
        scene,
        "editorial_sub",
        "How autonomous vector geometry turns intent into expressive visual systems.",
        region=(100, 1480, 760, 140),
        font_size=36,
        font_weight="500",
        line_height=1.3,
        fill="#cbd5e1",
        role="subhead",
        layer_id="typography",
    )
    return scene


def main() -> None:
    prof_9_16 = va.safe_zone_profile("vertical_9_16")
    prof_1_1 = va.safe_zone_profile("square_1_1")

    poster_a = build_poster_a_dessert()
    poster_b = build_poster_b_cozy_game()
    poster_c = build_poster_c_editorial_tech()

    # Semantic 1:1 adaptation of Poster A (reorganizing roles, NOT uniform scaling!)
    poster_a_sq = va.adapt_composition_aspect(
        poster_a,
        1080,
        1080,
        role_regions={
            "background": (-20, 680, 1120, 420),
            "decoration": (560, 240, 560, 560),
            "brand": (86, 86, 540, 46),
            "headline": (86, 144, 520, 240),
            "hero": (420, 230, 580, 620),
            "subhead": (86, 845, 900, 64),
            "cta": (86, 925, 900, 48),
        },
        fit_modes={"background": "cover", "decoration": "cover"},
    )
    poster_a_sq.title = "D: Poster A Adapted to 1:1 (Semantic)"

    items = [
        ("poster_a_dessert_9x16", poster_a, prof_9_16),
        ("poster_b_cozy_game_9x16", poster_b, prof_9_16),
        ("poster_c_editorial_tech_9x16", poster_c, prof_9_16),
        ("poster_a_dessert_1x1", poster_a_sq, prof_1_1),
    ]

    report: dict[str, object] = {"compositions": []}
    rendered: list[tuple[str, Path]] = []

    for name, sc, prof in items:
        lineless = va.audit_lineless_coherence(sc)
        comp_audit = va.audit_composition_safe_zones(sc, profile=prof)
        assert lineless["ok"], f"{name} failed lineless audit: {lineless['objective_violations']}"
        assert comp_audit["ok"], f"{name} failed safe-zone audit: {comp_audit['objective_errors']}"

        svg_path = OUT_DIR / f"{name}.svg"
        png_path = OUT_DIR / f"{name}.png"
        va.export_svg(sc, svg_path)
        subprocess.run(
            [sys.executable, "-m", "vectorai", "preview", str(svg_path), "-o", str(png_path), "--width", "540"],
            check=True,
            capture_output=True,
        )
        rendered.append((sc.title or name, png_path))
        report["compositions"].append(  # type: ignore[union-attr]
            {
                "name": name,
                "canvas": [int(sc.width), int(sc.height)],
                "safe_zone_profile": prof.to_dict(),
                "safe_zone_audit_ok": comp_audit["ok"],
                "intentional_decisions": len(comp_audit["intentional_decisions"]),
                "lineless_audit_ok": lineless["ok"],
            }
        )
        print(f"OK {name}: lineless=PASS, safe_zone=PASS, intentional={len(comp_audit['intentional_decisions'])}")

    (OUT_DIR / "composition_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")

    # Build 4-panel contact sheet (preserving aspect ratios cleanly)
    pad = 24
    header = 34
    col_w = 360
    row_h_top = int(col_w * 16 / 9)  # 640
    sheet_w = col_w * 4 + pad * 5
    sheet_h = row_h_top + header + pad * 2
    sheet = Image.new("RGB", (sheet_w, sheet_h), "#181e27")
    draw = ImageDraw.Draw(sheet)

    for idx, (label, p_path) in enumerate(rendered):
        x0 = pad + idx * (col_w + pad)
        draw.text((x0 + 4, pad), label, fill="#f8fafc")
        img = Image.open(p_path).convert("RGB")
        scale = min(col_w / img.width, row_h_top / img.height)
        nw, nh = int(img.width * scale), int(img.height * scale)
        img_resized = img.resize((nw, nh))
        y_off = pad + header + (row_h_top - nh) // 2
        sheet.paste(img_resized, (x0 + (col_w - nw) // 2, y_off))

    sheet_path = OUT_DIR / "contact_sheet.png"
    sheet.save(sheet_path)
    print(f"OK contact_sheet: {sheet_path}")


if __name__ == "__main__":
    main()
