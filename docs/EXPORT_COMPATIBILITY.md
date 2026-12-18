# SVG & Export Compatibility Matrix

VectorAI-Tools prioritizes **standard, editable, self-contained SVG** with zero embedded rasters and zero remote dependencies. Because external renderers implement different subsets of the SVG 1.1/2.0 specifications, VectorAI-Tools does **not** promise universal feature parity across every target—instead it audits compatibility and recommends deterministic alternatives.

## Target Support Matrix

| Feature | Modern Browsers (Chrome/Firefox/Safari) | Inkscape / Vector Editors | Game Engines (Godot/Unity/Phaser) | Native Vector PDF 1.4 (`--format pdf`) | Recommended Alternative |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Basic shapes & Bézier paths | Full | Full | Via SVG plugin or PNG | Full | — |
| Affine transforms & groups | Full | Full | Via SVG plugin or PNG | Full | — |
| Solid fills, strokes, opacity | Full | Full | Via PNG / sprite sheet | Full | — |
| Linear & radial gradients | Full | Full | Partial (prefer PNG) | Partial (warned) | Export high-DPI PNG or convert SVG via Inkscape/CairoSVG for PDF |
| Live `<text>` elements | Font-dependent | Font-dependent | Font-dependent | Requires outlines | Pass `--text-to-paths` for portable vector glyph paths |
| `<clipPath>` | Full | Full | Partial | Partial | Flatten with `boolean` (`intersection`) when strict portability is needed |
| `<mask>` / `<pattern>` | Full | Full | Limited | Not native (warned) | Bake with boolean geometry or export transparent PNG |
| SVG `<filter>` (blur/shadow) | Full (minor engine diffs) | Full | Rarely supported | Not native (warned) | Use vector cel-shading/gradients or export PNG |
| CSS `@keyframes` animation | Full | Ignored | Ignored | Static only | Export `--format frames` (PNG sequence) or `--format spritesheet` |
| SMIL `<animate*>` animation | Broad (browsers) | Ignored | Ignored | Static only | Prefer `--anim-mode css` for web; `frames`/`spritesheet` for games |
| Embedded raster `<image>` | Supported | Supported | Supported | — | **Disallowed** by VectorAI-Tools export audit (keep pure vectors) |

## Export Profiles (`--profile`)

- `browser`: Production-optimized SVG, CSS `@keyframes` animations, no external URLs.
- `web-ui`: Compact inline-ready SVG (`precision=2`), strips editor metadata.
- `icon`: Compact SVG with `--text-to-paths` enabled by default; ideal with `--sizes 16,24,32,64,128`.
- `game`: Transparent PNGs, animation frame sequences, and sprite sheets with JSON UV metadata.
- `print`: High-precision (`precision=4`) vector PDF or outlined SVG with `--text-to-paths` enabled by default.
- `editor`: Pretty-printed editable SVG preserving semantic IDs, `data-name`, and `inkscape:label` / `inkscape:groupmode="layer"`.
