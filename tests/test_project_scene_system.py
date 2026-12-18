"""Tests for the professional vector scene & versioned project system."""

import json
from pathlib import Path

import pytest

from vectorai.cli.main import main
from vectorai.project.store import Project
from vectorai.svg.importer import import_svg_with_report


def test_progressive_character_project_constraints_scope_and_undo_redo(tmp_path: Path, capsys):
    proj_path = tmp_path / "hero.vproj.json"
    patch_base = tmp_path / "base.json"
    patch_hand = tmp_path / "fix_hand.json"
    patch_bad_scope = tmp_path / "bad_scope.json"
    out_svg = tmp_path / "hero.svg"

    # 1. Initialize versioned project
    assert main(["project", "init", str(proj_path), "--name", "Hero", "--width", "512", "--height", "512", "--json"]) == 0
    capsys.readouterr()

    # 2. Build hierarchical character with semantic names, tags, anchors, reuse (<use>), and constraints
    patch_base.write_text(
        json.dumps(
            [
                {"op": "group", "id": "torso", "name": "Torso", "layer": "main", "tags": ["body"], "anchors": {"neck": [256, 200], "right_wrist": [340, 260]}},
                {"op": "rect", "id": "torso_shape", "parent": "torso", "x": 216, "y": 200, "width": 80, "height": 110, "rx": 18, "fill": "#334155"},
                {"op": "group", "id": "cabeza", "name": "Cabeza", "layer": "main", "tags": ["head"], "anchors": {"chin": [256, 190]}},
                {"op": "circle", "id": "head_base", "parent": "cabeza", "cx": 256, "cy": 150, "r": 40, "fill": "#f5d0a9"},
                {"op": "group", "id": "ojos", "name": "Ojos", "parent": "cabeza", "tags": ["face"]},
                {"op": "circle", "id": "ojo_izq", "name": "Ojo Izquierdo", "parent": "ojos", "cx": 242, "cy": 146, "r": 5, "fill": "#0f172a", "tags": ["eye"]},
                {"op": "use", "id": "ojo_der", "name": "Ojo Derecho", "parent": "ojos", "href": "ojo_izq", "x": 28, "y": 0, "tags": ["eye"]},
                {"op": "group", "id": "mano_derecha", "name": "Mano Derecha", "layer": "main", "tags": ["limb"], "anchors": {"wrist": [340, 260]}},
                {"op": "circle", "id": "palm_r", "parent": "mano_derecha", "cx": 348, "cy": 260, "r": 12, "fill": "#f5d0a9"},
                {"op": "ellipse", "id": "ground_shadow", "name": "Sombra", "layer": "main", "cx": 256, "cy": 340, "rx": 60, "ry": 12, "fill": "#000000", "opacity": 0.25, "tags": ["shadow"]},
                {"op": "add_constraint", "kind": "attach_anchor", "target": "cabeza", "target_anchor": "chin", "reference": "torso", "ref_anchor": "neck"},
            ]
        ),
        encoding="utf-8",
    )
    assert main(["project", "apply", str(proj_path), "--patch", str(patch_base), "--label", "Build character", "--json"]) == 0
    apply_out = json.loads(capsys.readouterr().out)
    assert apply_out["rev"] == 1

    # Verify constraint snapped cabeza's chin to torso's neck (y=200)
    proj = Project.load(proj_path)
    chin_world = proj.scene.world_anchor("cabeza", "chin")
    assert chin_world.y == pytest.approx(200.0, abs=1e-3)

    # 3. Low-token targeted query by group, tag, and semantic name
    assert main(["query", str(proj_path), "--group", "mano_derecha", "--json"]) == 0
    q_hand = json.loads(capsys.readouterr().out)
    assert {n["id"] for n in q_hand["nodes"]} == {"mano_derecha", "palm_r"}

    assert main(["query", str(proj_path), "--tag", "shadow", "--json"]) == 0
    q_shadow = json.loads(capsys.readouterr().out)
    assert [n["id"] for n in q_shadow["nodes"]] == ["ground_shadow"]

    # 4. Scoped atomic transaction editing ONLY mano_derecha succeeds
    patch_hand.write_text(
        json.dumps([{"op": "update", "target": "palm_r", "set": {"r": 15}}, {"op": "restyle", "target": "palm_r", "stroke": "#1e293b", "stroke_width": 2}]),
        encoding="utf-8",
    )
    assert main(["project", "apply", str(proj_path), "--patch", str(patch_hand), "--scope", "mano_derecha", "--label", "Refine right hand", "--json"]) == 0
    hand_out = json.loads(capsys.readouterr().out)
    assert hand_out["rev"] == 2
    assert [m["id"] for m in hand_out["diff"]["nodes"]["modified"]] == ["palm_r"]

    # Visual bbox accounts for stroke_width=2 (diameter 30 + stroke 2 = 32)
    proj2 = Project.load(proj_path)
    vb = proj2.scene.visual_bbox("palm_r")
    assert vb is not None
    assert vb.width == pytest.approx(32.0)

    # 5. Scope violation (touching cabeza while scoped to mano_derecha) MUST roll back!
    patch_bad_scope.write_text(
        json.dumps([{"op": "restyle", "target": "head_base", "fill": "#ff0000"}]),
        encoding="utf-8",
    )
    rc_bad = main(["project", "apply", str(proj_path), "--patch", str(patch_bad_scope), "--scope", "mano_derecha", "--json"])
    assert rc_bad == 6
    err = json.loads(capsys.readouterr().err)
    assert "Scope isolation violated" in err["message"]
    assert Project.load(proj_path).current_rev == 2

    # 6. Undo, Redo, History, Diff, and Export
    assert main(["project", "undo", str(proj_path), "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["rev"] == 1

    assert main(["project", "redo", str(proj_path), "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["rev"] == 2

    assert main(["project", "diff", str(proj_path), "--from", "1", "--to", "2", "--json"]) == 0
    diff_out = json.loads(capsys.readouterr().out)
    assert diff_out["summary"]["modified"] == 1

    assert main(["project", "history", str(proj_path), "--json"]) == 0
    hist_out = json.loads(capsys.readouterr().out)
    assert len(hist_out["history"]) == 3

    assert main(["project", "export", str(proj_path), "-o", str(out_svg), "--optimize", "--json"]) == 0
    capsys.readouterr()
    svg_text = out_svg.read_text(encoding="utf-8")
    assert 'href="#ojo_izq"' in svg_text


def test_svg_import_fidelity_report_documents_unsupported_features(tmp_path: Path, capsys):
    complex_svg = """<?xml version="1.0" encoding="UTF-8"?>
    <svg xmlns="http://www.w3.org/2000/svg" width="200" height="200" viewBox="0 0 200 200">
      <style>.cls { fill: red; }</style>
      <defs>
        <filter id="turb"><feTurbulence type="fractalNoise" baseFrequency="0.05" /></filter>
      </defs>
      <g id="layer1">
        <rect id="r1" x="10" y="10" width="80" height="80" fill="#38bdf8" marker-end="url(#arrow)" />
        <use id="u1" href="#r1" x="90" y="0" />
        <animate attributeName="opacity" from="0" to="1" dur="1s" />
      </g>
    </svg>
    """
    scene, report = import_svg_with_report(complex_svg)
    assert scene.find_node("r1") is not None
    assert scene.find_node("u1") is not None
    assert report["lossless"] is False
    features = {item["feature"] for item in report["unsupported_features"]}
    assert "element:<style>" in features
    assert "element:<animate>" in features
    assert "filter:feTurbulence" in features
    assert "attribute:marker-end" in features

    svg_file = tmp_path / "ext.svg"
    proj_file = tmp_path / "ext.vproj.json"
    svg_file.write_text(complex_svg, encoding="utf-8")
    assert main(["import", str(svg_file), "-o", str(proj_file), "--as-project", "--json"]) == 0
    imp_out = json.loads(capsys.readouterr().out)
    assert imp_out["format"] == "project"
    assert imp_out["import_report"]["unsupported_count"] >= 4
