"""PHASE 07 cinematography & acting helpers on top of Timeline v2.

- `frame_subject`: virtual-camera framing (x, y, zoom) for named shot sizes
  (wide / full / medium / medium_close / close_up) from a subject bbox, with
  headroom, rule-of-thirds placement and clamping so the camera never shows
  outside the scene.
- `camera_move`: `__camera__` tracks between two framings (push-in, pan, pull-out).
- `acting_beat`: pose-to-pose secondary acting tracks for any grounded node
  (`breathe`, `hop`, `nod`, `lean`, `bounce`, `shiver`) with anticipation,
  overshoot and settle. Pivots should be the feet (`ground_node` sets it).
- `merge_tracks`: Timeline keeps one track per (target, prop); merge beats
  that animate the same property so later beats do not silently replace earlier ones.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence

from vectorai.art.motion_engine import Keyframe, Track

__all__ = ["SHOT_SIZES", "ACTING_BEATS", "frame_subject", "camera_move", "acting_beat", "merge_tracks"]

# fraction of the subject's height that should fill the frame height, and which part stays in view
SHOT_SIZES: dict[str, dict[str, float]] = {
    "wide": {"fill": 0.35, "focus": 0.5},
    "full": {"fill": 0.82, "focus": 0.5},
    "medium": {"fill": 1.55, "focus": 0.3},  # waist up: frame ~ 65% of subject
    "medium_close": {"fill": 2.2, "focus": 0.22},
    "close_up": {"fill": 3.2, "focus": 0.15},  # head
}


def frame_subject(
    bbox: Sequence[float],
    size: str,
    scene_w: float,
    scene_h: float,
    *,
    side: str = "center",
    headroom: float = 0.08,
    clamp: bool = True,
) -> dict[str, float]:
    """Return a camera {x, y, zoom} framing `bbox` = (x0, y0, x1, y1) at a shot size.

    `side` places the subject on the `left`/`right` third (looking room) or `center`.
    With `clamp`, zoom >= 1 and the view stays inside the scene (no empty borders).
    """
    if size not in SHOT_SIZES:
        raise ValueError(f"unknown shot size {size!r}; choose from {sorted(SHOT_SIZES)}")
    x0, y0, x1, y1 = bbox
    sh = max(1e-6, y1 - y0)
    spec = SHOT_SIZES[size]
    frame_h = sh / spec["fill"]
    zoom = scene_h / frame_h
    if clamp:
        zoom = max(1.0, zoom)
    frame_h = scene_h / zoom
    frame_w = scene_w / zoom
    cx = (x0 + x1) / 2
    if side == "left":
        cx += frame_w / 6
    elif side == "right":
        cx -= frame_w / 6
    elif side != "center":
        raise ValueError("side must be left, center or right")
    if spec["fill"] <= 1.0:
        cy = (y0 + y1) / 2
    else:
        top = y0 - headroom * frame_h
        cy = top + frame_h / 2
        # keep the focus point (eyes/chest) inside the upper part of frame
        focus_y = y0 + sh * spec["focus"]
        cy = min(cy, focus_y + frame_h * 0.1)
    if clamp:
        cx = min(max(cx, frame_w / 2), scene_w - frame_w / 2)
        cy = min(max(cy, frame_h / 2), scene_h - frame_h / 2)
    return {"x": round(cx, 3), "y": round(cy, 3), "zoom": round(zoom, 4)}


def camera_move(
    start: dict[str, float],
    end: dict[str, float],
    t0: float,
    t1: float,
    *,
    easing: str = "ease_in_out",
) -> list[Track]:
    """Camera tracks moving from framing `start` to `end` between t0 and t1."""
    if t1 <= t0:
        raise ValueError("t1 must be > t0")
    out = []
    for key, prop in (("x", "cam_x"), ("y", "cam_y"), ("zoom", "cam_zoom")):
        out.append(Track(target="__camera__", prop=prop, keyframes=[Keyframe(t0, float(start[key]), "linear"), Keyframe(t1, float(end[key]), easing)]))
    return out


def _kf(t: float, v: float, e: str = "ease_in_out") -> Keyframe:
    return Keyframe(t=round(t, 4), value=round(v, 4), easing=e)


ACTING_BEATS = ("breathe", "hop", "nod", "lean", "bounce", "shiver")


def acting_beat(target: str, beat: str, t0: float, *, duration: float = 1.0, amplitude: float = 1.0, cycles: int = 1) -> list[Track]:
    """Secondary-acting tracks for `target` starting at t0.

    Values are in the node's local units (a 512-canvas character -> pixels at scale 1).
    Each beat returns to rest at `t0 + duration * cycles` so beats can be chained.
    """
    a = float(amplitude)
    d = float(duration)
    if beat not in ACTING_BEATS:
        raise ValueError(f"unknown beat {beat!r}; choose from {ACTING_BEATS}")
    tracks: dict[str, list[Keyframe]] = {}

    def add(prop: str, *kfs: Keyframe) -> None:
        tracks.setdefault(prop, []).extend(kfs)

    for c in range(max(1, cycles)):
        s = t0 + c * d
        if beat == "breathe":
            add("scale_y", _kf(s, 1.0), _kf(s + d * 0.45, 1.0 + 0.025 * a), _kf(s + d, 1.0))
            add("scale_x", _kf(s, 1.0), _kf(s + d * 0.45, 1.0 - 0.008 * a), _kf(s + d, 1.0))
        elif beat == "hop":
            # anticipation squash -> stretch & rise -> fall -> landing squash -> settle
            add("squash", _kf(s, 0), _kf(s + d * 0.18, -0.12 * a, "ease_out"), _kf(s + d * 0.32, 0.1 * a, "ease_out"), _kf(s + d * 0.62, 0.0), _kf(s + d * 0.72, -0.14 * a, "ease_in"), _kf(s + d * 0.88, 0.03 * a, "ease_out"), _kf(s + d, 0))
            add("ty", _kf(s, 0), _kf(s + d * 0.18, 0), _kf(s + d * 0.45, -60 * a, "ease_out"), _kf(s + d * 0.72, 0, "ease_in"), _kf(s + d, 0))
        elif beat == "nod":
            add("rotation_deg", _kf(s, 0), _kf(s + d * 0.25, -2.5 * a), _kf(s + d * 0.55, 3.5 * a, "ease_out"), _kf(s + d, 0))
            add("ty", _kf(s, 0), _kf(s + d * 0.55, 4 * a), _kf(s + d, 0))
        elif beat == "lean":
            add("rotation_deg", _kf(s, 0), _kf(s + d * 0.15, 1.5 * a, "ease_out"), _kf(s + d * 0.5, -6 * a, "anticipation_overshoot"), _kf(s + d * 0.8, -6 * a, "hold"), _kf(s + d, 0))
        elif beat == "bounce":
            add("ty", _kf(s, 0), _kf(s + d * 0.5, -14 * a, "ease_out"), _kf(s + d, 0, "ease_in"))
            add("squash", _kf(s, 0.05 * a), _kf(s + d * 0.5, -0.04 * a), _kf(s + d, 0.05 * a))
        elif beat == "shiver":
            n = 8
            for i in range(n + 1):
                add("tx", _kf(s + d * i / n, (0 if i in (0, n) else (3 * a if i % 2 else -3 * a)) * (1 - i / (n + 1)), "linear"))
    return [Track(target=target, prop=p, keyframes=k) for p, k in tracks.items()]


def merge_tracks(tracks: Iterable[Track]) -> list[Track]:
    """Combine tracks with the same (target, prop) into one, sorted by time.

    When two keyframes share a time, the later one in input order wins.
    """
    merged: dict[tuple[str, str], dict[float, Keyframe]] = {}
    order: list[tuple[str, str]] = []
    for tr in tracks:
        key = (tr.target, tr.prop)
        if key not in merged:
            merged[key] = {}
            order.append(key)
        for k in tr.keyframes:
            merged[key][round(k.t, 6)] = k
    return [Track(target=t, prop=p, keyframes=[merged[(t, p)][k] for k in sorted(merged[(t, p)])]) for t, p in order]

