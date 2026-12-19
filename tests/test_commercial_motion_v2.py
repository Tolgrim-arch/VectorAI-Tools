"""Unit and integration tests for Commercial Motion Engine v2 (PR A core)."""

from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

from vectorai.art.choreography import (
    BeatGrid,
    TransitionSpec,
    macro_beat_pulse,
    macro_orbit_float,
    macro_punch_in,
    macro_stomp_impact,
)
from vectorai.art.kinetic_type import (
    build_kinetic_text_group,
    kinetic_mask_reveal_tracks,
    kinetic_pop_tracks,
    kinetic_typewriter_tracks,
    kinetic_wave_tracks,
)
from vectorai.art.motion_engine import (
    ColorKeyframe,
    ColorTrack,
    Keyframe,
    MorphTrack,
    Timeline,
    Track,
    compile_timeline_to_hyperframes_html,
    evaluate_timeline_scene,
    lerp_hex_oklab,
    morph_any_paths_d,
)
from vectorai.art.particles import ParticleEmitter, build_emitter_group
from vectorai.export.motion_ready import to_dom_inline_svg
from vectorai.model.nodes import CircleNode, GroupNode, LayerNode, PathNode, RectNode
from vectorai.model.scene import Scene
from vectorai.model.style import FilterDef, Style
from vectorai.svg.exporter import export_svg


def _make_scene() -> Scene:
    bg_star = CircleNode(id="bg_dot", cx=100, cy=100, r=20, style=Style(fill="#334155"), metadata={"depth": 0.3})
    hero = PathNode(
        id="hero_shape",
        d="M 200 200 L 300 200 L 300 300 L 200 300 Z",
        style=Style(fill="#38bdf8", stroke="#ffffff", stroke_width=4),
    )
    badge = RectNode(id="badge", x=180, y=340, width=140, height=48, rx=24, ry=24, style=Style(fill="#f472b6"))
    return Scene(
        width=540,
        height=960,
        background="#0b1120",
        defs=[
            FilterDef(id="neon", effect="neon_glow", std_deviation=4.0),
            FilterDef(id="hard_sh", effect="hard_shadow", dx=5.0, dy=6.0, flood_color="#000000", flood_opacity=0.8),
            FilterDef(id="chroma", effect="chromatic_split", dx=3.0),
        ],
        layers=[LayerNode(id="main", children=[GroupNode(id="bg_grp", children=[bg_star], metadata={"depth": 0.3}), hero, badge])],
    )


def test_universal_path_morph_between_different_topologies() -> None:
    # Triangle (3 lines) -> Rounded diamond (4 quads)
    tri = "M 100 20 L 180 160 L 20 160 Z"
    quad = "M 100 10 Q 190 100 100 190 Q 10 100 100 10 Z"
    for u in (0.0, 0.25, 0.5, 0.75, 1.0):
        d = morph_any_paths_d(tri, quad, u, num_segments=12)
        assert d.startswith("M ")
        assert "NaN" not in d


def test_oklab_color_interpolation_and_style_typography_filters() -> None:
    mid = lerp_hex_oklab("#ff0000", "#0000ff", 0.5)
    assert re.match(r"^#[0-9a-f]{6}$", mid)
    scene = _make_scene()
    svg = export_svg(scene)
    assert 'id="neon"' in svg
    assert 'id="hard_sh"' in svg
    assert 'id="chroma"' in svg
    assert "feColorMatrix" in svg


def test_motion_ready_always_injects_bbox_pivot_and_depth() -> None:
    scene = _make_scene()
    inline = to_dom_inline_svg(scene)
    # hero_shape had no explicit metadata["pivot"], yet must receive bbox-center transform-origin
    assert "transform-box: view-box; transform-origin: 250px 250px;" in inline
    assert 'data-depth="0.3"' in inline


def test_kinetic_typography_masked_and_tracks() -> None:
    kt = build_kinetic_text_group(
        "headline",
        "BUILD FAST",
        270,
        240,
        mode="chars",
        font_size=56,
        masked=True,
        highlight_pill={"fill": "#38bdf8"},
    )
    assert len(kt["item_ids"]) == 9  # space skipped
    assert kt["clip_def"] is not None
    assert kt["pill_id"] == "headline_pill"
    assert len(kinetic_pop_tracks(kt["item_ids"])) > 0
    assert len(kinetic_mask_reveal_tracks(kt["item_ids"])) > 0
    assert len(kinetic_wave_tracks(kt["item_ids"])) > 0
    assert len(kinetic_typewriter_tracks(kt["item_ids"])) == 9


def test_stateless_particles_all_kinds_and_seek_determinism() -> None:
    for kind in ("confetti_burst", "sparkle_twinkle", "pop_burst", "shockwave_ring", "speed_lines", "floating_bokeh"):
        em = ParticleEmitter(id=f"em_{kind}", kind=kind, origin=(270, 480), start_t=0.5, duration=1.2, count=10, seed=7)
        g1 = build_emitter_group(em, 0.9)
        g2 = build_emitter_group(em, 0.9)
        assert g1 is not None and g2 is not None
        assert g1.to_dict() == g2.to_dict()
        assert build_emitter_group(em, 0.1) is None


def test_timeline_v2_roundtrip_eval_and_hyperframes_js_syntax(tmp_path: Path) -> None:
    scene = _make_scene()
    grid = BeatGrid(bpm=128.0)
    tl = Timeline(duration=grid.at(8), fps=24)
    tl.tracks.extend(macro_punch_in("badge", start=grid.at(1), duration=grid.span(1)))
    stomp_tracks, shake = macro_stomp_impact("hero_shape", start=grid.at(0), impact_t=grid.at(0.5))
    tl.tracks.extend(stomp_tracks)
    tl.camera_shakes.append(shake)
    tl.tracks.extend(macro_beat_pulse("badge", grid.beat_times(2, 6, 1.0)))
    tl.tracks.extend(macro_orbit_float("bg_dot", start=0.0, duration=tl.duration))
    tl.tracks.append(Track(target="__camera__", prop="cam_zoom", keyframes=[Keyframe(0.0, 1.0), Keyframe(1.5, 1.15)]))
    tl.tracks.append(Track(target="__camera__", prop="cam_x", keyframes=[Keyframe(0.0, 270.0), Keyframe(1.5, 310.0)]))
    tl.color_tracks.append(ColorTrack(target="hero_shape", prop="fill", keyframes=[ColorKeyframe(0.0, "#38bdf8"), ColorKeyframe(2.0, "#f472b6")]))
    tl.morph_tracks.append(MorphTrack(target="hero_shape", from_d="M 200 200 L 300 200 L 300 300 L 200 300 Z", to_d="M 250 180 L 320 250 L 250 320 L 180 250 Z", start_t=0.5, duration=1.0))
    tl.particle_emitters.append(ParticleEmitter(id="conf", kind="confetti_burst", origin=(270, 300), start_t=0.5, duration=1.2, count=12))
    tl.transitions.append(TransitionSpec(id="wipe", kind="angled_wipe", start_t=0.0, duration=0.4))

    # JSON round-trip
    tl2 = Timeline.from_json(tl.to_json())
    assert tl2.to_dict() == tl.to_dict()

    # Evaluate in Python
    ev = evaluate_timeline_scene(scene, tl2, 0.9)
    svg = export_svg(ev)
    assert "__camera_rig__" in svg
    assert "__particles_layer__" in svg

    # Compile to HyperFrames HTML and validate JS syntax with node --check if available
    out_html = compile_timeline_to_hyperframes_html(scene, tl2, tmp_path / "index.html")
    html_text = out_html.read_text(encoding="utf-8")
    assert "scale(${cam.zoom.toFixed(4)}) rotate(${(-cam.rot).toFixed(2)}deg) translate(${dx.toFixed(2)}px, ${dy.toFixed(2)}px)" in html_text
    if shutil.which("node"):
        m = re.search(r"<script>(.*)</script>", html_text, flags=re.DOTALL)
        assert m is not None
        js_file = tmp_path / "compiled.js"
        js_file.write_text(m.group(1), encoding="utf-8")
        proc = subprocess.run(["node", "--check", str(js_file)], capture_output=True, text=True, check=False)
        assert proc.returncode == 0, proc.stderr


def test_rig_tracks_behaviors_breathe_blink_gaze_viseme() -> None:
    scene = _make_scene()
    tl = Timeline(
        duration=2.0,
        fps=24,
        behaviors=[
            {"kind": "breathe", "target": "hero_shape", "rate_hz": 0.5, "amplitude": 0.04},
            {"kind": "blink", "targets": ["badge"], "interval": 1.0, "duration": 0.2},
            {"kind": "gaze", "targets": ["bg_dot"], "keyframes": [{"t": 0.0, "dx": -4, "dy": 0}, {"t": 1.0, "dx": 4, "dy": 2}]},
            {"kind": "viseme_script", "shapes": {"closed": "badge", "ah": "hero_shape"}, "script": [{"t": 0.0, "viseme": "closed"}, {"t": 0.5, "viseme": "ah"}]},
        ],
    )
    ev0 = evaluate_timeline_scene(scene, tl, 0.2)
    assert ev0.find_node("badge").visible is True  # type: ignore[union-attr]
    assert ev0.find_node("hero_shape").visible is False  # type: ignore[union-attr]
    ev1 = evaluate_timeline_scene(scene, tl, 0.7)
    assert ev1.find_node("hero_shape").visible is True  # type: ignore[union-attr]
    assert ev1.find_node("badge").visible is False  # type: ignore[union-attr]


def test_fx_studio_presets_bridge_and_cli_motion(tmp_path: Path) -> None:
    import json

    from vectorai.cli.main import main as cli_main
    from vectorai.fx.presets import load_fx_presets

    presets = load_fx_presets()
    assert "handmade-3fps-mejor-preajuste" in presets
    assert "pixelart-smart-and-better" in presets
    assert "handmade-and-pixelart-professional" in presets

    scene = _make_scene()
    tl = Timeline(duration=0.4, fps=10)
    tl.tracks.extend(macro_punch_in("badge", start=0.0, duration=0.3))

    scene_path = tmp_path / "scene.json"
    tl_path = tmp_path / "timeline.json"
    html_path = tmp_path / "out.html"
    gif_path = tmp_path / "out.gif"
    scene_path.write_text(json.dumps(scene.to_dict()), encoding="utf-8")
    tl_path.write_text(tl.to_json(), encoding="utf-8")

    assert cli_main(["motion", "presets", "--json"]) == 0
    assert cli_main(["motion", "compile", "--scene", str(scene_path), "--timeline", str(tl_path), "--out", str(html_path), "--json"]) == 0
    assert html_path.exists()
    assert cli_main(["motion", "render", "--scene", str(scene_path), "--timeline", str(tl_path), "--out", str(gif_path), "--fps", "8", "--scale", "0.5", "--fx-preset", "handmade-3fps-mejor-preajuste", "--json"]) == 0
    assert gif_path.exists() and gif_path.stat().st_size > 100
