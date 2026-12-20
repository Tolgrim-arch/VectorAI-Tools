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
    constraints: list[dict[str, Any]] = field(default_factory=list)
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

    def add_layer(
        self,
        layer_id: str,
        name: str | None = None,
        *,
        exist_ok: bool = True,
    ) -> LayerNode:
        """Create and append a layer (idempotent when exist_ok=True, matching ensure_layer)."""
        existing = self.get_layer(layer_id)
        if existing is not None:
            if not exist_ok:
                raise ValueError(
                    f"Layer {layer_id!r} already exists in scene. "
                    "Pass exist_ok=True or call scene.ensure_layer(...) to reuse it."
                )
            return existing
        layer = LayerNode(id=layer_id, name=name)
        self.layers.append(layer)
        return layer

    def to_svg(
        self,
        *,
        precision: int = 3,
        pretty: bool = True,
        include_hidden: bool = False,
    ) -> str:
        """Serialize this Scene to deterministic SVG markup."""
        from vectorai.svg.exporter import export_svg

        return export_svg(
            self,
            precision=precision,
            pretty=pretty,
            include_hidden=include_hidden,
        )

    def save_svg(
        self,
        output_path: str | Any,
        *,
        precision: int = 3,
        pretty: bool = True,
        include_hidden: bool = False,
    ) -> Any:
        """Export this Scene to an SVG file on disk and return its Path."""
        from vectorai.svg.exporter import write_svg

        return write_svg(
            self,
            output_path,
            precision=precision,
            pretty=pretty,
            include_hidden=include_hidden,
        )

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
            raise ValueError(
                f"Duplicate node id {node.id!r} in scene. "
                "Use a unique id or call scene.next_id('prefix') to allocate one."
            )
        if parent_id is not None:
            parent = self.find_node(parent_id)
            if parent is None:
                available = [n.id for n in self.iter_nodes() if isinstance(n, GroupNode)]
                raise ValueError(
                    f"Parent container {parent_id!r} not found. "
                    f"Available containers: {available[:10]}. "
                    "Create a layer with scene.add_layer(...) or a GroupNode first."
                )
            if not isinstance(parent, GroupNode):
                raise ValueError(
                    f"Target parent {parent_id!r} is a {parent.kind!r}, not a layer or group. "
                    "Pass the id of a LayerNode or GroupNode as parent_id."
                )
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
            raise ValueError(
                f"Node {node_id!r} not found in scene. "
                f"Known ids (first 10): {self.all_ids()[:10]}."
            )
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

    def _find_with_parent_transform(
        self, node_id: str
    ) -> tuple[VectorNode, GroupNode | None, Transform2D] | None:
        def _search(
            container: GroupNode, parent_world: Transform2D
        ) -> tuple[VectorNode, GroupNode, Transform2D] | None:
            c_world = parent_world.compose(container.transform)
            for child in container.children:
                if child.id == node_id:
                    return (child, container, c_world)
                if isinstance(child, GroupNode):
                    found = _search(child, c_world)
                    if found is not None:
                        return found
            return None

        identity = Transform2D.identity()
        for layer in self.layers:
            if layer.id == node_id:
                return (layer, None, identity)
            found = _search(layer, identity)
            if found is not None:
                return found
        return None

    def world_transform(self, node_id: str) -> Transform2D:
        """Return the accumulated global Transform2D of a node."""
        ctx = self._find_with_parent_transform(node_id)
        if ctx is None:
            raise ValueError(f"Node {node_id!r} not found")
        node, _, parent_world = ctx
        return parent_world.compose(node.transform)

    def world_bbox(self, node_id: str) -> BBox | None:
        """Return the geometric world bounding box of a node."""
        ctx = self._find_with_parent_transform(node_id)
        if ctx is None:
            raise ValueError(f"Node {node_id!r} not found")
        node, _, parent_world = ctx
        return node.world_bbox(parent_world)

    def visual_bbox(self, node_id: str) -> BBox | None:
        """Return the visual world bounding box including stroke width and filter margins."""
        from vectorai.model.style import FilterDef

        ctx = self._find_with_parent_transform(node_id)
        if ctx is None:
            raise ValueError(f"Node {node_id!r} not found")
        node, _, parent_world = ctx
        geom = node.world_bbox(parent_world)
        if geom is None:
            return None
        pad = 0.0
        if node.style.stroke and node.style.stroke != "none":
            sw = float(node.style.stroke_width if node.style.stroke_width is not None else 1.0)
            pad = max(pad, sw * 0.5)
        if node.style.filter:
            fid = node.style.filter.removeprefix("url(#").removesuffix(")")
            for d in self.defs:
                if isinstance(d, FilterDef) and d.id == fid:
                    pad += d.std_deviation * 2.5 + max(abs(d.dx), abs(d.dy))
        return geom.expand(pad) if pad > 0.0 else geom

    def world_anchor(self, node_id: str, anchor: str = "center") -> Any:
        """Resolve a named anchor or standard box anchor ('center', 'top_left', etc.) in world space."""
        from vectorai.model.geometry import Point2D

        ctx = self._find_with_parent_transform(node_id)
        if ctx is None:
            raise ValueError(f"Node {node_id!r} not found")
        node, _, parent_world = ctx
        combined = parent_world.compose(node.transform)
        if anchor in node.anchors:
            return combined.apply(node.anchors[anchor])
        if anchor == "pivot" and node.pivot is not None:
            return combined.apply(node.pivot)
        bbox = node.world_bbox(parent_world)
        if bbox is None:
            raise ValueError(f"Node {node_id!r} has no visible bounding box for anchor {anchor!r}")
        named = {
            "center": Point2D(bbox.cx, bbox.cy),
            "pivot": Point2D(bbox.cx, bbox.cy),
            "top_left": Point2D(bbox.min_x, bbox.min_y),
            "top_center": Point2D(bbox.cx, bbox.min_y),
            "top_right": Point2D(bbox.max_x, bbox.min_y),
            "left_center": Point2D(bbox.min_x, bbox.cy),
            "right_center": Point2D(bbox.max_x, bbox.cy),
            "bottom_left": Point2D(bbox.min_x, bbox.max_y),
            "bottom_center": Point2D(bbox.cx, bbox.max_y),
            "bottom_right": Point2D(bbox.max_x, bbox.max_y),
        }
        if anchor not in named:
            raise ValueError(f"Unknown anchor {anchor!r} on node {node_id!r}")
        return named[anchor]

    def subtree_ids(self, node_id: str) -> set[str]:
        """Return the set of IDs containing node_id and all its descendants."""
        node = self.find_node(node_id)
        if node is None:
            raise ValueError(f"Node {node_id!r} not found")
        out: set[str] = set()

        def _collect(n: VectorNode) -> None:
            out.add(n.id)
            if isinstance(n, GroupNode):
                for c in n.children:
                    _collect(c)

        _collect(node)
        return out

    def select(
        self,
        *,
        node_id: str | None = None,
        name: str | None = None,
        group: str | None = None,
        tag: str | None = None,
        kind: str | None = None,
        layer: str | None = None,
    ) -> list[dict[str, Any]]:
        """Query only the relevant nodes without dumping the full scene into context."""
        allowed_ids: set[str] | None = None
        if group is not None:
            allowed_ids = self.subtree_ids(group)
        if layer is not None:
            layer_ids = self.subtree_ids(layer)
            allowed_ids = layer_ids if allowed_ids is None else (allowed_ids & layer_ids)

        results: list[dict[str, Any]] = []

        def _walk(node: VectorNode, parent_id: str | None, parent_world: Transform2D) -> None:
            combined = parent_world.compose(node.transform)
            match = True
            if allowed_ids is not None and node.id not in allowed_ids:
                match = False
            if node_id is not None and node.id != node_id:
                match = False
            if name is not None and (node.name is None or name.lower() not in node.name.lower()):
                match = False
            if tag is not None and tag not in node.tags:
                match = False
            if kind is not None and node.kind != kind:
                match = False

            if match:
                wb = node.world_bbox(parent_world)
                vb = self.visual_bbox(node.id)
                results.append(
                    {
                        "id": node.id,
                        "name": node.name,
                        "kind": node.kind,
                        "parent_id": parent_id,
                        "tags": list(node.tags),
                        "visible": node.visible,
                        "pivot": node.pivot.to_list() if node.pivot is not None else None,
                        "anchors": {k: v.to_list() for k, v in sorted(node.anchors.items())},
                        "world_bbox": wb.to_dict() if wb is not None else None,
                        "visual_bbox": vb.to_dict() if vb is not None else None,
                        "style": node.style.to_dict(),
                    }
                )
            if isinstance(node, GroupNode):
                for child in node.children:
                    _walk(child, node.id, combined)

        identity = Transform2D.identity()
        for lyr in self.layers:
            _walk(lyr, None, identity)
        return results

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
        if self.constraints:
            out["constraints"] = list(self.constraints)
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
            constraints=list(data.get("constraints", [])),
            metadata=dict(data.get("metadata", {})),
            schema_version=version,
        )

    @classmethod
    def from_json(cls, text: str) -> Scene:
        return cls.from_dict(json.loads(text))
