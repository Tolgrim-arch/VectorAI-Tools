"""Tests for tech-explainer motion graphics primitives, recipes, asset kits, and skills."""

from __future__ import annotations

import pytest

from vectorai.art.tech_explainer import (
    VALID_CHART_KINDS,
    build_asset_kit_plan,
    build_chart_primitive,
    build_data_flow_stream,
    build_git_timeline,
    build_node_graph,
)
from vectorai.recipe.runner import run_recipe
from vectorai.skills.registry import discover_skills, get_skill
from vectorai.svg.exporter import export_svg


def test_node_graph_and_git_timeline_pivots() -> None:
    graph = build_node_graph(
        "neural_net",
        nodes=[
            {"id": "in_1", "x": 40, "y": 80, "role": "input"},
            {"id": "hid_1", "x": 140, "y": 110, "role": "hidden"},
            {"id": "out_1", "x": 240, "y": 95, "role": "output"},
        ],
        edges=[["in_1", "hid_1"], ["hid_1", "out_1"]],
    )
    assert graph.id == "neural_net"
    assert len(graph.children[0].children) == 2  # edges
    assert len(graph.children[1].children) == 3  # nodes
    assert graph.children[1].children[0].metadata["pivot"] == [40.0, 80.0]

    git = build_git_timeline(
        "repo_history",
        branches=[
            {"name": "main", "color": "#38bdf8", "commits": [{"id": "c0", "step": 0}, {"id": "c1", "step": 1}, {"id": "c3", "step": 3}]},
            {"name": "feat", "color": "#f59e0b", "fork_from": "c1", "merge_into": "c3", "commits": [{"id": "c2", "step": 2}]},
        ],
    )
    assert git.id == "repo_history"
    assert len(git.children[1].children) == 4  # 4 commits with pivots


@pytest.mark.parametrize("shape", ["circle", "pill", "diamond"])
def test_data_flow_stream_shapes(shape: str) -> None:
    stream = build_data_flow_stream("api_pipe", [[20, 100], [120, 60], [220, 100]], packet_count=4, packet_shape=shape)
    assert stream.id == "api_pipe"
    packets = stream.children[1].children
    assert len(packets) == 4
    assert all("pivot" in p.metadata for p in packets)


@pytest.mark.parametrize("kind", sorted(VALID_CHART_KINDS))
def test_chart_primitives_all_kinds(kind: str) -> None:
    vals = [0.72] if kind == "radial_gauge" else [20, 55, 85, 40]
    chart = build_chart_primitive(f"chart_{kind}", vals, kind=kind)
    assert chart.id == f"chart_{kind}"
    assert len(chart.children) >= 2


def test_asset_kit_plan_and_recipe_integration() -> None:
    kit = build_asset_kit_plan(
        "ai_explainer_ep1",
        profile_path="examples/profiles/cozy_warm_editorial.json",
        assets=[
            {"id": "courier", "role": "character", "concept": "autonomous_agent", "metaphor": "compass_courier"},
            {"id": "prism", "role": "object", "concept": "ai_inference", "metaphor": "refracting_prism"},
            {"id": "shield", "role": "icon", "concept": "cybersecurity", "metaphor": "selective_sieve"},
            {"id": "repo", "role": "diagram", "concept": "github_workflow", "metaphor": "river_branches"},
            {"id": "blob_bg", "role": "decorative", "concept": "framing", "metaphor": "warm_paper_blob"},
        ],
    )
    assert kit["asset_count"] == 5
    assert kit["roles_present"] == ["character", "decorative", "diagram", "icon", "object"]

    recipe = {
        "schema_version": 1,
        "canvas": {"width": 360, "height": 360},
        "ops": [
            {"op": "node_graph", "id": "agent_loop", "nodes": [{"id": "n1", "x": 60, "y": 80}, {"id": "n2", "x": 180, "y": 80}], "edges": [["n1", "n2"]]},
            {"op": "git_timeline", "id": "git_flow", "origin_y": 150, "branches": [{"name": "main", "commits": ["m1", "m2"]}]},
            {"op": "data_flow_stream", "id": "cloud_pipe", "points": [[40, 230], [180, 210], [320, 230]], "packet_count": 3},
            {"op": "chart_primitive", "id": "bench_bars", "kind": "bar", "x": 40, "y": 260, "width": 260, "height": 70, "values": [30, 65, 95]},
            {"op": "apply_identity_profile", "profile_path": "examples/profiles/cozy_warm_editorial.json", "remap_colors": True},
        ],
    }
    scene = run_recipe(recipe).scene
    svg = export_svg(scene)
    assert "<svg " in svg and "agent_loop" in svg and "git_flow" in svg and "cloud_pipe" in svg and "bench_bars" in svg


def test_tech_explainer_skills_discoverable() -> None:
    names = {s.name for s in discover_skills()}
    assert "tech-explainer-metaphors" in names
    assert "coherent-motion-asset-kits" in names
    doc = get_skill("tech-explainer-metaphors")
    assert doc is not None and "Anti-Cliche" in doc.body
