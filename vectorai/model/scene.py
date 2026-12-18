"""Top-level Vector Scene container with deterministic serialization and tree queries."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Iterator
from dataclasses import dataclass, field
from typing import Any

from vectorai.model.geometry import BBox, Transform2D
from vectorai.model.nodes import GroupNode, LayerNode, VectorNode, node_from_dict
from vectorai.model.style import DefItem, def_from_dict

SCENE_SCHEMA_VERSION = 1


@dataclass(slots=True)
class Scene:
    """Editable, serializable, deterministic vector graphics scene."""

    width: float = 512.0
    height: float = 512.0
    view_box: tuple[float, float, float, float] | None = None
    background: str | None = None
    title: str | None = None
    description: str | None = None
    palette: dict[str, str] = field(default_factory=dict)
    defs: list[DefItem] = field(default_factory=list)
    layers: list[LayerNode] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)
    schema_version: int = SCENE_SCHEMA_VERSION
    _auto_id_counter: int = field(default=0, repr=False, compare=False)

    def __post_init__(self) -> None:
        self.width = float(self.width)
        self.height = float(self.height)
        if self.width <= 0 or self.height <= 0:
            raise ValueError(f"Scene width and height must be positive, got ({self.width}, {self.height})")
        if self.view_box is None:
            self.view_box = (0.0, 0.0, float(self.width), float(self.height))
        else:
            if len(self.view_box) != 4:
                raise ValueError(f"view_box must have 4 numbers, got {self.view_box!r}")
            vx, vy, vw, vh = (float(v) for v in self.view_box)
            if vw <= 0 or vh <= 0:
                raise ValueError(f"view_box width and height must be positive, got ({vw}, {vh})")
            self.view_box = (vx, vy, vw, vh)

    @property
    def viewport_bbox(self) -> BBox:
        assert self.view_box is not None
        vx, vy, vw, vh = self.view_box
        return BBox(vx, vy, vx + vw, vy + vh)

    def next_id(self, prefix: str = "node") -> str:
        """Allocate a deterministic, collision-free node ID."""
        existing = set(self.all_ids())
        while True:
            self._auto_id_counter += 1
            candidate = f"{prefix}_{self._auto_id_counter}"
            if candidate not in existing:
                return candidate

    def all_ids(self) -> list[str]:
        return [node.id for node in self.iter_nodes()]

    def iter_nodes(self) -> Iterator[VectorNode]:
        """Yield all nodes in pre-order traversal (layers, groups, and leaves)."""
        def _walk(node: VectorNode) -> Iterator[VectorNode]:
            yield node
            if isinstance(node, GroupNode):
                for child in node.children:
                    yield from _walk(child)

        for layer in self.layers:
            yield from _walk(layer)

    def get_layer(self, layer_id: str) -> LayerNode | None:
        for layer in self.layers:
            if layer.id == layer_id:
                return layer
        return None

    def ensure_layer(self, layer_id: str = "main", name: str | None = None) -> LayerNode:
        layer = self.get_layer(layer_id)
        if layer is None:
            layer = LayerNode(id=layer_id, name=name)
            self.layers.append(layer)
        return layer

    def find_node(self, node_id: str) -> VectorNode | None:
        for node in self.iter_nodes():
            if node.id == node_id:
                return node
        return None

    def find_node_with_parent(self, node_id: str) -> tuple[VectorNode, GroupNode | None] | None:
        def _search(container: GroupNode) -> tuple[VectorNode, GroupNode] | None:
            for child in container.children:
                if child.id == node_id:
                    return (child, container)
                if isinstance(child, GroupNode):
                    found = _search(child)
                    if found is not None:
                        return found
            return None

        for layer in self.layers:
            if layer.id == node_id:
                return (layer, None)
            found = _search(layer)
            if found is not None:
                return found
        return None

    def add_def(self, item: DefItem) -> None:
        for idx, existing in enumerate(self.defs):
            if existing.id == item.id:
                self.defs[idx] = item
                return
        self.defs.append(item)

    def add_node(
        self,
        node: VectorNode,
        *,
        layer_id: str = "main",
        parent_id: str | None = None,
        index: int | None = None,
    ) -> VectorNode:
        if self.find_node(node.id) is not None:
            raise ValueError(f"Duplicate node id {node.id!r} in scene")
        if parent_id is not None:
            parent = self.find_node(parent_id)
            if parent is None:
                raise ValueError(f"Parent container {parent_id!r} not found")
            if not isinstance(parent, GroupNode):
                raise ValueError(f"Target parent {parent_id!r} is a {parent.kind!r}, not a layer or group")
            target = parent
        else:
            target = self.ensure_layer(layer_id)

        if index is None:
            target.children.append(node)
        else:
            target.children.insert(index, node)
        return node

    def remove_node(self, node_id: str) -> VectorNode:
        found = self.find_node_with_parent(node_id)
        if found is None:
            raise ValueError(f"Node {node_id!r} not found")
        node, parent = found
        if parent is None:
            self.layers = [layer for layer in self.layers if layer.id != node_id]
        else:
            parent.children = [child for child in parent.children if child.id != node_id]
        return node

    def content_bbox(self) -> BBox | None:
        acc: BBox | None = None
        identity = Transform2D.identity()
        for layer in self.layers:
            lb = layer.world_bbox(identity)
            if lb is not None:
                acc = lb if acc is None else acc.union(lb)
        return acc

    def to_dict(self) -> dict[str, Any]:
        assert self.view_box is not None
        out: dict[str, Any] = {
            "schema_version": self.schema_version,
            "width": self.width,
            "height": self.height,
            "view_box": list(self.view_box),
        }
        if self.background is not None:
            out["background"] = self.background
        if self.title is not None:
            out["title"] = self.title
        if self.description is not None:
            out["description"] = self.description
        if self.palette:
            out["palette"] = dict(sorted(self.palette.items()))
        if self.defs:
            out["defs"] = [d.to_dict() for d in self.defs]
        out["layers"] = [layer.to_dict() for layer in self.layers]
        if self.metadata:
            out["metadata"] = dict(self.metadata)
        return out

    def to_json(self, indent: int | None = 2) -> str:
        return json.dumps(self.to_dict(), indent=indent, sort_keys=False, ensure_ascii=True)

    def content_hash(self) -> str:
        canonical = json.dumps(self.to_dict(), sort_keys=True, separators=(",", ":"), ensure_ascii=True)
        return hashlib.sha256(canonical.encode("utf-8")).hexdigest()

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Scene:
        version = int(data.get("schema_version", SCENE_SCHEMA_VERSION))
        if version != SCENE_SCHEMA_VERSION:
            raise ValueError(f"Unsupported scene schema_version {version}; expected {SCENE_SCHEMA_VERSION}")
        vb_raw = data.get("view_box")
        view_box = tuple(float(v) for v in vb_raw) if vb_raw is not None else None
        layers: list[LayerNode] = []
        for item in data.get("layers", []):
            item_copy = dict(item)
            item_copy.setdefault("kind", "layer")
            node = node_from_dict(item_copy)
            if not isinstance(node, LayerNode):
                raise ValueError(f"Top-level entry in 'layers' must have kind 'layer', got {node.kind!r}")
            layers.append(node)
        defs = [def_from_dict(d) for d in data.get("defs", [])]
        return cls(
            width=float(data.get("width", 512.0)),
            height=float(data.get("height", 512.0)),
            view_box=view_box,  # type: ignore[arg-type]
            background=data.get("background"),
            title=data.get("title"),
            description=data.get("description"),
            palette={str(k): str(v) for k, v in data.get("palette", {}).items()},
            defs=defs,
            layers=layers,
            metadata=dict(data.get("metadata", {})),
            schema_version=version,
        )

    @classmethod
    def from_json(cls, text: str) -> Scene:
        return cls.from_dict(json.loads(text))
