"""CLI entry point for VectorAI-Tools."""

from __future__ import annotations

import argparse
import importlib.util
import json
import shutil
import sys
from pathlib import Path
from typing import Any

from vectorai import __version__
from vectorai.cli.discovery import (
    AgentArgumentParser,
    build_command_catalog,
    json_error,
    parse_args,
)
from vectorai.inspect.diagnostics import inspect_scene
from vectorai.model.scene import Scene
from vectorai.preview.sheet import VALID_BACKGROUNDS, render_preview_png, render_review_sheet
from vectorai.recipe.runner import RecipeResult, run_recipe
from vectorai.recipe.schema import RECIPE_SCHEMA_VERSION, build_recipe_schema
from vectorai.svg.exporter import export_svg, write_svg
from vectorai.svg.importer import import_svg, import_svg_file
from vectorai.svg.optimizer import optimize_svg


def _read_json_source(source: str) -> tuple[Any, Path]:
    if source == "-":
        raw = sys.stdin.read().lstrip("\ufeff")
        return json.loads(raw), Path.cwd()
    path = Path(source).resolve()
    if not path.exists():
        raise FileNotFoundError(f"Input file not found: {path}")
    return json.loads(path.read_text(encoding="utf-8-sig")), path.parent


def _load_scene_or_recipe(source: str) -> RecipeResult:
    if source != "-" and Path(source).suffix.lower() == ".svg":
        scene = import_svg_file(source)
        return RecipeResult(scene=scene, warnings=[], ops_executed=0, recipe_hash=scene.content_hash())
    data, base_dir = _read_json_source(source)
    if not isinstance(data, dict):
        raise ValueError(f"Expected a JSON object for recipe or scene, got {type(data).__name__}")
    if "layers" in data and "ops" not in data:
        scene = Scene.from_dict(data)
        return RecipeResult(scene=scene, warnings=[], ops_executed=0, recipe_hash=scene.content_hash())
    return run_recipe(data, base_dir=base_dir)


def _emit(payload: dict[str, Any], *, as_json: bool, text: str) -> None:
    if as_json:
        print(json.dumps(payload, indent=2, ensure_ascii=True))
    else:
        print(text)


# ---------------------------------------------------------------------------
# Subcommand handlers
# ---------------------------------------------------------------------------


def _cmd_init(args: argparse.Namespace) -> int:
    out_path = Path(args.output)
    if out_path.exists() and not args.force:
        raise FileExistsError(f"Output file already exists: {out_path} (pass --force to overwrite)")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas: dict[str, Any] = {
        "width": args.width,
        "height": args.height,
        "view_box": [0, 0, args.width, args.height],
    }
    if args.background is not None:
        canvas["background"] = args.background
    if args.title is not None:
        canvas["title"] = args.title
    recipe: dict[str, Any] = {
        "schema_version": RECIPE_SCHEMA_VERSION,
        "canvas": canvas,
        "palette": {},
        "defs": [],
        "ops": [
            {"op": "layer", "id": "main", "name": "Main"},
        ],
    }
    out_path.write_text(json.dumps(recipe, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
    payload = {
        "ok": True,
        "schema_version": 1,
        "output": str(out_path),
        "canvas": canvas,
    }
    _emit(payload, as_json=args.json, text=f"Initialized recipe at {out_path}")
    return 0


def _cmd_validate(args: argparse.Namespace) -> int:
    result = _load_scene_or_recipe(args.source)
    diag = inspect_scene(result.scene)
    has_errors = diag["summary"]["errors"] > 0
    has_warnings = bool(result.warnings) or diag["summary"]["warnings"] > 0
    valid = not has_errors and (not args.strict or not has_warnings)

    payload = {
        "ok": valid,
        "schema_version": 1,
        "valid": valid,
        "ops_executed": result.ops_executed,
        "recipe_hash": result.recipe_hash,
        "content_hash": result.scene.content_hash(),
        "warnings": result.warnings,
        "diagnostics": diag,
    }
    status = "VALID" if valid else "INVALID"
    text = (
        f"{status}: {result.ops_executed} op(s), "
        f"{diag['scene']['visible_drawable_count']} visible drawable(s), "
        f"{len(result.warnings)} lint warning(s), "
        f"{diag['summary']['errors']} error(s), {diag['summary']['warnings']} diagnostic warning(s)."
    )
    _emit(payload, as_json=args.json, text=text)
    return 0 if valid else 1


def _cmd_render(args: argparse.Namespace) -> int:
    result = _load_scene_or_recipe(args.source)
    if args.optimize:
        raw_svg = export_svg(
            result.scene,
            precision=args.precision,
            pretty=not args.compact,
            include_hidden=args.include_hidden,
        )
        opt_svg = optimize_svg(raw_svg, compact=args.compact)
        svg_path = Path(args.output)
        svg_path.parent.mkdir(parents=True, exist_ok=True)
        svg_path.write_text(opt_svg, encoding="utf-8")
    else:
        svg_path = write_svg(
            result.scene,
            args.output,
            precision=args.precision,
            pretty=not args.compact,
            include_hidden=args.include_hidden,
        )
    scene_out_str: str | None = None
    if args.scene_out is not None:
        sp = Path(args.scene_out)
        sp.parent.mkdir(parents=True, exist_ok=True)
        sp.write_text(result.scene.to_json(indent=2) + "\n", encoding="utf-8")
        scene_out_str = str(sp)

    diag = inspect_scene(result.scene)
    payload = {
        "ok": True,
        "schema_version": 1,
        "output": str(svg_path),
        "scene_output": scene_out_str,
        "ops_executed": result.ops_executed,
        "recipe_hash": result.recipe_hash,
        "content_hash": result.scene.content_hash(),
        "warnings": result.warnings,
        "diagnostics_summary": diag["summary"],
        "bounds": diag["bounds"],
    }
    _emit(
        payload,
        as_json=args.json,
        text=f"Rendered {svg_path} ({diag['scene']['visible_drawable_count']} drawable(s), hash={result.scene.content_hash()[:12]})",
    )
    return 0


def _cmd_edit(args: argparse.Namespace) -> int:
    base_result = _load_scene_or_recipe(args.source)
    patch_raw, patch_dir = _read_json_source(args.patch)

    if isinstance(patch_raw, list):
        patch_recipe: dict[str, Any] = {
            "schema_version": RECIPE_SCHEMA_VERSION,
            "ops": patch_raw,
        }
    elif isinstance(patch_raw, dict):
        patch_recipe = patch_raw
    else:
        raise ValueError(
            f"Patch must be a recipe JSON object or list of ops, got {type(patch_raw).__name__}"
        )

    edited = run_recipe(patch_recipe, base_dir=patch_dir, initial_scene=base_result.scene)
    svg_out_str: str | None = None
    scene_out_str: str | None = None

    if args.output is not None:
        svg_path = write_svg(
            edited.scene,
            args.output,
            precision=args.precision,
            pretty=not args.compact,
            include_hidden=args.include_hidden,
        )
        svg_out_str = str(svg_path)
    if args.scene_out is not None:
        sp = Path(args.scene_out)
        sp.parent.mkdir(parents=True, exist_ok=True)
        sp.write_text(edited.scene.to_json(indent=2) + "\n", encoding="utf-8")
        scene_out_str = str(sp)
    if svg_out_str is None and scene_out_str is None:
        raise ValueError("Provide at least one output: -o/--output <svg> and/or --scene-out <json>")

    diag = inspect_scene(edited.scene)
    payload = {
        "ok": True,
        "schema_version": 1,
        "output": svg_out_str,
        "scene_output": scene_out_str,
        "ops_executed": edited.ops_executed,
        "content_hash": edited.scene.content_hash(),
        "warnings": base_result.warnings + edited.warnings,
        "diagnostics_summary": diag["summary"],
    }
    targets = ", ".join(p for p in (svg_out_str, scene_out_str) if p)
    _emit(
        payload,
        as_json=args.json,
        text=f"Applied {edited.ops_executed} edit op(s) -> {targets} (hash={edited.scene.content_hash()[:12]})",
    )
    return 0


def _cmd_inspect(args: argparse.Namespace) -> int:
    result = _load_scene_or_recipe(args.source)
    report = inspect_scene(result.scene, include_nodes=args.nodes)
    report["lint_warnings"] = result.warnings
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=True))
    else:
        sc = report["scene"]
        lines = [
            f"Scene {sc['width']}x{sc['height']} viewBox={sc['view_box']} hash={sc['content_hash'][:12]}",
            f"Layers: {sc['layer_count']} | Nodes: {sc['node_count']} | Visible drawables: {sc['visible_drawable_count']} | Defs: {sc['def_count']}",
            f"Coverage: {report['bounds']['coverage_ratio']:.2%} | Colors: {len(report['colors'])}",
            f"Issues: {report['summary']['errors']} error(s), {report['summary']['warnings']} warning(s)",
        ]
        for issue in report["issues"]:
            lines.append(f"  [{issue['severity']}] {issue['code']}: {issue['message']}")
        print("\n".join(lines))
    return 0 if report["ok"] else 1


def _cmd_schema(args: argparse.Namespace) -> int:
    data = build_recipe_schema(args.op_name)
    payload = {"ok": True, **data}
    if args.json:
        print(json.dumps(payload, indent=2, ensure_ascii=True))
    else:
        if args.op_name:
            spec = data["spec"]
            print(f"op: {args.op_name} ({spec['category']})")
            print(f"summary: {spec['summary']}")
            print(f"required: {', '.join(spec['required']) or 'none'}")
            print(f"optional: {', '.join(spec['optional']) or 'none'}")
            print(f"example: {json.dumps(spec['example'], ensure_ascii=True)}")
        else:
            print(f"VectorAI-Tools Recipe Schema v{data['schema_version']}")
            for name, spec in data["ops"].items():
                print(f"  {name:<16} [{spec['category']}] {spec['summary']}")
    return 0


def _cmd_commands(args: argparse.Namespace, parser: argparse.ArgumentParser) -> int:
    catalog = build_command_catalog(parser, args.path, recursive=args.recursive)
    if args.json:
        print(json.dumps(catalog, indent=2, ensure_ascii=True))
    else:
        cmd = catalog["command"]
        print(f"{cmd['usage']}")
        if cmd["summary"]:
            print(cmd["summary"])
        if cmd["commands"]:
            print("\nSubcommands:")
            for sub in cmd["commands"]:
                print(f"  {sub['name']:<14} {sub['summary']}")
    return 0


def _cmd_preview(args: argparse.Namespace) -> int:
    result = _load_scene_or_recipe(args.source)
    previous_scene = _load_scene_or_recipe(args.against).scene if args.against else None
    use_sheet = bool(args.sheet or previous_scene is not None)

    if use_sheet:
        info = render_review_sheet(
            result.scene,
            args.output,
            previous=previous_scene,
            width=args.width,
            height=args.height,
            scale=args.scale,
            grid_step=args.grid,
            show_bboxes=not args.no_bboxes,
            show_ids=not args.no_ids,
            show_rulers=not args.no_rulers,
        )
    else:
        info = render_preview_png(
            result.scene,
            args.output,
            width=args.width,
            height=args.height,
            scale=args.scale,
            background=args.bg,
            grid_step=args.grid,
            show_bboxes=args.bboxes,
            show_ids=args.ids,
            show_rulers=args.rulers,
        )

    payload = {
        "ok": True,
        "schema_version": 1,
        "mode": "review_sheet" if use_sheet else "single",
        "content_hash": result.scene.content_hash(),
        "warnings": result.warnings,
        **info,
    }
    _emit(
        payload,
        as_json=args.json,
        text=f"Preview saved to {info['output']} ({info['width']}x{info['height']}, backend={info['backend']})",
    )
    return 0


def _cmd_import(args: argparse.Namespace) -> int:
    if args.source == "-":
        scene = import_svg(sys.stdin.read())
    else:
        scene = import_svg_file(args.source)
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(scene.to_json(indent=2) + "\n", encoding="utf-8")
    diag = inspect_scene(scene)
    payload = {
        "ok": True,
        "schema_version": 1,
        "output": str(out),
        "content_hash": scene.content_hash(),
        "scene": diag["scene"],
        "diagnostics_summary": diag["summary"],
    }
    _emit(
        payload,
        as_json=args.json,
        text=f"Imported SVG -> {out} ({diag['scene']['visible_drawable_count']} drawable(s), {diag['scene']['layer_count']} layer(s))",
    )
    return 0


def _cmd_optimize(args: argparse.Namespace) -> int:
    if args.source == "-":
        raw_svg = sys.stdin.read()
    else:
        src_path = Path(args.source).resolve()
        if not src_path.exists():
            raise FileNotFoundError(f"SVG file not found: {src_path}")
        raw_svg = src_path.read_text(encoding="utf-8-sig")

    opt_svg = optimize_svg(
        raw_svg,
        strip_metadata=not args.keep_metadata,
        compact=not args.pretty,
    )
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(opt_svg, encoding="utf-8")

    before_bytes = len(raw_svg.encode("utf-8"))
    after_bytes = len(opt_svg.encode("utf-8"))
    saved_pct = round(((before_bytes - after_bytes) / before_bytes) * 100.0, 2) if before_bytes else 0.0
    payload = {
        "ok": True,
        "schema_version": 1,
        "output": str(out),
        "before_bytes": before_bytes,
        "after_bytes": after_bytes,
        "saved_percent": saved_pct,
    }
    _emit(
        payload,
        as_json=args.json,
        text=f"Optimized SVG -> {out} ({before_bytes}B -> {after_bytes}B, -{saved_pct}%)",
    )
    return 0


def _cmd_doctor(args: argparse.Namespace) -> int:
    preview_backends = {
        "resvg_py": importlib.util.find_spec("resvg_py") is not None,
        "cairosvg": importlib.util.find_spec("cairosvg") is not None,
        "rsvg_convert": shutil.which("rsvg-convert") is not None,
    }
    pillow_ok = importlib.util.find_spec("PIL") is not None
    shapely_ok = importlib.util.find_spec("shapely") is not None
    payload = {
        "ok": True,
        "schema_version": 1,
        "program": "vectorai",
        "version": __version__,
        "python": sys.version.split()[0],
        "core_dependencies": [],
        "optional_preview_backends": preview_backends,
        "optional_libraries": {
            "pillow": pillow_ok,
            "shapely": shapely_ok,
        },
        "preview_available": any(preview_backends.values()) and pillow_ok,
        "boolean_available": shapely_ok,
    }
    if args.json:
        print(json.dumps(payload, indent=2, ensure_ascii=True))
    else:
        avail = [k for k, v in preview_backends.items() if v]
        preview_msg = ", ".join(avail) if avail else "none (install vectorai-tools[preview])"
        bool_msg = "shapely" if shapely_ok else "none (install vectorai-tools[boolean])"
        print(f"vectorai {__version__} (Python {payload['python']})")
        print(f"Preview rasterizers: {preview_msg} | Pillow: {'yes' if pillow_ok else 'no'}")
        print(f"Boolean/offset backend: {bool_msg}")
    return 0


# ---------------------------------------------------------------------------
# Parser construction
# ---------------------------------------------------------------------------


def build_parser() -> AgentArgumentParser:
    parser = AgentArgumentParser(
        prog="vectorai",
        description="Deterministic CLI and vector scene engine for AI agents.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="subcommand", metavar="<command>")

    # init
    p_init = sub.add_parser("init", help="Create a starter vector recipe JSON file.")
    p_init.add_argument("output", help="Destination recipe JSON path.")
    p_init.add_argument("--width", type=float, default=512.0, help="Canvas width (default: 512).")
    p_init.add_argument("--height", type=float, default=512.0, help="Canvas height (default: 512).")
    p_init.add_argument("--background", default=None, help="Optional canvas background color.")
    p_init.add_argument("--title", default=None, help="Optional SVG title.")
    p_init.add_argument("--force", action="store_true", help="Overwrite existing file.")
    p_init.add_argument("--json", action="store_true", help="Emit machine-readable JSON output.")
    p_init.set_defaults(func=_cmd_init)

    # validate
    p_val = sub.add_parser("validate", help="Validate a recipe or scene JSON and report issues.")
    p_val.add_argument("source", help="Path to recipe/scene JSON or SVG, or '-' for stdin.")
    p_val.add_argument("--strict", action="store_true", help="Fail if any warnings are present.")
    p_val.add_argument("--json", action="store_true", help="Emit machine-readable JSON output.")
    p_val.set_defaults(func=_cmd_validate)

    # render
    p_ren = sub.add_parser("render", help="Execute a recipe or scene JSON and export standard SVG.")
    p_ren.add_argument("source", help="Path to recipe/scene JSON or SVG, or '-' for stdin.")
    p_ren.add_argument("-o", "--output", required=True, help="Output SVG file path.")
    p_ren.add_argument("--scene-out", default=None, help="Optional canonical scene JSON snapshot path.")
    p_ren.add_argument("--precision", type=int, default=3, help="Decimal precision for SVG numbers.")
    p_ren.add_argument("--compact", action="store_true", help="Emit compact non-indented SVG.")
    p_ren.add_argument("--optimize", action="store_true", help="Prune empty containers and strip editor metadata.")
    p_ren.add_argument("--include-hidden", action="store_true", help="Emit hidden nodes with display='none'.")
    p_ren.add_argument("--json", action="store_true", help="Emit machine-readable JSON output.")
    p_ren.set_defaults(func=_cmd_render)

    # optimize
    p_opt = sub.add_parser("optimize", help="Losslessly optimize and compact a standard SVG file.")
    p_opt.add_argument("source", help="Input SVG file path, or '-' for stdin.")
    p_opt.add_argument("-o", "--output", required=True, help="Output optimized SVG file path.")
    p_opt.add_argument("--pretty", action="store_true", help="Keep indented formatting instead of compacting.")
    p_opt.add_argument("--keep-metadata", action="store_true", help="Preserve data-name and data-layer attributes.")
    p_opt.add_argument("--json", action="store_true", help="Emit machine-readable JSON output.")
    p_opt.set_defaults(func=_cmd_optimize)

    # preview
    p_prev = sub.add_parser("preview", help="Render a PNG preview or multi-panel visual review sheet.")
    p_prev.add_argument("source", help="Path to recipe/scene JSON or SVG, or '-' for stdin.")
    p_prev.add_argument("-o", "--output", required=True, help="Output PNG file path.")
    p_prev.add_argument("--scale", type=float, default=1.0, help="Raster zoom scale (default: 1.0).")
    p_prev.add_argument("--width", type=int, default=None, help="Explicit output width in pixels.")
    p_prev.add_argument("--height", type=int, default=None, help="Explicit output height in pixels.")
    p_prev.add_argument(
        "--bg",
        choices=sorted(VALID_BACKGROUNDS),
        default="checker",
        help="Single-preview backdrop (default: checker).",
    )
    p_prev.add_argument("--grid", type=float, default=None, help="Overlay coordinate grid spacing.")
    p_prev.add_argument("--bboxes", action="store_true", help="Overlay node bounding boxes (single mode).")
    p_prev.add_argument("--ids", action="store_true", help="Overlay node ID labels (single mode).")
    p_prev.add_argument("--rulers", action="store_true", help="Overlay coordinate ruler ticks (single mode).")
    p_prev.add_argument("--sheet", action="store_true", help="Render 3-panel Light/Dark/Annotated review sheet.")
    p_prev.add_argument("--against", default=None, help="Previous recipe/scene/SVG for Before/After comparison sheet.")
    p_prev.add_argument("--no-bboxes", action="store_true", help="Disable bounding boxes on review sheet.")
    p_prev.add_argument("--no-ids", action="store_true", help="Disable node IDs on review sheet.")
    p_prev.add_argument("--no-rulers", action="store_true", help="Disable grid/rulers on review sheet.")
    p_prev.add_argument("--json", action="store_true", help="Emit machine-readable JSON output.")
    p_prev.set_defaults(func=_cmd_preview)

    # import
    p_imp = sub.add_parser("import", help="Import a standard SVG file into an editable scene JSON.")
    p_imp.add_argument("source", help="Input SVG file path, or '-' for stdin.")
    p_imp.add_argument("-o", "--output", required=True, help="Output scene JSON path.")
    p_imp.add_argument("--json", action="store_true", help="Emit machine-readable JSON output.")
    p_imp.set_defaults(func=_cmd_import)

    # edit
    p_edit = sub.add_parser("edit", help="Apply incremental edit ops to an existing scene or recipe.")
    p_edit.add_argument("source", help="Base scene JSON, recipe JSON, or SVG path.")
    p_edit.add_argument("--patch", required=True, help="Patch recipe JSON (or ops array) path, or '-' for stdin.")
    p_edit.add_argument("-o", "--output", default=None, help="Optional output SVG file path.")
    p_edit.add_argument("--scene-out", default=None, help="Optional updated scene JSON path.")
    p_edit.add_argument("--precision", type=int, default=3, help="Decimal precision for SVG numbers.")
    p_edit.add_argument("--compact", action="store_true", help="Emit compact non-indented SVG.")
    p_edit.add_argument("--include-hidden", action="store_true", help="Emit hidden nodes with display='none'.")
    p_edit.add_argument("--json", action="store_true", help="Emit machine-readable JSON output.")
    p_edit.set_defaults(func=_cmd_edit)

    # inspect
    p_ins = sub.add_parser("inspect", help="Inspect geometry bounds, styles, and diagnostics of a scene.")
    p_ins.add_argument("source", help="Path to recipe/scene JSON or SVG, or '-' for stdin.")
    p_ins.add_argument("--nodes", action="store_true", help="Include per-node bounding boxes in output.")
    p_ins.add_argument("--json", action="store_true", help="Emit machine-readable JSON output.")
    p_ins.set_defaults(func=_cmd_inspect)

    # schema
    p_sch = sub.add_parser("schema", help="Show the recipe schema and available operations.")
    p_sch.add_argument("op_name", nargs="?", default=None, help="Optional specific operation name.")
    p_sch.add_argument("--json", action="store_true", help="Emit machine-readable JSON output.")
    p_sch.set_defaults(func=_cmd_schema)

    # commands
    p_cmd = sub.add_parser("commands", help="Discover CLI commands and flags from the live parser.")
    p_cmd.add_argument("path", nargs="*", help="Optional subcommand path to inspect.")
    p_cmd.add_argument("--recursive", action="store_true", help="Include nested subcommand trees.")
    p_cmd.add_argument("--json", action="store_true", help="Emit machine-readable JSON output.")
    p_cmd.set_defaults(func=lambda a: _cmd_commands(a, parser))

    # doctor
    p_doc = sub.add_parser("doctor", help="Check runtime environment and optional preview backends.")
    p_doc.add_argument("--json", action="store_true", help="Emit machine-readable JSON output.")
    p_doc.set_defaults(func=_cmd_doctor)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parse_args(parser, argv)
    func = getattr(args, "func", None)
    if func is None:
        parser.print_help()
        return 0
    try:
        return int(func(args))
    except Exception as exc:
        command = " ".join(p for p in ("vectorai", getattr(args, "subcommand", None)) if p)
        if getattr(args, "json", False):
            print(
                json.dumps(
                    json_error(
                        error_code="execution_error",
                        command=command,
                        message=str(exc),
                        exit_code=1,
                        error_type=type(exc).__name__,
                    ),
                    ensure_ascii=True,
                ),
                file=sys.stderr,
            )
        else:
            print(f"error: {exc}", file=sys.stderr)
        return 1
