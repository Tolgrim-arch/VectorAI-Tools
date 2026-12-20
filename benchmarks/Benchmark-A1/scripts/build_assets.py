#!/usr/bin/env python3
"""Build and validate VectorAI-Tools SVG assets for the 30s HyperFrames commercial."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VECTORAI_REPO = ROOT.parent.parent  # repository root (benchmarks/Benchmark-A1/..)
RECIPES_DIR = ROOT / "assets" / "recipes"
SVG_DIR = ROOT / "assets" / "svg"
PREVIEW_DIR = ROOT / "assets" / "previews"


def run_vectorai(args: list[str]) -> dict:
    cmd = [sys.executable, "-m", "vectorai", *args, "--json", "--compact"]
    proc = subprocess.run(
        cmd,
        cwd=VECTORAI_REPO,
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(
            f"vectorai {' '.join(args)} failed (code {proc.returncode}):\n"
            f"STDOUT: {proc.stdout}\nSTDERR: {proc.stderr}"
        )
    return json.loads(proc.stdout)


def build_bez_mascot_recipe() -> dict:
    """BEZ: Original geometric Vector-Fox / Bezier-Sprite mascot (500x560 canvas)."""
    return {
        "schema_version": 1,
        "canvas": {"width": 500, "height": 560, "viewBox": "0 0 500 560"},
        "metadata": {
            "title": "BEZ — VectorAI-Tools Mascot",
            "author": "VectorAI-Tools",
            "style": "lineless-geometric",
        },
        "ops": [
            # Gradients
            {
                "op": "def",
                "kind": "linear_gradient",
                "id": "bez_head_grad",
                "x1": 0,
                "y1": 0,
                "x2": 0,
                "y2": 1,
                "stops": [
                    {"offset": 0, "color": "#24324D"},
                    {"offset": 1, "color": "#111827"},
                ],
            },
            {
                "op": "def",
                "kind": "linear_gradient",
                "id": "bez_body_grad",
                "x1": 0,
                "y1": 0,
                "x2": 0,
                "y2": 1,
                "stops": [
                    {"offset": 0, "color": "#1E293B"},
                    {"offset": 1, "color": "#0F172A"},
                ],
            },
            {
                "op": "def",
                "kind": "linear_gradient",
                "id": "bez_lime_grad",
                "x1": 0,
                "y1": 0,
                "x2": 1,
                "y2": 1,
                "stops": [
                    {"offset": 0, "color": "#78F01A"},
                    {"offset": 1, "color": "#58CC02"},
                ],
            },
            {
                "op": "def",
                "kind": "linear_gradient",
                "id": "bez_amber_grad",
                "x1": 0,
                "y1": 0,
                "x2": 1,
                "y2": 1,
                "stops": [
                    {"offset": 0, "color": "#FFE047"},
                    {"offset": 1, "color": "#F59E0B"},
                ],
            },
            {"op": "layer", "id": "mascot_root", "name": "BEZ Mascot"},
            # Ground contact shadow
            {
                "op": "ellipse",
                "id": "bez_shadow",
                "layer": "mascot_root",
                "cx": 250,
                "cy": 524,
                "rx": 106,
                "ry": 18,
                "fill": "#04070F",
                "opacity": 0.45,
            },
            # Flowing Bezier tail (behind body)
            {
                "op": "group",
                "id": "bez_tail",
                "layer": "mascot_root",
                "pivot": [300, 420],
            },
            {
                "op": "path",
                "id": "bez_tail_curve",
                "parent": "bez_tail",
                "d": "M 296 420 C 378 424 432 365 408 308 C 394 276 355 290 364 318 C 372 342 350 375 302 388 Z",
                "fill": "url(#bez_lime_grad)",
            },
            {
                "op": "line",
                "id": "bez_tail_handle_line",
                "parent": "bez_tail",
                "x1": 408,
                "y1": 308,
                "x2": 442,
                "y2": 268,
                "stroke": "#38BDF8",
                "stroke_width": 3,
                "stroke_dasharray": "6 5",
            },
            {
                "op": "circle",
                "id": "bez_tail_node",
                "parent": "bez_tail",
                "cx": 442,
                "cy": 268,
                "r": 9,
                "fill": "#38BDF8",
                "stroke": "#0B101E",
                "stroke_width": 3,
            },
            # Legs & Feet
            {"op": "group", "id": "bez_leg_l", "layer": "mascot_root", "pivot": [210, 452]},
            {
                "op": "rect",
                "id": "bez_leg_l_shin",
                "parent": "bez_leg_l",
                "x": 192,
                "y": 444,
                "width": 36,
                "height": 54,
                "rx": 18,
                "fill": "#111827",
            },
            {
                "op": "rect",
                "id": "bez_foot_l",
                "parent": "bez_leg_l",
                "x": 176,
                "y": 484,
                "width": 58,
                "height": 28,
                "rx": 14,
                "fill": "#334155",
            },
            {
                "op": "rect",
                "id": "bez_foot_l_sole",
                "parent": "bez_leg_l",
                "x": 180,
                "y": 504,
                "width": 50,
                "height": 8,
                "rx": 4,
                "fill": "#58CC02",
            },
            {"op": "group", "id": "bez_leg_r", "layer": "mascot_root", "pivot": [290, 452]},
            {
                "op": "rect",
                "id": "bez_leg_r_shin",
                "parent": "bez_leg_r",
                "x": 272,
                "y": 444,
                "width": 36,
                "height": 54,
                "rx": 18,
                "fill": "#111827",
            },
            {
                "op": "rect",
                "id": "bez_foot_r",
                "parent": "bez_leg_r",
                "x": 266,
                "y": 484,
                "width": 58,
                "height": 28,
                "rx": 14,
                "fill": "#334155",
            },
            {
                "op": "rect",
                "id": "bez_foot_r_sole",
                "parent": "bez_leg_r",
                "x": 270,
                "y": 504,
                "width": 50,
                "height": 8,
                "rx": 4,
                "fill": "#58CC02",
            },
            # Left Arm (behind/side)
            {"op": "group", "id": "bez_arm_l", "layer": "mascot_root", "pivot": [170, 344]},
            {
                "op": "path",
                "id": "bez_arm_l_limb",
                "parent": "bez_arm_l",
                "d": "M 172 340 C 130 348 112 385 124 416 C 132 436 160 432 162 408 C 164 388 176 374 186 364 Z",
                "fill": "#1E293B",
            },
            {
                "op": "circle",
                "id": "bez_hand_l",
                "parent": "bez_arm_l",
                "cx": 140,
                "cy": 416,
                "r": 20,
                "fill": "#FAF7F0",
            },
            {
                "op": "circle",
                "id": "bez_hand_l_node",
                "parent": "bez_arm_l",
                "cx": 140,
                "cy": 416,
                "r": 7,
                "fill": "#58CC02",
            },
            # Torso / Body
            {"op": "group", "id": "bez_body", "layer": "mascot_root", "pivot": [250, 385]},
            {
                "op": "rect",
                "id": "bez_torso",
                "parent": "bez_body",
                "x": 172,
                "y": 318,
                "width": 156,
                "height": 144,
                "rx": 64,
                "fill": "url(#bez_body_grad)",
            },
            # Chest cream plate
            {
                "op": "path",
                "id": "bez_chest_plate",
                "parent": "bez_body",
                "d": "M 204 334 L 296 334 C 308 386 286 436 250 444 C 214 436 192 386 204 334 Z",
                "fill": "#FAF7F0",
            },
            # Vector Nib 'V' Emblem on Chest
            {
                "op": "path",
                "id": "bez_chest_emblem",
                "parent": "bez_body",
                "d": "M 230 356 L 250 412 L 270 356 L 258 356 L 250 382 L 242 356 Z",
                "fill": "url(#bez_lime_grad)",
            },
            {
                "op": "circle",
                "id": "bez_chest_dot",
                "parent": "bez_body",
                "cx": 250,
                "cy": 350,
                "r": 5,
                "fill": "#0B101E",
            },
            # Right Arm
            {"op": "group", "id": "bez_arm_r", "layer": "mascot_root", "pivot": [330, 344]},
            {
                "op": "path",
                "id": "bez_arm_r_limb",
                "parent": "bez_arm_r",
                "d": "M 328 340 C 370 348 388 385 376 416 C 368 436 340 432 338 408 C 336 388 324 374 314 364 Z",
                "fill": "#24324D",
            },
            {
                "op": "circle",
                "id": "bez_hand_r",
                "parent": "bez_arm_r",
                "cx": 360,
                "cy": 416,
                "r": 20,
                "fill": "#FAF7F0",
            },
            {
                "op": "circle",
                "id": "bez_hand_r_node",
                "parent": "bez_arm_r",
                "cx": 360,
                "cy": 416,
                "r": 7,
                "fill": "#FFC800",
            },
            # Head Group (articulated)
            {"op": "group", "id": "bez_head", "layer": "mascot_root", "pivot": [250, 235]},
            # Left Bezier Ear
            {"op": "group", "id": "bez_ear_l", "parent": "bez_head", "pivot": [168, 152]},
            {
                "op": "path",
                "id": "bez_ear_l_outer",
                "parent": "bez_ear_l",
                "d": "M 136 168 L 118 66 C 116 54 128 48 138 56 L 198 122 Z",
                "fill": "#1E293B",
            },
            {
                "op": "path",
                "id": "bez_ear_l_inner",
                "parent": "bez_ear_l",
                "d": "M 144 152 L 132 82 L 180 128 Z",
                "fill": "#58CC02",
            },
            {
                "op": "line",
                "id": "bez_ear_l_stem",
                "parent": "bez_ear_l",
                "x1": 128,
                "y1": 56,
                "x2": 116,
                "y2": 26,
                "stroke": "#58CC02",
                "stroke_width": 4,
                "stroke_linecap": "round",
            },
            {
                "op": "regular_polygon",
                "id": "bez_ear_l_node",
                "parent": "bez_ear_l",
                "cx": 116,
                "cy": 24,
                "r": 12,
                "sides": 4,
                "rotation": 0,
                "fill": "url(#bez_lime_grad)",
                "stroke": "#0B101E",
                "stroke_width": 3,
            },
            # Right Bezier Ear
            {"op": "group", "id": "bez_ear_r", "parent": "bez_head", "pivot": [332, 152]},
            {
                "op": "path",
                "id": "bez_ear_r_outer",
                "parent": "bez_ear_r",
                "d": "M 364 168 L 382 66 C 384 54 372 48 362 56 L 302 122 Z",
                "fill": "#1E293B",
            },
            {
                "op": "path",
                "id": "bez_ear_r_inner",
                "parent": "bez_ear_r",
                "d": "M 356 152 L 368 82 L 320 128 Z",
                "fill": "#FFC800",
            },
            {
                "op": "line",
                "id": "bez_ear_r_stem",
                "parent": "bez_ear_r",
                "x1": 372,
                "y1": 56,
                "x2": 384,
                "y2": 28,
                "stroke": "#FFC800",
                "stroke_width": 4,
                "stroke_linecap": "round",
            },
            {
                "op": "regular_polygon",
                "id": "bez_ear_r_node",
                "parent": "bez_ear_r",
                "cx": 384,
                "cy": 24,
                "r": 12,
                "sides": 4,
                "rotation": 0,
                "fill": "url(#bez_amber_grad)",
                "stroke": "#0B101E",
                "stroke_width": 3,
            },
            # Head Base (broad friendly rounded silhouette)
            {
                "op": "path",
                "id": "bez_head_base",
                "parent": "bez_head",
                "d": "M 134 222 C 134 152 182 118 250 118 C 318 118 366 152 366 222 C 366 286 322 332 250 332 C 178 332 134 286 134 222 Z",
                "fill": "url(#bez_head_grad)",
            },
            # Subtle rim highlight on head top
            {
                "op": "path",
                "id": "bez_head_rim",
                "parent": "bez_head",
                "d": "M 164 166 C 188 134 220 126 250 126 C 280 126 312 134 336 166",
                "fill": "none",
                "stroke": "#38BDF8",
                "stroke_width": 4,
                "stroke_linecap": "round",
                "opacity": 0.55,
            },
            # Warm cream cheek / face mask (fox-like geometric cheeks)
            {
                "op": "path",
                "id": "bez_face_mask",
                "parent": "bez_head",
                "d": "M 142 232 C 142 204 172 192 206 206 C 228 214 240 226 250 226 C 260 226 272 214 294 206 C 328 192 358 204 358 232 C 358 286 314 326 250 326 C 186 326 142 286 142 232 Z",
                "fill": "#FAF7F0",
            },
            # Dark Visor / Eye Band
            {
                "op": "rect",
                "id": "bez_visor",
                "parent": "bez_head",
                "x": 164,
                "y": 192,
                "width": 172,
                "height": 74,
                "rx": 36,
                "fill": "#090D16",
            },
            # Eyes (normal expressive)
            {"op": "group", "id": "bez_eyes", "parent": "bez_head", "pivot": [250, 229]},
            {
                "op": "ellipse",
                "id": "bez_eye_l",
                "parent": "bez_eyes",
                "cx": 208,
                "cy": 229,
                "rx": 20,
                "ry": 24,
                "fill": "#58CC02",
            },
            {
                "op": "circle",
                "id": "bez_pupil_l",
                "parent": "bez_eyes",
                "cx": 211,
                "cy": 229,
                "r": 10,
                "fill": "#090D16",
            },
            {
                "op": "circle",
                "id": "bez_catch_l",
                "parent": "bez_eyes",
                "cx": 216,
                "cy": 219,
                "r": 6,
                "fill": "#FFFFFF",
            },
            {
                "op": "ellipse",
                "id": "bez_eye_r",
                "parent": "bez_eyes",
                "cx": 292,
                "cy": 229,
                "rx": 20,
                "ry": 24,
                "fill": "#58CC02",
            },
            {
                "op": "circle",
                "id": "bez_pupil_r",
                "parent": "bez_eyes",
                "cx": 295,
                "cy": 229,
                "r": 10,
                "fill": "#090D16",
            },
            {
                "op": "circle",
                "id": "bez_catch_r",
                "parent": "bez_eyes",
                "cx": 300,
                "cy": 219,
                "r": 6,
                "fill": "#FFFFFF",
            },
            # Nose & Mouth (rounded downward fox nose)
            {
                "op": "path",
                "id": "bez_nose",
                "parent": "bez_head",
                "d": "M 239 272 Q 250 268 261 272 Q 258 284 250 286 Q 242 284 239 272 Z",
                "fill": "#0B101E",
            },
            {
                "op": "path",
                "id": "bez_mouth",
                "parent": "bez_head",
                "d": "M 232 294 Q 250 310 268 294",
                "fill": "none",
                "stroke": "#0B101E",
                "stroke_width": 5,
                "stroke_linecap": "round",
            },
            # Rosy geometric cheek accents
            {
                "op": "ellipse",
                "id": "bez_cheek_l",
                "parent": "bez_head",
                "cx": 176,
                "cy": 278,
                "rx": 12,
                "ry": 7,
                "fill": "#FF6B6B",
                "opacity": 0.45,
            },
            {
                "op": "ellipse",
                "id": "bez_cheek_r",
                "parent": "bez_head",
                "cx": 324,
                "cy": 278,
                "rx": 12,
                "ry": 7,
                "fill": "#FF6B6B",
                "opacity": 0.45,
            },
        ],
    }


def build_showcase_badge_recipe() -> dict:
    """Crisp geometric VectorAI emblem rendered for Scene 3 showcase (440x440)."""
    return {
        "schema_version": 1,
        "canvas": {"width": 440, "height": 440, "viewBox": "0 0 440 440"},
        "metadata": {"title": "VectorAI Geometric Showcase Emblem"},
        "ops": [
            {
                "op": "def",
                "kind": "linear_gradient",
                "id": "emblem_grad",
                "x1": 0,
                "y1": 0,
                "x2": 1,
                "y2": 1,
                "stops": [
                    {"offset": 0, "color": "#58CC02"},
                    {"offset": 1, "color": "#0EA5E9"},
                ],
            },
            {"op": "layer", "id": "emblem_layer", "name": "Emblem"},
            {
                "op": "regular_polygon",
                "id": "emblem_hex_bg",
                "layer": "emblem_layer",
                "cx": 220,
                "cy": 220,
                "r": 182,
                "sides": 6,
                "rotation": 30,
                "fill": "#111827",
                "stroke": "#24324D",
                "stroke_width": 6,
            },
            {
                "op": "rect",
                "id": "emblem_tick_proto",
                "layer": "emblem_layer",
                "x": 216,
                "y": 62,
                "width": 8,
                "height": 22,
                "rx": 4,
                "fill": "#38BDF8",
                "opacity": 0.75,
            },
            {
                "op": "radial_array",
                "target": "emblem_tick_proto",
                "count": 12,
                "center": [220, 220],
                "rotate_items": True,
                "id_prefix": "emblem_tick",
            },
            {
                "op": "circle",
                "id": "emblem_ring",
                "layer": "emblem_layer",
                "cx": 220,
                "cy": 220,
                "r": 112,
                "fill": "none",
                "stroke": "url(#emblem_grad)",
                "stroke_width": 12,
            },
            {
                "op": "path",
                "id": "emblem_nib",
                "layer": "emblem_layer",
                "d": "M 220 124 L 274 214 L 244 300 L 196 300 L 166 214 Z",
                "fill": "url(#emblem_grad)",
            },
            {
                "op": "line",
                "id": "emblem_slit",
                "layer": "emblem_layer",
                "x1": 220,
                "y1": 124,
                "x2": 220,
                "y2": 212,
                "stroke": "#111827",
                "stroke_width": 8,
                "stroke_linecap": "round",
            },
            {
                "op": "circle",
                "id": "emblem_hole",
                "layer": "emblem_layer",
                "cx": 220,
                "cy": 220,
                "r": 16,
                "fill": "#111827",
            },
            {
                "op": "circle",
                "id": "emblem_node_top",
                "layer": "emblem_layer",
                "cx": 220,
                "cy": 108,
                "r": 10,
                "fill": "#FFC800",
                "stroke": "#111827",
                "stroke_width": 4,
            },
        ],
    }


def main() -> None:
    RECIPES_DIR.mkdir(parents=True, exist_ok=True)
    SVG_DIR.mkdir(parents=True, exist_ok=True)
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)

    assets = [
        ("bez_mascot", build_bez_mascot_recipe()),
        ("showcase_emblem", build_showcase_badge_recipe()),
    ]

    for name, recipe in assets:
        recipe_path = RECIPES_DIR / f"{name}.recipe.json"
        scene_path = RECIPES_DIR / f"{name}.scene.json"
        svg_path = SVG_DIR / f"{name}.svg"
        preview_path = PREVIEW_DIR / f"{name}_sheet.png"

        recipe_path.write_text(json.dumps(recipe, indent=2), encoding="utf-8")

        val = run_vectorai(["validate", str(recipe_path)])
        print(f"[validate] {name}: ok={val.get('ok')} errors={len(val.get('errors', []))}")

        ren = run_vectorai(["render", str(recipe_path), "-o", str(svg_path), "--scene-out", str(scene_path)])
        print(f"[render]   {name}: ok={ren.get('ok')} -> {svg_path}")

        crit = run_vectorai(["critique", str(scene_path)])
        print(f"[critique] {name}: ok={crit.get('ok')} issues={len(crit.get('issues', []))}")

        prev = run_vectorai(["preview", str(svg_path), "-o", str(preview_path), "--sheet"])
        print(f"[preview]  {name}: ok={prev.get('ok')} -> {preview_path}")


if __name__ == "__main__":
    main()
