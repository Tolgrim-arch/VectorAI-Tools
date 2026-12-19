"""Reusable, animation-ready vector primitives for tech explainers and abstract visual metaphors.

These are structural building blocks (not prefabricated illustrations):
- Node graphs (neural networks, agent loops, algorithms, cloud topologies)
- Git branch/commit timelines (repositories, forks, merges, CI flows)
- Data flow streams (information packets, pipelines, APIs, security shields)
- Editorial chart primitives (bars, sparklines, radial gauges, comparisons)
- Coherent asset-kit planning across characters, objects, icons, diagrams, and accents
"""

from __future__ import annotations

import math
from typing import Any

from vectorai.model.geometry import Point2D, fmt_num
from vectorai.model.nodes import CircleNode, GroupNode, PathNode, PolygonNode, RectNode, VectorNode
from vectorai.model.style import Style

VALID_CHART_KINDS = frozenset({"bar", "sparkline", "radial_gauge", "comparison_split"})


def build_node_graph(
    graph_id: str,
    nodes: list[dict[str, Any]],
    edges: list[list[str] | tuple[str, str] | dict[str, Any]],
    *,
    node_radius: float = 14.0,
    node_fill: str = "#38bdf8",
    edge_stroke: str = "#64748b",
    edge_width: float = 2.5,
    curved: bool = True,
    precision: int = 2,
) -> GroupNode:
    """Build an animation-ready node-and-edge graph with semantic IDs and per-node pivots."""
    node_map: dict[str, tuple[float, float]] = {}
    edge_children: list[VectorNode] = []
    node_children: list[VectorNode] = []

    for idx, n in enumerate(nodes):
        nid = str(n.get("id") or f"{graph_id}_n{idx}")
        x, y = float(n["x"]), float(n["y"])
        r = float(n.get("r", node_radius))
        fill = str(n.get("fill", node_fill))
        stroke = n.get("stroke")
        node_map[nid] = (x, y)
        node_children.append(
            CircleNode(
                id=nid,
                cx=x,
                cy=y,
                r=r,
                style=Style(fill=fill, stroke=stroke, stroke_width=2.0 if stroke else None),
                tags=["graph_node"],
                metadata={
                    "pivot": [round(x, 3), round(y, 3)],
                    "transform_origin": f"{fmt_num(x, 2)}px {fmt_num(y, 2)}px",
                    "role": str(n.get("role", "node")),
                },
            )
        )

    for idx, edge in enumerate(edges):
        if isinstance(edge, dict):
            src, dst = str(edge["from"]), str(edge["to"])
            e_stroke = str(edge.get("stroke", edge_stroke))
            e_width = float(edge.get("stroke_width", edge_width))
            eid = str(edge.get("id") or f"{graph_id}_e{idx}")
        else:
            src, dst = str(edge[0]), str(edge[1])
            e_stroke = edge_stroke
            e_width = edge_width
            eid = f"{graph_id}_e{idx}"
        if src not in node_map or dst not in node_map:
            continue
        x1, y1 = node_map[src]
        x2, y2 = node_map[dst]
        if curved:
            mx = (x1 + x2) * 0.5
            d = (
                f"M {fmt_num(x1, precision)} {fmt_num(y1, precision)} "
                f"C {fmt_num(mx, precision)} {fmt_num(y1, precision)} "
                f"{fmt_num(mx, precision)} {fmt_num(y2, precision)} "
                f"{fmt_num(x2, precision)} {fmt_num(y2, precision)}"
            )
        else:
            d = f"M {fmt_num(x1, precision)} {fmt_num(y1, precision)} L {fmt_num(x2, precision)} {fmt_num(y2, precision)}"
        edge_children.append(
            PathNode(
                id=eid,
                d=d,
                style=Style(fill="none", stroke=e_stroke, stroke_width=e_width, stroke_linecap="round"),
                tags=["graph_edge"],
                metadata={"from": src, "to": dst},
            )
        )

    return GroupNode(
        id=graph_id,
        children=[
            GroupNode(id=f"{graph_id}_edges", children=edge_children, tags=["graph_edges"]),
            GroupNode(id=f"{graph_id}_nodes", children=node_children, tags=["graph_nodes"]),
        ],
        tags=["node_graph", "tech_diagram"],
    )


def build_git_timeline(
    timeline_id: str,
    branches: list[dict[str, Any]],
    *,
    origin_x: float = 40.0,
    origin_y: float = 100.0,
    step_x: float = 60.0,
    lane_gap: float = 48.0,
    commit_radius: float = 9.0,
    stroke_width: float = 4.0,
    precision: int = 2,
) -> GroupNode:
    """Build an animation-ready Git branch & commit graph with semantic commit IDs and pivots."""
    line_children: list[VectorNode] = []
    commit_children: list[VectorNode] = []
    commit_coords: dict[str, tuple[float, float]] = {}

    for lane_idx, br in enumerate(branches):
        bname = str(br.get("name", f"branch_{lane_idx}"))
        color = str(br.get("color", "#38bdf8"))
        lane_y = origin_y + lane_idx * lane_gap
        commits = br.get("commits", [])
        pts: list[tuple[float, float]] = []

        for c in commits:
            if isinstance(c, dict):
                cid = str(c["id"])
                col = int(c.get("step", len(pts)))
            else:
                cid = str(c)
                col = len(pts)
            cx = origin_x + col * step_x
            cy = lane_y
            commit_coords[cid] = (cx, cy)
            pts.append((cx, cy))
            commit_children.append(
                CircleNode(
                    id=cid,
                    cx=cx,
                    cy=cy,
                    r=commit_radius,
                    style=Style(fill=color, stroke="#ffffff", stroke_width=2.5),
                    tags=["git_commit", f"branch:{bname}"],
                    metadata={
                        "pivot": [round(cx, 3), round(cy, 3)],
                        "transform_origin": f"{fmt_num(cx, 2)}px {fmt_num(cy, 2)}px",
                        "branch": bname,
                    },
                )
            )

        if len(pts) >= 2:
            d = (
                f"M {fmt_num(pts[0][0], precision)} {fmt_num(pts[0][1], precision)} "
                f"L {fmt_num(pts[-1][0], precision)} {fmt_num(pts[-1][1], precision)}"
            )
            line_children.append(
                PathNode(
                    id=f"{timeline_id}_branch_{bname}",
                    d=d,
                    style=Style(fill="none", stroke=color, stroke_width=stroke_width, stroke_linecap="round"),
                    tags=["git_branch"],
                )
            )

        fork_from = br.get("fork_from")
        if fork_from and fork_from in commit_coords and pts:
            fx, fy = commit_coords[fork_from]
            tx, ty = pts[0]
            mx = (fx + tx) * 0.5
            d = (
                f"M {fmt_num(fx, precision)} {fmt_num(fy, precision)} "
                f"C {fmt_num(mx, precision)} {fmt_num(fy, precision)} "
                f"{fmt_num(mx, precision)} {fmt_num(ty, precision)} "
                f"{fmt_num(tx, precision)} {fmt_num(ty, precision)}"
            )
            line_children.append(
                PathNode(
                    id=f"{timeline_id}_fork_{bname}",
                    d=d,
                    style=Style(fill="none", stroke=color, stroke_width=stroke_width, stroke_linecap="round"),
                    tags=["git_fork"],
                )
            )

        merge_into = br.get("merge_into")
        if merge_into and merge_into in commit_coords and pts:
            fx, fy = pts[-1]
            tx, ty = commit_coords[merge_into]
            mx = (fx + tx) * 0.5
            d = (
                f"M {fmt_num(fx, precision)} {fmt_num(fy, precision)} "
                f"C {fmt_num(mx, precision)} {fmt_num(fy, precision)} "
                f"{fmt_num(mx, precision)} {fmt_num(ty, precision)} "
                f"{fmt_num(tx, precision)} {fmt_num(ty, precision)}"
            )
            line_children.append(
                PathNode(
                    id=f"{timeline_id}_merge_{bname}",
                    d=d,
                    style=Style(fill="none", stroke=color, stroke_width=stroke_width, stroke_linecap="round"),
                    tags=["git_merge"],
                )
            )

    return GroupNode(
        id=timeline_id,
        children=[
            GroupNode(id=f"{timeline_id}_lines", children=line_children),
            GroupNode(id=f"{timeline_id}_commits", children=commit_children),
        ],
        tags=["git_timeline", "tech_diagram"],
    )


def build_data_flow_stream(
    stream_id: str,
    points: list[list[float]],
    *,
    packet_count: int = 5,
    packet_radius: float = 6.0,
    packet_shape: str = "circle",
    track_stroke: str = "#94a3b8",
    track_width: float = 3.0,
    packet_fill: str = "#f59e0b",
    precision: int = 2,
) -> GroupNode:
    """Build a directional data-flow track with evenly distributed animatable information packets."""
    pts = [Point2D(float(p[0]), float(p[1])) for p in points]
    if len(pts) < 2:
        raise ValueError("build_data_flow_stream requires at least 2 points")

    track_parts = [f"M {fmt_num(pts[0].x, precision)} {fmt_num(pts[0].y, precision)}"]
    for p in pts[1:]:
        track_parts.append(f"L {fmt_num(p.x, precision)} {fmt_num(p.y, precision)}")
    track_node = PathNode(
        id=f"{stream_id}_track",
        d=" ".join(track_parts),
        style=Style(fill="none", stroke=track_stroke, stroke_width=track_width, stroke_linecap="round"),
        tags=["data_track"],
    )

    # Compute cumulative lengths for even packet distribution
    cum = [0.0]
    for i in range(1, len(pts)):
        cum.append(cum[-1] + math.hypot(pts[i].x - pts[i - 1].x, pts[i].y - pts[i - 1].y))
    total_len = cum[-1] or 1.0

    def _sample(t: float) -> Point2D:
        target = t * total_len
        for i in range(1, len(cum)):
            if cum[i] >= target:
                seg_len = (cum[i] - cum[i - 1]) or 1.0
                u = (target - cum[i - 1]) / seg_len
                return Point2D(
                    pts[i - 1].x + (pts[i].x - pts[i - 1].x) * u,
                    pts[i - 1].y + (pts[i].y - pts[i - 1].y) * u,
                )
        return pts[-1]

    packets: list[VectorNode] = []
    count = max(1, int(packet_count))
    for i in range(count):
        t = (i + 0.5) / count
        p = _sample(t)
        pid = f"{stream_id}_pkt_{i}"
        meta = {
            "pivot": [round(p.x, 3), round(p.y, 3)],
            "transform_origin": f"{fmt_num(p.x, 2)}px {fmt_num(p.y, 2)}px",
            "t": round(t, 4),
        }
        if packet_shape == "diamond":
            r = packet_radius
            node: VectorNode = PolygonNode(
                id=pid,
                points=[Point2D(p.x, p.y - r), Point2D(p.x + r, p.y), Point2D(p.x, p.y + r), Point2D(p.x - r, p.y)],
                style=Style(fill=packet_fill, stroke="none"),
                tags=["data_packet"],
                metadata=meta,
            )
        elif packet_shape == "pill":
            node = RectNode(
                id=pid,
                x=p.x - packet_radius * 1.4,
                y=p.y - packet_radius * 0.7,
                width=packet_radius * 2.8,
                height=packet_radius * 1.4,
                rx=packet_radius * 0.7,
                style=Style(fill=packet_fill, stroke="none"),
                tags=["data_packet"],
                metadata=meta,
            )
        else:
            node = CircleNode(
                id=pid,
                cx=p.x,
                cy=p.y,
                r=packet_radius,
                style=Style(fill=packet_fill, stroke="none"),
                tags=["data_packet"],
                metadata=meta,
            )
        packets.append(node)

    return GroupNode(
        id=stream_id,
        children=[track_node, GroupNode(id=f"{stream_id}_packets", children=packets)],
        tags=["data_flow_stream", "tech_diagram"],
    )


def build_chart_primitive(
    chart_id: str,
    values: list[float],
    *,
    kind: str = "bar",
    x: float = 40.0,
    y: float = 40.0,
    width: float = 240.0,
    height: float = 140.0,
    colors: list[str] | None = None,
    precision: int = 2,
) -> GroupNode:
    """Build an editorial, animation-ready chart primitive ('bar', 'sparkline', 'radial_gauge', 'comparison_split')."""
    k = kind.strip().lower()
    if k not in VALID_CHART_KINDS:
        raise ValueError(f"Unknown chart kind {kind!r}; expected one of {sorted(VALID_CHART_KINDS)}")
    if not values:
        raise ValueError("build_chart_primitive requires at least one value")

    pal = colors or ["#38bdf8", "#f59e0b", "#10b981", "#f43f5e", "#8b5cf6"]
    children: list[VectorNode] = []

    if k == "bar":
        max_v = max(max(values), 1e-6)
        n = len(values)
        gap = width * 0.06
        bar_w = max(4.0, (width - gap * (n - 1)) / n)
        for i, v in enumerate(values):
            bh = max(2.0, (max(0.0, float(v)) / max_v) * height)
            bx = x + i * (bar_w + gap)
            by = y + height - bh
            children.append(
                RectNode(
                    id=f"{chart_id}_bar_{i}",
                    x=bx,
                    y=by,
                    width=bar_w,
                    height=bh,
                    rx=min(6.0, bar_w * 0.25),
                    style=Style(fill=pal[i % len(pal)], stroke="none"),
                    tags=["chart_bar"],
                    metadata={
                        "pivot": [round(bx + bar_w * 0.5, 3), round(y + height, 3)],
                        "transform_origin": f"{fmt_num(bx + bar_w * 0.5, 2)}px {fmt_num(y + height, 2)}px",
                        "value": float(v),
                    },
                )
            )
    elif k == "sparkline":
        min_v, max_v = min(values), max(values)
        span = (max_v - min_v) or 1.0
        n = len(values)
        pts: list[Point2D] = []
        for i, v in enumerate(values):
            px = x + (i / max(1, n - 1)) * width
            py = y + height - ((float(v) - min_v) / span) * height
            pts.append(Point2D(px, py))
        d = " ".join(
            [f"M {fmt_num(pts[0].x, precision)} {fmt_num(pts[0].y, precision)}"]
            + [f"L {fmt_num(p.x, precision)} {fmt_num(p.y, precision)}" for p in pts[1:]]
        )
        children.append(
            PathNode(
                id=f"{chart_id}_line",
                d=d,
                style=Style(fill="none", stroke=pal[0], stroke_width=3.5, stroke_linecap="round", stroke_linejoin="round"),
                tags=["chart_sparkline"],
            )
        )
        for i, p in enumerate(pts):
            children.append(
                CircleNode(
                    id=f"{chart_id}_pt_{i}",
                    cx=p.x,
                    cy=p.y,
                    r=4.5,
                    style=Style(fill=pal[0], stroke="#ffffff", stroke_width=2.0),
                    tags=["chart_point"],
                    metadata={"pivot": [round(p.x, 3), round(p.y, 3)]},
                )
            )
    elif k == "radial_gauge":
        ratio = max(0.0, min(1.0, float(values[0])))
        cx, cy = x + width * 0.5, y + height * 0.5
        r = min(width, height) * 0.42
        children.append(
            CircleNode(
                id=f"{chart_id}_track",
                cx=cx,
                cy=cy,
                r=r,
                style=Style(fill="none", stroke="#e2e8f0", stroke_width=12.0),
                tags=["gauge_track"],
            )
        )
        ang = -math.pi * 0.5 + ratio * math.tau * 0.999
        sx, sy = cx, cy - r
        ex, ey = cx + r * math.cos(ang), cy + r * math.sin(ang)
        large_arc = 1 if ratio > 0.5 else 0
        arc_d = (
            f"M {fmt_num(sx, precision)} {fmt_num(sy, precision)} "
            f"A {fmt_num(r, precision)} {fmt_num(r, precision)} 0 {large_arc} 1 "
            f"{fmt_num(ex, precision)} {fmt_num(ey, precision)}"
        )
        children.append(
            PathNode(
                id=f"{chart_id}_arc",
                d=arc_d,
                style=Style(fill="none", stroke=pal[0], stroke_width=12.0, stroke_linecap="round"),
                tags=["gauge_value"],
                metadata={"pivot": [round(cx, 3), round(cy, 3)], "ratio": round(ratio, 4)},
            )
        )
    else:  # comparison_split
        total = sum(max(0.0, float(v)) for v in values) or 1.0
        cur_x = x
        for i, v in enumerate(values):
            seg_w = (max(0.0, float(v)) / total) * width
            children.append(
                RectNode(
                    id=f"{chart_id}_seg_{i}",
                    x=cur_x,
                    y=y,
                    width=max(2.0, seg_w),
                    height=height * 0.35,
                    rx=4.0,
                    style=Style(fill=pal[i % len(pal)], stroke="none"),
                    tags=["comparison_segment"],
                    metadata={"pivot": [round(cur_x, 3), round(y + height * 0.175, 3)], "share": round(float(v) / total, 4)},
                )
            )
            cur_x += seg_w

    return GroupNode(id=chart_id, children=children, tags=["chart_primitive", f"chart:{k}"])


def build_asset_kit_plan(
    kit_name: str,
    *,
    profile_path: str | None = None,
    assets: list[dict[str, Any]],
) -> dict[str, Any]:
    """Create a structured, coherent asset-kit manifest across characters, objects, icons, diagrams, and accents."""
    valid_roles = {"character", "object", "icon", "diagram", "decorative"}
    normalized: list[dict[str, Any]] = []
    roles_present: set[str] = set()
    for a in assets:
        role = str(a.get("role", "object")).lower()
        if role not in valid_roles:
            raise ValueError(f"Invalid asset role {role!r}; expected one of {sorted(valid_roles)}")
        roles_present.add(role)
        normalized.append(
            {
                "id": str(a["id"]),
                "role": role,
                "concept": str(a.get("concept", "")),
                "metaphor": str(a.get("metaphor", "")),
                "recipe_path": a.get("recipe_path"),
            }
        )
    return {
        "kit_name": kit_name,
        "profile_path": profile_path,
        "asset_count": len(normalized),
        "roles_present": sorted(roles_present),
        "assets": normalized,
    }
