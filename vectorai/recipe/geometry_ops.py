"""Recipe operation handlers for boolean combinations and path offsetting."""

from __future__ import annotations

from typing import Any

from vectorai.model.boolean_ops import boolean_nodes, offset_node
from vectorai.model.nodes import PathNode
from vectorai.model.scene import Scene
from vectorai.recipe.composition import _find_node_context
from vectorai.recipe.operations import (
    _attach_node,
    _common_node_kwargs,
    _extract_style,
    register_op,
)


@register_op("boolean")
def _op_boolean(scene: Scene, op: dict[str, Any]) -> None:
    mode = str(op["mode"])
    targets = op["targets"]
    if not isinstance(targets, list) or len(targets) < 2:
        raise ValueError("boolean 'targets' must be a list of at least 2 node IDs")

    resolved = []
    first_node = None
    first_parent = None
    for tid in targets:
        node, parent, p_world = _find_node_context(scene, str(tid))
        if first_node is None:
            first_node = node
            first_parent = parent
        resolved.append((node, p_world))

    segments = int(op.get("segments", 48))
    precision = int(op.get("precision", 3))
    path_d, has_holes = boolean_nodes(resolved, mode, segments=segments, precision=precision)
    if not path_d.strip() and not bool(op.get("allow_empty", False)):
        raise ValueError(
            f"boolean {mode!r} on {targets!r} produced empty geometry "
            "(pass allow_empty: true if an empty result is intentional)"
        )

    kwargs = _common_node_kwargs(scene, op, f"bool_{mode}")
    # Inherit first source style if caller did not specify explicit style
    explicit_style = _extract_style(op).to_dict()
    if not explicit_style and first_node is not None:
        kwargs["style"] = first_node.style.merged_with({})
    if has_holes and kwargs["style"].fill_rule is None:
        kwargs["style"] = kwargs["style"].merged_with({"fill_rule": "evenodd"})

    if not bool(op.get("keep_sources", False)):
        for tid in targets:
            if scene.find_node(str(tid)) is not None:
                scene.remove_node(str(tid))

    result_node = PathNode(**kwargs, d=path_d)
    attach_op = dict(op)
    if attach_op.get("parent") is None and attach_op.get("layer") is None and first_parent is not None:
        attach_op["parent"] = first_parent.id
    _attach_node(scene, result_node, attach_op)


@register_op("offset")
def _op_offset(scene: Scene, op: dict[str, Any]) -> None:
    target_id = str(op["target"])
    distance = float(op["distance"])
    join_style = str(op.get("join_style", "round"))
    segments = int(op.get("segments", 48))
    precision = int(op.get("precision", 3))

    node, parent, p_world = _find_node_context(scene, target_id)
    path_d, has_holes = offset_node(
        node, p_world, distance, join_style=join_style, segments=segments, precision=precision
    )
    if not path_d.strip() and not bool(op.get("allow_empty", False)):
        raise ValueError(
            f"offset ({distance}) on {target_id!r} collapsed to empty geometry "
            "(pass allow_empty: true if intentional)"
        )

    kwargs = _common_node_kwargs(scene, op, "offset")
    explicit_style = _extract_style(op).to_dict()
    if not explicit_style:
        kwargs["style"] = node.style.merged_with({})
    if has_holes and kwargs["style"].fill_rule is None:
        kwargs["style"] = kwargs["style"].merged_with({"fill_rule": "evenodd"})

    if not bool(op.get("keep_source", True)):
        scene.remove_node(target_id)

    result_node = PathNode(**kwargs, d=path_d)
    attach_op = dict(op)
    if attach_op.get("parent") is None and attach_op.get("layer") is None and parent is not None:
        attach_op["parent"] = parent.id
    _attach_node(scene, result_node, attach_op)
