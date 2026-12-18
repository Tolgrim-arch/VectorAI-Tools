# AGENTS.md

## Mission
`VectorAI-Tools` is a deterministic Python CLI and vector scene engine designed so AI coding agents (ChatGPT Codex, Claude Code, GitHub Copilot, Google Antigravity) can design, build, inspect, incrementally edit, and export standard SVG graphics autonomously.

Do **not** build a chatbot, web frontend, server, human GUI editor, or mandatory AI API integration. The external agent supplies the intelligence; `VectorAI-Tools` supplies deterministic vector craftsmanship.

## Core Principles
- **Unlimited Creative Freedom:** Never impose a fixed artistic style or rely on prefabricated art templates. Provide general-purpose, composable low-level and high-level geometric primitives.
- **Deterministic & Reproducible:** Identical recipes must produce byte-identical SVG and scene JSON outputs.
- **Incremental Editing First:** Prefer targeted mutations (`update`, `restyle`, `transform`, `reorder`, `clone`, `remove`, `extends`) over regenerating an entire illustration.
- **Low Token & Context Cost:** Discover the live CLI via `vectorai commands --json` and recipe operations via `vectorai schema [op] --json` instead of reading source files.
- **Standard SVG Compatibility:** Emit clean, valid SVG 1.1/2.0 with zero external service dependencies.

## Mandatory Recommended Agent Workflow
Follow this 10-step closed loop for every illustration task:

**Interpret → Plan → Build → Render → Observe → Identify defects → Fix → Re-render → Validate → Deliver**

1. **Interpret:** Parse the user's request (subject, style, proportions, mood, constraints, target size/aspect ratio). Load only the relevant domain skills via `vectorai skills list --json` and `vectorai skills show <name>`.
2. **Plan:** Discover capabilities (`vectorai commands --json`, `vectorai schema [op] --json`) and outline semantic groups, layers, palette, and lighting before writing geometry.
3. **Build:** Author or extend a deterministic recipe (`schema_version: 1`) or import an existing SVG (`vectorai import in.svg -o scene.json`). Assign persistent, semantic `id`s to every structural part.
4. **Render:** Export both SVG and scene JSON (`vectorai render recipe.json -o out.svg --scene-out out.scene.json --json`) and generate PNG inspection renders (`vectorai preview out.scene.json -o review.png --sheet --json`).
5. **Observe:** Visually inspect the rendered PNGs directly (never declare success solely because the SVG is syntactically valid). Use targeted views when needed:
   - Views: `--view silhouette | wireframe | nodes | bboxes | grayscale | normal`
   - Isolation & zoom: `--target <node_id>`, `--region x,y,w,h`
   - Backdrops: `--bg light | dark | checker | transparent`
   - Multi-size / evaluation sheet: `--eval` or `vectorai contact-sheet a.json b.json -o grid.png`
6. **Identify defects:** Combine structured diagnostics (`vectorai inspect out.scene.json --nodes --json`, `vectorai compose out.scene.json --json`) with visual critique (proportions, anatomy, silhouette clarity, tangents, contrast, alignment).
7. **Fix:** Apply localized incremental edits (`vectorai edit out.scene.json --patch patch.json ...`) targeting only offending `node_id`s—do not rebuild unrelated geometry.
8. **Re-render:** Generate an updated PNG and a visual diff map (`vectorai preview out.scene.json --against prev.scene.json --diff-map -o diff.png --json`) to confirm the fix improved the target area without regressions.
9. **Validate:** Confirm zero technical errors (`vectorai validate`, `vectorai inspect`) and acceptable visual quality across sizes/backgrounds.
10. **Deliver:** Present the final SVG (and PNG preview when helpful) cleanly.

### Technical Validation vs. Artistic Evaluation
- **Technical validation** (`validate`, `inspect`) verifies objective structural integrity: valid XML/SVG export, resolved `defs`/`<use>` references, non-degenerate paths, no unintended clipping/invisibility/overflow, precision, and reasonable complexity.
- **Artistic & multimodal evaluation** (`preview --view ...`, `--eval`, `--diff-map`, `contact-sheet`, `compose`) evaluates semantic accuracy, anatomy, silhouette readability, tonal hierarchy, color harmony, and stylistic fidelity. A technically valid SVG can still be artistically wrong; always inspect visually when multimodal vision is available.
- Respect intentional stylistic choices (asymmetry, monochrome palettes, stylized proportions) and distinguish them from objective defects.

### Iteration Budgets & Honest Limitation Reporting
- **Cap refinement loops:** Spend at most **3–5 localized correction passes** per milestone (and pivot construction strategy if 2 consecutive attempts fail to resolve the same structural defect). Never enter infinite self-correction loops.
- **Report limitations honestly:** If a raster backend is missing, multimodal visual inspection is unavailable, or a requested level of complexity/detail cannot be reliably verified or achieved within budget, explicitly communicate that limitation to the user instead of claiming the result is perfect.

## Engineering Standards
- **SOLID / DRY / KISS:** Keep scene modeling (`vectorai.model`), SVG export (`vectorai.svg`), recipe execution (`vectorai.recipe`), diagnostics (`vectorai.inspect`), and CLI (`vectorai.cli`) strictly decoupled.
- **Open/Closed Operations:** Add new geometric builders or edit ops via `@register_op` + `OP_SPECS` without modifying the core runner loop.
- **Minimal Dependencies:** Keep the core engine dependency-free (Python 3.11+ stdlib). Add optional extras only when justified by real needs (e.g., raster preview backends).
- **Zero Workarounds:** When a task exposes a missing primitive, diagnostic blind spot, or CLI friction, fix it in `VectorAI-Tools` with automated tests rather than writing one-off scripts.
- **Verification:** Always run `pytest` and `ruff check` before finishing changes.

## Git & GitHub Workflow
- Use feature branches and Pull Requests targeting `main` whenever delivering new systems or enhancements.
- Include the following trailers in every commit:
  ```text
  Co-authored-by: Claude <noreply@anthropic.com>
  Co-authored-by: Codex <noreply@openai.com>
  ```
