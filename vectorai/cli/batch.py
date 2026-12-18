"""Single-invocation batch runner for executing multi-step agent pipelines."""

from __future__ import annotations

import contextlib
import io
import json
from collections.abc import Callable
from typing import Any


def execute_batch_manifest(
    manifest: dict[str, Any],
    dispatch: Callable[[list[str]], int],
    *,
    stop_on_error: bool = True,
) -> dict[str, Any]:
    """Execute a sequence of vectorai CLI steps in-process and collect structured results/warnings/errors."""
    steps = manifest.get("steps")
    if not isinstance(steps, list) or not steps:
        raise ValueError("Batch manifest must contain a non-empty 'steps' list")

    effective_stop = bool(manifest.get("stop_on_error", stop_on_error))
    results: list[dict[str, Any]] = []
    warnings: list[dict[str, Any]] = []
    errors: list[dict[str, Any]] = []
    outputs: list[str] = []
    succeeded = 0
    failed = 0

    for idx, step in enumerate(steps):
        if not isinstance(step, dict):
            raise ValueError(f"Batch step[{idx}] must be a JSON object")
        step_id = str(step.get("id") or f"step_{idx + 1}")
        raw_argv = step.get("argv")
        if not isinstance(raw_argv, list) or not raw_argv:
            raise ValueError(f"Batch step {step_id!r} must provide a non-empty 'argv' list")
        argv = [str(tok) for tok in raw_argv]
        if argv[0] == "batch":
            raise ValueError(f"Batch step {step_id!r} cannot recursively invoke 'batch'")
        if "--json" not in argv:
            argv.append("--json")
        if "--compact" not in argv:
            argv.append("--compact")

        out_buf = io.StringIO()
        err_buf = io.StringIO()
        try:
            with contextlib.redirect_stdout(out_buf), contextlib.redirect_stderr(err_buf):
                rc = int(dispatch(argv))
        except SystemExit as exc:
            rc = int(exc.code) if isinstance(exc.code, int) else 1

        stdout_text = out_buf.getvalue().strip()
        stderr_text = err_buf.getvalue().strip()
        parsed_out: Any = None
        parsed_err: Any = None
        if stdout_text:
            try:
                parsed_out = json.loads(stdout_text)
            except json.JSONDecodeError:
                parsed_out = {"raw_stdout": stdout_text}
        if stderr_text:
            try:
                parsed_err = json.loads(stderr_text)
            except json.JSONDecodeError:
                parsed_err = {"raw_stderr": stderr_text}

        step_ok = rc == 0 and (not isinstance(parsed_out, dict) or parsed_out.get("ok", True) is not False)
        step_record: dict[str, Any] = {
            "id": step_id,
            "argv": raw_argv,
            "ok": step_ok,
            "exit_code": rc,
            "result": parsed_out,
        }
        if isinstance(parsed_out, dict):
            for key in ("output", "scene_output", "path"):
                val = parsed_out.get(key)
                if isinstance(val, str) and val not in outputs:
                    outputs.append(val)
            for w in parsed_out.get("warnings") or []:
                warnings.append({"step": step_id, "warning": w})
        if not step_ok:
            failed += 1
            step_record["error"] = parsed_err or (parsed_out if isinstance(parsed_out, dict) else {"message": "Step failed"})
            errors.append({"step": step_id, "exit_code": rc, "error": step_record["error"]})
            results.append(step_record)
            if effective_stop:
                break
        else:
            succeeded += 1
            results.append(step_record)

    return {
        "ok": failed == 0,
        "schema_version": 1,
        "total_steps": len(steps),
        "executed": len(results),
        "succeeded": succeeded,
        "failed": failed,
        "outputs": outputs,
        "results": results,
        "warnings": warnings,
        "errors": errors,
    }
