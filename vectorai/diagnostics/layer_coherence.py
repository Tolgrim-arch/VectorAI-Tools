"""Layer coherence, anatomical Z-order, containment, and structural connectivity auditor."""

from __future__ import annotations

from typing import Any

from vectorai.model.geometry import BBox
from vectorai.model.nodes import GroupNode, LayerNode, VectorNode
from vectorai.model.scene import Scene

# Canonical anatomical paint order (lower renders behind higher)
ANATOMICAL_ROLE_RULES: tuple[tuple[str, int, tuple[str, ...]], ...] = (
    ("background", 0, ("bg", "background", "backdrop")),
    ("hair_back", 10, ("hair_back", "back_hair", "ponytail", "cape")),
    ("back_limb", 20, ("back_arm", "back_leg")),
    ("lower_body", 30, ("pants", "skirt", "leg_")),
    ("torso", 40, ("torso", "sweater", "jacket", "shirt", "body_blob", "cup_body")),
    ("neck", 50, ("neck",)),
    ("front_limb", 55, ("arm_", "hand_")),
    ("head", 60, ("head", "face")),
    ("ear", 65, ("ear",)),
    ("facial_feature", 75, ("eye", "pupil", "eyelid", "nose", "mouth", "brow", "mustache", "beak")),
    ("hair_front", 85, ("hair_front", "bangs", "hair_top")),
    ("accessory", 95, ("glasses", "hat", "headband", "earring", "lantern")),
)


def infer_anatomical_role(node: VectorNode) -> tuple[str, int] | None:
    """Infer an anatomical Z-order role and priority from node ID and tags."""
    haystack = f"{node.id} {' '.join(node.tags)}".lower()
    # Skip container groups that wrap both head and hair, etc., unless explicitly named
    if isinstance(node, (GroupNode, LayerNode)) and any(k in node.id.lower() for k in ("root", "group", "layer", "main")):
        return None
    for role, prio, keywords in ANATOMICAL_ROLE_RULES:
        if any(kw in haystack for kw in keywords):
            return (role, prio)
    return None


def _bboxes_overlap(a: BBox, b: BBox, margin: float = 0.0) -> bool:
    return not (
        a.max_x + margin < b.min_x
        or b.max_x + margin < a.min_x
        or a.max_y + margin < b.min_y
        or b.max_y + margin < a.min_y
    )


def _overflow_amount(inner: BBox, outer: BBox) -> float:
    return max(
        0.0,
        outer.min_x - inner.min_x,
        inner.max_x - outer.max_x,
        outer.min_y - inner.min_y,
        inner.max_y - outer.max_y,
    )


def audit_layer_coherence(
    scene: Scene,
    *,
    connections: list[tuple[str, str]] | None = None,
    containment: list[tuple[str, str]] | None = None,
    max_gap: float = 2.0,
) -> dict[str, Any]:
    """Audit a Scene for Z-order inversions, unclipped containment overflows, and disconnected parts."""
    # Collect leaf drawable nodes in exact SVG paint order
    ordered_leaves: list[tuple[int, VectorNode, BBox | None]] = []
    # Anatomical z-order only makes sense inside one figure: remember each leaf's group ancestors
    # so parts of two different characters are never compared (they are ordered by staging).
    groups_of: dict[int, frozenset[int]] = {}

    def _walk_groups(node: VectorNode, chain: tuple[int, ...]) -> None:
        if isinstance(node, GroupNode) and not isinstance(node, LayerNode):
            chain = (*chain, id(node))
        groups_of[id(node)] = frozenset(chain)
        for ch in getattr(node, "children", []) or []:
            _walk_groups(ch, chain)

    for layer in scene.layers:
        _walk_groups(layer, ())
    idx = 0
    for node in scene.iter_nodes():
        if isinstance(node, (GroupNode, LayerNode)):
            continue
        ordered_leaves.append((idx, node, node.world_bbox()))
        idx += 1

    z_order_violations: list[dict[str, Any]] = []
    for i in range(len(ordered_leaves)):
        idx_a, node_a, bb_a = ordered_leaves[i]
        role_a = infer_anatomical_role(node_a)
        if role_a is None or bb_a is None:
            continue
        for j in range(i + 1, len(ordered_leaves)):
            idx_b, node_b, bb_b = ordered_leaves[j]
            role_b = infer_anatomical_role(node_b)
            if role_b is None or bb_b is None:
                continue
            ga, gb = groups_of.get(id(node_a), frozenset()), groups_of.get(id(node_b), frozenset())
            if (ga or gb) and not (ga & gb):
                continue  # different figures
            # Violation: node_a has strictly HIGHER priority (should be in front) than node_b,
            # yet node_a is painted BEFORE node_b and their bounding boxes overlap!
            if role_a[1] > role_b[1] and _bboxes_overlap(bb_a, bb_b):
                # Ignore background vs anything
                if role_b[0] == "background":
                    continue
                z_order_violations.append(
                    {
                        "code": "z_order_inversion",
                        "behind_id": node_a.id,
                        "behind_role": role_a[0],
                        "in_front_id": node_b.id,
                        "in_front_role": role_b[0],
                        "message": (
                            f"{node_b.id!r} ({role_b[0]}) is painted in front of {node_a.id!r} ({role_a[0]}), "
                            f"but {role_b[0]} should render behind {role_a[0]}."
                        ),
                    }
                )

    # Containment checks (auto-detect mouth tongue & eye pupils + explicit pairs)
    containment_violations: list[dict[str, Any]] = []
    pairs: list[tuple[str, str]] = list(containment or [])
    node_map = {n.id: n for n in scene.iter_nodes()}
    for nid in node_map:
        if nid.endswith("_tongue"):
            shape_id = nid[:-7] + "_shape"
            if shape_id in node_map:
                pairs.append((nid, shape_id))
        elif nid.endswith("_pupil_core"):
            sclera_id = nid[:-11] + "_sclera"
            if sclera_id in node_map:
                pairs.append((nid, sclera_id))

    for inner_id, outer_id in pairs:
        inner = node_map.get(inner_id)
        outer = node_map.get(outer_id)
        if inner is None or outer is None:
            continue
        if getattr(inner.style, "clip_path", None):
            continue  # explicitly clipped
        bb_in = inner.world_bbox()
        bb_out = outer.world_bbox()
        if bb_in is None or bb_out is None:
            continue
        ov = _overflow_amount(bb_in, bb_out)
        if ov > 1.0:
            containment_violations.append(
                {
                    "code": "containment_overflow",
                    "inner_id": inner_id,
                    "outer_id": outer_id,
                    "overflow_px": round(ov, 2),
                    "message": f"{inner_id!r} overflows {outer_id!r} by {ov:.2f}px without a clip_path.",
                }
            )

    # Structural connectivity checks
    disconnections: list[dict[str, Any]] = []
    for id_a, id_b in connections or []:
        na, nb = node_map.get(id_a), node_map.get(id_b)
        if na is None or nb is None:
            continue
        bba, bbb = na.world_bbox(), nb.world_bbox()
        if bba is None or bbb is None:
            continue
        if not _bboxes_overlap(bba, bbb, margin=max_gap):
            disconnections.append(
                {
                    "code": "disconnected_parts",
                    "part_a": id_a,
                    "part_b": id_b,
                    "message": f"{id_a!r} and {id_b!r} are separated by more than {max_gap}px.",
                }
            )

    ok = not z_order_violations and not containment_violations and not disconnections
    return {
        "ok": ok,
        "z_order_violations": z_order_violations,
        "containment_violations": containment_violations,
        "disconnections": disconnections,
    }


def enforce_anatomical_z_order(container: GroupNode | LayerNode) -> list[str]:
    """Sort direct children of a GroupNode or LayerNode by anatomical Z-order priority (stable)."""
    def _key(node: VectorNode) -> int:
        role = infer_anatomical_role(node)
        return role[1] if role is not None else 50

    container.children.sort(key=_key)
    return [c.id for c in container.children]
