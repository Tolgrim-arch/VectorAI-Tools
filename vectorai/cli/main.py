"""CLI entry point for VectorAI-Tools."""

from __future__ import annotations

import argparse
import importlib.util
import json
import platform
import shutil
import sys
from pathlib import Path
from typing import Any

from vectorai import __version__
from vectorai.benchmark import (
    evaluate_svg_automated,
    generate_benchmark_report,
    get_benchmark_task,
    init_benchmark_study,
    list_benchmark_tasks,
    record_automated_evaluation,
    record_visual_rubric_score,
    render_ab_comparison_sheet,
)
from vectorai.cli.batch import execute_batch_manifest
from vectorai.cli.discovery import (
    _COMPACT_OUTPUT,
    AgentArgumentParser,
    build_command_catalog,
    build_python_api_catalog,
    classify_exception,
    format_json,
    inspect_python_api_symbol,
    json_error,
    parse_args,
)
from vectorai.cli.examples import get_example, list_examples
from vectorai.color import (
    HARMONY_OFFSETS,
    analyze_palette_contrast,
    describe_color,
    format_hex,
    gamut_map_oklch,
    generate_harmony,
    generate_lighting_ramp,
    generate_palette,
    perceptual_variations,
    plan_tonal_planes,
)
from vectorai.export import (
    EXPORT_PROFILES,
    export_illustration,
    export_variants,
    list_export_profiles,
)
from vectorai.inspect.composition import critique_scene
from vectorai.inspect.diagnostics import inspect_scene
from vectorai.model.scene import Scene
from vectorai.preview.evaluation import render_evaluation_sheet
from vectorai.preview.sheet import VALID_BACKGROUNDS, render_review_sheet
from vectorai.preview.views import (
    VALID_VIEW_MODES,
    render_contact_sheet,
    render_diff_comparison_sheet,
    render_view_png,
)
from vectorai.project.store import Project, diff_scenes
from vectorai.recipe.runner import RecipeResult, run_recipe
from vectorai.recipe.schema import RECIPE_SCHEMA_VERSION, build_recipe_schema
from vectorai.skills import discover_skills, get_skill, get_skill_section, search_skills
from vectorai.svg.exporter import export_svg, write_svg
from vectorai.svg.importer import (
    import_svg_file,
    import_svg_file_with_report,
    import_svg_with_report,
)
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
        raise ValueError(f"Expected a JSON object for recipe, scene, or project, got {type(data).__name__}")
    if "project_schema_version" in data and "scene" in data:
        proj = Project.from_dict(data)
        return RecipeResult(scene=proj.scene, warnings=[], ops_executed=0, recipe_hash=proj.scene.content_hash())
    if "layers" in data and "ops" not in data:
        scene = Scene.from_dict(data)
        return RecipeResult(scene=scene, warnings=[], ops_executed=0, recipe_hash=scene.content_hash())
    return run_recipe(data, base_dir=base_dir)


def _emit(payload: dict[str, Any], *, as_json: bool, text: str) -> None:
    if as_json:
        print(format_json(payload))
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
        print(format_json(report))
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
        print(format_json(payload))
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
    catalog = build_command_catalog(
        parser,
        args.path,
        recursive=args.recursive,
        compact=bool(getattr(args, "compact", False)),
    )
    if args.json:
        print(format_json(catalog))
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


def _cmd_api(args: argparse.Namespace) -> int:
    if args.symbol:
        payload = inspect_python_api_symbol(args.symbol)
        if args.json:
            print(format_json(payload))
        else:
            sig = payload.get("signature", "")
            print(f"{payload['symbol']}{sig}")
            print(f"Import: {payload['import']}")
            if payload.get("summary"):
                print(payload["summary"])
            if payload.get("example"):
                print(f"\nExample:\n{payload['example']}")
        return 0

    payload = build_python_api_catalog(
        category=args.category,
        compact=bool(getattr(args, "compact", False)),
    )
    if args.json:
        print(format_json(payload))
    else:
        print(f"VectorAI-Tools Python API ({payload['import_hint']})")
        for cat, items in payload["categories"].items():
            print(f"\n[{cat}]")
            for item in items:
                print(f"  {item['symbol']:<36} {item['summary']}")
    return 0


def _parse_region(raw: str | None) -> tuple[float, float, float, float] | None:
    if raw is None:
        return None
    parts = [float(p.strip()) for p in raw.split(",")]
    if len(parts) != 4:
        raise ValueError(f"--region expects 'x,y,w,h' (4 numbers), got {raw!r}")
    return (parts[0], parts[1], parts[2], parts[3])


def _cmd_preview(args: argparse.Namespace) -> int:
    result = _load_scene_or_recipe(args.source)
    previous_scene = _load_scene_or_recipe(args.against).scene if args.against else None
    use_eval = bool(args.eval)
    use_diff_map = bool(args.diff_map)
    use_sheet = bool(args.sheet or previous_scene is not None)
    region = _parse_region(args.region)

    if use_diff_map:
        if previous_scene is None:
            raise ValueError("--diff-map requires --against <previous_scene_or_recipe>")
        info = render_diff_comparison_sheet(
            result.scene,
            previous_scene,
            args.output,
            width=args.width,
            height=args.height,
            scale=args.scale,
        )
        mode = "diff_map"
    elif use_eval:
        info = render_evaluation_sheet(
            result.scene,
            args.output,
            panel_width=args.width or 256,
        )
        mode = "evaluation"
    elif use_sheet:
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
        mode = "review_sheet"
    else:
        info = render_view_png(
            result.scene,
            args.output,
            view=args.view,
            target_id=args.target,
            region=region,
            auto_crop=not args.no_auto_crop,
            crop_pad=args.crop_pad,
            width=args.width,
            height=args.height,
            scale=args.scale,
            background=args.bg,
            grid_step=args.grid,
            show_bboxes=args.bboxes,
            show_ids=args.ids,
            show_rulers=args.rulers,
        )
        mode = "single"

    payload = {
        "ok": True,
        "schema_version": 1,
        "mode": mode,
        "content_hash": result.scene.content_hash(),
        "warnings": result.warnings,
        **info,
    }
    _emit(
        payload,
        as_json=args.json,
        text=f"Preview saved to {info['output']} ({info['width']}x{info['height']}, mode={mode}, backend={info['backend']})",
    )
    return 0


def _cmd_contact_sheet(args: argparse.Namespace) -> int:
    items = []
    for src in args.sources:
        res = _load_scene_or_recipe(src)
        label = Path(src).stem
        items.append((label, res.scene))
    info = render_contact_sheet(
        items,
        args.output,
        columns=args.columns,
        tile_width=args.tile_width,
        background=args.bg,
    )
    payload = {"ok": True, "schema_version": 1, **info}
    _emit(
        payload,
        as_json=args.json,
        text=f"Contact sheet saved to {info['output']} ({info['count']} variant(s), {info['width']}x{info['height']})",
    )
    return 0


def _cmd_import(args: argparse.Namespace) -> int:
    if args.source == "-":
        scene, report = import_svg_with_report(sys.stdin.read())
    else:
        scene, report = import_svg_file_with_report(args.source)
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    if args.as_project:
        proj = Project.from_scene(scene, name=args.name or out.stem, label="Imported from SVG")
        proj.save(out)
    else:
        out.write_text(scene.to_json(indent=2) + "\n", encoding="utf-8")
    diag = inspect_scene(scene)
    payload = {
        "ok": True,
        "schema_version": 1,
        "output": str(out),
        "format": "project" if args.as_project else "scene",
        "content_hash": scene.content_hash(),
        "scene": diag["scene"],
        "diagnostics_summary": diag["summary"],
        "import_report": report,
    }
    _emit(
        payload,
        as_json=args.json,
        text=(
            f"Imported SVG -> {out} ({diag['scene']['visible_drawable_count']} drawable(s), "
            f"lossless={report['lossless']}, unsupported={report['unsupported_count']})"
        ),
    )
    return 0


def _cmd_query(args: argparse.Namespace) -> int:
    result = _load_scene_or_recipe(args.source)
    matches = result.scene.select(
        node_id=args.id,
        name=args.name,
        group=args.group,
        tag=args.tag,
        kind=args.kind,
        layer=args.layer,
    )
    payload = {
        "ok": True,
        "schema_version": 1,
        "count": len(matches),
        "nodes": matches,
    }
    if args.json:
        print(format_json(payload))
    else:
        print(f"Matched {len(matches)} node(s):")
        for m in matches:
            tag_str = f" tags={m['tags']}" if m["tags"] else ""
            name_str = f" ({m['name']})" if m["name"] else ""
            print(f"  {m['id']}{name_str} [{m['kind']}] parent={m['parent_id']}{tag_str}")
    return 0


def _cmd_diff(args: argparse.Namespace) -> int:
    scene_a = _load_scene_or_recipe(args.source_a).scene
    scene_b = _load_scene_or_recipe(args.source_b).scene
    report = diff_scenes(scene_a, scene_b)
    payload = {"ok": True, **report}
    _emit(
        payload,
        as_json=args.json,
        text=(
            f"Diff: +{report['summary']['added']} -{report['summary']['removed']} "
            f"~{report['summary']['modified']} (identical={report['identical']})"
        ),
    )
    return 0


def _cmd_project_init(args: argparse.Namespace) -> int:
    out = Path(args.project)
    if out.exists() and not args.force:
        raise FileExistsError(f"Project file already exists: {out} (pass --force to overwrite)")
    proj = Project.create(
        name=args.name or out.stem,
        width=args.width,
        height=args.height,
        background=args.background,
    )
    proj.save(out)
    payload = {
        "ok": True,
        "schema_version": 1,
        "project": str(out),
        "name": proj.name,
        "rev": proj.current_rev,
        "scene_hash": proj.scene.content_hash(),
    }
    _emit(payload, as_json=args.json, text=f"Initialized project {proj.name!r} at {out} (rev 0)")
    return 0


def _cmd_project_apply(args: argparse.Namespace) -> int:
    proj = Project.load(args.project)
    patch_raw, patch_dir = _read_json_source(args.patch)
    result = proj.apply_transaction(
        patch_raw,
        label=args.label,
        scope=args.scope,
        solve=not args.no_solve,
        base_dir=patch_dir,
    )
    proj.save(args.project)
    payload = {"ok": True, "schema_version": 1, "project": str(args.project), **result}
    _emit(
        payload,
        as_json=args.json,
        text=f"Committed rev {result['rev']} ({result['label']}): +{result['diff']['summary']['added']} -{result['diff']['summary']['removed']} ~{result['diff']['summary']['modified']}",
    )
    return 0


def _cmd_project_undo(args: argparse.Namespace) -> int:
    proj = Project.load(args.project)
    info = proj.undo(steps=args.steps)
    proj.save(args.project)
    payload = {"ok": True, "schema_version": 1, "project": str(args.project), **info}
    _emit(payload, as_json=args.json, text=f"Undid to rev {info['rev']} ({info['label']})")
    return 0


def _cmd_project_redo(args: argparse.Namespace) -> int:
    proj = Project.load(args.project)
    info = proj.redo(steps=args.steps)
    proj.save(args.project)
    payload = {"ok": True, "schema_version": 1, "project": str(args.project), **info}
    _emit(payload, as_json=args.json, text=f"Redid to rev {info['rev']} ({info['label']})")
    return 0


def _cmd_project_history(args: argparse.Namespace) -> int:
    proj = Project.load(args.project)
    entries = proj.history_summary()
    payload = {
        "ok": True,
        "schema_version": 1,
        "project": str(args.project),
        "name": proj.name,
        "current_rev": proj.current_rev,
        "history": entries,
    }
    if args.json:
        print(format_json(payload))
    else:
        for e in entries:
            marker = "*" if e["active"] else " "
            print(f"{marker} rev {e['rev']}: {e['label']} ({e['scene_hash'][:10]}) ops={e['op_count']}")
    return 0


def _cmd_project_diff(args: argparse.Namespace) -> int:
    proj = Project.load(args.project)
    report = proj.diff(from_rev=args.from_rev, to_rev=args.to_rev)
    payload = {"ok": True, "project": str(args.project), **report}
    _emit(
        payload,
        as_json=args.json,
        text=(
            f"Diff rev {report['from_rev']} -> rev {report['to_rev']}: "
            f"+{report['summary']['added']} -{report['summary']['removed']} ~{report['summary']['modified']}"
        ),
    )
    return 0


def _cmd_project_export(args: argparse.Namespace) -> int:
    proj = Project.load(args.project)
    raw_svg = export_svg(
        proj.scene,
        precision=args.precision,
        pretty=not args.compact,
        include_hidden=args.include_hidden,
    )
    if args.optimize:
        raw_svg = optimize_svg(raw_svg, compact=args.compact)
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(raw_svg, encoding="utf-8")
    payload = {
        "ok": True,
        "schema_version": 1,
        "project": str(args.project),
        "rev": proj.current_rev,
        "output": str(out),
        "scene_hash": proj.scene.content_hash(),
    }
    _emit(payload, as_json=args.json, text=f"Exported rev {proj.current_rev} -> {out}")
    return 0


def _cmd_critique(args: argparse.Namespace) -> int:
    result = _load_scene_or_recipe(args.source)
    sizes = tuple(int(s.strip()) for s in args.sizes.split(",") if s.strip())
    report = critique_scene(
        result.scene,
        safe_margin_ratio=args.safe_margin,
        tangent_tolerance=args.tangent_tol,
        target_sizes=sizes or (16, 32, 64, 128),
    )
    payload = {"ok": True, **report}
    _emit(
        payload,
        as_json=args.json,
        text=(
            f"Critique: primary={report['hierarchy']['primary_focal']}, "
            f"balance={report['balance']['style']}, neg_space={report['space']['negative_space_ratio']:.0%}, "
            f"objective_defects={len(report['objective_defects'])}, "
            f"stylistic_observations={len(report['stylistic_observations'])}"
        ),
    )
    return 0


def _cmd_self_review(args: argparse.Namespace) -> int:
    from vectorai.inspect.self_review import self_review

    result = _load_scene_or_recipe(args.source)
    exc = [e.strip() for e in (args.exceptions or "").split(",") if e.strip()]
    report = self_review(result.scene, intentional_exceptions=exc)
    _emit(
        {"schema_version": 1, **report},
        as_json=args.json,
        text=(
            f"Self-review: objective_errors={len(report['objective_errors'])}, "
            f"heuristic_warnings={len(report['heuristic_warnings'])}, weakest_area={report['weakest_area']}. "
            "No score is computed; render and look before delivering."
        ),
    )
    return 0


def _cmd_portability(args: argparse.Namespace) -> int:
    from vectorai.export.compat import audit_bundle_portability

    report = audit_bundle_portability(args.path, allow_urls=tuple(args.allow_url or ()), git_tracked_only=args.git_tracked)
    _emit(
        {"schema_version": 1, **report},
        as_json=args.json,
        text=f"Portability: ok={report['ok']}, files={report['files_scanned']}, errors={len(report['errors'])}, warnings={len(report['warnings'])}",
    )
    return 0 if report["ok"] else 6


def _cmd_color(args: argparse.Namespace) -> int:
    action = args.color_cmd
    if action == "describe":
        payload = {"ok": True, "schema_version": 1, "color": describe_color(args.hex)}
        _emit(payload, as_json=args.json, text=json.dumps(payload["color"]))
    elif action == "harmony":
        colors = generate_harmony(args.hex, scheme=args.scheme, steps=args.steps)
        payload = {"ok": True, "schema_version": 1, "base": args.hex, "scheme": args.scheme, "colors": colors}
        _emit(payload, as_json=args.json, text=", ".join(colors))
    elif action == "palette":
        pal = generate_palette(args.hex, mode=args.mode, scheme=args.scheme, dark_mode=args.dark)
        payload = {"ok": True, "schema_version": 1, **pal}
        _emit(payload, as_json=args.json, text=json.dumps(pal["roles"]))
    elif action == "ramp":
        ramp = generate_lighting_ramp(
            args.hex,
            steps=args.steps,
            contrast=args.contrast,
            warm_light=not args.neutral_temp,
            cool_shadow=not args.neutral_temp,
        )
        payload = {"ok": True, "schema_version": 1, "base": args.hex, "ramp": ramp}
        _emit(payload, as_json=args.json, text=" -> ".join(ramp))
    elif action == "planes":
        planes = plan_tonal_planes(args.hex, planes=args.planes, dark_background=args.dark)
        payload = {"ok": True, "schema_version": 1, "planes": planes}
        _emit(payload, as_json=args.json, text=", ".join(f"{p['plane']}={p['hex']}" for p in planes))
    elif action == "variations":
        vars_out = perceptual_variations(
            args.hex,
            count=args.count,
            spread_l=args.spread_l,
            spread_c=args.spread_c,
            spread_h=args.spread_h,
            seed=args.seed,
        )
        payload = {"ok": True, "schema_version": 1, "base": args.hex, "variations": vars_out}
        _emit(payload, as_json=args.json, text=", ".join(vars_out))
    elif action == "contrast":
        report = analyze_palette_contrast(args.colors)
        payload = {"ok": True, "schema_version": 1, **report}
        _emit(payload, as_json=args.json, text=f"Analyzed {report['color_count']} colors (value_spread={report['value_spread']})")
    elif action == "gamut":
        rgb, mapped, clipped = gamut_map_oklch(args.L, args.C, args.h)
        hx = format_hex(rgb)
        payload = {
            "ok": True,
            "schema_version": 1,
            "input_oklch": {"L": args.L, "C": args.C, "h": args.h},
            "mapped_oklch": {"L": round(mapped[0], 4), "C": round(mapped[1], 4), "h": round(mapped[2], 2)},
            "was_out_of_gamut": clipped,
            "hex": hx,
        }
        _emit(payload, as_json=args.json, text=f"{hx} (out_of_gamut={clipped})")
    else:
        raise ValueError(f"Unknown color subcommand: {action!r}")
    return 0


def _cmd_skills(args: argparse.Namespace) -> int:
    action = args.skills_cmd
    if action == "list":
        docs = discover_skills()
        if args.category:
            docs = [d for d in docs if d.category.lower() == args.category.lower()]
        items = [d.metadata_dict() for d in docs]
        payload = {"ok": True, "schema_version": 1, "count": len(items), "skills": items}
        if args.json:
            print(format_json(payload))
        else:
            for item in items:
                print(f"  {item['name']:<30} [{item['category']:<12}] {item['summary']}")
    elif action in ("search", "recommend"):
        query = " ".join(args.query)
        matches = search_skills(query, category=getattr(args, "category", None), limit=args.limit)
        payload = {"ok": True, "schema_version": 1, "query": query, "count": len(matches), "skills": matches}
        if args.json:
            print(format_json(payload))
        else:
            for item in matches:
                print(f"  {item['name']:<30} (score={item['score']}) {item['summary']}")
    elif action in ("show", "read"):
        doc = get_skill(args.name)
        if args.section:
            heading, content = get_skill_section(doc, args.section)
            payload = {
                "ok": True,
                "schema_version": 1,
                "skill": doc.metadata_dict(),
                "section": heading,
                "content": content,
            }
            _emit(payload, as_json=args.json, text=f"# {doc.title}\n\n## {heading}\n{content}")
        else:
            payload = {
                "ok": True,
                "schema_version": 1,
                "skill": doc.metadata_dict(),
                "content": doc.body,
            }
            _emit(payload, as_json=args.json, text=doc.body)
    else:
        raise ValueError(f"Unknown skills subcommand: {action!r}")
    return 0


def _cmd_create(args: argparse.Namespace) -> int:
    out_path = Path(args.output)
    if out_path.exists() and not args.force:
        raise FileExistsError(f"Output file already exists: {out_path} (pass --force to overwrite)")
    out_path.parent.mkdir(parents=True, exist_ok=True)

    fmt = args.format
    if args.from_example:
        ex = get_example(args.from_example)
        content = ex["content"]
        if fmt == "recipe":
            out_path.write_text(json.dumps(content, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
        elif fmt == "scene":
            res = run_recipe(content)
            out_path.write_text(json.dumps(res.scene.to_dict(), indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
        elif fmt == "project":
            res = run_recipe(content)
            proj = Project.create(
                name=args.title or args.from_example,
                width=res.scene.width,
                height=res.scene.height,
                background=res.scene.background,
            )
            proj.scene = res.scene
            proj.save(out_path)
        else:
            raise ValueError(f"Unsupported format: {fmt!r}")
    else:
        if fmt == "recipe":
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
                "ops": [{"op": "layer", "id": "main", "name": "Main"}],
            }
            out_path.write_text(json.dumps(recipe, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
        elif fmt == "scene":
            scene = Scene(
                width=args.width,
                height=args.height,
                view_box=(0.0, 0.0, args.width, args.height),
                background=args.background,
                title=args.title,
            )
            scene.ensure_layer("main", name="Main")
            out_path.write_text(json.dumps(scene.to_dict(), indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
        elif fmt == "project":
            proj = Project.create(
                name=args.title or out_path.stem,
                width=args.width,
                height=args.height,
                background=args.background,
            )
            proj.save(out_path)
        else:
            raise ValueError(f"Unsupported format: {fmt!r}")

    payload = {
        "ok": True,
        "schema_version": 1,
        "output": str(out_path.resolve()),
        "format": fmt,
        "from_example": args.from_example,
        "warnings": [],
        "errors": [],
    }
    _emit(payload, as_json=args.json, text=f"Created {fmt} -> {out_path}")
    return 0


def _cmd_examples(args: argparse.Namespace) -> int:
    if not args.name:
        items = list_examples()
        payload = {
            "ok": True,
            "schema_version": 1,
            "count": len(items),
            "examples": items,
            "warnings": [],
            "errors": [],
        }
        if args.json:
            print(format_json(payload))
        else:
            for item in items:
                print(f"  {item['name']:<26} [{item['category']:<10}] {item['description']}")
        return 0

    entry = get_example(args.name)
    copied_to: str | None = None
    if args.copy:
        dest = Path(args.copy)
        if dest.exists() and not args.force:
            raise FileExistsError(f"Destination already exists: {dest} (pass --force to overwrite)")
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(json.dumps(entry["content"], indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
        copied_to = str(dest.resolve())

    if args.raw and not args.json:
        print(format_json(entry["content"]))
        return 0

    payload = {
        "ok": True,
        "schema_version": 1,
        **entry,
        "warnings": [],
        "errors": [],
    }
    if copied_to is not None:
        payload["output"] = copied_to
    _emit(
        payload,
        as_json=args.json,
        text=(
            f"Copied example {args.name!r} -> {copied_to}"
            if copied_to
            else f"{entry['name']}: {entry['description']}\nCommand: {entry['recommended_cmd']}"
        ),
    )
    return 0


def _parse_color_variants(items: list[str] | None) -> dict[str, dict[str, str]] | None:
    if not items:
        return None
    variants: dict[str, dict[str, str]] = {}
    for raw in items:
        if ":" not in raw:
            raise ValueError(f"Invalid --color-variant {raw!r}; expected 'name:key=val,key2=val2'")
        vname, pairs_str = raw.split(":", 1)
        overrides: dict[str, str] = {}
        for pair in pairs_str.split(","):
            pair = pair.strip()
            if not pair:
                continue
            if "=" not in pair:
                raise ValueError(f"Invalid color override {pair!r} in variant {vname!r}; expected 'key=value'")
            k, v = pair.split("=", 1)
            overrides[k.strip()] = v.strip()
        variants[vname.strip()] = overrides
    return variants


def _cmd_export(args: argparse.Namespace) -> int:
    if args.list_profiles:
        profs = list_export_profiles()
        payload = {"ok": True, "schema_version": 1, "count": len(profs), "profiles": profs, "warnings": [], "errors": []}
        if args.json:
            print(format_json(payload))
        else:
            for p in profs:
                print(f"  {p['name']:<10} [{p['default_format']:<4}] {p['description']}")
        return 0

    if not args.source or not args.output:
        raise ValueError("export requires both 'source' and '-o/--output' (unless --list-profiles is passed)")

    result = _load_scene_or_recipe(args.source)
    sizes = [int(s.strip()) for s in args.sizes.split(",") if s.strip()] if args.sizes else None
    targets = [t.strip() for t in args.target.split(",") if t.strip()] if args.target else None
    color_variants = _parse_color_variants(args.color_variant)

    # Multi-variant / multi-target batch export into a directory
    if sizes or color_variants or (targets and len(targets) > 1):
        fmt = args.format if args.format != "auto" else "png"
        report = export_variants(
            result.scene,
            args.output,
            base_name=args.base_name or Path(args.source).stem.replace(".recipe", "").replace(".scene", ""),
            fmt=fmt,
            profile=args.profile,
            sizes=sizes,
            color_variants=color_variants,
            targets=targets,
            background=args.bg,
            optimize=True if args.optimize else (False if args.no_optimize else None),
            text_to_paths=True if args.text_to_paths else None,
        )
        _emit(report, as_json=args.json, text=f"Exported {report['count']} variant(s) -> {report['output_dir']}")
        return 0 if report["ok"] else 1

    anim_spec: dict[str, Any] | None = None
    if args.animation:
        anim_data, _ = _read_json_source(args.animation)
        if not isinstance(anim_data, dict):
            raise ValueError("Animation spec must be a JSON object")
        anim_spec = anim_data

    single_target = targets[0] if targets else None
    opt_flag: bool | None = True if args.optimize else (False if args.no_optimize else None)
    report = export_illustration(
        result.scene,
        args.output,
        fmt=args.format,
        profile=args.profile,
        optimize=opt_flag,
        text_to_paths=True if args.text_to_paths else None,
        precision=args.precision,
        include_hidden=args.include_hidden,
        compact_svg=True if getattr(args, "compact", False) else None,
        target_id=single_target,
        auto_crop=not args.no_auto_crop,
        crop_pad=args.crop_pad,
        width=args.width,
        height=args.height,
        scale=args.scale,
        view=args.view,
        background=args.bg,
        animation_spec=anim_spec,
        anim_mode=args.anim_mode,
        fps=args.fps,
        frame_count=args.frames,
        columns=args.columns,
        padding=args.padding,
        verify_optimization=args.verify_optimization,
        probe_external=args.probe_external,
    )
    report["warnings"] = list(dict.fromkeys([*result.warnings, *report.get("warnings", [])]))
    _emit(report, as_json=args.json, text=f"Exported {report['format']} -> {report['output']}")
    return 0 if report["ok"] else 1


def _cmd_batch(args: argparse.Namespace) -> int:
    manifest, _ = _read_json_source(args.manifest)
    if not isinstance(manifest, dict):
        raise ValueError("Batch manifest must be a JSON object")
    report = execute_batch_manifest(
        manifest,
        dispatch=main,
        stop_on_error=not args.continue_on_error,
    )
    _emit(
        report,
        as_json=args.json,
        text=(
            f"Batch completed: {report['succeeded']}/{report['total_steps']} succeeded, "
            f"{report['failed']} failed"
        ),
    )
    return 0 if report["ok"] else 1


def _cmd_benchmark(args: argparse.Namespace) -> int:
    action = args.bench_cmd
    if action == "list":
        tasks = list_benchmark_tasks(tier=args.tier, category=args.category)
        payload = {"ok": True, "schema_version": 1, "count": len(tasks), "tasks": tasks, "warnings": [], "errors": []}
        if args.json:
            print(format_json(payload))
        else:
            for t in tasks:
                print(f"  {t['id']:<24} [T{t['tier']}] {t['category']:<20} {t['title']}")
        return 0

    if action == "init-run":
        task_ids = [s.strip() for s in args.tasks.split(",") if s.strip()] if args.tasks else None
        res = init_benchmark_study(args.run_dir, model=args.model, task_ids=task_ids, seed=args.seed)
        _emit(res, as_json=args.json, text=f"Initialized benchmark study ({res['task_count']} tasks) -> {res['run_dir']}")
        return 0

    if action == "evaluate":
        if args.run_dir:
            rec = record_automated_evaluation(
                args.run_dir,
                args.svg,
                task_id=args.task,
                condition=args.condition,
                model=args.model,
                tokens_in=args.tokens_in,
                tokens_out=args.tokens_out,
                iterations=args.iterations,
                elapsed_ms=args.elapsed_ms,
                notes=args.notes,
            )
        else:
            rec = evaluate_svg_automated(
                args.svg,
                get_benchmark_task(args.task),
                condition=args.condition,
                model=args.model,
                tokens_in=args.tokens_in,
                tokens_out=args.tokens_out,
                iterations=args.iterations,
                elapsed_ms=args.elapsed_ms,
            )
        payload = {"ok": True, "schema_version": 1, "evaluation": rec, "warnings": [], "errors": []}
        _emit(
            payload,
            as_json=args.json,
            text=(
                f"Evaluated {rec['task_id']} [{rec['condition']}] -> {rec['status']} "
                f"(edit={rec['automated_metrics']['editability_score']}, "
                f"compat={rec['automated_metrics']['compatibility_score']}, "
                f"geom={rec['automated_metrics']['geometric_precision_score']})"
            ),
        )
        return 0

    if action == "score":
        scores_data, _ = _read_json_source(args.rubric)
        if not isinstance(scores_data, dict):
            raise ValueError("Rubric file must be a JSON object mapping criterion keys to scores (1..5)")
        rec = record_visual_rubric_score(
            args.run_dir,
            task_id=args.task,
            condition=args.condition,
            scores=scores_data,
            evaluator=args.evaluator,
            blind_label=args.blind_label,
            notes=args.notes,
        )
        payload = {"ok": True, "schema_version": 1, "rubric_record": rec, "warnings": [], "errors": []}
        _emit(payload, as_json=args.json, text=f"Recorded visual score for {rec['task_id']} [{rec['condition']}]: mean={rec['mean_score']}/5")
        return 0

    if action == "sheet":
        swap = False
        blind_key_file = Path(args.run_dir) / "blind_key.json"
        if args.blind and blind_key_file.exists():
            bkey = json.loads(blind_key_file.read_text(encoding="utf-8"))
            swap = bkey.get(args.task, {}).get("X") == "B"
        res = render_ab_comparison_sheet(
            args.svg_a,
            args.svg_b,
            args.output,
            task_id=args.task,
            blind=args.blind,
            swap_order=swap,
            tile_size=args.tile_size,
        )
        _emit(res, as_json=args.json, text=f"Rendered benchmark review sheet -> {res['output']}")
        return 0

    if action == "report":
        report = generate_benchmark_report(args.run_dir, markdown_out=args.output)
        _emit(
            report,
            as_json=args.json,
            text=(
                f"Benchmark report: A={report['conditions']['A']['runs_total']} runs, "
                f"B={report['conditions']['B']['runs_total']} runs, "
                f"preserved_failures={report['failures_preserved_count']}"
            ),
        )
        return 0

    raise ValueError(f"Unknown benchmark subcommand: {action!r}")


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
        "platform": platform.system().lower(),
        "offline_ready": True,
        "core_dependencies": [],
        "skills_count": len(discover_skills()),
        "examples_count": len(list_examples()),
        "optional_preview_backends": preview_backends,
        "optional_libraries": {
            "pillow": pillow_ok,
            "shapely": shapely_ok,
        },
        "preview_available": any(preview_backends.values()) and pillow_ok,
        "boolean_available": shapely_ok,
        "warnings": [],
        "errors": [],
    }
    if args.json:
        print(format_json(payload))
    else:
        avail = [k for k, v in preview_backends.items() if v]
        preview_msg = ", ".join(avail) if avail else "none (install vectorai-tools[preview])"
        bool_msg = "shapely" if shapely_ok else "none (install vectorai-tools[boolean])"
        print(f"vectorai {__version__} (Python {payload['python']} on {payload['platform']})")
        print(f"Skills: {payload['skills_count']} | Examples: {payload['examples_count']} | Offline-ready: yes")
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
    parser.add_argument(
        "--compact",
        action="store_true",
        help="Emit minified single-line JSON and trim verbose defaults to minimize agent tokens.",
    )
    sub = parser.add_subparsers(dest="subcommand", metavar="<command>")

    # create
    p_create = sub.add_parser("create", help="Create a starter recipe, scene, or versioned project (or copy from an example).")
    p_create.add_argument("output", help="Destination file path.")
    p_create.add_argument("--format", choices=["recipe", "scene", "project"], default="recipe", help="Artifact format (default: recipe).")
    p_create.add_argument("--from-example", default=None, help="Seed from a built-in or bundled example name.")
    p_create.add_argument("--width", type=float, default=512.0, help="Canvas width (default: 512).")
    p_create.add_argument("--height", type=float, default=512.0, help="Canvas height (default: 512).")
    p_create.add_argument("--background", default=None, help="Optional canvas background color.")
    p_create.add_argument("--title", default=None, help="Optional SVG/project title.")
    p_create.add_argument("--force", action="store_true", help="Overwrite existing file.")
    p_create.add_argument("--json", action="store_true", help="Emit machine-readable JSON output.")
    p_create.set_defaults(func=_cmd_create)

    # examples
    p_ex = sub.add_parser("examples", help="List, inspect, or copy minimal runnable examples.")
    p_ex.add_argument("name", nargs="?", default=None, help="Optional example name to inspect.")
    p_ex.add_argument("--copy", default=None, help="Copy the selected example JSON to this destination path.")
    p_ex.add_argument("--raw", action="store_true", help="Print only the raw example JSON content.")
    p_ex.add_argument("--force", action="store_true", help="Overwrite destination when using --copy.")
    p_ex.add_argument("--json", action="store_true", help="Emit machine-readable JSON output.")
    p_ex.set_defaults(func=_cmd_examples)

    # export
    p_exp = sub.add_parser(
        "export",
        help="Professional export to editable/optimized SVG, vector PDF, transparent PNG, animated SVG, frames, sprite sheets, or variants.",
    )
    p_exp.add_argument("source", nargs="?", default=None, help="Input recipe, scene, project, or SVG path (or '-' for stdin).")
    p_exp.add_argument("-o", "--output", default=None, help="Output file path (or output directory for frames/variants).")
    p_exp.add_argument("--list-profiles", action="store_true", help="List available export profiles and exit.")
    p_exp.add_argument("--profile", choices=sorted(EXPORT_PROFILES), default=None, help="Target export profile (browser, web-ui, icon, game, print, editor).")
    p_exp.add_argument(
        "--format",
        choices=["auto", "svg", "png", "pdf", "scene", "frames", "spritesheet"],
        default="auto",
        help="Target format (default: inferred from extension or profile).",
    )
    p_exp.add_argument("--optimize", action="store_true", help="Losslessly optimize SVG output.")
    p_exp.add_argument("--no-optimize", action="store_true", help="Disable SVG optimization even if enabled by profile.")
    p_exp.add_argument("--verify-optimization", action="store_true", help="Verify via raster diff that optimization did not alter appearance.")
    p_exp.add_argument("--text-to-paths", action="store_true", help="Convert <text> elements to portable vector outlines.")
    p_exp.add_argument("--precision", type=int, default=None, help="Numeric precision override (default: 3 or profile default).")
    p_exp.add_argument("--include-hidden", action="store_true", help="Include hidden nodes when exporting SVG.")
    p_exp.add_argument("--target", default=None, help="Export specific node/group ID (or comma-separated IDs for multi-target export).")
    p_exp.add_argument("--no-auto-crop", action="store_true", help="Keep full scene viewBox when isolating --target.")
    p_exp.add_argument("--crop-pad", type=float, default=8.0, help="Padding around isolated --target (default: 8).")
    p_exp.add_argument("--sizes", default=None, help="Comma-separated pixel widths for multi-size variant export (e.g. '16,32,64,128').")
    p_exp.add_argument("--color-variant", action="append", default=None, help="Color/palette variant override 'name:key=val,key2=val2' (repeatable).")
    p_exp.add_argument("--base-name", default=None, help="Base filename prefix for multi-variant exports.")
    p_exp.add_argument("--animation", default=None, help="Path to animation timeline JSON for animated SVG, frames, or spritesheet.")
    p_exp.add_argument("--anim-mode", choices=["css", "smil"], default=None, help="Animated SVG mechanism (css or smil).")
    p_exp.add_argument("--fps", type=int, default=None, help="Frames per second for frames/spritesheet export.")
    p_exp.add_argument("--frames", type=int, default=None, help="Explicit total frame count for frames/spritesheet export.")
    p_exp.add_argument("--columns", type=int, default=None, help="Sprite sheet grid columns.")
    p_exp.add_argument("--padding", type=int, default=0, help="Sprite sheet cell padding in pixels.")
    p_exp.add_argument("--view", choices=sorted(VALID_VIEW_MODES), default="normal", help="PNG view mode.")
    p_exp.add_argument("--bg", choices=sorted(VALID_BACKGROUNDS), default="transparent", help="PNG backdrop (default: transparent).")
    p_exp.add_argument("--width", type=int, default=None, help="PNG output width in pixels.")
    p_exp.add_argument("--height", type=int, default=None, help="PNG output height in pixels.")
    p_exp.add_argument("--scale", type=float, default=1.0, help="PNG render scale factor.")
    p_exp.add_argument("--probe-external", action="store_true", help="Probe external Chrome/Inkscape rendering compatibility if installed.")
    p_exp.add_argument("--json", action="store_true", help="Emit machine-readable JSON output.")
    p_exp.set_defaults(func=_cmd_export)

    # batch
    p_batch = sub.add_parser("batch", help="Execute a multi-step JSON manifest of vectorai commands in a single invocation.")
    p_batch.add_argument("manifest", help="Path to batch manifest JSON, or '-' for stdin.")
    p_batch.add_argument("--continue-on-error", action="store_true", help="Continue remaining steps even if a step fails.")
    p_batch.add_argument("--json", action="store_true", help="Emit machine-readable JSON output.")
    p_batch.set_defaults(func=_cmd_batch)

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
    p_prev = sub.add_parser("preview", help="Render a PNG preview, specialized view, diff map, or evaluation sheet.")
    p_prev.add_argument("source", help="Path to project, recipe, scene JSON, or SVG, or '-' for stdin.")
    p_prev.add_argument("-o", "--output", required=True, help="Output PNG file path.")
    p_prev.add_argument(
        "--view",
        choices=sorted(VALID_VIEW_MODES),
        default="normal",
        help="Inspection view mode: normal, silhouette, wireframe, nodes, bboxes, grayscale (default: normal).",
    )
    p_prev.add_argument("--target", default=None, help="Isolate and preview a single element or group ID.")
    p_prev.add_argument("--no-auto-crop", action="store_true", help="Keep full canvas viewBox when isolating --target.")
    p_prev.add_argument("--crop-pad", type=float, default=12.0, help="Padding around auto-cropped --target (default: 12).")
    p_prev.add_argument("--region", default=None, help="Zoom into a specific region 'x,y,w,h' at full vector sharpness.")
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
    p_prev.add_argument("--eval", action="store_true", help="Render perception evaluation sheet (Light/Dark/Grayscale/Silhouette/Small sizes).")
    p_prev.add_argument("--against", default=None, help="Previous recipe/scene/project/SVG for Before/After comparison.")
    p_prev.add_argument("--diff-map", action="store_true", help="Render 4-panel BEFORE/AFTER/DIFF MAP/ANNOTATED sheet (requires --against).")
    p_prev.add_argument("--no-bboxes", action="store_true", help="Disable bounding boxes on review sheet.")
    p_prev.add_argument("--no-ids", action="store_true", help="Disable node IDs on review sheet.")
    p_prev.add_argument("--no-rulers", action="store_true", help="Disable grid/rulers on review sheet.")
    p_prev.add_argument("--json", action="store_true", help="Emit machine-readable JSON output.")
    p_prev.set_defaults(func=_cmd_preview)

    # contact-sheet
    p_cs = sub.add_parser("contact-sheet", help="Render a labeled contact sheet grid comparing multiple variants.")
    p_cs.add_argument("sources", nargs="+", help="Two or more recipe, scene, project, or SVG paths.")
    p_cs.add_argument("-o", "--output", required=True, help="Output contact sheet PNG path.")
    p_cs.add_argument("--columns", type=int, default=3, help="Grid columns (default: 3).")
    p_cs.add_argument("--tile-width", type=int, default=256, help="Tile width in pixels (default: 256).")
    p_cs.add_argument("--bg", choices=sorted(VALID_BACKGROUNDS), default="checker", help="Tile backdrop.")
    p_cs.add_argument("--json", action="store_true", help="Emit machine-readable JSON output.")
    p_cs.set_defaults(func=_cmd_contact_sheet)

    # import
    p_imp = sub.add_parser("import", help="Import a standard SVG file into an editable scene or versioned project.")
    p_imp.add_argument("source", help="Input SVG file path, or '-' for stdin.")
    p_imp.add_argument("-o", "--output", required=True, help="Output scene or project JSON path.")
    p_imp.add_argument("--as-project", action="store_true", help="Save as a versioned .vproj.json project with history.")
    p_imp.add_argument("--name", default=None, help="Optional project name when using --as-project.")
    p_imp.add_argument("--json", action="store_true", help="Emit machine-readable JSON output.")
    p_imp.set_defaults(func=_cmd_import)

    # query
    p_q = sub.add_parser("query", help="Query specific nodes by id, name, group, tag, kind, or layer without dumping the full scene.")
    p_q.add_argument("source", help="Path to project, scene, recipe JSON, or SVG.")
    p_q.add_argument("--id", default=None, help="Exact node ID.")
    p_q.add_argument("--name", default=None, help="Case-insensitive substring match on semantic name.")
    p_q.add_argument("--group", default=None, help="Restrict search to a group/layer subtree ID.")
    p_q.add_argument("--tag", default=None, help="Filter by exact tag.")
    p_q.add_argument("--kind", default=None, help="Filter by node kind (rect, path, group, etc.).")
    p_q.add_argument("--layer", default=None, help="Restrict search to a top-level layer ID.")
    p_q.add_argument("--json", action="store_true", help="Emit machine-readable JSON output.")
    p_q.set_defaults(func=_cmd_query)

    # diff
    p_diff = sub.add_parser("diff", help="Compare two scenes, recipes, projects, or SVGs semantically.")
    p_diff.add_argument("source_a", help="Baseline scene/recipe/project/SVG.")
    p_diff.add_argument("source_b", help="Updated scene/recipe/project/SVG.")
    p_diff.add_argument("--json", action="store_true", help="Emit machine-readable JSON output.")
    p_diff.set_defaults(func=_cmd_diff)

    # project
    p_proj = sub.add_parser("project", help="Manage versioned editable vector projects with history, undo/redo, and scoped transactions.")
    proj_sub = p_proj.add_subparsers(dest="project_cmd", metavar="<action>")

    pp_init = proj_sub.add_parser("init", help="Create a new versioned project file.")
    pp_init.add_argument("project", help="Output .vproj.json path.")
    pp_init.add_argument("--name", default=None, help="Project name.")
    pp_init.add_argument("--width", type=float, default=512.0, help="Canvas width.")
    pp_init.add_argument("--height", type=float, default=512.0, help="Canvas height.")
    pp_init.add_argument("--background", default=None, help="Optional canvas background.")
    pp_init.add_argument("--force", action="store_true", help="Overwrite existing project file.")
    pp_init.add_argument("--json", action="store_true", help="Emit machine-readable JSON output.")
    pp_init.set_defaults(func=_cmd_project_init)

    pp_apply = proj_sub.add_parser("apply", help="Apply an atomic edit transaction with optional scope isolation.")
    pp_apply.add_argument("project", help="Project .vproj.json path.")
    pp_apply.add_argument("--patch", required=True, help="Patch ops JSON or recipe path, or '-' for stdin.")
    pp_apply.add_argument("--label", default="Edit", help="Revision label.")
    pp_apply.add_argument("--scope", default=None, help="Restrict modifications strictly to this node/group subtree ID.")
    pp_apply.add_argument("--no-solve", action="store_true", help="Skip automatic geometric constraint solving.")
    pp_apply.add_argument("--json", action="store_true", help="Emit machine-readable JSON output.")
    pp_apply.set_defaults(func=_cmd_project_apply)

    pp_undo = proj_sub.add_parser("undo", help="Undo one or more revisions.")
    pp_undo.add_argument("project", help="Project .vproj.json path.")
    pp_undo.add_argument("--steps", type=int, default=1, help="Number of revisions to undo.")
    pp_undo.add_argument("--json", action="store_true", help="Emit machine-readable JSON output.")
    pp_undo.set_defaults(func=_cmd_project_undo)

    pp_redo = proj_sub.add_parser("redo", help="Redo one or more undone revisions.")
    pp_redo.add_argument("project", help="Project .vproj.json path.")
    pp_redo.add_argument("--steps", type=int, default=1, help="Number of revisions to redo.")
    pp_redo.add_argument("--json", action="store_true", help="Emit machine-readable JSON output.")
    pp_redo.set_defaults(func=_cmd_project_redo)

    pp_hist = proj_sub.add_parser("history", help="List compact revision history.")
    pp_hist.add_argument("project", help="Project .vproj.json path.")
    pp_hist.add_argument("--json", action="store_true", help="Emit machine-readable JSON output.")
    pp_hist.set_defaults(func=_cmd_project_history)

    pp_diff = proj_sub.add_parser("diff", help="Diff two revisions in a project.")
    pp_diff.add_argument("project", help="Project .vproj.json path.")
    pp_diff.add_argument("--from", dest="from_rev", type=int, default=None, help="Source revision number.")
    pp_diff.add_argument("--to", dest="to_rev", type=int, default=None, help="Target revision number.")
    pp_diff.add_argument("--json", action="store_true", help="Emit machine-readable JSON output.")
    pp_diff.set_defaults(func=_cmd_project_diff)

    pp_exp = proj_sub.add_parser("export", help="Export the active project revision to standard SVG.")
    pp_exp.add_argument("project", help="Project .vproj.json path.")
    pp_exp.add_argument("-o", "--output", required=True, help="Output SVG path.")
    pp_exp.add_argument("--precision", type=int, default=3, help="Decimal precision.")
    pp_exp.add_argument("--compact", action="store_true", help="Emit compact SVG.")
    pp_exp.add_argument("--optimize", action="store_true", help="Optimize SVG output.")
    pp_exp.add_argument("--include-hidden", action="store_true", help="Include hidden nodes.")
    pp_exp.add_argument("--json", action="store_true", help="Emit machine-readable JSON output.")
    pp_exp.set_defaults(func=_cmd_project_export)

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

    # api
    p_api = sub.add_parser("api", help="Introspect live Python API symbols, signatures, types, and examples.")
    p_api.add_argument("symbol", nargs="?", default=None, help="Optional public symbol or Class.method to inspect (e.g. 'export_svg', 'Scene.add_layer', 'Production').")
    p_api.add_argument("--category", default=None, help="Optional category filter (scene, geometry, export, preproduction, storyboard, motion, rigging, workflow).")
    p_api.add_argument("--json", action="store_true", help="Emit machine-readable JSON output.")
    p_api.set_defaults(func=_cmd_api)

    # critique
    p_crit = sub.add_parser("critique", help="Analyze visual hierarchy, balance, tangents, optical alignment, and multi-size legibility.")
    p_crit.add_argument("source", help="Path to project, scene, recipe JSON, or SVG.")
    p_crit.add_argument("--safe-margin", type=float, default=0.05, help="Safe margin ratio of min(width, height) (default: 0.05).")
    p_crit.add_argument("--tangent-tol", type=float, default=2.5, help="Maximum gap in units to flag accidental visual tangents (default: 2.5).")
    p_crit.add_argument("--sizes", default="16,32,64,128", help="Comma-separated target pixel sizes for legibility analysis.")
    p_crit.add_argument("--json", action="store_true", help="Emit machine-readable JSON output.")
    p_crit.set_defaults(func=_cmd_critique)

    # portability
    p_port = sub.add_parser("portability", help="Check a delivery folder works offline elsewhere: no CDN/remote loads, web fonts, absolute local paths or tool-state dirs. Exit 6 on errors.")
    p_port.add_argument("path", help="Folder or file to scan.")
    p_port.add_argument("--allow-url", action="append", help="URL prefix allowed to be loaded (repeatable).")
    p_port.add_argument("--git-tracked", action="store_true", help="Scan only files tracked by git (skip ignored local caches).")
    p_port.add_argument("--json", action="store_true", help="Emit machine-readable JSON output.")
    p_port.set_defaults(func=_cmd_portability)

    # self-review
    p_sr = sub.add_parser("self-review", help="Run every static audit (composition, art direction, lineless, layers, ids) as one report: objective errors vs heuristics, weakest area, visual-judgement checklist. No scores.")
    p_sr.add_argument("source", help="Path to project, scene, recipe JSON, or SVG.")
    p_sr.add_argument("--exceptions", default=None, help="Comma-separated intentional exception codes (e.g. 'asymmetric_balance').")
    p_sr.add_argument("--json", action="store_true", help="Emit machine-readable JSON output.")
    p_sr.set_defaults(func=_cmd_self_review)

    # color
    p_col = sub.add_parser("color", help="Perceptual color theory tools (RGB/HSL/HSV/OKLab/OKLCH, harmonies, palettes, ramps, gamut, contrast).")
    col_sub = p_col.add_subparsers(dest="color_cmd", metavar="<action>")

    pc_desc = col_sub.add_parser("describe", help="Convert a hex color to RGB, HSL, HSV, OKLab, OKLCH, and luminance.")
    pc_desc.add_argument("hex", help="Hex color (e.g. '#38bdf8').")
    pc_desc.add_argument("--json", action="store_true", help="Emit JSON output.")
    pc_desc.set_defaults(func=_cmd_color)

    pc_harm = col_sub.add_parser("harmony", help="Generate a perceptual OKLCH color harmony.")
    pc_harm.add_argument("hex", help="Base hex color.")
    pc_harm.add_argument("--scheme", choices=sorted(HARMONY_OFFSETS), default="analogous", help="Harmony scheme.")
    pc_harm.add_argument("--steps", type=int, default=5, help="Number of steps (for monochromatic).")
    pc_harm.add_argument("--json", action="store_true", help="Emit JSON output.")
    pc_harm.set_defaults(func=_cmd_color)

    pc_pal = col_sub.add_parser("palette", help="Generate a limited or extended semantic palette.")
    pc_pal.add_argument("hex", help="Base hex color.")
    pc_pal.add_argument("--mode", choices=["limited", "extended"], default="limited", help="Palette scope.")
    pc_pal.add_argument("--scheme", choices=sorted(HARMONY_OFFSETS), default="split_complementary", help="Harmony scheme.")
    pc_pal.add_argument("--dark", action="store_true", help="Optimize background/surface/ink roles for dark mode.")
    pc_pal.add_argument("--json", action="store_true", help="Emit JSON output.")
    pc_pal.set_defaults(func=_cmd_color)

    pc_ramp = col_sub.add_parser("ramp", help="Generate a shadow-to-highlight perceptual lighting ramp.")
    pc_ramp.add_argument("hex", help="Base midtone hex color.")
    pc_ramp.add_argument("--steps", type=int, default=5, help="Number of ramp stops.")
    pc_ramp.add_argument("--contrast", type=float, default=0.32, help="OKLab lightness spread.")
    pc_ramp.add_argument("--neutral-temp", action="store_true", help="Disable warm-light / cool-shadow hue shifting.")
    pc_ramp.add_argument("--json", action="store_true", help="Emit JSON output.")
    pc_ramp.set_defaults(func=_cmd_color)

    pc_planes = col_sub.add_parser("planes", help="Separate foreground/midground/background tonal value planes.")
    pc_planes.add_argument("hex", help="Base hex color.")
    pc_planes.add_argument("--planes", type=int, default=3, help="Number of depth planes (2..5).")
    pc_planes.add_argument("--dark", action="store_true", help="Invert value progression for dark backgrounds.")
    pc_planes.add_argument("--json", action="store_true", help="Emit JSON output.")
    pc_planes.set_defaults(func=_cmd_color)

    pc_var = col_sub.add_parser("variations", help="Generate reproducible perceptually coherent OKLCH variations.")
    pc_var.add_argument("hex", help="Base hex color.")
    pc_var.add_argument("--count", type=int, default=5, help="Number of variations.")
    pc_var.add_argument("--spread-l", type=float, default=0.08, help="Lightness spread.")
    pc_var.add_argument("--spread-c", type=float, default=0.04, help="Chroma spread.")
    pc_var.add_argument("--spread-h", type=float, default=12.0, help="Hue spread in degrees.")
    pc_var.add_argument("--seed", type=int, default=42, help="Random seed.")
    pc_var.add_argument("--json", action="store_true", help="Emit JSON output.")
    pc_var.set_defaults(func=_cmd_color)

    pc_con = col_sub.add_parser("contrast", help="Analyze pairwise WCAG contrast and OKLab value spread.")
    pc_con.add_argument("colors", nargs="+", help="Two or more hex colors.")
    pc_con.add_argument("--json", action="store_true", help="Emit JSON output.")
    pc_con.set_defaults(func=_cmd_color)

    pc_gam = col_sub.add_parser("gamut", help="Check and perceptually map an OKLCH color into sRGB gamut.")
    pc_gam.add_argument("L", type=float, help="OKLab lightness (0..1).")
    pc_gam.add_argument("C", type=float, help="OKLCH chroma (>= 0).")
    pc_gam.add_argument("h", type=float, help="OKLCH hue in degrees (0..360).")
    pc_gam.add_argument("--json", action="store_true", help="Emit JSON output.")
    pc_gam.set_defaults(func=_cmd_color)

    # skills
    p_sk = sub.add_parser("skills", help="Discover, search, and selectively load specialized artistic skills.")
    sk_sub = p_sk.add_subparsers(dest="skills_cmd", metavar="<action>")

    ps_list = sk_sub.add_parser("list", help="List available artistic skills (metadata only, low-token).")
    ps_list.add_argument("--category", default=None, help="Filter by category.")
    ps_list.add_argument("--json", action="store_true", help="Emit JSON output.")
    ps_list.set_defaults(func=_cmd_skills)

    ps_search = sk_sub.add_parser("search", help="Search skills by keywords, tags, or VectorAI-Tools ops.")
    ps_search.add_argument("query", nargs="+", help="Search query terms.")
    ps_search.add_argument("--category", default=None, help="Optional category filter.")
    ps_search.add_argument("--limit", type=int, default=6, help="Maximum results (default: 6).")
    ps_search.add_argument("--json", action="store_true", help="Emit JSON output.")
    ps_search.set_defaults(func=_cmd_skills)

    ps_rec = sk_sub.add_parser("recommend", help="Recommend top relevant skills for a natural-language task prompt.")
    ps_rec.add_argument("query", nargs="+", help="Task description or keywords.")
    ps_rec.add_argument("--limit", type=int, default=4, help="Maximum recommended skills (default: 4).")
    ps_rec.add_argument("--json", action="store_true", help="Emit JSON output.")
    ps_rec.set_defaults(func=_cmd_skills)

    ps_show = sk_sub.add_parser(
        "show",
        aliases=["read"],
        help="Load a single skill or a specific section (1..7 or heading keyword).",
    )
    ps_show.add_argument("name", help="Skill name (e.g. 'hands-feet').")
    ps_show.add_argument("--section", default=None, help="Optional section number ('1'..'7') or heading keyword.")
    ps_show.add_argument("--json", action="store_true", help="Emit JSON output.")
    ps_show.set_defaults(func=_cmd_skills)

    # benchmark
    p_bm = sub.add_parser("benchmark", help="Rigorous A (raw SVG) vs B (VectorAI-Tools) benchmark suite and reporting.")
    bm_sub = p_bm.add_subparsers(dest="bench_cmd", metavar="<action>")

    pb_list = bm_sub.add_parser("list", help="List the 18 progressive unseen benchmark tasks and budgets.")
    pb_list.add_argument("--tier", type=int, choices=[1, 2, 3, 4, 5], default=None, help="Filter by difficulty tier (1..5).")
    pb_list.add_argument("--category", default=None, help="Filter by category name.")
    pb_list.add_argument("--json", action="store_true", help="Emit JSON output.")
    pb_list.set_defaults(func=_cmd_benchmark)

    pb_init = bm_sub.add_parser("init-run", help="Initialize an A/B benchmark study directory with randomized blind keys.")
    pb_init.add_argument("run_dir", help="Study output directory.")
    pb_init.add_argument("--model", required=True, help="Identifier of the AI model being benchmarked.")
    pb_init.add_argument("--tasks", default=None, help="Optional comma-separated subset of task IDs.")
    pb_init.add_argument("--seed", type=int, default=42, help="Random seed for blind A/B assignment.")
    pb_init.add_argument("--json", action="store_true", help="Emit JSON output.")
    pb_init.set_defaults(func=_cmd_benchmark)

    pb_eval = bm_sub.add_parser("evaluate", help="Run automated objective metrics & novelty guard on a candidate SVG.")
    pb_eval.add_argument("svg", help="Candidate SVG file path.")
    pb_eval.add_argument("--task", required=True, help="Benchmark task ID (e.g. t01_simple_icon).")
    pb_eval.add_argument("--condition", choices=["A", "B"], required=True, help="Condition A (raw SVG) or B (VectorAI-Tools).")
    pb_eval.add_argument("--model", required=True, help="AI model identifier.")
    pb_eval.add_argument("--run-dir", default=None, help="Optional study directory to append the evaluation log.")
    pb_eval.add_argument("--tokens-in", type=int, default=0, help="Prompt/input tokens consumed.")
    pb_eval.add_argument("--tokens-out", type=int, default=0, help="Completion/output tokens consumed.")
    pb_eval.add_argument("--iterations", type=int, default=1, help="Number of iterations used.")
    pb_eval.add_argument("--elapsed-ms", type=int, default=0, help="Wall-clock elapsed time in milliseconds.")
    pb_eval.add_argument("--notes", default=None, help="Optional run notes.")
    pb_eval.add_argument("--json", action="store_true", help="Emit JSON output.")
    pb_eval.set_defaults(func=_cmd_benchmark)

    pb_score = bm_sub.add_parser("score", help="Record independent visual/human rubric scores (1..5) for a benchmark run.")
    pb_score.add_argument("run_dir", help="Study directory.")
    pb_score.add_argument("--task", required=True, help="Benchmark task ID.")
    pb_score.add_argument("--condition", choices=["A", "B"], required=True, help="Condition A or B.")
    pb_score.add_argument("--rubric", required=True, help="Path to JSON file with 11 visual rubric scores (or '-' for stdin).")
    pb_score.add_argument("--evaluator", required=True, help="Reviewer / VLM judge identifier.")
    pb_score.add_argument("--blind-label", choices=["X", "Y"], default=None, help="Optional blind label assigned during review.")
    pb_score.add_argument("--notes", default=None, help="Optional qualitative critique notes.")
    pb_score.add_argument("--json", action="store_true", help="Emit JSON output.")
    pb_score.set_defaults(func=_cmd_benchmark)

    pb_sheet = bm_sub.add_parser("sheet", help="Render a side-by-side (or blinded X/Y) Normal+Silhouette+Grayscale review sheet.")
    pb_sheet.add_argument("run_dir", help="Study directory (reads blind_key.json when --blind is set).")
    pb_sheet.add_argument("--task", required=True, help="Benchmark task ID.")
    pb_sheet.add_argument("--svg-a", required=True, help="Condition A SVG path.")
    pb_sheet.add_argument("--svg-b", required=True, help="Condition B SVG path.")
    pb_sheet.add_argument("-o", "--output", required=True, help="Output PNG review sheet path.")
    pb_sheet.add_argument("--blind", action="store_true", help="Anonymize A/B as X/Y using study blind_key.json.")
    pb_sheet.add_argument("--tile-size", type=int, default=240, help="Panel tile size in pixels (default: 240).")
    pb_sheet.add_argument("--json", action="store_true", help="Emit JSON output.")
    pb_sheet.set_defaults(func=_cmd_benchmark)

    pb_rep = bm_sub.add_parser("report", help="Generate an honest A vs B aggregate report preserving all failures & improvement backlog.")
    pb_rep.add_argument("run_dir", help="Study directory.")
    pb_rep.add_argument("-o", "--output", default=None, help="Optional Markdown report output path.")
    pb_rep.add_argument("--json", action="store_true", help="Emit JSON output.")
    pb_rep.set_defaults(func=_cmd_benchmark)

    # motion (Commercial Motion Engine v2)
    p_mot = sub.add_parser("motion", help="Compile and render Commercial Motion Engine v2 timelines and FX presets.")
    mot_sub = p_mot.add_subparsers(dest="motion_cmd", metavar="<action>", required=True)

    pm_presets = mot_sub.add_parser("presets", help="List available FX Studio presets (built-in + optional JSON file).")
    pm_presets.add_argument("--presets-file", default=None, help="Optional vectorai_fx_presets.json path.")
    pm_presets.add_argument("--json", action="store_true", help="Emit JSON output.")
    pm_presets.set_defaults(func=_cmd_motion)

    pm_comp = mot_sub.add_parser("compile", help="Compile a Scene + Timeline v2 JSON into a seekable HyperFrames HTML.")
    pm_comp.add_argument("--scene", required=True, help="Input Scene JSON (or recipe JSON) file.")
    pm_comp.add_argument("--timeline", required=True, help="Input Timeline v2 JSON file.")
    pm_comp.add_argument("-o", "--out", required=True, help="Output HTML file path.")
    pm_comp.add_argument("--title", default="VectorAI-Tools × HyperFrames Motion", help="HTML document title.")
    pm_comp.add_argument("--composition-id", default="vectorai-motion", help="HyperFrames composition ID.")
    pm_comp.add_argument("--id-prefix", default="", help="Optional SVG ID prefix.")
    pm_comp.add_argument("--json", action="store_true", help="Emit JSON output.")
    pm_comp.set_defaults(func=_cmd_motion)

    pm_ren = mot_sub.add_parser("render", help="Render a Scene + Timeline v2 JSON to GIF, MP4, or PNG frames with optional FX preset.")
    pm_ren.add_argument("--scene", required=True, help="Input Scene JSON (or recipe JSON) file.")
    pm_ren.add_argument("--timeline", required=True, help="Input Timeline v2 JSON file.")
    pm_ren.add_argument("-o", "--out", required=True, help="Output .gif, .mp4, or PNG directory path.")
    pm_ren.add_argument("--fps", type=int, default=None, help="Override timeline FPS.")
    pm_ren.add_argument("--scale", type=float, default=1.0, help="Raster zoom scale (default: 1.0).")
    pm_ren.add_argument("--fx-preset", default=None, help="Optional FX Studio preset name.")
    pm_ren.add_argument("--presets-file", default=None, help="Optional vectorai_fx_presets.json path.")
    pm_ren.add_argument("--review-sheet", default=None, help="Optional contact sheet PNG path for visual review.")
    pm_ren.add_argument("--json", action="store_true", help="Emit JSON output.")
    pm_ren.set_defaults(func=_cmd_motion)

    pm_bird = mot_sub.add_parser(
        "bird",
        help="Generate a seamless-loop flapping-flight shot of a lineless flat bird rig (dove, pigeon).",
    )
    pm_bird.add_argument("-o", "--out", required=True, help="Output .gif, .mp4, or PNG directory path.")
    pm_bird.add_argument("--species", default="dove", help="Bird species preset (dove, pigeon). Default: dove.")
    pm_bird.add_argument("--cycles", type=int, default=6, help="Flap cycles in the loop (default: 6).")
    pm_bird.add_argument("--period", type=float, default=None, help="Seconds per flap (default: species preset).")
    pm_bird.add_argument("--width", type=int, default=800, help="Canvas width (default: 800).")
    pm_bird.add_argument("--height", type=int, default=500, help="Canvas height (default: 500).")
    pm_bird.add_argument("--fps", type=int, default=30, help="Frames per second (default: 30).")
    pm_bird.add_argument("--bird-scale", type=float, default=1.2, help="Bird rig scale (default: 1.2).")
    pm_bird.add_argument("--scale", type=float, default=1.0, help="Raster zoom scale (default: 1.0).")
    pm_bird.add_argument("--scene-out", default=None, help="Optional path to save the editable Scene JSON.")
    pm_bird.add_argument("--timeline-out", default=None, help="Optional path to save the Timeline v2 JSON.")
    pm_bird.add_argument("--html-out", default=None, help="Optional HyperFrames HTML output path.")
    pm_bird.add_argument("--review-sheet", default=None, help="Optional contact sheet PNG path for visual review.")
    pm_bird.add_argument("--no-render", action="store_true", help="Only write scene/timeline/html; skip raster rendering.")
    pm_bird.add_argument("--json", action="store_true", help="Emit JSON output.")
    pm_bird.set_defaults(func=_cmd_motion)

    # art-direct (Art Direction, Layout Grids & Anti-PowerPoint Audit)
    p_ad = sub.add_parser("art-direct", help="Compute editorial layout grids, 60-30-10 palette roles, type scales, and run art-direction audits.")
    ad_sub = p_ad.add_subparsers(dest="ad_cmd", metavar="<action>", required=True)

    pad_grid = ad_sub.add_parser("grid", help="Compute Swiss modular grid, Rule of Thirds, Golden Ratio, or spatial blueprint.")
    pad_grid.add_argument("--width", type=float, default=540.0, help="Canvas width (default: 540).")
    pad_grid.add_argument("--height", type=float, default=960.0, help="Canvas height (default: 960).")
    pad_grid.add_argument("--archetype", default=None, help="Optional layout archetype (asymmetric_editorial, rule_of_thirds_hero, split_screen_tension, diagonal_dynamic, framing_depth).")
    pad_grid.add_argument("--json", action="store_true", help="Emit JSON output.")
    pad_grid.set_defaults(func=_cmd_art_direct)

    pad_ts = ad_sub.add_parser("type-scale", help="Compute modular typographic hierarchy (display -> caption).")
    pad_ts.add_argument("--base", type=float, default=20.0, help="Base body font size (default: 20).")
    pad_ts.add_argument("--ratio", default="perfect_fourth", help="Scale ratio name or float (default: perfect_fourth).")
    pad_ts.add_argument("--json", action="store_true", help="Emit JSON output.")
    pad_ts.set_defaults(func=_cmd_art_direct)

    pad_pal = ad_sub.add_parser("palette-roles", help="Allocate hex colors into 60-30-10 Ground/Secondary/Accent roles in OKLCH.")
    pad_pal.add_argument("colors", nargs="+", help="Hex colors (e.g. #111827 #faf7f0 #58cc02 #ff4b4b #ffc800).")
    pad_pal.add_argument("--json", action="store_true", help="Emit JSON output.")
    pad_pal.set_defaults(func=_cmd_art_direct)

    pad_aud = ad_sub.add_parser("audit", help="Run studio art-direction & Anti-PowerPoint audit on a Scene (+ optional Timeline).")
    pad_aud.add_argument("--scene", required=True, help="Input Scene JSON (or recipe JSON) file.")
    pad_aud.add_argument("--timeline", default=None, help="Optional Timeline v2 JSON file.")
    pad_aud.add_argument("--aspect", default="auto", help="Safe-zone profile (auto, vertical_9_16, landscape_16_9, square_1_1).")
    pad_aud.add_argument("--json", action="store_true", help="Emit JSON output.")
    pad_aud.set_defaults(func=_cmd_art_direct)

    # doctor
    p_doc = sub.add_parser("doctor", help="Check runtime environment and optional preview backends.")
    p_doc.add_argument("--json", action="store_true", help="Emit machine-readable JSON output.")
    p_doc.set_defaults(func=_cmd_doctor)

    return parser


def _cmd_art_direct(args: argparse.Namespace) -> int:
    from vectorai.art.layout_grid import (
        CompositionGrid,
        allocate_palette_roles,
        spatial_blueprint,
        type_scale,
    )
    from vectorai.art.motion_engine import Timeline
    from vectorai.inspect.art_direction import audit_art_direction

    action = args.ad_cmd
    if action == "grid":
        if args.archetype:
            payload = spatial_blueprint(args.archetype, width=args.width, height=args.height)
        else:
            payload = CompositionGrid(args.width, args.height).to_dict()
        print(format_json(payload) if args.json else json.dumps(payload, indent=2))
        return 0

    if action == "type-scale":
        try:
            ratio_arg: str | float = float(args.ratio)
        except ValueError:
            ratio_arg = args.ratio
        payload = {"ok": True, "scale": type_scale(args.base, ratio=ratio_arg)}
        print(format_json(payload) if args.json else json.dumps(payload, indent=2))
        return 0

    if action == "palette-roles":
        payload = {"ok": True, **allocate_palette_roles(args.colors)}
        print(format_json(payload) if args.json else json.dumps(payload, indent=2))
        return 0

    if action == "audit":
        scene_data = json.loads(Path(args.scene).read_text(encoding="utf-8"))
        scene = run_recipe(scene_data) if ("operations" in scene_data or "ops" in scene_data) else Scene.from_dict(scene_data)
        tl = Timeline.from_json(Path(args.timeline).read_text(encoding="utf-8")) if args.timeline else None
        payload = audit_art_direction(scene, aspect_profile=args.aspect, timeline=tl)
        if args.json:
            print(format_json(payload))
        else:
            print(
                f"Art Direction Audit: ok={payload['ok']} "
                f"(objective_errors={len(payload['objective_errors'])}, "
                f"heuristic_warnings={len(payload['heuristic_warnings'])})"
            )
            for fix in payload["top_fixes"]:
                print(f"  - {fix}")
        return 0

    raise ValueError(f"Unsupported art-direct action: {action}")


def _cmd_motion(args: argparse.Namespace) -> int:
    from vectorai.art.motion_engine import Timeline, compile_timeline_to_hyperframes_html
    from vectorai.fx.presets import load_fx_presets, render_timeline_media

    action = args.motion_cmd
    if action == "presets":
        presets = load_fx_presets(args.presets_file)
        payload = {"ok": True, "count": len(presets), "presets": presets}
        if args.json:
            print(format_json(payload))
        else:
            for name in sorted(presets):
                print(name)
        return 0

    if action == "bird":
        return _cmd_motion_bird(args)

    scene_data = json.loads(Path(args.scene).read_text(encoding="utf-8"))
    if "operations" in scene_data or "ops" in scene_data:
        scene = run_recipe(scene_data)
    else:
        scene = Scene.from_dict(scene_data)
    tl = Timeline.from_json(Path(args.timeline).read_text(encoding="utf-8"))

    if action == "compile":
        out_path = compile_timeline_to_hyperframes_html(
            scene,
            tl,
            args.out,
            composition_id=args.composition_id,
            title=args.title,
            id_prefix=args.id_prefix,
        )
        payload = {"ok": True, "output": str(out_path.resolve()), "duration": tl.duration, "fps": tl.fps}
        if args.json:
            print(format_json(payload))
        else:
            print(f"Compiled HyperFrames HTML: {out_path}")
        return 0

    if action == "render":
        res = render_timeline_media(
            scene,
            tl,
            args.out,
            fps=args.fps,
            scale=args.scale,
            fx_preset=args.fx_preset,
            presets_file=args.presets_file,
            review_sheet_path=args.review_sheet,
        )
        if args.json:
            print(format_json(res))
        else:
            print(f"Rendered {res['frames']} frames to {res['output']}")
        return 0

    raise ValueError(f"Unsupported motion action: {action}")


def _cmd_motion_bird(args: argparse.Namespace) -> int:
    from vectorai.art.birds import build_bird_flight_scene
    from vectorai.art.motion_engine import compile_timeline_to_hyperframes_html

    scene, tl = build_bird_flight_scene(
        species=args.species,
        width=args.width,
        height=args.height,
        cycles=args.cycles,
        period=args.period,
        fps=args.fps,
        bird_scale=args.bird_scale,
    )
    payload: dict[str, Any] = {
        "ok": True,
        "species": args.species,
        "duration": tl.duration,
        "fps": tl.fps,
        "loop": True,
        "rig_ids": sorted(
            n.id for n in scene.iter_nodes() if n.id and n.id.startswith(args.species.strip().lower())
            and isinstance(n.metadata.get("pivot"), list)
        ),
    }
    if args.scene_out:
        Path(args.scene_out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.scene_out).write_text(json.dumps(scene.to_dict(), indent=2), encoding="utf-8")
        payload["scene_output"] = args.scene_out
    if args.timeline_out:
        Path(args.timeline_out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.timeline_out).write_text(tl.to_json(), encoding="utf-8")
        payload["timeline_output"] = args.timeline_out
    if args.html_out:
        out_html = compile_timeline_to_hyperframes_html(
            scene, tl, args.html_out, composition_id=f"{args.species}-flight", title=f"{args.species} flight loop"
        )
        payload["html_output"] = str(out_html)
    if not args.no_render:
        from vectorai.fx.presets import render_timeline_media
        from vectorai.preview.rasterizer import detect_rasterizer

        if detect_rasterizer() != "resvg_py":
            raise RuntimeError(
                "No SVG rasterizer backend found. Install the preview extra with: "
                "pip install 'vectorai-tools[preview]' (or pass --no-render)."
            )
        res = render_timeline_media(scene, tl, args.out, scale=args.scale, review_sheet_path=args.review_sheet)
        payload["output"] = res["output"]
        payload["frames"] = res["frames"]
        if "review" in res:
            payload["review"] = res["review"]
    if args.json:
        print(format_json(payload))
    else:
        print(f"Bird flight loop ({args.species}, {tl.duration}s) -> {payload.get('output', 'not rendered')}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parse_args(parser, argv)
    func = getattr(args, "func", None)
    if func is None:
        parser.print_help()
        return 0
    compact_token = _COMPACT_OUTPUT.set(bool(getattr(args, "compact", False)))
    try:
        return int(func(args))
    except Exception as exc:
        command = " ".join(p for p in ("vectorai", getattr(args, "subcommand", None)) if p)
        error_code, exit_code, hint = classify_exception(exc)
        if getattr(args, "json", False):
            print(
                format_json(
                    json_error(
                        error_code=error_code,
                        command=command,
                        message=str(exc),
                        exit_code=exit_code,
                        error_type=type(exc).__name__,
                        hint=hint,
                    )
                ),
                file=sys.stderr,
            )
        else:
            print(f"error [{error_code}]: {exc}\nhint: {hint}", file=sys.stderr)
        return exit_code
    finally:
        _COMPACT_OUTPUT.reset(compact_token)
