"""Security & hardening regression tests for untrusted SVG import, optimizer safety, and portfolio integrity."""

from __future__ import annotations

import pytest

from vectorai.svg.importer import import_svg_with_report
from vectorai.svg.optimizer import optimize_svg
from vectorai.svg.security import safe_parse_svg_xml


def test_untrusted_svg_blocks_doctype_and_entity_bombs() -> None:
    xxe_svg = (
        '<?xml version="1.0"?>'
        '<!DOCTYPE svg [<!ENTITY xxe SYSTEM "file:///etc/passwd">]>'
        '<svg xmlns="http://www.w3.org/2000/svg"><text>&xxe;</text></svg>'
    )
    with pytest.raises(ValueError, match="DOCTYPE|ENTITY"):
        import_svg_with_report(xxe_svg)
    with pytest.raises(ValueError, match="DOCTYPE|ENTITY"):
        optimize_svg(xxe_svg)


def test_untrusted_svg_enforces_size_and_nesting_depth_limits() -> None:
    deep = '<svg xmlns="http://www.w3.org/2000/svg">' + ("<g>" * 80) + ("</g>" * 80) + "</svg>"
    with pytest.raises(ValueError, match="nesting depth"):
        safe_parse_svg_xml(deep, max_depth=32)

    with pytest.raises(ValueError, match="maximum allowed size"):
        safe_parse_svg_xml('<svg xmlns="http://www.w3.org/2000/svg"/>', max_bytes=16)


def test_untrusted_svg_strips_scripts_event_handlers_and_javascript_uris() -> None:
    malicious = (
        '<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100" onload="alert(1)">'
        "<script>alert('xss')</script>"
        '<foreignObject width="50" height="50"><div>x</div></foreignObject>'
        '<a href="javascript:alert(2)"><rect id="r1" x="10" y="10" width="40" height="40" fill="#2563eb" onclick="evil()"/></a>'
        '<circle id="c1" cx="50" cy="50" r="20" fill="#10b981"/>'
        "</svg>"
    )
    scene, report = import_svg_with_report(malicious)
    assert scene.find_node("c1") is not None
    codes = {f["code"] for f in report["security_findings"]}
    assert "stripped_event_handler" in codes
    assert "stripped_script" in codes
    assert "stripped_foreignobject" in codes
    assert "stripped_dangerous_uri" in codes
    assert report["lossless"] is False

    cleaned = optimize_svg(malicious)
    assert "<script" not in cleaned
    assert "onload=" not in cleaned
    assert "onclick=" not in cleaned
    assert "javascript:" not in cleaned


def test_portfolio_recipes_validate_and_pass_compatibility_audit() -> None:
    from pathlib import Path

    from vectorai.export import audit_export_compatibility
    from vectorai.inspect import inspect_scene
    from vectorai.recipe.runner import run_recipe_file
    from vectorai.svg.exporter import export_svg

    portfolio_dir = Path(__file__).resolve().parent.parent / "portfolio" / "recipes"
    recipes = sorted(portfolio_dir.glob("*.recipe.json"))
    assert len(recipes) >= 4
    for rpath in recipes:
        res = run_recipe_file(rpath)
        diag = inspect_scene(res.scene)
        assert diag["ok"] is True, f"{rpath.name} failed diagnostics: {diag['issues']}"
        svg_text = export_svg(res.scene, pretty=True)
        audit = audit_export_compatibility(res.scene, svg_text)
        assert audit["compatible"] is True, f"{rpath.name} failed export audit: {audit['errors']}"
