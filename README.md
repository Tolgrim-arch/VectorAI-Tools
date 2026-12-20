# VectorAI-Tools

**A deterministic Python CLI and vector scene engine that empowers AI coding agents to design, inspect, incrementally edit, and export standard SVG illustrations autonomously.**

VectorAI-Tools is built for AI agents such as **ChatGPT Codex**, **Claude Code**, **GitHub Copilot**, and **Google Antigravity**. The human describes what they want in natural language; the external agent supplies the creative intelligence, while `VectorAI-Tools` supplies deterministic vector geometry, perceptual color/composition analysis, visual PNG inspection, structured diagnostics, and production export—with **zero mandatory runtime dependencies**, **no chatbot**, **no web GUI**, and **no external AI APIs**.

---

## Visual Portfolio

### Commercial Motion Graphics & Character Animation (9:16 Vertical)

`VectorAI-Tools` includes **Commercial Motion Engine v2**—a deterministic timeline, kinetic typography, stateless vector particle, universal path morphing, OKLab color-transition, and declarative mascot rigging engine that compiles directly to both **GIF/MP4** and seekable **HyperFrames HTML**:

<p align="center">
  <a href="examples/hyperframes_tolgrim_6planos_mascot/tolgrim_6planos_mascot.gif">
    <img src="examples/hyperframes_tolgrim_6planos_mascot/tolgrim_6planos_mascot.gif" alt="6-Plane Dynamic Commercial Spot with Walking Lineless Mascot created with VectorAI-Tools" width="320" />
  </a>
</p>

<p align="center">
  <a href="examples/hyperframes_tolgrim_6planos_mascot/tolgrim_6planos_mascot.gif"><strong>Animated GIF (9:16)</strong></a> ·
  <a href="examples/hyperframes_tolgrim_6planos_mascot/index.html"><strong>Seekable HyperFrames HTML</strong></a> ·
  <a href="examples/hyperframes_tolgrim_6planos_mascot/scene.json"><strong>Scene JSON</strong></a> ·
  <a href="examples/hyperframes_tolgrim_6planos_mascot/timeline.json"><strong>Timeline v2 JSON</strong></a>
</p>

### Character Illustration & Scene Composition (100% Pure Vector SVG, Lineless Style)

`VectorAI-Tools` excels at **creating expressive characters in general**—combining layered anatomy, stylized hair, detailed eyes, and full architectural environments in a clean **lineless vector** aesthetic. Authored from scratch from a natural-language description, visually inspected with `vectorai preview`, and iteratively refined with **zero diagnostic errors** and **zero embedded rasters**:

<p align="center">
  <a href="portfolio/svg/character_japanese_office.svg">
    <img src="portfolio/svg/character_japanese_office.svg" alt="Lineless Vector Character in a Traditional Japanese Office created with VectorAI-Tools" width="380" />
  </a>
</p>

<p align="center">
  <a href="portfolio/svg/character_japanese_office.svg"><strong>View Native SVG</strong></a> ·
  <a href="portfolio/previews/character_japanese_office.png"><strong>High-Res PNG (1024×1280)</strong></a> ·
  <a href="portfolio/recipes/character_japanese_office.recipe.json"><strong>Deterministic Recipe JSON</strong></a>
</p>

### Diverse Original Portfolio

All illustrations below were authored from scratch as deterministic, editable `VectorAI-Tools` recipes (`portfolio/recipes/`), exported to pure standard SVG (`portfolio/svg/`), audited for zero errors, and visually refined via PNG preview inspection:

![VectorAI-Tools Original Portfolio Showcase](portfolio/previews/portfolio_showcase.png)

| Illustration | Style & Focus | Source Recipe | Standard SVG | PNG Preview |
| :--- | :--- | :--- | :--- | :--- |
| **Character in Traditional Office** | Lineless character illustration, layered hair & braid, expressive eyes, shoji & sunlit office backdrop | [`character_japanese_office.recipe.json`](portfolio/recipes/character_japanese_office.recipe.json) | [`character_japanese_office.svg`](portfolio/svg/character_japanese_office.svg) | [`character_japanese_office.png`](portfolio/previews/character_japanese_office.png) |
| **Nocturnal Coastal Lighthouse** | Atmospheric twilight gradients, volumetric light beams, crescent path, coastal silhouettes | [`nocturnal_lighthouse.recipe.json`](portfolio/recipes/nocturnal_lighthouse.recipe.json) | [`nocturnal_lighthouse.svg`](portfolio/svg/nocturnal_lighthouse.svg) | [`nocturnal_lighthouse.png`](portfolio/previews/nocturnal_lighthouse.png) |
| **Botanical Glass Terrarium** | Editorial organic foliage, faceted brass frame, translucent glass speculars, pebble strata | [`botanical_terrarium.recipe.json`](portfolio/recipes/botanical_terrarium.recipe.json) | [`botanical_terrarium.svg`](portfolio/svg/botanical_terrarium.svg) | [`botanical_terrarium.png`](portfolio/previews/botanical_terrarium.png) |
| **Alpine Mechanical Chronograph** | Metallic brushed steel gradients, radial array indices, sunburst dial, beveled hands | [`alpine_chronograph.recipe.json`](portfolio/recipes/alpine_chronograph.recipe.json) | [`alpine_chronograph.svg`](portfolio/svg/alpine_chronograph.svg) | [`alpine_chronograph.png`](portfolio/previews/alpine_chronograph.png) |
| **Isometric Espresso Station** | 30° isometric product architecture, walnut/steel/brass material planes, steam curves | [`isometric_espresso.recipe.json`](portfolio/recipes/isometric_espresso.recipe.json) | [`isometric_espresso.svg`](portfolio/svg/isometric_espresso.svg) | [`isometric_espresso.png`](portfolio/previews/isometric_espresso.png) |

---

## Installation

Core geometry, scene modeling, recipe execution, SVG export, hardened SVG import, color math, diagnostics, and native Vector PDF 1.4 require **Python 3.11+ standard library only** (`dependencies = []`).

```bash
# Core engine (pure Python stdlib, offline-capable)
pip install -e .

# Recommended: add fast PNG visual inspection (resvg-py + Pillow)
pip install -e ".[preview]"

# Optional: add exact boolean geometry & contour offsetting (shapely)
pip install -e ".[boolean]"

# Full toolchain (preview + boolean + dev)
pip install -e ".[all]"
```

Verify your environment at any time:

```bash
vectorai doctor --json --compact
```

---

## Autonomous AI Agent Integration

`VectorAI-Tools` is designed so an AI agent with zero prior knowledge of the codebase can discover, learn, and operate it autonomously with minimal token overhead:

```bash
# 1. Discover the entire CLI tree, flags, and exit codes in minified single-line JSON
vectorai commands --json --compact

# 2. Inspect any recipe or edit operation schema on demand
vectorai schema --json --compact
vectorai schema radial_array --json --compact

# 3. Inspect minimal runnable examples (works offline)
vectorai examples --json --compact
vectorai examples minimal-icon --copy icon.recipe.json --json --compact

# 4. Load only the artistic domain skill needed for the task (27 specialized skills)
vectorai skills list --json --compact
vectorai skills recommend "expressive character hands" --json --compact
vectorai skills read hands-feet --section 1 --json --compact

# 5. Execute multi-step pipelines in a single CLI invocation
vectorai batch pipeline.json --json --compact
```

See [`AGENTS.md`](AGENTS.md) for the concise 10-step autonomous workflow (`Interpret → Plan → Build → Render → Observe → Identify defects → Fix → Re-render → Validate → Deliver`).

---

## Demonstrated Capabilities

- **Universal Vector Geometry Engine (`vectorai/geometry/`)**: Primitives, quadratic/cubic Béziers, Catmull-Rom splines, variable-width strokes, corner rounding/chamfering, boolean union/difference/intersection/XOR, contour offsetting, symmetry, radial/path arrays, lattice/control-point deformation, shape morphing, organic procedural contours, and individual node/handle editing.
- **Versioned Scene & Project System (`vectorai/model/`, `vectorai/project/`)**: Persistent semantic IDs, hierarchical layers/groups, local/global transforms, anchor constraints, scoped atomic transactions (automatic rollback on out-of-scope edits), undo/redo history, semantic `diff`, low-token `query`, and hardened SVG import (`vectorai/svg/security.py` blocks XXE/DTD entity bombs, depth/size DoS, `<script>`, event handlers, and `javascript:` URIs).
- **Artistic Craftsmanship (`vectorai/art/`)**: Tapered/pressure-simulated strokes, cel shading, directional/rim lighting, contact/cast shadows, ambient occlusion approximations, procedural hatching/stippling/textures, isometric/orthographic/perspective projections, skeletal/volume construction, and composable material builders.
- **Perceptual Color & Composition (`vectorai/color/`, `vectorai/inspect/composition.py`)**: RGB, HSL, HSV, OKLab, and OKLCH spaces, chromatic harmonies, lighting ramps, tonal plane separation, WCAG contrast, sRGB gamut mapping, visual hierarchy, balance, negative space, tangent detection, and multi-size legibility—distinguishing objective defects from intentional stylistic choices.
- **27 Selective Artistic Skills (`vectorai/skills/`)**: Modular on-demand guides covering fundamentals, anatomy, faces, hands/feet, hair/clothing, animals, creatures, character design, anime/manga, cartoon/chibi, realism, icons, logos, UI, game assets, weapons, vehicles, architecture, nature, isometric, abstract, lettering, infographics, VFX, animation, color/lighting, and critique.
- **Visual Inspection & Structured Diagnostics (`vectorai/preview/`, `vectorai/inspect/`)**: PNG previews with `--view normal|silhouette|wireframe|nodes|bboxes|grayscale`, `--target <id>` isolation, `--region x,y,w,h` vector zoom, light/dark/checker/transparent backdrops, 4-panel `--against --diff-map` visual diffs, `contact-sheet` grids, and persistent `node_id` diagnostics.
- **Professional Export System (`vectorai/export/`)**: Target profiles (`browser`, `web-ui`, `icon`, `game`, `print`, `editor` with Inkscape labels), lossless production optimization with pixel-diff perceptual verification (`--verify-optimization`), offline `--text-to-paths`, native Vector PDF 1.4, CSS `@keyframes` & SMIL animated SVG, PNG frame sequences, sprite sheets with JSON UV metadata, and multi-size/color variant batches. See [`docs/EXPORT_COMPATIBILITY.md`](docs/EXPORT_COMPATIBILITY.md).

---

## Rigorous A/B Benchmarking

`VectorAI-Tools` includes a scientifically honest A/B benchmark suite (`vectorai benchmark`) comparing **Condition A** (agent writing raw SVG directly) against **Condition B** (same model using `VectorAI-Tools`) under identical time, token, and iteration budgets across **18 unseen progressive-difficulty categories**:

- Strict separation between **automated objective metrics** (SVG validity, editability, compatibility, geometric precision, novelty guard, budget compliance) and an **11-criterion independent visual/human rubric** (1–5 scale, never auto-filled).
- Randomized blinded X/Y review sheets (`vectorai benchmark sheet --blind`) showing Normal, Silhouette, and Grayscale views.
- Append-only logging that **preserves all failures and poor results** and maps recurring defects into an actionable improvement backlog.

See [`docs/BENCHMARKS.md`](docs/BENCHMARKS.md) for the full protocol.

---

## Known Limitations & Honest Scope

We deliberately document real boundaries rather than claiming universal perfection:

1. **Multimodal Visual Inspection Remains Essential**: Automated diagnostics verify structural and technical soundness, not artistic beauty or anatomical truth. Agents without multimodal vision cannot visually verify proportions, expressions, or silhouette appeal on their own.
2. **Native Vector PDF 1.4 Scope**: The dependency-free PDF exporter supports solid fills, strokes, opacity, Bézier curves, transforms, and outlined text, but does not natively encode SVG gradients, filters, masks, or patterns (it reports explicit compatibility warnings and recommends Inkscape/CairoSVG or high-DPI PNG when those effects are used).
3. **Offline Text-to-Paths Outlines**: `--text-to-paths` uses a deterministic built-in geometric vector stroke glyph set (printable ASCII + Spanish/Latin accents) so it works offline without system fonts; for custom typographic fonts (serif/display kerning and TrueType hinting), convert text in Inkscape or a dedicated font shaper.
4. **External Renderer Differences**: SVG filters, blend modes, and SMIL animations vary across browsers, vector editors, and game engines. Use `vectorai export --profile <target>` and consult [`docs/EXPORT_COMPATIBILITY.md`](docs/EXPORT_COMPATIBILITY.md).

---

## Development & License

```bash
ruff check vectorai tests
python3 -m pytest -v
```

Licensed under the **MIT License** — see [`LICENSE`](LICENSE).