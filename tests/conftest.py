"""Shared pytest configuration.

The core engine is stdlib-only; rasterization (``[preview]``) and boolean geometry
(``[boolean]``) are optional extras. Tests that hit a *missing optional backend*
are reported as skipped instead of failed, so a core-only install yields a green,
honest test run. Any other error still fails normally.
"""

from __future__ import annotations

import pytest

_OPTIONAL_MODULES = {"shapely", "resvg_py", "cairosvg", "PIL"}
_OPTIONAL_MESSAGES = (
    "No SVG rasterizer backend found",
    "require 'shapely'",
    "missing_dependency",
)


def _missing_optional_dependency(exc: BaseException | None) -> str | None:
    seen: set[int] = set()
    while exc is not None and id(exc) not in seen:
        seen.add(id(exc))
        if isinstance(exc, ModuleNotFoundError) and (exc.name or "").split(".")[0] in _OPTIONAL_MODULES:
            return f"optional dependency not installed: {exc.name}"
        text = str(exc)
        for marker in _OPTIONAL_MESSAGES:
            if marker in text:
                return f"optional backend unavailable ({marker})"
        exc = exc.__cause__ or exc.__context__
    return None


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report = outcome.get_result()
    if call.when != "call" or not report.failed or call.excinfo is None:
        return
    reason = _missing_optional_dependency(call.excinfo.value)
    if reason is None:
        # CLI tests assert on exit codes; the JSON error is in captured stderr.
        captured = "".join(text for _name, text in report.sections if "stderr" in _name)
        if '"error_code":"missing_dependency"' in captured.replace(" ", ""):
            reason = "optional backend unavailable (missing_dependency)"
    if reason is not None:
        report.outcome = "skipped"
        report.longrepr = (str(item.path), item.location[1] or 0, f"Skipped: {reason}")
