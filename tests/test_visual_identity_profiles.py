"""Tests for portable visual identity profiles, palette importers, and OKLab perceptual remapping."""

from __future__ import annotations

from pathlib import Path

from PIL import Image

from vectorai.color.profiles import (
    VisualIdentityProfile,
    apply_identity_profile,
    clamp_chroma_oklch,
    cluster_colors_oklab,
    import_palette,
    import_palette_from_image,
    load_identity_profile,
    nearest_palette_color,
    remap_scene_to_palette,
    save_identity_profile,
)
from vectorai.color.spaces import oklab_to_oklch, parse_hex, rgb_to_oklab
from vectorai.recipe.runner import run_recipe


def test_identity_profile_roundtrip_and_example_load(tmp_path: Path) -> None:
    example = Path("examples/profiles/cozy_warm_editorial.json")
    assert example.exists()
    profile = load_identity_profile(example)
    assert profile.name == "cozy_warm_editorial"
    assert len(profile.primary_palette) == 5
    assert profile.saturation_limits["max_chroma"] == 0.19
    assert "brand" in profile.constraints_and_exceptions["preserve_tags"]

    saved = save_identity_profile(profile, tmp_path / "copy.json")
    reloaded = load_identity_profile(saved)
    assert reloaded.to_dict() == profile.to_dict()


def test_import_palette_formats(tmp_path: Path) -> None:
    # 1. HEX list & raw string
    assert import_palette(["#FFF", "#112233"]) == ["#ffffff", "#112233"]
    assert import_palette("colors: #ff0000, #00ff00") == ["#ff0000", "#00ff00"]

    # 2. JSON
    json_file = tmp_path / "pal.json"
    json_file.write_text('{"colors": ["#123456", "#abcdef"]}', encoding="utf-8")
    assert import_palette(json_file) == ["#123456", "#abcdef"]

    # 3. GIMP .gpl
    gpl_file = tmp_path / "pal.gpl"
    gpl_file.write_text("GIMP Palette\nName: Test\n#\n255 0 0 Red\n0 128 255 Sky\n", encoding="utf-8")
    assert import_palette(gpl_file) == ["#ff0000", "#0080ff"]

    # 4. JASC-PAL .pal
    pal_file = tmp_path / "pal.pal"
    pal_file.write_text("JASC-PAL\n0100\n2\n10 20 30\n200 150 100\n", encoding="utf-8")
    assert import_palette(pal_file) == ["#0a141e", "#c89664"]

    # 5. Lospec bare .hex
    hex_file = tmp_path / "pal.hex"
    hex_file.write_text("232946\neebbc3\nfffffe\n", encoding="utf-8")
    assert import_palette(hex_file) == ["#232946", "#eebbc3", "#fffffe"]


def test_import_palette_from_local_image_deterministic(tmp_path: Path) -> None:
    img_path = tmp_path / "swatch.png"
    img = Image.new("RGB", (40, 20), (224, 122, 95))
    for x in range(20, 40):
        for y in range(20):
            img.putpixel((x, y), (61, 64, 91))
    img.save(img_path)

    pal1 = import_palette_from_image(img_path, max_colors=2)
    pal2 = import_palette(img_path, max_colors=2)
    assert pal1 == pal2
    assert len(pal1) == 2
    assert "#3d405b" in pal1 and "#e07a5f" in pal1


def test_oklab_clustering_and_chroma_clamp() -> None:
    colors = ["#ff0000", "#fe0505", "#0000ff", "#0505fe", "#ffffff", "#fafafa"]
    clustered = cluster_colors_oklab(colors, k=3)
    assert len(clustered) == 3

    muted = clamp_chroma_oklch("#ff0000", max_chroma=0.10)
    _, chroma, _ = oklab_to_oklch(rgb_to_oklab(parse_hex(muted)))
    assert chroma <= 0.11
    assert nearest_palette_color("#fe1010", ["#0000ff", "#e02020", "#ffffff"]) == "#e02020"


def test_remap_and_profile_preserve_official_brand_colors() -> None:
    recipe = {
        "schema_version": 1,
        "canvas": {"width": 200, "height": 200},
        "ops": [
            {"op": "rect", "id": "bg_rect", "x": 0, "y": 0, "width": 200, "height": 200, "fill": "#f0f0f0"},
            {"op": "circle", "id": "character_body", "cx": 100, "cy": 100, "r": 40, "fill": "#ff2222"},
            {"op": "rect", "id": "official_logo", "x": 10, "y": 10, "width": 30, "height": 30, "fill": "#00ff00", "tags": ["brand"]},
        ],
    }
    scene = run_recipe(recipe).scene
    profile = load_identity_profile("examples/profiles/cozy_warm_editorial.json")
    report = apply_identity_profile(scene, profile, remap_colors=True)

    assert report["remapped_count"] >= 1
    assert "official_logo" in report["preserved_nodes"]
    # Brand logo keeps its exact official hex
    assert scene.find_node("official_logo").style.fill == "#00ff00"
    # Non-brand shape is remapped into the profile palette
    assert scene.find_node("character_body").style.fill in profile.all_palette_colors()
    assert scene.metadata["identity_profile"]["name"] == "cozy_warm_editorial"


def test_recipe_ops_apply_identity_profile_and_remap_palette() -> None:
    recipe = {
        "schema_version": 1,
        "canvas": {"width": 200, "height": 200},
        "ops": [
            {"op": "circle", "id": "dot", "cx": 100, "cy": 100, "r": 30, "fill": "#ff0000"},
            {"op": "circle", "id": "logo_mark", "cx": 40, "cy": 40, "r": 12, "fill": "#00ff00", "tags": ["logo"]},
            {"op": "apply_identity_profile", "profile_path": "examples/profiles/cozy_warm_editorial.json", "remap_colors": True},
        ],
    }
    scene = run_recipe(recipe).scene
    assert scene.find_node("logo_mark").style.fill == "#00ff00"
    assert scene.find_node("dot").style.fill != "#ff0000"

    # Also test standalone remap_palette op
    res = remap_scene_to_palette(scene, ["#000000", "#ffffff"], preserve_ids={"logo_mark"})
    assert "logo_mark" in res["preserved_nodes"]
    assert scene.find_node("logo_mark").style.fill == "#00ff00"
    assert scene.find_node("dot").style.fill in {"#000000", "#ffffff"}
    assert isinstance(VisualIdentityProfile(name="minimal").to_dict(), dict)
