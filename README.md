# VectorAI-Tools

**A deterministic Python CLI and vector scene engine built for AI coding agents.**

`VectorAI-Tools` empowers agents such as ChatGPT Codex, Claude Code, GitHub Copilot, and Google Antigravity to design, build, inspect, incrementally refine, and export standard SVG vector graphics autonomously—without prefabricated templates, fixed art styles, or external services.

## Why VectorAI-Tools?

Writing raw SVG strings by hand is brittle, token-heavy, and hard to edit incrementally. `VectorAI-Tools` gives agents:

- **Structured Vector Scene Model** (`vectorai.model`): Layers, groups, standard primitives (`rect`, `circle`, `ellipse`, `line`, `polyline`, `polygon`, `path`, `text`), 2D affine transforms, palette tokens, gradients, and clip paths with stable node IDs.
- **High-Level & Low-Level Geometry**: Compose raw SVG paths alongside deterministic builders (`regular_polygon`, `star`, `arc`, `smooth_curve`), spatial composition (`align`, `distribute`, `fit_to_viewbox`, `mirror`, `linear_array`, `grid_array`, `radial_array`), and optional boolean/offset geometry (`boolean`, `offset`).
- **Reproducible Recipes & Incremental Editing** (`vectorai.recipe`): Versioned JSON recipes with `extends` chaining and targeted edit operations (`update`, `restyle`, `transform`, `reorder`, `clone`, `remove`) so agents fix details without rewriting whole illustrations.
- **Visual Preview & Review Sheets** (`vectorai.preview`): Rasterize scenes to PNG with light/dark/checkerboard backdrops, coordinate grids, bounding boxes, node ID overlays, and Before/After diff sheets (`--against`).
- **Standard SVG Import & Export** (`vectorai.svg`): Export deterministic SVG 1.1/2.0 and import existing SVGs into editable `.scene.json` documents.
- **Agent-Optimized CLI** (`vectorai.cli`): Live parser introspection (`vectorai commands --json`), schema inspection (`vectorai schema --json`), fuzzy field linting, stdin (`-`) support, and predictable JSON contracts + exit codes (`0`, `1`, `2`).
- **Structured Diagnostics** (`vectorai.inspect`): Spatial bounding boxes, viewport overflow detection, degenerate geometry checks, unused/missing `defs`, and deterministic SHA-256 content hashes.
- **Zero Mandatory Runtime Dependencies**: Pure Python 3.11+ standard library for the core engine; optional `[preview]` (`resvg-py`, `Pillow`) and `[boolean]` (`shapely`) extras.

## Quickstart

Requires **Python 3.11+**.

```bash
git clone https://github.com/Tolgrim-arch/VectorAI-Tools.git
cd VectorAI-Tools
python -m pip install -e ".[all,dev]"

# Discover CLI commands and recipe operations as JSON
vectorai commands --json
vectorai schema --json

# Render an example recipe to standard SVG + canonical scene JSON
vectorai render examples/mechanical_gear.recipe.json -o build/gear.svg --scene-out build/gear.scene.json --json

# Generate a 3-panel visual review sheet (Light / Dark / Annotated)
vectorai preview examples/mechanical_gear.recipe.json -o build/gear_review.png --sheet --json

# Inspect bounds, colors, and diagnostic issues
vectorai inspect build/gear.scene.json --nodes --json

# Apply an incremental edit and compare Before/After visually
vectorai edit examples/geometric_emblem.recipe.json --patch examples/geometric_emblem_patch.recipe.json -o build/emblem_v2.svg --json
vectorai preview examples/geometric_emblem_patch.recipe.json --against examples/geometric_emblem.recipe.json -o build/emblem_diff.png --json
```

## CLI Commands

| Command | Purpose |
| :--- | :--- |
| `vectorai init` | Scaffold a starter recipe JSON file |
| `vectorai validate` | Validate a recipe/scene/SVG and report lint + diagnostic issues |
| `vectorai render` | Execute a recipe/scene and export deterministic standard SVG |
| `vectorai preview` | Render PNG previews or 3-panel visual review/comparison sheets |
| `vectorai import` | Import a standard SVG file into an editable `.scene.json` |
| `vectorai edit` | Apply incremental edit ops to an existing scene, recipe, or SVG |
| `vectorai inspect` | Compute bounding boxes, viewport coverage, and diagnostics |
| `vectorai schema` | Inspect the recipe schema and individual op specifications |
| `vectorai commands` | Introspect the live CLI parser (`--json`, `--recursive`) |
| `vectorai doctor` | Check Python environment and optional preview/boolean backends |

## Repository Structure

```text
vectorai/
├── model/      # Geometry, transforms, styles, scene graph nodes, boolean/offset ops
├── svg/        # Deterministic standard SVG exporter & importer
├── preview/    # Pluggable PNG rasterizer, diagnostic overlays, review sheets
├── recipe/     # Schema, extensible op registry, composition ops, reproducible runner
├── inspect/    # Structured spatial & structural diagnostics
└── cli/        # Agent-first CLI and live parser discovery
skills/         # Foundation for future specialized artistic skills
examples/       # Reproducible declarative, boolean, and incremental patch recipes
tests/          # Automated pytest suite
```

## Development

```bash
pytest
ruff check vectorai tests
```

## License

MIT — see [LICENSE](LICENSE).