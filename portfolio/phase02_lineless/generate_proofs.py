"""Generate the 4 Phase 02 Lineless Flat Art visual proof illustrations + PNG previews + contact sheet.

Uses strictly public ``vectorai`` APIs (zero external images or one-off engine generators).
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw

import vectorai as va

OUT_DIR = Path(__file__).resolve().parent


def build_a_japanese_dessert() -> va.Scene:
    """A. Japanese matcha daifuku mochi with strawberry & organic silhouette + flat shading."""
    pal = va.build_semantic_flat_palette(
        background="#f6f1e7",
        primary="#89a87a",
        secondary="#d95d5d",
        accent="#e8d8c3",
    )
    plate_ramp = va.build_material_ramp("#3c4856")
    scene = va.Scene(width=512, height=512, background="$bg", palette=pal, title="A: Japanese Matcha Daifuku")
    scene.add_layer("plate")
    scene.add_layer("dessert")

    # Ceramic plate (solid flat + rim shadow)
    scene.add_node(
        va.EllipseNode(id="plate_shadow", cx=264, cy=358, rx=168, ry=52, style=va.Style(fill="#dfd5c5")),
        layer_id="plate",
    )
    scene.add_node(
        va.EllipseNode(id="plate_base", cx=256, cy=342, rx=164, ry=48, style=va.Style(fill=plate_ramp["base"])),
        layer_id="plate",
    )
    scene.add_node(
        va.EllipseNode(id="plate_inner", cx=256, cy=338, rx=126, ry=32, style=va.Style(fill=plate_ramp["shadow_primary"])),
        layer_id="plate",
    )

    # Organic mochi body + flat volume
    mochi_d = va.organic_blob_d(cx=256, cy=278, rx=112, ry=76, lobes=6, irregularity=0.06, seed=14)
    scene.add_node(va.PathNode(id="mochi_body", d=mochi_d, style=va.Style(fill="$primary")), layer_id="dessert")
    va.build_flat_volume(scene, "mochi_body", light_angle_deg=-130, include_contact_shadow=True, layer_id="dessert")

    # Strawberry crown + flat volume
    berry_d = va.organic_blob_d(cx=264, cy=188, rx=40, ry=46, lobes=5, irregularity=0.08, seed=21)
    scene.add_node(va.PathNode(id="strawberry", d=berry_d, style=va.Style(fill="$secondary")), layer_id="dessert")
    va.build_flat_volume(scene, "strawberry", light_angle_deg=-130, layer_id="dessert")

    # Matcha leaf accent + internal vein
    leaf_d = va.organic_blob_d(cx=214, cy=196, rx=30, ry=14, lobes=4, irregularity=0.07, seed=3)
    scene.add_node(
        va.PathNode(
            id="leaf",
            d=leaf_d,
            transform=va.Transform2D.translate(214, 196).compose(va.Transform2D.rotate(-22)).compose(va.Transform2D.translate(-214, -196)),
            style=va.Style(fill="#4f7750"),
        ),
        layer_id="dessert",
    )
    scene.add_node(
        va.PathNode(
            id="leaf_vein",
            d=va.organic_curve_d([(192, 203), (214, 196), (236, 189)], closed=False),
            style=va.Style(fill="none", stroke="#b7d3a8", stroke_width=2.5, stroke_linecap="round"),
        ),
        layer_id="dessert",
    )
    return scene


def build_b_expressive_character() -> va.Scene:
    """B. Expressive lineless character with organic silhouette, flat shading, and internal details."""
    skin = va.build_material_ramp("#f2b89b")
    hair = va.build_material_ramp("#2b3445")
    coat = va.build_material_ramp("#d96b43")
    scene = va.Scene(width=512, height=512, background="#f4efe6", title="B: Expressive Lineless Character")
    scene.add_layer("backdrop")
    scene.add_layer("character")

    # Soft asymmetric backdrop shape
    scene.add_node(
        va.PathNode(
            id="bg_halo",
            d=va.organic_blob_d(cx=264, cy=256, rx=185, ry=170, lobes=6, irregularity=0.07, seed=7),
            style=va.Style(fill="#e8decb"),
        ),
        layer_id="backdrop",
    )

    # Coat / shoulders
    coat_d = va.organic_blob_d(cx=256, cy=405, rx=140, ry=98, lobes=6, irregularity=0.05, seed=11)
    scene.add_node(va.PathNode(id="coat_body", d=coat_d, style=va.Style(fill=coat["base"])), layer_id="character")
    va.build_flat_volume(scene, "coat_body", light_angle_deg=-135, layer_id="character")

    # Neck + Head
    scene.add_node(
        va.RectNode(id="neck", x=232, y=288, width=48, height=56, rx=20, style=va.Style(fill=skin["shadow_primary"])),
        layer_id="character",
    )
    head_d = va.organic_blob_d(cx=256, cy=218, rx=78, ry=88, lobes=6, irregularity=0.04, seed=5)
    scene.add_node(va.PathNode(id="head", d=head_d, style=va.Style(fill=skin["base"])), layer_id="character")
    va.build_flat_volume(scene, "head", light_angle_deg=-135, layer_id="character")

    # Hair silhouette (controlled asymmetry)
    hair_d = va.organic_blob_d(cx=252, cy=156, rx=92, ry=58, lobes=7, irregularity=0.11, seed=19)
    scene.add_node(va.PathNode(id="hair_mass", d=hair_d, style=va.Style(fill=hair["base"])), layer_id="character")
    va.build_flat_volume(scene, "hair_mass", light_angle_deg=-135, layer_id="character")

    # Eyes (solid lineless shapes) + expressive internal strokes (brows & smile)
    for side, cx in (("left", 226), ("right", 286)):
        scene.add_node(va.EllipseNode(id=f"eye_{side}", cx=cx, cy=216, rx=9, ry=11, style=va.Style(fill="#1e242b")), layer_id="character")
        scene.add_node(va.CircleNode(id=f"cheek_{side}", cx=cx + (-12 if side == "left" else 12), cy=238, r=14, style=va.Style(fill="#e88d7a", opacity=0.45)), layer_id="character")
        brow_d = va.organic_curve_d([(cx - 16, 196), (cx, 190), (cx + 16, 195)], closed=False)
        scene.add_node(
            va.PathNode(id=f"brow_{side}", d=brow_d, style=va.Style(fill="none", stroke="#1e242b", stroke_width=4.5, stroke_linecap="round")),
            layer_id="character",
        )
    smile_d = va.organic_curve_d([(236, 250), (256, 266), (278, 248)], closed=False)
    scene.add_node(
        va.PathNode(id="mouth_smile", d=smile_d, style=va.Style(fill="none", stroke="#6b2d26", stroke_width=4.5, stroke_linecap="round")),
        layer_id="character",
    )
    return scene


def build_c_layered_scene() -> va.Scene:
    """C. Layered coastal/mountain scene with depth planes and OKLCH chromatic separation."""
    planes = va.build_depth_plane_colors("#264653", atmosphere_hex="#f4e8d1", planes=4)
    scene = va.Scene(width=512, height=512, background="#f4e8d1", title="C: Layered Depth Scene")
    scene.add_layer("sky")
    scene.add_layer("far")
    scene.add_layer("mid")
    scene.add_layer("near")

    # Sun disc
    scene.add_node(va.CircleNode(id="sun", cx=360, cy=135, r=54, style=va.Style(fill="#e9b44c")), layer_id="sky")

    # Far ridge (plane 3)
    scene.add_node(
        va.PathNode(id="ridge_far", d="M 0 320 Q 130 205 265 275 T 512 240 L 512 512 L 0 512 Z", style=va.Style(fill=planes[3])),
        layer_id="far",
    )
    # Mid ridge (plane 2)
    scene.add_node(
        va.PathNode(id="ridge_mid", d="M 0 365 Q 160 270 320 330 T 512 300 L 512 512 L 0 512 Z", style=va.Style(fill=planes[2])),
        layer_id="mid",
    )
    # Near slope (plane 1)
    scene.add_node(
        va.PathNode(id="slope_near", d="M 0 415 Q 200 355 380 410 T 512 390 L 512 512 L 0 512 Z", style=va.Style(fill=planes[1])),
        layer_id="near",
    )
    # Foreground silhouette tree (plane 0)
    scene.add_node(va.RectNode(id="tree_trunk", x=96, y=350, width=20, height=130, rx=6, style=va.Style(fill=planes[0])), layer_id="near")
    canopy_d = va.organic_blob_d(cx=106, cy=315, rx=62, ry=74, lobes=7, irregularity=0.1, seed=31)
    scene.add_node(va.PathNode(id="tree_canopy", d=canopy_d, style=va.Style(fill=planes[0])), layer_id="near")
    va.build_flat_volume(scene, "tree_canopy", light_angle_deg=-45, layer_id="near")
    return scene


def build_d_complex_object() -> va.Scene:
    """D. Multi-material artisanal ceramic teapot with brass handle & wooden lid knob via flat shading."""
    ceramic = va.build_material_ramp("#3d6b7d")
    wood = va.build_material_ramp("#8d5b3e")
    brass = va.build_material_ramp("#d4a24c")

    scene = va.Scene(width=512, height=512, background="#f5f0e6", title="D: Multi-Material Teapot")
    scene.add_layer("surface")
    scene.add_layer("teapot")

    # Table plane + cast shadow
    scene.add_node(va.RectNode(id="table", x=0, y=355, width=512, height=157, style=va.Style(fill="#e6dccb")), layer_id="surface")
    scene.add_node(va.EllipseNode(id="pot_cast_shadow", cx=272, cy=378, rx=135, ry=28, style=va.Style(fill="#cbbba3")), layer_id="surface")

    # Brass arch handle
    handle_d = "M 178 228 C 178 112 334 112 334 228"
    scene.add_node(
        va.PathNode(id="brass_handle", d=handle_d, style=va.Style(fill="none", stroke=brass["base"], stroke_width=14, stroke_linecap="round")),
        layer_id="teapot",
    )
    # Ceramic spout
    spout_d = "M 342 260 Q 408 242 426 202 L 410 192 Q 388 222 336 232 Z"
    scene.add_node(va.PathNode(id="ceramic_spout", d=spout_d, style=va.Style(fill=ceramic["shadow_primary"])), layer_id="teapot")

    # Ceramic body + flat volume
    pot_d = va.organic_blob_d(cx=256, cy=294, rx=118, ry=88, lobes=6, irregularity=0.03, seed=2)
    scene.add_node(va.PathNode(id="ceramic_body", d=pot_d, style=va.Style(fill=ceramic["base"])), layer_id="teapot")
    va.build_flat_volume(scene, "ceramic_body", light_angle_deg=-135, include_contact_shadow=True, layer_id="teapot")

    # Wooden lid & knob + flat volume
    scene.add_node(va.EllipseNode(id="wood_lid", cx=256, cy=214, rx=66, ry=18, style=va.Style(fill=wood["base"])), layer_id="teapot")
    scene.add_node(va.CircleNode(id="wood_knob", cx=256, cy=194, r=15, style=va.Style(fill=wood["highlight_flat"])), layer_id="teapot")
    va.build_flat_volume(scene, "wood_lid", light_angle_deg=-135, layer_id="teapot")
    return scene


def main() -> None:
    builders = [
        ("a_japanese_dessert", build_a_japanese_dessert),
        ("b_expressive_character", build_b_expressive_character),
        ("c_layered_scene", build_c_layered_scene),
        ("d_complex_object", build_d_complex_object),
    ]
    png_paths: list[tuple[str, Path]] = []
    for name, fn in builders:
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
        png_paths.append((scene.title or name, png_path))
        print(f"OK {name}: audit=PASS, svg={svg_path.name}, png={png_path.name}")

    # Build 2x2 contact sheet
    tile = 512
    pad = 24
    header = 36
    sheet_w = tile * 2 + pad * 3
    sheet_h = (tile + header) * 2 + pad * 3
    sheet = Image.new("RGB", (sheet_w, sheet_h), "#1e242b")
    draw = ImageDraw.Draw(sheet)

    for idx, (label, p_path) in enumerate(png_paths):
        col = idx % 2
        row = idx // 2
        x0 = pad + col * (tile + pad)
        y0 = pad + row * (tile + header + pad)
        img = Image.open(p_path).convert("RGB").resize((tile, tile))
        sheet.paste(img, (x0, y0 + header))
        draw.text((x0 + 8, y0 + 10), label, fill="#f8f5ef")

    sheet_path = OUT_DIR / "contact_sheet.png"
    sheet.save(sheet_path)
    print(f"OK contact_sheet: {sheet_path}")


if __name__ == "__main__":
    main()
