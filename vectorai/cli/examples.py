"""Built-in minimal runnable examples for zero-friction autonomous agent discovery."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from vectorai.recipe.schema import RECIPE_SCHEMA_VERSION

BUILTIN_EXAMPLES: dict[str, dict[str, Any]] = {
    "minimal-icon": {
        "description": "Minimal 64x64 rounded icon with 3 deterministic primitives (lowest token baseline).",
        "category": "basics",
        "recommended_cmd": "vectorai render minimal-icon.recipe.json -o icon.svg --scene-out icon.scene.json --json --compact",
        "recipe": {
            "schema_version": RECIPE_SCHEMA_VERSION,
            "canvas": {"width": 64, "height": 64, "view_box": [0, 0, 64, 64]},
            "palette": {"bg": "#0f172a", "accent": "#38bdf8", "fg": "#f8fafc"},
            "ops": [
                {"op": "layer", "id": "main"},
                {"op": "rect", "id": "badge", "x": 4, "y": 4, "width": 56, "height": 56, "rx": 14, "style": {"fill": "$bg"}},
                {"op": "circle", "id": "ring", "cx": 32, "cy": 32, "r": 16, "style": {"fill": "none", "stroke": "$accent", "stroke_width": 4}},
                {"op": "circle", "id": "dot", "cx": 32, "cy": 32, "r": 5, "style": {"fill": "$fg"}},
            ],
        },
    },
    "incremental-patch": {
        "description": "Minimal patch recipe demonstrating incremental restyle + transform without rebuilding the scene.",
        "category": "editing",
        "recommended_cmd": "vectorai edit icon.scene.json --patch patch.json -o icon_v2.svg --scene-out icon_v2.scene.json --json --compact",
        "recipe": {
            "schema_version": RECIPE_SCHEMA_VERSION,
            "ops": [
                {"op": "restyle", "target": "ring", "style": {"stroke": "#f59e0b", "stroke_width": 5}},
                {"op": "update", "target": "dot", "r": 7},
            ],
        },
    },
    "boolean-badge": {
        "description": "Boolean difference + rounded polygon emblem with linear gradient.",
        "category": "geometry",
        "recommended_cmd": "vectorai render boolean-badge.recipe.json -o badge.svg --json --compact",
        "recipe": {
            "schema_version": RECIPE_SCHEMA_VERSION,
            "canvas": {"width": 128, "height": 128, "view_box": [0, 0, 128, 128]},
            "defs": [
                {
                    "kind": "linearGradient",
                    "id": "grad_main",
                    "x1": "0%",
                    "y1": "0%",
                    "x2": "100%",
                    "y2": "100%",
                    "stops": [
                        {"offset": "0%", "color": "#2563eb"},
                        {"offset": "100%", "color": "#06b6d4"},
                    ],
                }
            ],
            "ops": [
                {"op": "layer", "id": "main"},
                {"op": "regular_polygon", "id": "hex_outer", "cx": 64, "cy": 64, "radius": 52, "sides": 6, "style": {"fill": "url(#grad_main)"}},
                {"op": "circle", "id": "center_cut", "cx": 64, "cy": 64, "r": 20, "style": {"fill": "#ffffff"}},
                {"op": "boolean", "id": "hex_ring", "operation": "difference", "a": "hex_outer", "b": "center_cut", "remove_sources": True, "style": {"fill": "url(#grad_main)"}},
            ],
        },
    },
    "batch-pipeline": {
        "description": "Single-call batch manifest running create, render, validate, inspect, and export.",
        "category": "automation",
        "recommended_cmd": "vectorai batch pipeline.json --json --compact",
        "recipe": {
            "schema_version": 1,
            "stop_on_error": True,
            "steps": [
                {"id": "create_recipe", "argv": ["create", "demo.recipe.json", "--from-example", "minimal-icon", "--force"]},
                {"id": "validate_recipe", "argv": ["validate", "demo.recipe.json"]},
                {"id": "render_svg", "argv": ["render", "demo.recipe.json", "-o", "demo.svg", "--scene-out", "demo.scene.json"]},
                {"id": "inspect_scene", "argv": ["inspect", "demo.scene.json"]},
            ],
        },
    },
}


def _repo_examples_dir() -> Path | None:
    candidate = Path(__file__).resolve().parents[2] / "examples"
    return candidate if candidate.is_dir() else None


def list_examples() -> list[dict[str, Any]]:
    """Return metadata for all built-in and repository-bundled examples."""
    items: list[dict[str, Any]] = []
    for name, entry in sorted(BUILTIN_EXAMPLES.items()):
        recipe = entry["recipe"]
        items.append(
            {
                "name": name,
                "source": "builtin",
                "category": entry["category"],
                "description": entry["description"],
                "ops_count": len(recipe.get("ops", recipe.get("steps", []))),
                "recommended_cmd": entry["recommended_cmd"],
            }
        )
    repo_dir = _repo_examples_dir()
    if repo_dir is not None:
        for path in sorted(repo_dir.glob("*.recipe.json")):
            stem = path.name.removesuffix(".recipe.json")
            if stem in BUILTIN_EXAMPLES:
                continue
            try:
                data = json.loads(path.read_text(encoding="utf-8-sig"))
                ops_count = len(data.get("ops", []))
            except Exception:
                ops_count = 0
            items.append(
                {
                    "name": stem,
                    "source": "file",
                    "path": str(path),
                    "category": "recipe",
                    "description": f"Bundled example recipe ({path.name}).",
                    "ops_count": ops_count,
                    "recommended_cmd": f"vectorai render {path} -o {stem}.svg --json --compact",
                }
            )
    return items


def get_example(name: str) -> dict[str, Any]:
    """Return full payload + metadata for a named example."""
    if name in BUILTIN_EXAMPLES:
        entry = BUILTIN_EXAMPLES[name]
        return {
            "name": name,
            "source": "builtin",
            "category": entry["category"],
            "description": entry["description"],
            "recommended_cmd": entry["recommended_cmd"],
            "content": entry["recipe"],
        }
    repo_dir = _repo_examples_dir()
    if repo_dir is not None:
        path = repo_dir / f"{name}.recipe.json"
        if path.is_file():
            return {
                "name": name,
                "source": "file",
                "path": str(path),
                "category": "recipe",
                "description": f"Bundled example recipe ({path.name}).",
                "recommended_cmd": f"vectorai render {path} -o {name}.svg --json --compact",
                "content": json.loads(path.read_text(encoding="utf-8-sig")),
            }
    available = ", ".join(item["name"] for item in list_examples())
    raise ValueError(f"Unknown example {name!r}; available: {available}")
