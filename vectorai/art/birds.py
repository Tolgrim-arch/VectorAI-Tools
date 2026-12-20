"""Deterministic lineless flat bird rigs and flapping-flight motion cycles.

A bird is built as a semantic, articulated rig (side view, facing right) whose
wings are nested groups with anatomical pivots:

    <id>                    root group (placement + flight bob)
      <id>_wing_far         far wing (shoulder pivot), drawn behind the body
        <id>_wing_far_hand  primaries (wrist pivot)
      <id>_tail             fan tail (tail-base pivot)
      <id>_body             body silhouette + belly / shadow planes
      <id>_head             head, beak, eye (neck pivot)
      <id>_wing_near        near wing (shoulder pivot)
        <id>_wing_near_hand primaries (wrist pivot)

`bird_flap_tracks` samples a biomechanical flap cycle into ordinary Timeline v2
`Track`s (scale_y foreshortening through the stroke plane, lagging primaries,
counter-phase body lift, head stabilisation, tail follow-through), so the result
renders with `vectorai motion render` and compiles with `vectorai motion compile`
without any special runtime support.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass, field

from vectorai.art.motion_engine import Keyframe, Timeline, Track
from vectorai.model.geometry import Point2D, Transform2D
from vectorai.model.nodes import CircleNode, EllipseNode, GroupNode, PathNode, RectNode, VectorNode
from vectorai.model.scene import Scene
from vectorai.model.style import GradientStop, LinearGradientDef, Style

# --------------------------------------------------------------------------- #
# Species presets
# --------------------------------------------------------------------------- #


@dataclass(frozen=True, slots=True)
class BirdPalette:
    """Lineless flat value ramp for a bird (light -> shadow) plus accents."""

    body: str
    belly: str
    shadow: str
    wing_near: str
    wing_near_shadow: str
    wing_far: str
    primaries: str
    tail: str
    beak: str
    cere: str
    eye: str
    feet: str
    neck_accent: str | None = None


@dataclass(frozen=True, slots=True)
class BirdSpecies:
    name: str
    palette: BirdPalette
    flap_period: float = 0.6
    description: str = ""
    tags: tuple[str, ...] = field(default_factory=tuple)


BIRD_SPECIES: dict[str, BirdSpecies] = {
    "dove": BirdSpecies(
        name="dove",
        description="White peace dove: warm off-white body, cool lavender shadows, coral beak and feet.",
        palette=BirdPalette(
            body="#f7f4ee",
            belly="#ffffff",
            shadow="#d9dbe8",
            wing_near="#fbfaf6",
            wing_near_shadow="#e3e4ef",
            wing_far="#c9cbdc",
            primaries="#eceaf2",
            tail="#e6e6ef",
            beak="#e7967f",
            cere="#fbe3da",
            eye="#2b2a3a",
            feet="#e98a78",
        ),
        flap_period=0.6,
        tags=("paloma", "dove", "peace", "bird", "ave"),
    ),
    "pigeon": BirdSpecies(
        name="pigeon",
        description="Rock pigeon: blue-grey body, iridescent green/violet neck, dark wing bars.",
        palette=BirdPalette(
            body="#9aa3b5",
            belly="#b3bac9",
            shadow="#7a8296",
            wing_near="#a9b1c2",
            wing_near_shadow="#878fa3",
            wing_far="#6d7488",
            primaries="#4c5264",
            tail="#5f6577",
            beak="#3a3438",
            cere="#e9e4e6",
            eye="#e2702e",
            feet="#d1626a",
            neck_accent="#5f9a86",
        ),
        flap_period=0.5,
        tags=("paloma", "pigeon", "bird", "ave", "city"),
    ),
}


def bird_species(name: str) -> BirdSpecies:
    key = name.strip().lower()
    if key not in BIRD_SPECIES:
        raise ValueError(f"Unknown bird species {name!r}. Available: {sorted(BIRD_SPECIES)}")
    return BIRD_SPECIES[key]


# --------------------------------------------------------------------------- #
# Rig construction (local units, body centre at origin, facing +x)
# --------------------------------------------------------------------------- #

# Anatomical landmarks in local rig space.
SHOULDER = (14.0, -22.0)
WRIST = (-30.0, -102.0)
TAIL_BASE = (-58.0, 4.0)
NECK = (58.0, -20.0)

_BODY_D = (
    "M 84 -30 C 78 -52 46 -50 22 -38 C -6 -30 -42 -20 -66 -6 "
    "C -74 0 -72 12 -60 16 C -30 30 8 40 42 30 C 66 22 86 2 84 -30 Z"
)
_BELLY_D = "M 74 -8 C 70 14 46 30 12 34 C -12 34 -36 26 -52 16 C -24 20 10 22 38 12 C 56 6 68 -2 74 -8 Z"
_TAIL_D = "M -54 -8 L -150 -26 C -164 -12 -166 14 -152 30 L -54 16 Z"
_TAIL_SPLIT_D = "M -60 2 L -158 4 L -152 -8 L -60 -2 Z"
_HEAD_BEAK_D = "M 104 -40 C 112 -40 124 -36 130 -32 C 124 -29 112 -27 104 -28 Z"
_CERE_D = "M 102 -42 C 107 -44 111 -42 111 -38 C 107 -38 104 -39 102 -42 Z"
# Near wing drawn in its UP pose (pointing towards -y), swept back.
# Arm = coverts + scalloped secondaries; hand = long primaries with notched tips.
_WING_ARM_D = (
    "M 36 -16 C 42 -56 22 -96 -16 -114 C -30 -112 -44 -104 -52 -94 "
    "Q -60 -84 -52 -76 Q -60 -66 -52 -58 Q -58 -48 -50 -40 C -48 -28 -40 -20 -30 -16 Z"
)
_WING_ARM_SHADOW_D = "M 36 -16 C 30 -30 10 -36 -14 -34 C -30 -32 -44 -30 -50 -38 C -48 -28 -40 -20 -30 -16 Z"
_WING_HAND_D = (
    "M -2 -104 C -30 -150 -70 -186 -124 -204 C -118 -194 -114 -188 -110 -182 "
    "C -104 -180 -98 -178 -94 -172 C -88 -168 -84 -164 -80 -156 C -74 -150 -70 -144 -66 -134 "
    "C -60 -126 -56 -118 -56 -98 C -40 -100 -18 -104 -2 -104 Z"
)
_WING_HAND_SHADOW_D = "M -20 -112 C -46 -146 -80 -176 -116 -196 C -84 -170 -58 -142 -36 -106 Z"


def _pivot(node: VectorNode, x: float, y: float) -> VectorNode:
    node.pivot = Point2D(x, y)
    node.metadata["pivot"] = [x, y]
    return node


def build_bird(
    *,
    species: str = "dove",
    id: str = "dove",
    x: float = 0.0,
    y: float = 0.0,
    scale: float = 1.0,
    facing: str = "right",
) -> GroupNode:
    """Build an articulated lineless flat bird rig (side view, wings up pose).

    `x`, `y` place the body centre; `scale` 1.0 gives a ~300 unit wingspan-height
    silhouette. `facing="left"` mirrors the bird. Every animatable part has a
    semantic id and an anatomical pivot in `metadata["pivot"]`.
    """
    sp = bird_species(species)
    p = sp.palette

    def path(suffix: str, d: str, fill: str, *, tags: tuple[str, ...] = ()) -> PathNode:
        return PathNode(id=f"{id}_{suffix}", d=d, style=Style(fill=fill), tags=list(tags))

    def wing(side: str, arm_fill: str, arm_shadow: str, hand_fill: str, hand_shadow: str) -> GroupNode:
        hand = GroupNode(
            id=f"{id}_wing_{side}_hand",
            children=[
                path(f"wing_{side}_primaries", _WING_HAND_D, hand_fill, tags=("feathers",)),
                path(f"wing_{side}_primaries_shadow", _WING_HAND_SHADOW_D, hand_shadow),
            ],
            tags=["wing_hand"],
        )
        _pivot(hand, *WRIST)
        arm = GroupNode(
            id=f"{id}_wing_{side}",
            children=[
                hand,
                path(f"wing_{side}_coverts", _WING_ARM_D, arm_fill),
                path(f"wing_{side}_coverts_shadow", _WING_ARM_SHADOW_D, arm_shadow),
            ],
            tags=["wing"],
        )
        _pivot(arm, *SHOULDER)
        return arm

    wing_far = wing("far", p.wing_far, p.shadow, p.wing_far, p.shadow)
    wing_far.transform = Transform2D.translate(-10.0, -4.0)

    tail = GroupNode(
        id=f"{id}_tail",
        children=[path("tail_fan", _TAIL_D, p.tail), path("tail_split", _TAIL_SPLIT_D, p.shadow)],
        tags=["tail"],
    )
    _pivot(tail, *TAIL_BASE)

    feet = path("feet", "M -4 30 C 0 40 14 44 24 40 C 18 36 10 32 6 28 Z", p.feet)
    body_children: list[VectorNode] = [
        path("body_shape", _BODY_D, p.body),
        path("belly", _BELLY_D, p.belly),
    ]
    if p.neck_accent:
        body_children.append(path("neck_accent", "M 54 -48 C 70 -56 92 -44 90 -12 C 76 -10 60 -22 54 -48 Z", p.neck_accent))
    body = GroupNode(id=f"{id}_body", children=body_children, tags=["body"])

    head = GroupNode(
        id=f"{id}_head",
        children=[
            CircleNode(id=f"{id}_head_shape", cx=86.0, cy=-38.0, r=22.0, style=Style(fill=p.body)),
            EllipseNode(id=f"{id}_cheek", cx=84.0, cy=-28.0, rx=14.0, ry=8.0, style=Style(fill=p.belly)),
            path("beak", _HEAD_BEAK_D, p.beak),
            path("cere", _CERE_D, p.cere),
            CircleNode(id=f"{id}_eye", cx=94.0, cy=-43.0, r=3.8, style=Style(fill=p.eye)),
            CircleNode(id=f"{id}_eye_glint", cx=95.3, cy=-44.4, r=1.2, style=Style(fill="#ffffff")),
        ],
        tags=["head"],
    )
    _pivot(head, *NECK)

    near = wing("near", p.wing_near, p.wing_near_shadow, p.primaries, p.wing_near_shadow)

    root_t = Transform2D.translate(x, y).compose(Transform2D.scale(-scale if facing == "left" else scale, scale))
    root = GroupNode(
        id=id,
        name=f"{sp.name} rig",
        children=[wing_far, tail, feet, body, head, near],
        transform=root_t,
        tags=["bird", sp.name],
        metadata={"species": sp.name, "flap_period": sp.flap_period},
    )
    _pivot(root, 0.0, 0.0)
    return root


# --------------------------------------------------------------------------- #
# Flap cycle
# --------------------------------------------------------------------------- #


def flap_stroke(phase: float, downstroke: float = 0.45) -> float:
    """Wing elevation for a cycle phase in [0, 1): +1 = fully up, -1 = fully down.

    The downstroke (power stroke) is shorter than the recovery upstroke, as in
    real flapping flight; both halves are cosine-eased so the wing decelerates
    at the extremes.
    """
    ph = phase % 1.0
    if ph < downstroke:
        u = ph / downstroke
        return math.cos(u * math.pi)
    u = (ph - downstroke) / (1.0 - downstroke)
    return -math.cos(u * math.pi)


def sample_cyclic_track(
    target: str,
    prop: str,
    fn: Callable[[float], float],
    *,
    period: float,
    duration: float,
    samples_per_cycle: int = 24,
) -> Track:
    """Sample a periodic function `fn(phase)` into a linear-keyframe Track.

    Using plain keyframes keeps the result portable to every Timeline consumer
    (Python renderer, HyperFrames compiler). The last keyframe lands exactly on
    `duration`, so a duration that is a multiple of `period` loops seamlessly.
    """
    if period <= 0 or duration <= 0:
        raise ValueError("period and duration must be positive")
    n = max(2, int(math.ceil(duration / period * samples_per_cycle)))
    kfs = []
    for i in range(n + 1):
        t = duration * i / n
        kfs.append(Keyframe(t=round(t, 5), value=round(fn(t / period), 5), easing="linear"))
    return Track(target=target, prop=prop, keyframes=kfs)


def bird_flap_tracks(
    bird_id: str,
    *,
    duration: float,
    period: float = 0.6,
    amplitude: float = 1.0,
    downstroke: float = 0.45,
    body_lift: float = 7.0,
    phase_offset: float = 0.0,
    far_wing_lag: float = 0.04,
    samples_per_cycle: int = 24,
) -> list[Track]:
    """Timeline tracks for a looping flap cycle of a rig built by `build_bird`.

    - Wings: `scale_y` sweeps through the stroke plane (up = 1, edge-on ~0.1,
      down = negative, showing the underside) with a slight pitch rotation.
    - Primaries (`*_hand`) lag the arm (follow-through), curling on reversals.
    - Body: lifts on the downstroke (counter-phase bob), head stays stabilised,
      tail pitches with a delay.
    Make `duration` a multiple of `period` for a seamless loop.
    """
    a = max(0.0, float(amplitude))

    def stroke(ph: float, lag: float = 0.0) -> float:
        return flap_stroke(ph + phase_offset - lag, downstroke)

    def wing_sy(lag: float) -> Callable[[float], float]:
        def f(ph: float) -> float:
            s = stroke(ph, lag) * a
            return 0.12 + (0.88 * s if s >= 0 else 0.92 * s)

        return f

    def wing_rot(lag: float) -> Callable[[float], float]:
        return lambda ph: 12.0 * (stroke(ph, lag) - 1.0) * a

    def hand_rot(lag: float) -> Callable[[float], float]:
        # Velocity of the stroke (finite difference) drives the trailing curl.
        def f(ph: float) -> float:
            v = stroke(ph + 0.01, lag + 0.08) - stroke(ph - 0.01, lag + 0.08)
            return 18.0 * a * max(-1.0, min(1.0, v / 0.12))

        return f

    def cyc(target: str, prop: str, fn: Callable[[float], float]) -> Track:
        return sample_cyclic_track(
            target, prop, fn, period=period, duration=duration, samples_per_cycle=samples_per_cycle
        )

    return [
        cyc(f"{bird_id}_wing_near", "scale_y", wing_sy(0.0)),
        cyc(f"{bird_id}_wing_near", "rotation_deg", wing_rot(0.0)),
        cyc(f"{bird_id}_wing_near_hand", "rotation_deg", hand_rot(0.0)),
        cyc(f"{bird_id}_wing_far", "scale_y", wing_sy(far_wing_lag)),
        cyc(f"{bird_id}_wing_far", "rotation_deg", wing_rot(far_wing_lag)),
        cyc(f"{bird_id}_wing_far_hand", "rotation_deg", hand_rot(far_wing_lag)),
        cyc(bird_id, "ty", lambda ph: body_lift * stroke(ph, 0.12) * a),
        cyc(f"{bird_id}_head", "ty", lambda ph: -0.45 * body_lift * stroke(ph, 0.12) * a),
        cyc(f"{bird_id}_tail", "rotation_deg", lambda ph: 6.0 * stroke(ph, 0.22) * a),
    ]


# --------------------------------------------------------------------------- #
# Turnkey scene: bird flying through a lineless sky (seamless loop)
# --------------------------------------------------------------------------- #

_CLOUD_D = (
    "M 0 0 C -6 -22 18 -34 36 -24 C 44 -46 82 -46 92 -22 C 112 -30 132 -14 124 4 "
    "C 124 14 114 18 104 18 L 10 18 C -2 18 -8 10 0 0 Z"
)


def build_bird_flight_scene(
    *,
    species: str = "dove",
    width: int = 800,
    height: int = 500,
    cycles: int = 6,
    period: float | None = None,
    fps: int = 30,
    bird_scale: float = 1.2,
    sky_top: str = "#8fc3ea",
    sky_bottom: str = "#e8f3fb",
) -> tuple[Scene, Timeline]:
    """Complete seamless-loop flight shot: sky gradient, parallax clouds, flapping bird.

    Returns `(scene, timeline)` ready for `render_timeline_media` /
    `vectorai motion render` / `vectorai motion compile`.
    """
    sp = bird_species(species)
    per = float(period or sp.flap_period)
    duration = round(per * max(1, int(cycles)), 5)

    scene = Scene(width=width, height=height, background=sky_bottom)
    scene.add_def(
        LinearGradientDef(
            id="sky_grad",
            x1=0.0,
            y1=0.0,
            x2=0.0,
            y2=1.0,
            stops=[GradientStop(offset=0.0, color=sky_top), GradientStop(offset=1.0, color=sky_bottom)],
        )
    )
    sky = scene.add_layer("sky")
    sky.children.append(RectNode(id="sky_fill", x=0, y=0, width=width, height=height, style=Style(fill="url(#sky_grad)")))

    timeline = Timeline(duration=duration, fps=fps)
    # Two cloud depth planes drift a whole number of canvas widths per loop and are
    # tiled that many extra widths to the right, so the loop is seamless.
    planes = [
        ("clouds_far", "#f4f9fd", 0.55, [(0.12, 0.22), (0.58, 0.14), (0.86, 0.34)], 1),
        ("clouds_near", "#ffffff", 1.0, [(0.18, 0.93), (0.66, 0.97)], 2),
    ]
    for layer_id, color, s, spots, speed in planes:
        if layer_id == "clouds_near":
            # The bird sits between the two cloud planes for depth.
            bird_layer = scene.add_layer("bird")
            bird_layer.children.append(
                build_bird(species=sp.name, id=sp.name, x=width * 0.5, y=height * 0.62, scale=bird_scale)
            )
        layer = scene.add_layer(layer_id)
        group = GroupNode(id=f"{layer_id}_drift")
        for copy_i in range(speed + 1):
            for i, (fx, fy) in enumerate(spots):
                cx = fx * width + copy_i * width
                group.children.append(
                    PathNode(
                        id=f"{layer_id}_{copy_i}_{i}",
                        d=_CLOUD_D,
                        style=Style(fill=color, opacity=0.85 if speed == 1 else 0.95),
                        transform=Transform2D.translate(cx, fy * height).compose(Transform2D.scale(s * 1.2, s * 1.2)),
                    )
                )
        _pivot(group, 0.0, 0.0)
        layer.children.append(group)
        # Far plane drifts one width per loop, near plane two widths (parallax).
        timeline.add_track(
            group.id,
            "tx",
            [
                Keyframe(t=0.0, value=0.0, easing="linear"),
                Keyframe(t=duration, value=-float(width * speed), easing="linear"),
            ],
        )

    for tr in bird_flap_tracks(sp.name, duration=duration, period=per):
        timeline.tracks.append(tr)
    return scene, timeline
