"""Read-only CLI discovery for AI agents, derived directly from the live argparse tree."""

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


def json_error(
    *,
    error_code: str,
    command: str,
    message: str,
    exit_code: int,
    error_type: str | None = None,
) -> dict[str, Any]:
    """Build the stable machine-readable error envelope emitted on stderr when --json is set."""
    payload: dict[str, Any] = {
        "ok": False,
        "schema_version": 1,
        "error_code": error_code,
        "command": command,
        "message": message,
        "exit_code": exit_code,
    }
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
            json.dumps(
                json_error(
                    error_code="invalid_arguments",
                    command=self.prog,
                    message=message,
                    exit_code=2,
                    error_type="ArgumentError",
                ),
                ensure_ascii=True,
            ),
            file=sys.stderr,
        )
        self.exit(2)


def parse_args(parser: argparse.ArgumentParser, argv: list[str] | None = None) -> argparse.Namespace:
    args_list = list(sys.argv[1:] if argv is None else argv)
    options = args_list[: args_list.index("--")] if "--" in args_list else args_list
    token = _JSON_PARSE_ERRORS.set("--json" in options)
    try:
        return parser.parse_args(args_list)
    finally:
        _JSON_PARSE_ERRORS.reset(token)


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


def _describe_argument(action: argparse.Action) -> dict[str, Any]:
    class_name = type(action).__name__.strip("_").removesuffix("Action")
    kind = re.sub(r"(?<!^)(?=[A-Z])", "_", class_name).lower()
    flags = list(action.option_strings)
    converter = action.type
    return {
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


def _describe_parser(
    parser: argparse.ArgumentParser,
    path: list[str],
    summary: str | None,
    *,
    recursive: bool,
) -> dict[str, Any]:
    arguments = [_describe_argument(action) for action in parser._actions if _visible(action)]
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
            entry["command"] = _describe_parser(child, [*path, name], brief, recursive=True)
        commands.append(entry)
    return {
        "path": path,
        "summary": summary or parser.description or "",
        "usage": " ".join(parser.format_usage().split()),
        "runnable": callable(parser.get_default("func")),
        "supports_json_flag": any("--json" in arg["flags"] for arg in arguments),
        "arguments": arguments,
        "mutually_exclusive": mutex,
        "commands": commands,
    }


def build_command_catalog(
    parser: argparse.ArgumentParser,
    path: list[str],
    *,
    recursive: bool = False,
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
            "exit_codes": {
                "success": 0,
                "execution_error": 1,
                "invalid_arguments": 2,
            },
        },
        "command": _describe_parser(node, traversed, summary, recursive=recursive),
    }
