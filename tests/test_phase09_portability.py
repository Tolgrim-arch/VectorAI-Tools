import json
import subprocess
import sys

from vectorai.export.compat import audit_bundle_portability


def _bundle(tmp_path, html: str, extra: dict[str, str] | None = None):
    (tmp_path / "index.html").write_text(html, encoding="utf-8")
    for name, text in (extra or {}).items():
        p = tmp_path / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
    return tmp_path


def test_clean_bundle_passes(tmp_path):
    svg = '<svg xmlns="http://www.w3.org/2000/svg"><rect id="a"/></svg>'
    rep = audit_bundle_portability(_bundle(tmp_path, f"<html><body>{svg}<script src='./app.js'></script></body></html>", {"app.js": "1"}))
    assert rep["ok"] and rep["errors"] == []


def test_cdn_font_abs_path_and_tool_state_are_errors(tmp_path):
    html = (
        '<script src="https://cdn.jsdelivr.net/npm/gsap@3/dist/gsap.min.js"></script>'
        '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter">'
        "<style>.a{background:url(//example.com/x.png)}</style>"
    )
    rep = audit_bundle_portability(_bundle(tmp_path, html, {"report.json": json.dumps({"out": "/home/someone/x.mp4"}), ".hyperframes/state.json": "{}"}))
    codes = sorted({e["code"] for e in rep["errors"]})
    assert codes == ["absolute_local_path", "remote_resource", "tool_state_in_bundle", "web_font"]
    assert any(e.get("url", "").startswith("https://example.com") for e in rep["errors"])


def test_allow_url_and_plain_links_are_warnings(tmp_path):
    rep = audit_bundle_portability(_bundle(tmp_path, '<script src="https://cdn.example/x.js"></script>', {"README.md": "see https://example.org/docs"}), allow_urls=("https://cdn.example/",))
    assert rep["ok"]
    assert [w["code"] for w in rep["warnings"]] == ["url_reference"]


def test_cli_exit_code(tmp_path):
    _bundle(tmp_path, '<script src="https://cdn.example/x.js"></script>')
    r = subprocess.run([sys.executable, "-m", "vectorai", "portability", str(tmp_path), "--json"], capture_output=True, text=True)
    assert r.returncode == 6 and json.loads(r.stdout)["ok"] is False


def test_export_hyperframes_html_has_no_reserved_data_layer(tmp_path):
    import vectorai as va
    from vectorai.export.hyperframes import export_hyperframes_html

    sc = va.Scene(width=64, height=64)
    sc.add_layer("bg")
    sc.add_node(va.CircleNode(id="c", cx=32, cy=32, r=10), layer_id="bg")
    export_hyperframes_html(sc, tmp_path / "index.html", duration=1.0)
    html = (tmp_path / "index.html").read_text()
    assert 'data-layer="true"' not in html and 'data-vai-layer="true"' in html


def test_absolute_path_in_markdown_is_only_a_warning(tmp_path):
    rep = audit_bundle_portability(_bundle(tmp_path, "<p>ok</p>", {"NOTES.md": "state lived in /root/.cache/tool"}))
    assert rep["ok"] and any(w["code"] == "absolute_local_path" for w in rep["warnings"])
