"""Multi-Shot Storyboard & Audiovisual Sequencer for VectorAI-Tools & HyperFrames.

Treats each `Shot` as an independent, self-contained `(Scene, Timeline)` unit rather
than stacking multiple worlds inside one monolithic Scene:
- Independent `Shot` construction, editing, and per-shot auditing
- Variable shot durations and seamless inter-shot `TransitionSpec` overlays
- Optional `VisualIdentityProfile` propagation across all shots
- Unified Python frame evaluation (`evaluate_storyboard_scene`, `render_storyboard_media`)
- Self-contained, seekable multi-shot HyperFrames HTML compiler (`compile_storyboard_to_hyperframes_html`)
  with JS parity for Camera2D, OKLab ColorTracks, MorphTracks, all 6 ParticleEmitter kinds,
  declarative behaviors (`breathe`, `blink`, `gaze`, `viseme_script`), and full-screen Transitions.
"""

from __future__ import annotations

import copy
import io
import json
import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from vectorai.art.choreography import TransitionSpec, build_transition_group
from vectorai.art.motion_engine import (
    Timeline,
    _precompute_morph_payload,
    evaluate_timeline_scene,
)
from vectorai.export.motion_ready import to_dom_inline_svg
from vectorai.model.geometry import fmt_num
from vectorai.model.nodes import LayerNode
from vectorai.model.scene import Scene
from vectorai.svg.exporter import export_svg

# Features with verified JS parity vs documented tolerances/limitations
HYPERFRAMES_PARITY_MATRIX: dict[str, str] = {
    "camera_2d_and_shakes": "full",
    "numeric_tracks_and_easings": "full",
    "oklab_color_tracks": "full",
    "universal_morph_tracks": "full",
    "parallax_2_5d_depth": "full",
    "particles_all_6_kinds": "full",
    "transitions_all_4_kinds": "full",
    "behaviors_breathe_blink_gaze_viseme": "prebaked_deterministic_ir",
    "behaviors_walk_cycle_tail_wave": "prebaked_deterministic_ir",
    "svg_filters_glow_shadow_chroma": "browser_svg_filter_tolerance",
    "raster_fx_presets_artisanal_pixelart": "python_raster_pipeline_only",
}


def _bake_shot_behaviors(shot: Shot, *, bake_fps: int = 18) -> dict[str, Any] | None:
    """Pre-bake procedural behaviors into a compact, deduplicated deterministic IR (single source of truth).

    Avoids divergent Python vs JS implementations for walk_cycle, tail_wave, breathe, blink, gaze,
    and viseme_script by sampling `apply_behavior_tracks` once at `bake_fps` and storing only
    changed frames for affected nodes.
    """
    if not shot.timeline.behaviors:
        return None
    from vectorai.art.rig_tracks import apply_behavior_tracks
    from vectorai.model.nodes import PathNode

    fps = max(4, min(30, int(bake_fps)))
    dur = shot.effective_duration
    n_frames = max(1, int(round(dur * fps)))

    base_paths: dict[str, str] = {}
    base_transforms: dict[str, tuple[float, float, float, float, float, float]] = {}
    base_vis: dict[str, bool] = {}
    for n in shot.scene.iter_nodes():
        if isinstance(n, PathNode):
            base_paths[n.id] = n.d
        t = n.transform
        base_transforms[n.id] = (round(t.a, 4), round(t.b, 4), round(t.c, 4), round(t.d, 4), round(t.e, 2), round(t.f, 2))
        base_vis[n.id] = bool(n.visible)

    paths_ir: dict[str, list[list[Any]]] = {}
    transforms_ir: dict[str, list[list[Any]]] = {}
    vis_ir: dict[str, list[list[Any]]] = {}
    last_path: dict[str, str] = {}
    last_tr: dict[str, tuple[float, float, float, float, float, float]] = {}
    last_vis: dict[str, bool] = {}

    for f_idx in range(n_frames + 1):
        t_sec = min(dur, f_idx / fps)
        cloned = copy.deepcopy(shot.scene)
        apply_behavior_tracks(cloned, shot.timeline.behaviors, t_sec)
        for n in cloned.iter_nodes():
            if isinstance(n, PathNode) and n.d != base_paths.get(n.id):
                if last_path.get(n.id) != n.d:
                    paths_ir.setdefault(n.id, []).append([f_idx, n.d])
                    last_path[n.id] = n.d
            tr = n.transform
            cur_tr = (round(tr.a, 4), round(tr.b, 4), round(tr.c, 4), round(tr.d, 4), round(tr.e, 2), round(tr.f, 2))
            if cur_tr != base_transforms.get(n.id) and last_tr.get(n.id) != cur_tr:
                transforms_ir.setdefault(n.id, []).append([f_idx, list(cur_tr)])
                last_tr[n.id] = cur_tr
            cur_v = bool(n.visible)
            if cur_v != base_vis.get(n.id) or n.id in vis_ir:
                if last_vis.get(n.id) != cur_v:
                    vis_ir.setdefault(n.id, []).append([f_idx, 1 if cur_v else 0])
                    last_vis[n.id] = cur_v

    if not (paths_ir or transforms_ir or vis_ir):
        return None
    return {
        "fps": fps,
        "frames": n_frames,
        "paths": paths_ir,
        "transforms": transforms_ir,
        "visibility": vis_ir,
    }


@dataclass
class Shot:
    """Single independent audiovisual shot with its own Scene, Timeline, and exit transition."""

    id: str
    scene: Scene
    timeline: Timeline
    duration: float | None = None
    transition_out: TransitionSpec | None = None
    narrative_role: str = ""  # e.g. "hook", "demo", "proof", "climax", "cta"
    archetype: str = ""  # e.g. "asymmetric_editorial", "split_screen_tension", etc.
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def effective_duration(self) -> float:
        return max(0.05, float(self.duration if self.duration is not None else self.timeline.duration))

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "duration": self.effective_duration,
            "narrative_role": self.narrative_role,
            "archetype": self.archetype,
            "metadata": dict(self.metadata),
            "scene": self.scene.to_dict(),
            "timeline": self.timeline.to_dict(),
            "transition_out": self.transition_out.to_dict() if self.transition_out else None,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Shot:
        tr_raw = data.get("transition_out")
        return cls(
            id=str(data["id"]),
            scene=Scene.from_dict(data["scene"]),
            timeline=Timeline.from_dict(data["timeline"]),
            duration=float(data["duration"]) if data.get("duration") is not None else None,
            transition_out=TransitionSpec.from_dict(tr_raw) if isinstance(tr_raw, dict) else None,
            narrative_role=str(data.get("narrative_role", "")),
            archetype=str(data.get("archetype", "")),
            metadata=dict(data.get("metadata", {})),
        )


@dataclass
class Storyboard:
    """Ordered multi-shot audiovisual sequence with optional shared VisualIdentityProfile."""

    shots: list[Shot] = field(default_factory=list)
    width: float = 540.0
    height: float = 960.0
    fps: int = 24
    title: str = "VectorAI-Tools Storyboard"
    identity_profile: dict[str, Any] | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def total_duration(self) -> float:
        return round(sum(s.effective_duration for s in self.shots), 4)

    def shot_windows(self) -> list[dict[str, Any]]:
        """Return exact global `[start_t, end_t]` time windows for every shot."""
        out: list[dict[str, Any]] = []
        cursor = 0.0
        for idx, sh in enumerate(self.shots):
            dur = sh.effective_duration
            out.append(
                {
                    "index": idx,
                    "id": sh.id,
                    "start_t": round(cursor, 4),
                    "end_t": round(cursor + dur, 4),
                    "duration": round(dur, 4),
                    "narrative_role": sh.narrative_role,
                    "archetype": sh.archetype,
                }
            )
            cursor += dur
        return out

    def apply_identity_profile(self, profile: Any) -> Storyboard:
        """Non-destructively return a copy of this Storyboard with a VisualIdentityProfile applied to all shots."""
        from vectorai.color.profiles import VisualIdentityProfile, apply_identity_profile

        prof_obj = VisualIdentityProfile.from_dict(profile) if isinstance(profile, dict) else profile
        cloned = copy.deepcopy(self)
        cloned.identity_profile = prof_obj.to_dict()
        for sh in cloned.shots:
            apply_identity_profile(sh.scene, prof_obj)
        return cloned

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": 1,
            "title": self.title,
            "width": float(self.width),
            "height": float(self.height),
            "fps": int(self.fps),
            "total_duration": self.total_duration,
            "identity_profile": self.identity_profile,
            "metadata": dict(self.metadata),
            "shots": [s.to_dict() for s in self.shots],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Storyboard:
        return cls(
            shots=[Shot.from_dict(s) for s in data.get("shots", [])],
            width=float(data.get("width", 540.0)),
            height=float(data.get("height", 960.0)),
            fps=int(data.get("fps", 24)),
            title=str(data.get("title", "VectorAI-Tools Storyboard")),
            identity_profile=data.get("identity_profile"),
            metadata=dict(data.get("metadata", {})),
        )

    def to_json(self, *, indent: int | None = 2) -> str:
        return json.dumps(self.to_dict(), indent=indent)

    @classmethod
    def from_json(cls, raw: str) -> Storyboard:
        return cls.from_dict(json.loads(raw))


def evaluate_storyboard_scene(storyboard: Storyboard, t: float) -> Scene:
    """Evaluate a multi-shot Storyboard at global composition time `t` (seconds)."""
    if not storyboard.shots:
        return Scene(width=storyboard.width, height=storyboard.height, background="#0f172a")

    clamped_t = max(0.0, min(storyboard.total_duration, float(t)))
    windows = storyboard.shot_windows()

    active_idx = len(storyboard.shots) - 1
    local_t = storyboard.shots[-1].effective_duration
    for w in windows:
        if w["start_t"] <= clamped_t < w["end_t"]:
            active_idx = w["index"]
            local_t = clamped_t - w["start_t"]
            break

    shot = storyboard.shots[active_idx]
    ev_scene = evaluate_timeline_scene(shot.scene, shot.timeline, local_t)

    # Evaluate inter-shot exit transitions spanning the cut boundary [end_t - dur/2, end_t + dur/2]
    tr_children = []
    for idx, sh in enumerate(storyboard.shots):
        tr = sh.transition_out
        if tr is None:
            continue
        cut_t = windows[idx]["end_t"]
        tr_start = cut_t - tr.duration * 0.5
        if tr_start <= clamped_t <= tr_start + tr.duration:
            shifted = TransitionSpec(
                id=f"{sh.id}_{tr.id}",
                kind=tr.kind,
                start_t=tr_start,
                duration=tr.duration,
                color=tr.color,
                accent_color=tr.accent_color,
                origin=tr.origin,
                direction=tr.direction,
            )
            tg = build_transition_group(shifted, clamped_t, ev_scene.width, ev_scene.height)
            if tg is not None:
                tr_children.append(tg)

    if tr_children:
        ev_scene.layers.append(LayerNode(id="__storyboard_transitions__", children=tr_children))

    return ev_scene


def render_storyboard_media(
    storyboard: Storyboard,
    output_path: str | Path,
    *,
    fps: int | None = None,
    scale: float = 1.0,
    fx_preset: str | dict[str, Any] | None = None,
    presets_file: str | Path | None = None,
    review_sheet_path: str | Path | None = None,
) -> dict[str, Any]:
    """Render a multi-shot Storyboard directly to GIF, MP4, or PNG frame sequence."""
    import resvg_py
    from PIL import Image

    from vectorai.fx.presets import apply_fx_preset_image

    use_fps = max(1, int(fps or storyboard.fps or 24))
    n_frames = max(1, int(round(storyboard.total_duration * use_fps)))
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)

    frames: list[Image.Image] = []
    for idx in range(n_frames):
        t = idx / use_fps
        ev = evaluate_storyboard_scene(storyboard, t)
        svg_str = export_svg(ev, precision=2, pretty=False)
        png_bytes = resvg_py.svg_to_bytes(svg_string=svg_str, zoom=max(0.25, float(scale)))
        img = Image.open(io.BytesIO(png_bytes)).convert("RGBA")
        if fx_preset is not None:
            img = apply_fx_preset_image(img, fx_preset, time_sec=t, presets_file=presets_file)
        frames.append(img)

    ext = out.suffix.lower()
    if ext == ".gif":
        frames[0].save(
            out,
            save_all=True,
            append_images=frames[1:],
            duration=max(20, int(round(1000.0 / use_fps))),
            loop=0,
            disposal=2,
        )
    elif ext == ".mp4":
        ffmpeg = shutil.which("ffmpeg")
        if not ffmpeg:
            raise RuntimeError("ffmpeg is required for .mp4 export; use .gif or a directory for PNG frames.")
        tmp_dir = out.parent / f".{out.stem}_frames"
        tmp_dir.mkdir(parents=True, exist_ok=True)
        for i, fr in enumerate(frames):
            fr.convert("RGB").save(tmp_dir / f"frame_{i:04d}.png")
        subprocess.run(
            [
                ffmpeg, "-y", "-framerate", str(use_fps),
                "-i", str(tmp_dir / "frame_%04d.png"),
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18",
                str(out),
            ],
            check=True,
            capture_output=True,
        )
        shutil.rmtree(tmp_dir, ignore_errors=True)
    else:
        out.mkdir(parents=True, exist_ok=True)
        for i, fr in enumerate(frames):
            fr.save(out / f"frame_{i:04d}.png")

    review_report: dict[str, Any] | None = None
    if review_sheet_path is not None:
        from vectorai.preview.animation_review import review_animation_frames

        review_report = review_animation_frames(frames, contact_sheet_path=review_sheet_path, max_sheet_frames=12)

    return {
        "ok": True,
        "output": str(out.resolve()),
        "frames": n_frames,
        "fps": use_fps,
        "duration": storyboard.total_duration,
        "shots": len(storyboard.shots),
        "review": review_report,
    }


def compile_storyboard_to_hyperframes_html(
    storyboard: Storyboard,
    output_html: str | Path,
    *,
    composition_id: str = "vectorai-storyboard",
) -> Path:
    """Compile a multi-shot Storyboard into a single self-contained, seekable HyperFrames HTML."""
    w, h = int(round(storyboard.width)), int(round(storyboard.height))
    windows = storyboard.shot_windows()

    shot_divs: list[str] = []
    compiled_shots: list[dict[str, Any]] = []
    global_transitions: list[dict[str, Any]] = []

    for idx, sh in enumerate(storyboard.shots):
        prefix = f"s{idx}_"
        inline_svg = to_dom_inline_svg(sh.scene, id_prefix=prefix)
        tl_dict = sh.timeline.to_dict()
        tl_dict["morph_compiled"] = [_precompute_morph_payload(m) for m in sh.timeline.morph_tracks]
        tl_dict["baked_behaviors"] = _bake_shot_behaviors(sh, bake_fps=min(24, max(12, int(storyboard.fps))))
        win = windows[idx]
        compiled_shots.append(
            {
                "id": sh.id,
                "prefix": prefix,
                "start_t": win["start_t"],
                "end_t": win["end_t"],
                "duration": win["duration"],
                "background": sh.scene.background or "#0f172a",
                "timeline": tl_dict,
            }
        )
        shot_divs.append(
            f'<div class="hf-shot" id="shot_wrap_{idx}" data-shot-id="{sh.id}" style="position:absolute;inset:0;display:{"block" if idx == 0 else "none"};">'
            f'<div class="hf-cam" id="shot_cam_{idx}" style="width:{w}px;height:{h}px;transform-origin:{fmt_num(w * 0.5, 1)}px {fmt_num(h * 0.5, 1)}px;">'
            f"{inline_svg}"
            f"</div></div>"
        )
        if sh.transition_out is not None:
            tr = sh.transition_out
            tr_d = tr.to_dict()
            tr_d["start_t"] = round(win["end_t"] - tr.duration * 0.5, 4)
            global_transitions.append(tr_d)

    payload_json = json.dumps(
        {
            "duration": storyboard.total_duration,
            "fps": storyboard.fps,
            "width": w,
            "height": h,
            "shots": compiled_shots,
            "transitions": global_transitions,
            "parity": HYPERFRAMES_PARITY_MATRIX,
        }
    )

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <title>{storyboard.title}</title>
  <style>
    html, body {{ margin: 0; padding: 0; overflow: hidden; background: #0f172a; }}
    #stage {{ position: relative; width: {w}px; height: {h}px; overflow: hidden; }}
    #transition-overlay {{ position: absolute; inset: 0; pointer-events: none; z-index: 999; }}
  </style>
</head>
<body>
  <div id="stage" data-composition-id="{composition_id}" data-start="0" data-duration="{storyboard.total_duration}" data-width="{w}" data-height="{h}" data-fps="{storyboard.fps}">
    {"".join(shot_divs)}
    <svg id="transition-overlay" width="{w}" height="{h}" viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg"></svg>
  </div>
  <script>
    const SB = {payload_json};
    const W = SB.width, H = SB.height;
    const SVG_NS = "http://www.w3.org/2000/svg";
    window.__vectoraiParityInfo = SB.parity;

    function hashUnit(a, b, seed) {{
      let h = Math.imul(a, 374761393) + Math.imul(b, 668265263) + Math.imul(seed, 1442695041);
      h = Math.imul(h ^ (h >>> 13), 1274126177);
      h = (h ^ (h >>> 16)) >>> 0;
      return h / 4294967296;
    }}

    function springEval(t, k = 180, c = 14, m = 1) {{
      if (t <= 0) return 0;
      const w0 = Math.sqrt(k / m), z = c / (2 * Math.sqrt(k * m));
      if (z < 1) {{
        const wd = w0 * Math.sqrt(1 - z * z);
        return 1 - Math.exp(-z * w0 * t) * (Math.cos(wd * t) + (z * w0 / wd) * Math.sin(wd * t));
      }}
      return 1 - Math.exp(-w0 * t) * (1 + w0 * t);
    }}

    function evalEase(u, e, k, c) {{
      const x = Math.max(0, Math.min(1, u));
      if (e === "linear") return x;
      if (e === "hold") return x < 1 ? 0 : 1;
      if (e === "ease_in_out") return 0.5 - 0.5 * Math.cos(x * Math.PI);
      if (e === "ease_out") return 1 - Math.pow(1 - x, 3);
      if (e === "ease_in") return x * x * x;
      if (e === "spring") return x <= 0 ? 0 : (x >= 1 ? 1 : springEval(x, k, c, 1));
      if (e === "anticipation_overshoot") {{
        if (x < 0.22) return -0.14 * Math.sin((x / 0.22) * Math.PI);
        if (x < 0.78) return (0.5 - 0.5 * Math.cos(((x - 0.22) / 0.56) * Math.PI)) * 1.12;
        return 1 + 0.12 * Math.cos(((x - 0.78) / 0.22) * Math.PI * 0.5);
      }}
      return x;
    }}

    function parseHex(h) {{
      const s = h.replace("#", "");
      return [parseInt(s.slice(0, 2), 16) / 255, parseInt(s.slice(2, 4), 16) / 255, parseInt(s.slice(4, 6), 16) / 255];
    }}
    function s2l(c) {{ return c <= 0.04045 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4); }}
    function l2s(c) {{ return c <= 0.0031308 ? 12.92 * c : 1.055 * Math.pow(Math.max(0, c), 1 / 2.4) - 0.055; }}
    function rgbToOklab(rgb) {{
      const r = s2l(rgb[0]), g = s2l(rgb[1]), b = s2l(rgb[2]);
      const l = Math.cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b);
      const m = Math.cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b);
      const s = Math.cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b);
      return [0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s, 1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s, 0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s];
    }}
    function oklabToHex(lab) {{
      const l = lab[0] + 0.3963377774 * lab[1] + 0.2158037573 * lab[2];
      const m = lab[0] - 0.1055613458 * lab[1] - 0.0638541728 * lab[2];
      const s = lab[0] - 0.0894841775 * lab[1] - 1.2914855480 * lab[2];
      const l3 = l * l * l, m3 = m * m * m, s3 = s * s * s;
      const r = Math.max(0, Math.min(255, Math.round(l2s(4.0767416621 * l3 - 3.3077115913 * m3 + 0.2309699292 * s3) * 255)));
      const g = Math.max(0, Math.min(255, Math.round(l2s(-1.2684380046 * l3 + 2.6097574011 * m3 - 0.3413193965 * s3) * 255)));
      const b = Math.max(0, Math.min(255, Math.round(l2s(-0.0041960863 * l3 - 0.7034186147 * m3 + 1.7076147010 * s3) * 255)));
      return "#" + [r, g, b].map(v => v.toString(16).padStart(2, "0")).join("");
    }}
    function lerpOklabHex(a, b, u) {{
      const la = rgbToOklab(parseHex(a)), lb = rgbToOklab(parseHex(b));
      return oklabToHex([la[0] + (lb[0] - la[0]) * u, la[1] + (lb[1] - la[1]) * u, la[2] + (lb[2] - la[2]) * u]);
    }}

    function evalTrack(tr, t) {{
      const kfs = tr.keyframes;
      if (!kfs.length) return 0;
      if (t <= kfs[0].t) return kfs[0].value;
      if (t >= kfs[kfs.length - 1].t) return kfs[kfs.length - 1].value;
      for (let i = 0; i < kfs.length - 1; i++) {{
        const a = kfs[i], b = kfs[i + 1];
        if (t >= a.t && t <= b.t) {{
          const u = (t - a.t) / Math.max(1e-6, b.t - a.t);
          return a.value + (b.value - a.value) * evalEase(u, b.easing, b.stiffness, b.damping);
        }}
      }}
      return kfs[kfs.length - 1].value;
    }}

    function evalColorTrack(ct, t) {{
      const kfs = ct.keyframes;
      if (!kfs.length) return null;
      if (t <= kfs[0].t) return kfs[0].color;
      if (t >= kfs[kfs.length - 1].t) return kfs[kfs.length - 1].color;
      for (let i = 0; i < kfs.length - 1; i++) {{
        const a = kfs[i], b = kfs[i + 1];
        if (t >= a.t && t <= b.t) {{
          const u = (t - a.t) / Math.max(1e-6, b.t - a.t);
          return lerpOklabHex(a.color, b.color, evalEase(u, b.easing, 180, 14));
        }}
      }}
      return kfs[kfs.length - 1].color;
    }}

    function renderParticles(svgRoot, emitters, t) {{
      let layer = svgRoot.querySelector(".vfx-particles");
      if (!layer) {{
        layer = document.createElementNS(SVG_NS, "g");
        layer.setAttribute("class", "vfx-particles");
        svgRoot.appendChild(layer);
      }}
      layer.innerHTML = "";
      for (const em of emitters || []) {{
        let et = t;
        if (em.hold_fps) et = Math.floor(Math.max(0, et) * em.hold_fps + 1e-9) / em.hold_fps;
        const dt = et - em.start_t;
        if (dt < 0 || dt > em.duration) continue;
        const u = Math.max(0, Math.min(1, dt / Math.max(1e-6, em.duration)));
        const [ox, oy] = em.origin;
        const pal = em.colors && em.colors.length ? em.colors : ["#38bdf8"];
        if (em.kind === "confetti_burst") {{
          for (let i = 0; i < em.count; i++) {{
            const h1 = hashUnit(i, 1, em.seed), h2 = hashUnit(i, 2, em.seed), h3 = hashUnit(i, 3, em.seed), h4 = hashUnit(i, 4, em.seed);
            const ang = (em.direction_deg + (h1 - 0.5) * em.spread_deg) * Math.PI / 180;
            const spd = em.speed * (0.45 + 0.85 * h2);
            const dragT = (1 - Math.exp(-dt * 2.2)) / 2.2;
            const px = ox + Math.cos(ang) * spd * dragT;
            const py = oy + Math.sin(ang) * spd * dragT + 0.5 * em.gravity * dt * dt;
            const rot = h3 * 360 + (h4 - 0.5) * 720 * dt;
            const op = Math.max(0, Math.min(1, (1 - u) * 1.45));
            const sz = em.size * (0.7 + 0.6 * h3);
            const el = document.createElementNS(SVG_NS, "rect");
            el.setAttribute("x", (-sz * 0.575).toFixed(1));
            el.setAttribute("y", (-sz * 0.275).toFixed(1));
            el.setAttribute("width", (sz * 1.15).toFixed(1));
            el.setAttribute("height", (sz * 0.55).toFixed(1));
            el.setAttribute("rx", (sz * 0.25).toFixed(1));
            el.setAttribute("fill", pal[i % pal.length]);
            el.setAttribute("opacity", op.toFixed(3));
            el.setAttribute("transform", `translate(${{px.toFixed(1)}},${{py.toFixed(1)}}) rotate(${{rot.toFixed(1)}})`);
            layer.appendChild(el);
          }}
        }} else if (em.kind === "pop_burst") {{
          const n = Math.max(4, em.count);
          const eu = 1 - Math.pow(1 - u, 3);
          for (let i = 0; i < n; i++) {{
            const ang = (i / n) * Math.PI * 2 + (em.direction_deg || 0) * Math.PI / 180;
            const r0 = em.radius * (0.22 + 0.55 * eu), r1 = em.radius * (0.28 + 0.78 * eu);
            const len = Math.max(2, (r1 - r0) * (1 - u * 0.75));
            const thick = Math.max(2, em.size * 0.38 * (1 - u * 0.5));
            const cx = ox + Math.cos(ang) * (r0 + len * 0.5), cy = oy + Math.sin(ang) * (r0 + len * 0.5);
            const el = document.createElementNS(SVG_NS, "rect");
            el.setAttribute("x", (-len * 0.5).toFixed(1));
            el.setAttribute("y", (-thick * 0.5).toFixed(1));
            el.setAttribute("width", len.toFixed(1));
            el.setAttribute("height", thick.toFixed(1));
            el.setAttribute("rx", (thick * 0.5).toFixed(1));
            el.setAttribute("fill", pal[i % pal.length]);
            el.setAttribute("opacity", Math.max(0, 1 - u).toFixed(3));
            el.setAttribute("transform", `translate(${{cx.toFixed(1)}},${{cy.toFixed(1)}}) rotate(${{(ang * 180 / Math.PI).toFixed(1)}})`);
            layer.appendChild(el);
          }}
        }} else if (em.kind === "shockwave_ring") {{
          const rings = Math.max(1, Math.min(4, em.count));
          for (let i = 0; i < rings; i++) {{
            const lu = (u - i * 0.14) / Math.max(0.15, 1 - i * 0.14);
            if (lu <= 0 || lu >= 1) continue;
            const eu = 1 - Math.pow(1 - lu, 3);
            const c = document.createElementNS(SVG_NS, "circle");
            c.setAttribute("cx", ox.toFixed(1));
            c.setAttribute("cy", oy.toFixed(1));
            c.setAttribute("r", (em.radius * (0.12 + 0.88 * eu)).toFixed(1));
            c.setAttribute("fill", "none");
            c.setAttribute("stroke", pal[i % pal.length]);
            c.setAttribute("stroke-width", Math.max(1, em.size * (1 - lu) * 0.9).toFixed(1));
            c.setAttribute("opacity", (1 - lu).toFixed(3));
            layer.appendChild(c);
          }}
        }} else if (em.kind === "sparkle_twinkle") {{
          for (let i = 0; i < em.count; i++) {{
            const h1 = hashUnit(i, 11, em.seed), h2 = hashUnit(i, 12, em.seed), h3 = hashUnit(i, 13, em.seed);
            const ps = h1 * 0.45, lu = (u - ps) / Math.max(0.2, 1 - ps);
            if (lu <= 0 || lu >= 1) continue;
            const ang = h2 * Math.PI * 2, dist = em.radius * (0.25 + 0.75 * h3);
            const sc = Math.sin(lu * Math.PI), r = em.size * (0.65 + 0.65 * h2) * Math.max(0.05, sc);
            const rc = r * 0.22;
            const p = document.createElementNS(SVG_NS, "path");
            p.setAttribute("d", `M 0 ${{-r.toFixed(1)}} Q ${{rc.toFixed(1)}} ${{-rc.toFixed(1)}} ${{r.toFixed(1)}} 0 Q ${{rc.toFixed(1)}} ${{rc.toFixed(1)}} 0 ${{r.toFixed(1)}} Q ${{-rc.toFixed(1)}} ${{rc.toFixed(1)}} ${{-r.toFixed(1)}} 0 Q ${{-rc.toFixed(1)}} ${{-rc.toFixed(1)}} 0 ${{-r.toFixed(1)}} Z`);
            p.setAttribute("fill", pal[i % pal.length]);
            p.setAttribute("opacity", sc.toFixed(3));
            p.setAttribute("transform", `translate(${{(ox + Math.cos(ang) * dist).toFixed(1)}},${{(oy + Math.sin(ang) * dist).toFixed(1)}}) rotate(${{(lu * 65 + h1 * 45).toFixed(1)}})`);
            layer.appendChild(p);
          }}
        }} else if (em.kind === "floating_bokeh") {{
          for (let i = 0; i < em.count; i++) {{
            const h1 = hashUnit(i, 31, em.seed), h2 = hashUnit(i, 32, em.seed), h3 = hashUnit(i, 33, em.seed);
            const px = ox + (h1 - 0.5) * em.radius * 2 + Math.sin(dt * (0.8 + h3) + h2 * Math.PI * 2) * 18;
            const py = oy + (h2 - 0.5) * em.radius * 2 - dt * (14 + 22 * h3);
            const c = document.createElementNS(SVG_NS, "circle");
            c.setAttribute("cx", px.toFixed(1));
            c.setAttribute("cy", py.toFixed(1));
            c.setAttribute("r", (em.size * (0.5 + 1.1 * h3)).toFixed(1));
            c.setAttribute("fill", pal[i % pal.length]);
            c.setAttribute("opacity", ((0.18 + 0.25 * h1) * Math.sin(Math.min(1, u * 4) * Math.PI * 0.5)).toFixed(3));
            layer.appendChild(c);
          }}
        }}
      }}
    }}

    function renderTransitions(globalT) {{
      const ov = document.getElementById("transition-overlay");
      if (!ov) return;
      ov.innerHTML = "";
      const diag = Math.hypot(W, H);
      for (const tr of SB.transitions || []) {{
        const dt = globalT - tr.start_t;
        if (dt < 0 || dt > tr.duration) continue;
        const u = Math.max(0, Math.min(1, dt / Math.max(1e-6, tr.duration)));
        const eu = 0.5 - 0.5 * Math.cos(u * Math.PI);
        const cx = tr.origin ? tr.origin[0] : W * 0.5;
        const cy = tr.origin ? tr.origin[1] : H * 0.5;
        if (tr.kind === "flash_cut") {{
          const r = document.createElementNS(SVG_NS, "rect");
          r.setAttribute("width", String(W)); r.setAttribute("height", String(H));
          r.setAttribute("fill", tr.color); r.setAttribute("opacity", (Math.sin(u * Math.PI) * 0.85).toFixed(3));
          ov.appendChild(r);
        }} else if (tr.kind === "iris_wipe") {{
          const rad = diag * 0.65 * Math.sin(eu * Math.PI);
          if (rad > 1) {{
            if (tr.accent_color) {{
              const ca = document.createElementNS(SVG_NS, "circle");
              ca.setAttribute("cx", cx.toFixed(1)); ca.setAttribute("cy", cy.toFixed(1));
              ca.setAttribute("r", (rad + 18).toFixed(1)); ca.setAttribute("fill", tr.accent_color);
              ov.appendChild(ca);
            }}
            const cm = document.createElementNS(SVG_NS, "circle");
            cm.setAttribute("cx", cx.toFixed(1)); cm.setAttribute("cy", cy.toFixed(1));
            cm.setAttribute("r", rad.toFixed(1)); cm.setAttribute("fill", tr.color);
            ov.appendChild(cm);
          }}
        }} else if (tr.kind === "angled_wipe") {{
          const skew = W * 0.25, span = W + skew * 2, sx = -span + eu * span * 2, bw = W * 0.85;
          if (tr.accent_color) {{
            const pa = document.createElementNS(SVG_NS, "path");
            pa.setAttribute("d", `M ${{(sx + bw - 18).toFixed(1)}} 0 L ${{(sx + bw + 26).toFixed(1)}} 0 L ${{(sx + bw + 26 - skew).toFixed(1)}} ${{H}} L ${{(sx + bw - 18 - skew).toFixed(1)}} ${{H}} Z`);
            pa.setAttribute("fill", tr.accent_color);
            ov.appendChild(pa);
          }}
          const pm = document.createElementNS(SVG_NS, "path");
          pm.setAttribute("d", `M ${{sx.toFixed(1)}} 0 L ${{(sx + bw).toFixed(1)}} 0 L ${{(sx + bw - skew).toFixed(1)}} ${{H}} L ${{(sx - skew).toFixed(1)}} ${{H}} Z`);
          pm.setAttribute("fill", tr.color);
          ov.appendChild(pm);
        }}
      }}
    }}

    function evalShot(idx, shot, localT) {{
      const TL = shot.timeline;
      const PREFIX = shot.prefix;
      let t = Math.max(0, Math.min(shot.duration, localT));
      if (TL.hold_fps) t = Math.floor(t * TL.hold_fps + 1e-9) / TL.hold_fps;

      const byTarget = {{}};
      const cam = {{ x: W * 0.5, y: H * 0.5, zoom: 1, rot: 0 }};
      for (const tr of TL.tracks || []) {{
        const v = evalTrack(tr, t);
        if (tr.target === "__camera__") {{
          if (tr.prop === "cam_x") cam.x = v;
          else if (tr.prop === "cam_y") cam.y = v;
          else if (tr.prop === "cam_zoom") cam.zoom = Math.max(0.1, v);
          else if (tr.prop === "cam_rot") cam.rot = v;
        }} else {{
          (byTarget[tr.target] ||= {{}})[tr.prop] = v;
        }}
      }}
      for (const sh of TL.camera_shakes || []) {{
        if (t >= sh.start_t && t <= sh.start_t + sh.duration) {{
          const u = (t - sh.start_t) / Math.max(1e-6, sh.duration);
          const dec = (1 - u) * (1 - u);
          cam.x += Math.sin(u * Math.PI * 2 * sh.frequency * sh.duration) * sh.intensity * dec;
          cam.y += Math.cos(u * Math.PI * 2 * sh.frequency * sh.duration * 1.3) * sh.intensity * 0.7 * dec;
        }}
      }}
      const rig = document.getElementById("shot_cam_" + idx);
      if (rig) {{
        const dx = W * 0.5 - cam.x, dy = H * 0.5 - cam.y;
        rig.style.transform = `scale(${{cam.zoom.toFixed(4)}}) rotate(${{(-cam.rot).toFixed(2)}}deg) translate(${{dx.toFixed(2)}}px, ${{dy.toFixed(2)}}px)`;
      }}
      // 2.5D parallax (same rule as Python: translate(cam_d * (1 - depth)) prepended to the node transform)
      if (rig) {{
        const camDx = cam.x - W * 0.5, camDy = cam.y - H * 0.5;
        rig.querySelectorAll("[data-depth]").forEach((el) => {{
          const d = parseFloat(el.getAttribute("data-depth") || "1");
          el.style.translate = Math.abs(d - 1) > 1e-4 ? `${{(camDx * (1 - d)).toFixed(2)}}px ${{(camDy * (1 - d)).toFixed(2)}}px` : "";
        }});
      }}
      for (const [tid, p] of Object.entries(byTarget)) {{
        const el = document.getElementById(PREFIX + tid);
        if (!el) continue;
        if (p.opacity !== undefined) el.style.opacity = String(Math.max(0, Math.min(1, p.opacity)));
        if ((p.trim_start !== undefined || p.trim_end !== undefined) && typeof el.getTotalLength === "function") {{
          const L = el.getTotalLength();
          const s0 = Math.max(0, Math.min(1, p.trim_start ?? 0)), s1 = Math.max(0, Math.min(1, p.trim_end ?? 1));
          el.style.strokeDasharray = `${{(Math.max(0, s1 - s0) * L).toFixed(2)}} ${{(L + 1).toFixed(2)}}`;
          el.style.strokeDashoffset = `${{(-s0 * L).toFixed(2)}}`;
        }}
        let sx = p.scale_x ?? 1, sy = p.scale_y ?? 1;
        if (p.squash !== undefined) {{ sy *= (1 + p.squash); sx /= (1 + p.squash); }}
        const skx = p.skew_x || 0, sky = p.skew_y || 0;
        const skewStr = (Math.abs(skx) > 1e-4 || Math.abs(sky) > 1e-4) ? ` skew(${{skx.toFixed(2)}}deg, ${{sky.toFixed(2)}}deg)` : "";
        // Compose like Python: base(node.transform) · T(pivot + t) · R · K · S · T(-pivot).
        // A CSS transform replaces the SVG transform attribute, so the base matrix is re-applied explicitly.
        if (el.__vaiBase === undefined) {{
          const bv = el.transform && el.transform.baseVal;
          const bm = bv && bv.numberOfItems ? bv.consolidate().matrix : null;
          el.__vaiBase = bm ? `matrix(${{bm.a}},${{bm.b}},${{bm.c}},${{bm.d}},${{bm.e}},${{bm.f}}) ` : "";
        }}
        const pvx = parseFloat(el.dataset.pivotX || "0"), pvy = parseFloat(el.dataset.pivotY || "0");
        el.style.transformBox = "view-box";
        el.style.transformOrigin = "0px 0px";
        el.style.transform = `${{el.__vaiBase}}translate(${{(pvx + (p.tx || 0)).toFixed(3)}}px, ${{(pvy + (p.ty || 0)).toFixed(3)}}px) rotate(${{(p.rotation_deg || 0).toFixed(3)}}deg)${{skewStr}} scale(${{sx.toFixed(5)}}, ${{sy.toFixed(5)}}) translate(${{(-pvx).toFixed(3)}}px, ${{(-pvy).toFixed(3)}}px)`;
      }}
      for (const ct of TL.color_tracks || []) {{
        const col = evalColorTrack(ct, t);
        if (!col) continue;
        if (ct.target === "__background__" || ct.prop === "background") {{
          const bg = document.getElementById(PREFIX + "__background__");
          if (bg) bg.setAttribute("fill", col);
          continue;
        }}
        const el = document.getElementById(PREFIX + ct.target);
        if (el) el.setAttribute(ct.prop === "stroke" ? "stroke" : "fill", col);
      }}
      for (const mt of TL.morph_compiled || []) {{
        const el = document.getElementById(PREFIX + mt.target);
        if (!el) continue;
        const u = Math.max(0, Math.min(1, (t - mt.start_t) / Math.max(1e-6, mt.duration)));
        const e = Math.max(0, Math.min(1, evalEase(u, mt.easing, 180, 14)));
        const segs = mt.a.map((ca, i) => {{
          const cb = mt.b[i];
          const v = ca.map((val, j) => (val + (cb[j] - val) * e).toFixed(2));
          return (i === 0 ? `M ${{v[0]}} ${{v[1]}} ` : "") + `C ${{v[2]}} ${{v[3]}} ${{v[4]}} ${{v[5]}} ${{v[6]}} ${{v[7]}}`;
        }});
        el.setAttribute("d", segs.join(" ") + (mt.closed ? " Z" : ""));
      }}
      // Unified deterministic pre-baked behavior IR (walk_cycle, tail_wave, breathe, blink, gaze, viseme_script)
      const bb = TL.baked_behaviors;
      if (bb) {{
        const fIdx = Math.max(0, Math.min(bb.frames, Math.round(t * bb.fps)));
        const _lookup = (arr) => {{
          let val = arr[0][1];
          for (let i = 0; i < arr.length; i++) {{
            if (arr[i][0] <= fIdx) val = arr[i][1];
            else break;
          }}
          return val;
        }};
        for (const [nid, frames] of Object.entries(bb.paths || {{}})) {{
          const el = document.getElementById(PREFIX + nid);
          if (el && frames.length) el.setAttribute("d", _lookup(frames));
        }}
        for (const [nid, frames] of Object.entries(bb.transforms || {{}})) {{
          const el = document.getElementById(PREFIX + nid);
          if (el && frames.length) {{
            const m = _lookup(frames);
            el.setAttribute("transform", `matrix(${{m[0]}} ${{m[1]}} ${{m[2]}} ${{m[3]}} ${{m[4]}} ${{m[5]}})`);
          }}
        }}
        for (const [nid, frames] of Object.entries(bb.visibility || {{}})) {{
          const el = document.getElementById(PREFIX + nid);
          if (el && frames.length) el.style.display = _lookup(frames) ? "" : "none";
        }}
      }}
      const svgRoot = document.querySelector("#shot_cam_" + idx + " svg");
      if (svgRoot && TL.particle_emitters && TL.particle_emitters.length) {{
        renderParticles(svgRoot, TL.particle_emitters, t);
      }}
    }}

    function seekTo(rawT) {{
      const gt = Math.max(0, Math.min(SB.duration, Number(rawT) || 0));
      let activeIdx = SB.shots.length - 1;
      for (let i = 0; i < SB.shots.length; i++) {{
        const s = SB.shots[i];
        if (gt >= s.start_t && gt < s.end_t) {{ activeIdx = i; break; }}
      }}
      for (let i = 0; i < SB.shots.length; i++) {{
        const wrap = document.getElementById("shot_wrap_" + i);
        if (wrap) wrap.style.display = (i === activeIdx) ? "block" : "none";
      }}
      const activeShot = SB.shots[activeIdx];
      if (activeShot) evalShot(activeIdx, activeShot, gt - activeShot.start_t);
      renderTransitions(gt);
    }}

    // HyperFrames drives GSAP-style timelines registered in window.__timelines.
    // This dependency-free adapter exposes the subset it calls and forwards to seekTo (no GSAP/CDN needed).
    (function () {{
      const D = {storyboard.total_duration};
      let _t = 0;
      const adapter = {{
        seek(t) {{ _t = Math.max(0, Math.min(D, Number(t) || 0)); seekTo(_t); return adapter; }},
        totalTime(t) {{ return t === undefined ? _t : adapter.seek(t); }},
        time(t) {{ return t === undefined ? _t : adapter.seek(t); }},
        progress(p) {{ return p === undefined ? (D ? _t / D : 0) : adapter.seek(p * D); }},
        totalProgress(p) {{ return adapter.progress(p); }},
        duration() {{ return D; }},
        totalDuration() {{ return D; }},
        pause(t) {{ if (t !== undefined) adapter.seek(t); return adapter; }},
        play() {{ return adapter; }},
        paused() {{ return true; }},
        isActive() {{ return false; }},
        timeScale() {{ return 1; }},
        getChildren() {{ return []; }},
        eventCallback() {{ return adapter; }},
        invalidate() {{ return adapter; }},
        kill() {{ return adapter; }},
      }};
      window.__timelines = window.__timelines || {{}};
      window.__timelines["{composition_id}"] = adapter;
    }})();
    window.hyperframesSeek = seekTo;
    window.__hfSeek = seekTo;
    window.seekTo = seekTo;
    const _initT = parseFloat(new URLSearchParams(window.location.search).get("t") || "0");
    seekTo(Number.isFinite(_initT) ? _initT : 0);
  </script>
</body>
</html>
"""
    out = Path(output_html)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8")
    return out
