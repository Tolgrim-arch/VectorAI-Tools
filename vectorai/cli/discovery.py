"""Read-only CLI discovery, error taxonomy, and compact output helpers for AI agents."""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections.abc import Iterator
from contextvars import ContextVar
from typing import Any

from vectorai import __version__

_JSON_PARSE_ERRORS: ContextVar[bool] = ContextVar("vectorai_json_parse_errors", default=False)
_COMPACT_OUTPUT: ContextVar[bool] = ContextVar("vectorai_compact_output", default=False)

EXIT_CODES: dict[str, int] = {
    "success": 0,
    "execution_error": 1,
    "invalid_arguments": 2,
    "file_not_found": 3,
    "file_exists": 4,
    "invalid_json": 5,
    "validation_error": 6,
    "missing_dependency": 7,
}


def classify_exception(exc: Exception) -> tuple[str, int, str]:
    """Map an exception to a consistent (error_code, exit_code, actionable_hint) tuple."""
    if isinstance(exc, FileNotFoundError):
        return (
            "file_not_found",
            EXIT_CODES["file_not_found"],
            "Verify the input file path exists (use '-' to read JSON from stdin).",
        )
    if isinstance(exc, FileExistsError):
        return (
            "file_exists",
            EXIT_CODES["file_exists"],
            "Pass --force to overwrite an existing output file, or choose a new output path.",
        )
    if isinstance(exc, json.JSONDecodeError):
        return (
            "invalid_json",
            EXIT_CODES["invalid_json"],
            f"Fix JSON syntax near line {exc.lineno}, column {exc.colno}, then retry.",
        )
    if isinstance(exc, (ImportError, ModuleNotFoundError)):
        return (
            "missing_dependency",
            EXIT_CODES["missing_dependency"],
            "Run 'vectorai doctor --json' and install optional extras (e.g. pip install 'vectorai-tools[all]').",
        )
    if isinstance(exc, RuntimeError) and any(
        k in str(exc).lower() for k in ("backend", "pillow", "resvg", "shapely", "install")
    ):
        return (
            "missing_dependency",
            EXIT_CODES["missing_dependency"],
            "Run 'vectorai doctor --json' to inspect available optional backends.",
        )
    if isinstance(exc, (ValueError, KeyError, TypeError)):
        return (
            "validation_error",
            EXIT_CODES["validation_error"],
            "Check operation parameters via 'vectorai schema --json' or command flags via 'vectorai commands --json'.",
        )
    return (
        "execution_error",
        EXIT_CODES["execution_error"],
        "Inspect the error message and run 'vectorai doctor --json' if the failure persists.",
    )


def format_json(payload: dict[str, Any], *, compact: bool | None = None) -> str:
    """Serialize JSON deterministically; compact mode strips whitespace to minimize agent tokens."""
    use_compact = _COMPACT_OUTPUT.get() if compact is None else compact
    if use_compact:
        return json.dumps(payload, separators=(",", ":"), ensure_ascii=True)
    return json.dumps(payload, indent=2, ensure_ascii=True)


def json_error(
    *,
    error_code: str,
    command: str,
    message: str,
    exit_code: int,
    error_type: str | None = None,
    hint: str | None = None,
) -> dict[str, Any]:
    """Build the stable machine-readable error envelope emitted on stderr when --json is set."""
    error_entry: dict[str, Any] = {"code": error_code, "message": message}
    if hint:
        error_entry["hint"] = hint
    payload: dict[str, Any] = {
        "ok": False,
        "schema_version": 1,
        "error_code": error_code,
        "command": command,
        "message": message,
        "exit_code": exit_code,
        "warnings": [],
        "errors": [error_entry],
    }
    if hint:
        payload["hint"] = hint
    if error_type is not None:
        payload["error_type"] = error_type
    return payload


class AgentArgumentParser(argparse.ArgumentParser):
    """Preserve argparse exit code 2 while emitting JSON diagnostics when --json is passed."""

    def error(self, message: str) -> None:  # type: ignore[override]
        if not _JSON_PARSE_ERRORS.get():
            super().error(message)
            return
        print(
            format_json(
                json_error(
                    error_code="invalid_arguments",
                    command=self.prog,
                    message=message,
                    exit_code=EXIT_CODES["invalid_arguments"],
                    error_type="ArgumentError",
                    hint=f"Run 'vectorai commands {self.prog.removeprefix('vectorai').strip()} --json' to inspect valid arguments.".replace(
                        "  ", " "
                    ),
                )
            ),
            file=sys.stderr,
        )
        self.exit(EXIT_CODES["invalid_arguments"])


def parse_args(parser: argparse.ArgumentParser, argv: list[str] | None = None) -> argparse.Namespace:
    args_list = list(sys.argv[1:] if argv is None else argv)
    options = args_list[: args_list.index("--")] if "--" in args_list else args_list
    has_compact = "--compact" in options
    # Allow --compact anywhere on the command line (before or after subcommands)
    cleaned_args = [tok for i, tok in enumerate(args_list) if not (tok == "--compact" and i < len(options))]
    json_token = _JSON_PARSE_ERRORS.set("--json" in options)
    compact_token = _COMPACT_OUTPUT.set(has_compact)
    try:
        ns = parser.parse_args(cleaned_args)
        ns.compact = bool(getattr(ns, "compact", False) or has_compact)
        return ns
    finally:
        _JSON_PARSE_ERRORS.reset(json_token)
        _COMPACT_OUTPUT.reset(compact_token)


def _children(
    parser: argparse.ArgumentParser,
) -> Iterator[tuple[str, argparse.ArgumentParser, str, str]]:
    for action in parser._actions:
        if isinstance(action, argparse._SubParsersAction):
            summaries = {item.dest: item.help for item in action._get_subactions()}
            canonical: dict[int, str] = {}
            for name, child in action.choices.items():
                canonical.setdefault(id(child), name)
                primary = canonical[id(child)]
                yield name, child, primary, summaries.get(primary) or child.description or ""


def _visible(action: argparse.Action) -> bool:
    return action.help != argparse.SUPPRESS and not isinstance(action, argparse._SubParsersAction)


def _serializable(value: Any) -> Any:
    try:
        json.dumps(value, allow_nan=False)
    except (TypeError, ValueError):
        return None
    return value


def _describe_argument(action: argparse.Action, *, compact: bool = False) -> dict[str, Any]:
    class_name = type(action).__name__.strip("_").removesuffix("Action")
    kind = re.sub(r"(?<!^)(?=[A-Z])", "_", class_name).lower()
    flags = list(action.option_strings)
    converter = action.type
    desc: dict[str, Any] = {
        "name": action.dest if action.dest != argparse.SUPPRESS else (flags[-1] if flags else ""),
        "kind": "option" if flags else "positional",
        "flags": flags,
        "required": bool(action.required),
        "arity": 1 if action.nargs is None else action.nargs,
        "action": kind,
        "repeatable": kind in {"append", "append_const", "count", "extend"},
        "value_type": (
            (getattr(converter, "__name__", None) or "custom")
            if converter
            else ("string" if action.nargs != 0 else None)
        ),
        "choices": list(action.choices) if action.choices is not None else None,
        "default": _serializable(action.default) if action.default != argparse.SUPPRESS else None,
        "metavar": action.metavar,
        "help": action.help or "",
    }
    if compact:
        return {k: v for k, v in desc.items() if v not in (None, False, "", [])}
    return desc


def _describe_parser(
    parser: argparse.ArgumentParser,
    path: list[str],
    summary: str | None,
    *,
    recursive: bool,
    compact: bool = False,
) -> dict[str, Any]:
    arguments = [_describe_argument(action, compact=compact) for action in parser._actions if _visible(action)]
    mutex = []
    for group in parser._mutually_exclusive_groups:
        members = [a.dest for a in group._group_actions if _visible(a)]
        if len(members) > 1:
            mutex.append({"arguments": members, "required": bool(group.required)})
    commands = []
    for name, child, primary, brief in _children(parser):
        entry: dict[str, Any] = {"name": name, "summary": brief}
        if name != primary:
            entry["alias_for"] = primary
        elif recursive:
            entry["command"] = _describe_parser(child, [*path, name], brief, recursive=True, compact=compact)
        commands.append(entry)
    return {
        "path": path,
        "summary": summary or parser.description or "",
        "usage": " ".join(parser.format_usage().split()),
        "runnable": callable(parser.get_default("func")),
        "supports_json_flag": any("--json" in arg.get("flags", []) for arg in arguments),
        "arguments": arguments,
        "mutually_exclusive": mutex,
        "commands": commands,
    }


def build_command_catalog(
    parser: argparse.ArgumentParser,
    path: list[str],
    *,
    recursive: bool = False,
    compact: bool = False,
) -> dict[str, Any]:
    """Introspect the live CLI parser and return a structured command catalog."""
    node = parser
    summary: str | None = None
    traversed: list[str] = []
    for token in path:
        children = {key: (child, brief) for key, child, _, brief in _children(node)}
        if token not in children:
            available = ", ".join(children) or "none"
            location = " ".join(["vectorai", *traversed])
            raise ValueError(f"Unknown subcommand {token!r} after {location}; available: {available}")
        node, summary = children[token]
        traversed.append(token)
    return {
        "ok": True,
        "schema_version": 1,
        "program": "vectorai",
        "version": __version__,
        "contract": {
            "success_stdout": "json when --json is supplied",
            "error_stderr": "json when --json is supplied, human-readable otherwise",
            "compact_flag": "--compact minimizes JSON whitespace and trims null/default schema fields",
            "interactive_prompts": False,
            "offline_capable": True,
            "exit_codes": dict(EXIT_CODES),
        },
        "command": _describe_parser(node, traversed, summary, recursive=recursive, compact=compact),
    }


PYTHON_API_CATEGORIES: dict[str, list[str]] = {
    "scene": [
        "Scene",
        "LayerNode",
        "GroupNode",
        "PathNode",
        "RectNode",
        "CircleNode",
        "EllipseNode",
        "PolygonNode",
        "PolylineNode",
        "LineNode",
        "TextNode",
        "Style",
    ],
    "geometry": [
        "Point2D",
        "BBox",
        "Transform2D",
        "normalize_point",
        "normalize_points",
        "organic_blob_d",
        "organic_curve_d",
    ],
    "export": [
        "export_svg",
        "write_svg",
        "export_hyperframes_html",
        "build_hyperframes_scene_html",
        "MOTION_SAFE_ZONES",
    ],
    "preproduction": ["CreativeBrief", "StyleBible"],
    "storyboard": [
        "Storyboard",
        "Shot",
        "evaluate_storyboard_scene",
        "render_storyboard_media",
        "compile_storyboard_to_hyperframes_html",
    ],
    "motion": [
        "Timeline",
        "Track",
        "Keyframe",
        "CameraShake",
        "BeatGrid",
        "TransitionSpec",
        "evaluate_timeline_scene",
        "compile_timeline_to_hyperframes_html",
        "macro_punch_in",
        "macro_stomp_impact",
        "macro_beat_pulse",
        "macro_orbit_float",
        "apply_behavior_tracks",
    ],
    "rigging": [
        "SkeletonRig",
        "Bone",
        "solve_two_bone_ik",
        "build_cartoon_eye_rig",
        "build_expressive_brow",
        "build_mouth_rig",
        "build_rubber_hose_limb",
        "apply_squash_stretch",
        "set_anatomical_pivot",
    ],
    "workflow": ["Production"],
    "lineless": [
        "lineless_flat_profile",
        "build_material_ramp",
        "build_depth_plane_colors",
        "build_semantic_flat_palette",
        "build_flat_volume",
        "add_clipped_shadow_plane",
        "audit_lineless_coherence",
        "audit_storyboard_lineless_coherence",
    ],
    "illustration": [
        "PathBuilder",
        "axial_profile_d",
        "deform_path_d",
        "fillet_polygon_d",
        "chamfer_polygon_d",
        "rounded_polygon_d",
        "spline_path_d",
        "variable_stroke_path_d",
        "parse_svg_path",
        "analyze_path",
        "validate_scene_geometry",
    ],
    "composition": [
        "SafeZoneProfile",
        "safe_zone_profile",
        "tag_composition_role",
        "get_node_role",
        "fit_node_to_region",
        "place_multiline_text",
        "adapt_composition_aspect",
        "audit_composition_safe_zones",
        "CompositionGrid",
        "LayoutBox",
        "spatial_blueprint",
        "type_scale",
        "SEMANTIC_ROLES",
        "ESSENTIAL_INFO_ROLES",
        "FULL_BLEED_ART_ROLES",
    ],
    "character": [
        "CharacterIdentity",
        "CharacterModel",
        "CharacterPose",
        "ExpressionSpec",
        "EXPRESSION_PRESETS",
        "AnchorSpec",
        "PartSpec",
        "audit_character_structure",
        "FaceStyle",
        "build_face",
        "face_style_variant",
        "mouth_shape_d",
        "limb_volume_d",
        "spine_volume_d",
        "skeleton_volume_d",
    ],
    "portability": [
        "audit_bundle_portability",
        "audit_export_compatibility",
    ],
    "self_review": [
        "self_review",
        "VISUAL_JUDGEMENT_CHECKLIST",
        "audit_storyboard_shots",
        "review_animation_frames",
    ],
    "cinematography": [
        "frame_subject",
        "camera_move",
        "acting_beat",
        "merge_tracks",
        "SHOT_SIZES",
        "ACTING_BEATS",
        "Storyboard",
        "compile_storyboard_to_hyperframes_html",
    ],
    "environment": [
        "namespace_ids",
        "Perspective",
        "build_depth_stage",
        "scatter_points",
        "ground_node",
        "polygon_d",
        "face_node",
        "build_depth_plane_colors",
        "build_projected_3d",
    ],
    "creature": [
        "build_bird",
        "bird_flap_tracks",
        "build_bird_flight_scene",
        "sample_cyclic_track",
    ],
}

_API_EXAMPLES: dict[str, str] = {
    "build_face": "import vectorai as va\nstyle = va.FaceStyle(eye_shape='almond', iris_color='#3f7a5a', nose='dot')\nface = va.build_face('hero_face', 256, 200, 'determination', style, scale=1.2)\nscene.add_node(face, layer_id='character')",
    "limb_volume_d": "import vectorai as va\nd, ik = va.limb_volume_d((200, 260), (150, 330), 48, 46, radii=(14, 11, 9), bend_dir=-1)\nscene.add_node(va.PathNode(id='arm_l', d=d, style=va.Style(fill='#d9714e')), layer_id='character')\nhand_at = ik['effector']",
    "Scene": "import vectorai as va\ns = va.Scene(width=512, height=512, background='#faf7f2')\ns.add_layer('main')\ns.add_node(va.CircleNode(id='dot', cx=256, cy=256, r=80, style=va.Style(fill='#e76f51')))\nva.export_svg(s, 'out.svg')",
    "export_svg": "import vectorai as va\nsvg_text = va.export_svg(scene, 'out.svg')  # writes file and returns SVG string",
    "Production": "import vectorai as va\np = va.Production('demo', width=1080, height=1920, fps=24)\ns = p.create_scene('s1', background='#faf7f2')\np.add_shot('shot_1', s, duration=2.0)\nhtml = p.compile_hyperframes('index.html')",
    "Storyboard": "import vectorai as va\nsb = va.Storyboard(name='spot', shots=[va.Shot(id='s1', scene=scene, duration=2.0)], width=1080, height=1920, fps=24)\nhtml = va.compile_storyboard_to_hyperframes_html(sb)",
    "SkeletonRig": "import vectorai as va\nrig = va.SkeletonRig()\nrig.add_bone(va.Bone(name='root', x=256, y=300, length=80, angle_deg=-90))",
}


def _describe_callable(obj: Any) -> dict[str, Any]:
    import inspect

    sig = inspect.signature(obj)
    params: list[dict[str, Any]] = []
    for p in sig.parameters.values():
        entry: dict[str, Any] = {
            "name": p.name,
            "kind": p.kind.name.lower(),
            "required": p.default is inspect.Parameter.empty
            and p.kind not in (inspect.Parameter.VAR_POSITIONAL, inspect.Parameter.VAR_KEYWORD),
        }
        if p.annotation is not inspect.Parameter.empty:
            entry["type"] = str(p.annotation)
        if p.default is not inspect.Parameter.empty:
            entry["default"] = repr(p.default)
        params.append(entry)
    out: dict[str, Any] = {
        "signature": str(sig),
        "parameters": params,
    }
    if sig.return_annotation is not inspect.Signature.empty:
        out["returns"] = str(sig.return_annotation)
    return out


def inspect_python_api_symbol(symbol_name: str) -> dict[str, Any]:
    """Introspect a live public symbol (or Class.method) from the top-level vectorai package."""
    import inspect

    import vectorai

    parts = symbol_name.split(".")
    root_name = parts[0]
    if not hasattr(vectorai, root_name):
        available = sorted(getattr(vectorai, "__all__", []))
        raise ValueError(
            f"Unknown public API symbol {symbol_name!r}. "
            f"Run 'vectorai api --json --compact' to list all {len(available)} public symbols."
        )
    obj: Any = getattr(vectorai, root_name)
    for attr in parts[1:]:
        if not hasattr(obj, attr):
            public_methods = sorted(
                m for m in dir(obj) if not m.startswith("_") and callable(getattr(obj, m, None))
            )
            raise ValueError(
                f"Symbol {root_name!r} has no attribute {attr!r}. "
                f"Public methods: {public_methods[:15]}."
            )
        obj = getattr(obj, attr)

    doc = inspect.getdoc(obj) or ""
    info: dict[str, Any] = {
        "ok": True,
        "schema_version": 1,
        "symbol": symbol_name,
        "import": f"from vectorai import {root_name}",
        "kind": "class" if inspect.isclass(obj) else ("function" if callable(obj) else "constant"),
        "module": getattr(obj, "__module__", "vectorai"),
        "summary": doc.splitlines()[0] if doc else "",
        "doc": doc,
    }
    if callable(obj):
        try:
            info.update(_describe_callable(obj))
        except (TypeError, ValueError):
            pass
    if inspect.isclass(obj):
        methods: dict[str, str] = {}
        for m_name in sorted(dir(obj)):
            if m_name.startswith("_"):
                continue
            member = getattr(obj, m_name, None)
            if callable(member):
                try:
                    methods[m_name] = str(inspect.signature(member))
                except (TypeError, ValueError):
                    methods[m_name] = "(...)"
        info["methods"] = methods
    if symbol_name in _API_EXAMPLES:
        info["example"] = _API_EXAMPLES[symbol_name]
    return info


def build_python_api_catalog(
    *,
    category: str | None = None,
    compact: bool = False,
) -> dict[str, Any]:
    """Return a live, introspected catalog of VectorAI-Tools' public Python API."""
    import inspect

    import vectorai

    if category is not None and category not in PYTHON_API_CATEGORIES:
        raise ValueError(
            f"Unknown API category {category!r}. "
            f"Available categories: {sorted(PYTHON_API_CATEGORIES.keys())}."
        )
    selected = (
        {category: PYTHON_API_CATEGORIES[category]}
        if category is not None
        else PYTHON_API_CATEGORIES
    )
    categories_out: dict[str, list[dict[str, Any]]] = {}
    for cat, names in selected.items():
        entries: list[dict[str, Any]] = []
        for name in names:
            obj = getattr(vectorai, name, None)
            if obj is None:
                continue
            doc = inspect.getdoc(obj) or ""
            entry: dict[str, Any] = {
                "symbol": name,
                "kind": "class" if inspect.isclass(obj) else ("function" if callable(obj) else "constant"),
                "summary": doc.splitlines()[0] if doc else "",
            }
            if callable(obj) and not compact:
                try:
                    entry["signature"] = str(inspect.signature(obj))
                except (TypeError, ValueError):
                    pass
            entries.append(entry)
        categories_out[cat] = entries

    return {
        "ok": True,
        "schema_version": 1,
        "program": "vectorai",
        "version": __version__,
        "import_hint": "import vectorai as va",
        "inspect_hint": "vectorai api <SymbolName> --json --compact",
        "categories": categories_out,
    }
