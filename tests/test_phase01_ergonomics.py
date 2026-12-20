"""Phase 01 deterministic ergonomics, discovery, and integration tests (A–F).

Uses strictly public top-level ``vectorai`` APIs and CLI discovery commands.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

import vectorai as va


# ---------------------------------------------------------------------------
# A. Organic illustration with layers, solid colors, and SVG export
# ---------------------------------------------------------------------------
def test_a_organic_illustration_layers_and_svg_export(tmp_path: Path) -> None:
    scene = va.Scene(width=512, height=512, background="#faf7f2", title="Organic Botanical")
    scene.add_layer("backdrop")
    scene.add_layer("subject")

    blob_d = va.organic_blob_d(cx=256, cy=260, rx=130, ry=150, lobes=7, seed=42)
    scene.add_node(
        va.PathNode(id="leaf_body", d=blob_d, style=va.Style(fill="#2a9d8f")),
        layer_id="subject",
    )
    vein_d = va.organic_curve_d([(256, 370), (252, 260), (260, 145)], closed=False, smoothness=0.45)
    scene.add_node(
        va.PathNode(
            id="leaf_vein",
            d=vein_d,
            style=va.Style(fill="none", stroke="#e9f5db", stroke_width=4, stroke_linecap="round"),
        ),
        layer_id="subject",
    )

    out_a = tmp_path / "organic_a.svg"
    svg_text = va.export_svg(scene, out_a)
    assert out_a.exists()
    assert out_a.read_text(encoding="utf-8") == svg_text
    assert 'id="leaf_body"' in svg_text
    assert 'fill="#2a9d8f"' in svg_text

    out_b = tmp_path / "organic_b.svg"
    returned_path = scene.save_svg(out_b)
    assert returned_path == out_b
    assert out_b.read_text(encoding="utf-8") == scene.to_svg()


# ---------------------------------------------------------------------------
# B. Hierarchical scene with transforms and Point2D/tuple normalization
# ---------------------------------------------------------------------------
def test_b_hierarchical_scene_transforms_and_points() -> None:
    p1 = va.normalize_point((10, 20))
    p2 = va.normalize_point({"x": 40, "y": 60})
    pts = va.normalize_points([p1, [25, 35], p2])
    assert len(pts) == 3
    x, y = p1  # Point2D unpacks cleanly like a 2-tuple
    assert (x, y) == (10.0, 20.0)
    assert p1[0] == 10.0 and p1[1] == 20.0
    assert p1.distance_to((10, 30)) == pytest.approx(10.0)

    scene = va.Scene(width=640, height=360, background="#1d3557")
    scene.add_layer("stage")
    group = va.GroupNode(
        id="badge_group",
        transform=va.Transform2D.translate(120, 80).compose(va.Transform2D.rotate(12)),
    )
    scene.add_node(group, layer_id="stage")
    scene.add_node(
        va.RectNode(id="card", x=0, y=0, width=160, height=90, rx=16, style=va.Style(fill="#f1faee")),
        parent_id="badge_group",
    )
    scene.add_node(
        va.CircleNode(id="accent_dot", cx=36, cy=45, r=14, style=va.Style(fill="#e63946")),
        parent_id="badge_group",
    )
    svg = scene.to_svg()
    assert 'id="badge_group"' in svg
    assert 'id="card"' in svg
    assert 'id="accent_dot"' in svg


# ---------------------------------------------------------------------------
# C. Articulated character using existing rigging APIs
# ---------------------------------------------------------------------------
def test_c_articulated_character_rigging() -> None:
    rig = va.SkeletonRig(
        bones=[
            va.Bone(id="torso", origin=(256.0, 320.0), length=100.0, angle_deg=-90.0),
            va.Bone(id="upper_arm", parent_id="torso", length=65.0, angle_deg=35.0),
            va.Bone(id="forearm", parent_id="upper_arm", length=55.0, angle_deg=-20.0),
        ]
    )
    world = rig.solve_fk()
    assert "torso" in world and "forearm" in world

    ik = va.solve_two_bone_ik((256.0, 240.0), (340.0, 210.0), 65.0, 55.0)
    assert "joint" in ik and "effector" in ik

    scene = va.Scene(width=512, height=512, background="#fefae0")
    scene.add_layer("character")
    eye = va.build_cartoon_eye_rig("hero_eye", cx=230, cy=180, rx=18, ry=20)
    mouth = va.build_mouth_rig("hero_mouth", cx=256, cy=220, width=36, viseme="smile")
    limb = va.build_rubber_hose_limb(
        "hero_arm",
        start=(256.0, 240.0),
        end=ik["effector"],
        thickness=14.0,
        stroke="#264653",
    )
    scene.add_node(eye, layer_id="character")
    scene.add_node(mouth, layer_id="character")
    scene.add_node(limb, layer_id="character")
    svg = scene.to_svg()
    assert "hero_eye" in svg
    assert "hero_mouth" in svg
    assert "hero_arm" in svg


# ---------------------------------------------------------------------------
# D & E. Multi-shot sequence + HyperFrames compilation via Production workflow
# ---------------------------------------------------------------------------
def test_d_and_e_multishot_production_and_hyperframes_compilation(tmp_path: Path) -> None:
    brief = va.CreativeBrief(
        goal="Minimal two-shot brand reveal",
        subject="Abstract geometric mascot",
        audience="Developers",
        format_aspect="vertical_9_16",
        target_duration_sec=3.0,
    )
    bible = va.StyleBible(
        name="lineless-flat",
        aesthetic_direction="professional lineless flat art",
        palette=["#faf7f2", "#e76f51", "#264653"],
    )
    prod = va.Production(
        name="ergonomics_demo",
        width=1080,
        height=1920,
        fps=24,
        brief=brief,
        style_bible=bible,
        background="$bg",
        palette={"bg": "#faf7f2", "primary": "#e76f51", "ink": "#264653"},
    )

    s1 = prod.create_scene("shot1")
    s1.add_layer("main")
    s1.add_node(
        va.CircleNode(id="hero_orb", cx=540, cy=960, r=180, style=va.Style(fill="$primary")),
        layer_id="main",
    )
    tl1 = va.Timeline(
        duration=1.5,
        fps=24,
        tracks=[
            va.Track(
                target="hero_orb",
                prop="ty",
                keyframes=[va.Keyframe(0.0, 120.0), va.Keyframe(1.5, 0.0, easing="ease_out")],
            )
        ],
        camera_shakes=[va.CameraShake(start_t=0.2, duration=0.4, intensity=4.0, frequency=6.0)],
    )

    s2 = prod.create_scene("shot2")
    s2.add_layer("main")
    s2.add_node(
        va.RectNode(id="end_card", x=180, y=760, width=720, height=400, rx=32, style=va.Style(fill="$ink")),
        layer_id="main",
    )

    prod.add_shot(
        "s1",
        s1,
        duration=1.5,
        timeline=tl1,
        transition_out=va.TransitionSpec(id="tr_s1", kind="iris_wipe", start_t=1.2, duration=0.3),
    )
    prod.add_shot("s2", s2, duration=1.5)

    # D. Verify deterministic storyboard evaluation across shots
    mid_s1 = prod.evaluate_at(0.75)
    assert mid_s1.find_node("hero_orb") is not None
    mid_s2 = prod.evaluate_at(2.25)
    assert mid_s2.find_node("end_card") is not None

    # E. Compile to HyperFrames HTML and verify output structure
    hf_path = tmp_path / "index.html"
    html = prod.compile_hyperframes(hf_path, composition_id="ergonomics_demo")
    assert hf_path.exists()
    assert hf_path.read_text(encoding="utf-8") == html
    assert "data-composition-id" in html
    assert "<svg" in html
    assert "hero_orb" in html
    assert "end_card" in html


# ---------------------------------------------------------------------------
# F. Actionable error recovery & live CLI API discovery
# ---------------------------------------------------------------------------
def test_f_actionable_errors_and_cli_api_discovery() -> None:
    scene = va.Scene(width=200, height=200)
    scene.add_layer("main")
    with pytest.raises(ValueError, match="ensure_layer"):
        scene.add_layer("main", exist_ok=False)

    scene.add_node(va.CircleNode(id="c1", cx=50, cy=50, r=10), layer_id="main")
    with pytest.raises(ValueError, match="next_id"):
        scene.add_node(va.CircleNode(id="c1", cx=60, cy=60, r=10), layer_id="main")

    with pytest.raises(ValueError, match="Available containers"):
        scene.add_node(va.CircleNode(id="c2", cx=50, cy=50, r=10), parent_id="missing_group")

    with pytest.raises(ValueError, match="Expected Point2D"):
        va.normalize_point("bad-point")  # type: ignore[arg-type]

    # Live CLI Python API discovery
    proc = subprocess.run(
        [sys.executable, "-m", "vectorai", "api", "Scene.add_layer", "--json", "--compact"],
        capture_output=True,
        text=True,
        check=True,
    )
    payload = json.loads(proc.stdout)
    assert payload["ok"] is True
    assert payload["symbol"] == "Scene.add_layer"
    assert any(p["name"] == "exist_ok" for p in payload["parameters"])

    proc_cat = subprocess.run(
        [sys.executable, "-m", "vectorai", "api", "--json", "--compact"],
        capture_output=True,
        text=True,
        check=True,
    )
    cat_payload = json.loads(proc_cat.stdout)
    assert cat_payload["ok"] is True
    assert "workflow" in cat_payload["categories"]
    assert "storyboard" in cat_payload["categories"]
