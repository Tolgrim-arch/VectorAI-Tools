"""PHASE 07 validation: a 4-shot short ("A cup at Kissa Hoshi") using the PHASE 06 sets.

Pipeline exercised end to end:
  PHASE 06 scenes -> Shot(Timeline: acting_beat + camera_move) -> Storyboard
  -> render_storyboard_media (Python, MP4 + review sheet)
  -> compile_storyboard_to_hyperframes_html -> `npx hyperframes lint/render` (optional, external)
Run: python portfolio/phase07_motion/film.py
"""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import vectorai as va

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("p06scenes", HERE.parent / "phase06_environments" / "scenes.py")
envs = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(envs)

W, H = envs.W, envs.H


def bbox_of(sc: va.Scene, node_id: str) -> tuple[float, float, float, float]:
    node = sc.find_node(node_id)
    if node is None:
        raise KeyError(node_id)
    b = node.world_bbox()
    return (b.min_x, b.min_y, b.max_x, b.max_y)


def shot_cafe_establish() -> va.Shot:
    sc = envs.cafe()
    wide = {"x": W / 2, "y": H / 2, "zoom": 1.0}
    full = va.frame_subject(bbox_of(sc, "mina_in_cafe"), "full", W, H, side="left")
    tracks = va.camera_move(wide, full, 0.6, 3.2, easing="ease_in_out")
    tracks += va.acting_beat("mina_in_cafe", "breathe", 0.0, duration=1.6, cycles=2)
    tracks += va.acting_beat("puff_in_cafe", "bounce", 0.0, duration=1.1, cycles=3)
    tl = va.Timeline(duration=3.6, fps=24, tracks=va.merge_tracks(tracks))
    tl.transitions.append(va.TransitionSpec(id="t1", kind="flash_cut", start_t=3.45, duration=0.15, color="#fff6e4", accent_color=None))
    return va.Shot(id="cafe_establish", scene=sc, timeline=tl, narrative_role="establish")


def shot_mina_hop() -> va.Shot:
    sc = envs.cafe()
    cam = va.frame_subject(bbox_of(sc, "mina_in_cafe"), "medium", W, H, side="left")
    tracks = [va.Track("__camera__", p, [va.Keyframe(0, cam[k])]) for k, p in (("x", "cam_x"), ("y", "cam_y"), ("zoom", "cam_zoom"))]
    # clamp the medium shot: zoom ~3.8 is too tight for the hop, open it to a medium-wide
    tracks[2] = va.Track("__camera__", "cam_zoom", [va.Keyframe(0, 2.0), va.Keyframe(2.6, 2.15, "ease_in_out")])
    tracks += va.acting_beat("mina_in_cafe", "breathe", 0.0, duration=0.5)
    tracks += va.acting_beat("mina_in_cafe", "hop", 0.5, duration=1.0, amplitude=0.6)
    tracks += va.acting_beat("mina_in_cafe", "nod", 1.6, duration=0.8)
    tl = va.Timeline(duration=2.6, fps=24, tracks=va.merge_tracks(tracks))
    return va.Shot(id="mina_hop", scene=sc, timeline=tl, narrative_role="action")


def shot_puff_reaction() -> va.Shot:
    sc = envs.cafe()
    cam = va.frame_subject(bbox_of(sc, "puff_in_cafe"), "full", W, H, side="right")
    cam_close = dict(cam, zoom=cam["zoom"] * 1.25)
    tracks = va.camera_move(cam, cam_close, 0.0, 2.4, easing="ease_out")
    tracks += va.acting_beat("puff_in_cafe", "shiver", 0.2, duration=0.5, amplitude=1.4)
    tracks += va.acting_beat("puff_in_cafe", "lean", 0.8, duration=1.4)
    tl = va.Timeline(duration=2.4, fps=24, tracks=va.merge_tracks(tracks))
    tl.transitions.append(va.TransitionSpec(id="t3", kind="iris_wipe", start_t=1.95, duration=0.45, color="#2b2230", accent_color="#f6c35b", direction="cover"))
    return va.Shot(id="puff_reaction", scene=sc, timeline=tl, narrative_role="reaction")


def shot_lake_finale() -> va.Shot:
    sc = envs.lake()
    tower = {"x": 600.0, "y": 230.0, "zoom": 1.6}
    pair = va.frame_subject((330, 300, 620, 500), "full", W, H)
    tracks = va.camera_move(tower, pair, 0.3, 2.6, easing="ease_in_out")
    tracks += va.acting_beat("moss_lake", "hop", 1.6, duration=0.9, amplitude=0.7)
    tracks += va.acting_beat("mina_lake", "bounce", 1.2, duration=0.6, cycles=3)
    tl = va.Timeline(duration=3.4, fps=24, tracks=va.merge_tracks(tracks))
    tl.transitions.append(va.TransitionSpec(id="t0", kind="iris_wipe", start_t=0.0, duration=0.45, color="#2b2230", accent_color="#f6c35b", direction="reveal"))
    return va.Shot(id="lake_finale", scene=sc, timeline=tl, narrative_role="resolution")


def build_storyboard() -> va.Storyboard:
    shots = [shot_cafe_establish(), shot_mina_hop(), shot_puff_reaction(), shot_lake_finale()]
    return va.Storyboard(shots=shots, width=W, height=H, fps=24, title="A cup at Kissa Hoshi")


def main() -> None:
    sb = build_storyboard()
    out = {}
    out["python_mp4"] = va.render_storyboard_media(sb, HERE / "film_python.mp4", review_sheet_path=HERE / "review_sheet.png")
    va.render_storyboard_media(sb, HERE / "film_preview.gif", fps=12, scale=0.5)
    html = va.compile_storyboard_to_hyperframes_html(sb, HERE / "hyperframes" / "index.html", composition_id="kissa-hoshi")
    out["hyperframes_html"] = str(html.relative_to(HERE))
    from vectorai.inspect.art_direction import audit_storyboard_shots

    out["audit"] = audit_storyboard_shots(sb)
    text = json.dumps(out, indent=2, default=str).replace(str(HERE) + "/", "").replace(str(HERE), ".")
    (HERE / "film_report.json").write_text(text, encoding="utf-8")  # bundle-relative paths only


if __name__ == "__main__":
    main()
