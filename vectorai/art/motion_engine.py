"""Commercial-grade 2D Motion Engine for VectorAI-Tools & HyperFrames.

Bridges low-level motion math into a declarative, agency-ready choreography engine:
- Exact de Casteljau `trim_path_d` for progressive logo/underline/arrow stroke reveals
- True `morph_paths_d` interpolation between topologically compatible SVG paths
- Virtual `Camera2D` (pan, zoom, Dutch tilt, deterministic impact shake)
- Multi-track `Timeline` + `stagger_tracks` with spring & anticipation/overshoot easings
- Direct zero-dependency `compile_timeline_to_hyperframes_html` compiler
"""

from __future__ import annotations

import copy
import json
import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from vectorai.art.motion_dynamics import (
    anticipation_overshoot_ease,
    spring_eval,
    step_hold_time,
)
from vectorai.export.motion_ready import to_dom_inline_svg
from vectorai.geometry.path_ir import (
    CubicBezier,
    EditablePath,
    LineSegment,
    QuadBezier,
    Subpath,
    parse_svg_path,
)
from vectorai.model.geometry import Point2D, Transform2D, fmt_num
from vectorai.model.nodes import GroupNode, LayerNode, PathNode
from vectorai.model.scene import Scene


def _lerp(a: float, b: float, u: float) -> float:
    return a + (b - a) * u


def _lerp_pt(a: Point2D, b: Point2D, u: float) -> Point2D:
    return Point2D(_lerp(a.x, b.x, u), _lerp(a.y, b.y, u))


def evaluate_easing(u: float, easing: str = "ease_out", *, stiffness: float = 180.0, damping: float = 14.0) -> float:
    """Evaluate a named easing curve for normalized progress u in [0, 1]."""
    x = max(0.0, min(1.0, float(u)))
    e = easing.strip().lower()
    if e == "linear":
        return x
    if e == "hold":
        return 0.0 if x < 1.0 else 1.0
    if e == "ease_in_out":
        return 0.5 - 0.5 * math.cos(x * math.pi)
    if e == "ease_out":
        return 1.0 - (1.0 - x) ** 3
    if e == "anticipation_overshoot":
        return anticipation_overshoot_ease(x)
    if e == "spring":
        # Map u in [0, 1] over a 1.0s spring settle window
        return 0.0 if x <= 0.0 else (1.0 if x >= 1.0 else spring_eval(x, stiffness=stiffness, damping=damping))
    return x


def trim_path_d(
    path_d: str,
    *,
    start_ratio: float = 0.0,
    end_ratio: float = 1.0,
    precision: int = 2,
) -> str:
    """Trim an SVG path to [start_ratio, end_ratio] using exact de Casteljau subdivision (for stroke-draw reveals)."""
    s0 = max(0.0, min(1.0, float(start_ratio)))
    s1 = max(0.0, min(1.0, float(end_ratio)))
    if s1 <= s0 + 1e-6:
        return ""
    ep = parse_svg_path(path_d)
    if not ep.subpaths:
        return ""

    out_subpaths: list[Subpath] = []
    for sp in ep.subpaths:
        if not sp.segments:
            continue
        lengths = [max(1e-6, seg.length()) for seg in sp.segments]
        total = sum(lengths)
        d0, d1 = s0 * total, s1 * total
        acc = 0.0
        kept: list[Any] = []
        for seg, slen in zip(sp.segments, lengths, strict=True):
            seg_start, seg_end = acc, acc + slen
            acc = seg_end
            if seg_end <= d0 or seg_start >= d1:
                continue
            t_a = max(0.0, (d0 - seg_start) / slen)
            t_b = min(1.0, (d1 - seg_start) / slen)
            cur = seg
            if t_a > 1e-6:
                _, cur = cur.split(t_a)
                t_b = (t_b - t_a) / max(1e-6, 1.0 - t_a)
            if t_b < 1.0 - 1e-6:
                cur, _ = cur.split(t_b)
            kept.append(cur)
        if kept:
            out_subpaths.append(Subpath(segments=kept, closed=(sp.closed and s0 <= 1e-6 and s1 >= 1.0 - 1e-6)))

    return EditablePath(subpaths=out_subpaths).to_svg_d(precision=precision)


def morph_paths_d(path_d_a: str, path_d_b: str, u: float, *, precision: int = 2) -> str:
    """Interpolate between two topologically compatible SVG paths at u in [0, 1]."""
    ep_a = parse_svg_path(path_d_a)
    ep_b = parse_svg_path(path_d_b)
    if len(ep_a.subpaths) != len(ep_b.subpaths):
        raise ValueError("morph_paths_d requires identical subpath counts")

    out_sps: list[Subpath] = []
    for sp_a, sp_b in zip(ep_a.subpaths, ep_b.subpaths, strict=True):
        if len(sp_a.segments) != len(sp_b.segments):
            raise ValueError("morph_paths_d requires identical segment counts per subpath")
        segs: list[Any] = []
        for sa, sb in zip(sp_a.segments, sp_b.segments, strict=True):
            if type(sa) is not type(sb):
                raise ValueError(f"morph_paths_d segment type mismatch: {type(sa).__name__} vs {type(sb).__name__}")
            if isinstance(sa, LineSegment) and isinstance(sb, LineSegment):
                segs.append(LineSegment(_lerp_pt(sa.p0, sb.p0, u), _lerp_pt(sa.p1, sb.p1, u)))
            elif isinstance(sa, QuadBezier) and isinstance(sb, QuadBezier):
                segs.append(
                    QuadBezier(
                        _lerp_pt(sa.p0, sb.p0, u),
                        _lerp_pt(sa.p1, sb.p1, u),
                        _lerp_pt(sa.p2, sb.p2, u),
                    )
                )
            elif isinstance(sa, CubicBezier) and isinstance(sb, CubicBezier):
                segs.append(
                    CubicBezier(
                        _lerp_pt(sa.p0, sb.p0, u),
                        _lerp_pt(sa.p1, sb.p1, u),
                        _lerp_pt(sa.p2, sb.p2, u),
                        _lerp_pt(sa.p3, sb.p3, u),
                    )
                )
        out_sps.append(Subpath(segments=segs, closed=sp_a.closed and sp_b.closed))

    return EditablePath(subpaths=out_sps).to_svg_d(precision=precision)


@dataclass
class Keyframe:
    """Single keyframe at composition time `t` (seconds)."""

    t: float
    value: float
    easing: str = "ease_out"
    stiffness: float = 180.0
    damping: float = 14.0


@dataclass
class Track:
    """Property track targeting a node ID (or '__camera__')."""

    target: str
    prop: str  # tx, ty, scale_x, scale_y, rotation_deg, opacity, trim_end, squash, cam_x, cam_y, cam_zoom, cam_rot
    keyframes: list[Keyframe] = field(default_factory=list)

    def evaluate(self, t: float) -> float:
        if not self.keyframes:
            return 0.0
        kfs = sorted(self.keyframes, key=lambda k: k.t)
        if t <= kfs[0].t:
            return kfs[0].value
        if t >= kfs[-1].t:
            return kfs[-1].value
        for i in range(len(kfs) - 1):
            k0, k1 = kfs[i], kfs[i + 1]
            if k0.t <= t <= k1.t:
                span = max(1e-6, k1.t - k0.t)
                u = (t - k0.t) / span
                e = evaluate_easing(u, k1.easing, stiffness=k1.stiffness, damping=k1.damping)
                return _lerp(k0.value, k1.value, e)
        return kfs[-1].value

    def to_dict(self) -> dict[str, Any]:
        return {
            "target": self.target,
            "prop": self.prop,
            "keyframes": [
                {
                    "t": k.t,
                    "value": k.value,
                    "easing": k.easing,
                    "stiffness": k.stiffness,
                    "damping": k.damping,
                }
                for k in sorted(self.keyframes, key=lambda kf: kf.t)
            ],
        }


@dataclass
class CameraShake:
    """Deterministic decaying impact camera shake."""

    start_t: float
    duration: float = 0.25
    intensity: float = 8.0
    frequency: float = 28.0


@dataclass
class Timeline:
    """Declarative multi-track motion choreography + virtual 2D camera."""

    duration: float = 3.0
    fps: int = 30
    hold_fps: float | None = None  # e.g. 12.0 for animating 'on twos'
    tracks: list[Track] = field(default_factory=list)
    camera_shakes: list[CameraShake] = field(default_factory=list)

    def add_track(self, target: str, prop: str, keyframes: list[Keyframe]) -> None:
        self.tracks.append(Track(target=target, prop=prop, keyframes=keyframes))

    def evaluate_camera(self, t: float, width: float, height: float) -> dict[str, float]:
        """Evaluate virtual 2D camera (x, y, zoom, rotation_deg) including deterministic impact shakes."""
        cam = {"x": width * 0.5, "y": height * 0.5, "zoom": 1.0, "rotation_deg": 0.0}
        for tr in self.tracks:
            if tr.target != "__camera__":
                continue
            val = tr.evaluate(t)
            if tr.prop == "cam_x":
                cam["x"] = val
            elif tr.prop == "cam_y":
                cam["y"] = val
            elif tr.prop == "cam_zoom":
                cam["zoom"] = max(0.1, val)
            elif tr.prop == "cam_rot":
                cam["rotation_deg"] = val

        for sh in self.camera_shakes:
            if sh.start_t <= t <= sh.start_t + sh.duration:
                u = (t - sh.start_t) / max(1e-6, sh.duration)
                decay = (1.0 - u) ** 2
                cam["x"] += math.sin(u * math.tau * sh.frequency * sh.duration) * sh.intensity * decay
                cam["y"] += math.cos(u * math.tau * sh.frequency * sh.duration * 1.3) * sh.intensity * 0.7 * decay
        return {k: round(v, 4) for k, v in cam.items()}

    def to_dict(self) -> dict[str, Any]:
        return {
            "duration": self.duration,
            "fps": self.fps,
            "hold_fps": self.hold_fps,
            "tracks": [tr.to_dict() for tr in self.tracks],
            "camera_shakes": [
                {
                    "start_t": s.start_t,
                    "duration": s.duration,
                    "intensity": s.intensity,
                    "frequency": s.frequency,
                }
                for s in self.camera_shakes
            ],
        }


def stagger_tracks(
    target_ids: list[str],
    prop: str,
    from_val: float,
    to_val: float,
    *,
    start: float = 0.0,
    stagger: float = 0.08,
    duration: float = 0.45,
    easing: str = "spring",
) -> list[Track]:
    """Generate staggered choreography tracks for kinetic typography, badges, or icon cascades."""
    out: list[Track] = []
    for idx, tid in enumerate(target_ids):
        t0 = start + idx * stagger
        out.append(
            Track(
                target=tid,
                prop=prop,
                keyframes=[
                    Keyframe(t=t0, value=from_val, easing="linear"),
                    Keyframe(t=t0 + duration, value=to_val, easing=easing),
                ],
            )
        )
    return out


def evaluate_timeline_scene(scene: Scene, timeline: Timeline, t: float) -> Scene:
    """Non-destructively evaluate a Scene at composition time `t` using Timeline + virtual Camera2D."""
    eval_t = step_hold_time(t, hold_fps=timeline.hold_fps) if timeline.hold_fps else max(0.0, float(t))
    cloned = copy.deepcopy(scene)

    # Group evaluated property values by target node ID
    props_by_target: dict[str, dict[str, float]] = {}
    for tr in timeline.tracks:
        if tr.target == "__camera__":
            continue
        props_by_target.setdefault(tr.target, {})[tr.prop] = tr.evaluate(eval_t)

    for tid, props in props_by_target.items():
        node = cloned.find_node(tid)
        if node is None:
            continue
        if "opacity" in props:
            node.style.opacity = max(0.0, min(1.0, props["opacity"]))
        if "trim_end" in props and isinstance(node, PathNode):
            node.d = trim_path_d(node.d, start_ratio=0.0, end_ratio=props["trim_end"])

        tx = props.get("tx", 0.0)
        ty = props.get("ty", 0.0)
        rot = props.get("rotation_deg", 0.0)
        sx = props.get("scale_x", 1.0)
        sy = props.get("scale_y", 1.0)
        if "squash" in props:
            sq = max(-0.5, min(0.8, props["squash"]))
            sy *= 1.0 + sq
            sx /= 1.0 + sq

        if any(abs(v) > 1e-5 for v in (tx, ty, rot)) or abs(sx - 1.0) > 1e-5 or abs(sy - 1.0) > 1e-5:
            pv = node.metadata.get("pivot")
            if isinstance(pv, list) and len(pv) == 2:
                px, py = float(pv[0]), float(pv[1])
            else:
                bb = node.world_bbox()
                px, py = ((bb.min_x + bb.max_x) * 0.5, (bb.min_y + bb.max_y) * 0.5) if bb else (0.0, 0.0)
            tr_mat = (
                Transform2D.translate(px + tx, py + ty)
                .compose(Transform2D.rotate(rot))
                .compose(Transform2D.scale(sx, sy))
                .compose(Transform2D.translate(-px, -py))
            )
            node.transform = node.transform.compose(tr_mat)

    # Apply virtual 2D camera framing by wrapping scene layers in a camera GroupNode
    cam = timeline.evaluate_camera(eval_t, cloned.width, cloned.height)
    cx, cy = cloned.width * 0.5, cloned.height * 0.5
    if (
        abs(cam["zoom"] - 1.0) > 1e-4
        or abs(cam["rotation_deg"]) > 1e-4
        or abs(cam["x"] - cx) > 1e-4
        or abs(cam["y"] - cy) > 1e-4
    ):
        cam_t = (
            Transform2D.translate(cx, cy)
            .compose(Transform2D.scale(cam["zoom"], cam["zoom"]))
            .compose(Transform2D.rotate(-cam["rotation_deg"]))
            .compose(Transform2D.translate(-cam["x"], -cam["y"]))
        )
        cam_group = GroupNode(id="__camera_rig__", children=list(cloned.layers), transform=cam_t)
        cloned.layers = [LayerNode(id="camera_layer", children=[cam_group])]

    return cloned


def compile_timeline_to_hyperframes_html(
    scene: Scene,
    timeline: Timeline,
    output_html: str | Path,
    *,
    composition_id: str = "vectorai-motion",
    title: str = "VectorAI-Tools × HyperFrames Motion",
    id_prefix: str = "",
) -> Path:
    """Compile a Scene + declarative Timeline directly into a self-contained, seekable HyperFrames HTML."""
    inline_svg = to_dom_inline_svg(scene, id_prefix=id_prefix)
    tl_json = json.dumps(timeline.to_dict())
    w, h = int(round(scene.width)), int(round(scene.height))

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <title>{title}</title>
  <style>
    html, body {{ margin: 0; padding: 0; overflow: hidden; background: {scene.background or '#0f172a'}; }}
    #stage {{ position: relative; width: {w}px; height: {h}px; overflow: hidden; }}
    #camera-rig {{ width: {w}px; height: {h}px; transform-origin: {fmt_num(w * 0.5, 1)}px {fmt_num(h * 0.5, 1)}px; }}
  </style>
</head>
<body>
  <div id="stage" data-composition-id="{composition_id}" data-start="0" data-duration="{timeline.duration}" data-width="{w}" data-height="{h}" data-fps="{timeline.fps}">
    <div id="camera-rig" class="clip" data-start="0" data-duration="{timeline.duration}" data-track-index="0">
      {inline_svg}
    </div>
  </div>
  <script>
    const TL = {tl_json};
    const PREFIX = {json.dumps(id_prefix)};
    const W = {w}, H = {h};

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
      if (e === "spring") return x <= 0 ? 0 : (x >= 1 ? 1 : springEval(x, k, c, 1));
      if (e === "anticipation_overshoot") {{
        if (x < 0.22) return -0.14 * Math.sin((x / 0.22) * Math.PI);
        if (x < 0.78) return (0.5 - 0.5 * Math.cos(((x - 0.22) / 0.56) * Math.PI)) * 1.12;
        return 1 + 0.12 * Math.cos(((x - 0.78) / 0.22) * Math.PI * 0.5);
      }}
      return x;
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

    function seekTo(rawT) {{
      let t = Math.max(0, Math.min(TL.duration, Number(rawT) || 0));
      if (TL.hold_fps) t = Math.floor(t * TL.hold_fps + 1e-9) / TL.hold_fps;

      const byTarget = {{}};
      const cam = {{ x: W * 0.5, y: H * 0.5, zoom: 1, rot: 0 }};
      for (const tr of TL.tracks) {{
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

      const rig = document.getElementById("camera-rig");
      if (rig) {{
        const dx = W * 0.5 - cam.x, dy = H * 0.5 - cam.y;
        rig.style.transform = `translate(${{dx.toFixed(2)}}px, ${{dy.toFixed(2)}}px) scale(${{cam.zoom.toFixed(4)}}) rotate(${{(-cam.rot).toFixed(2)}}deg)`;
      }}

      for (const [tid, p] of Object.entries(byTarget)) {{
        const el = document.getElementById(PREFIX + tid);
        if (!el) continue;
        if (p.opacity !== undefined) el.style.opacity = String(Math.max(0, Math.min(1, p.opacity)));
        if (p.trim_end !== undefined && typeof el.getTotalLength === "function") {{
          const L = el.getTotalLength();
          el.style.strokeDasharray = `${{L}}`;
          el.style.strokeDashoffset = `${{(L * (1 - Math.max(0, Math.min(1, p.trim_end)))).toFixed(2)}}`;
        }}
        let sx = p.scale_x ?? 1, sy = p.scale_y ?? 1;
        if (p.squash !== undefined) {{ sy *= (1 + p.squash); sx /= (1 + p.squash); }}
        el.style.transform = `translate(${{(p.tx || 0).toFixed(2)}}px, ${{(p.ty || 0).toFixed(2)}}px) rotate(${{(p.rotation_deg || 0).toFixed(2)}}deg) scale(${{sx.toFixed(4)}}, ${{sy.toFixed(4)}})`;
      }}
    }}

    window.hyperframesSeek = seekTo;
    window.__hfSeek = seekTo;
    window.seekTo = seekTo;
    seekTo(0);
  </script>
</body>
</html>
"""
    out = Path(output_html)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8")
    return out
