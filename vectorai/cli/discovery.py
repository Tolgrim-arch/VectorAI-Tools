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
