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

## Agent Workflow
1. Discover capabilities: `vectorai commands --json` / `vectorai schema --json` / `vectorai doctor --json`.
2. Author, extend, or import (`vectorai import in.svg -o scene.json`) a scene/recipe (`schema_version: 1`).
3. Validate before exporting: `vectorai validate recipe.json --json`.
4. Render SVG and inspect structurally & visually: `vectorai render recipe.json -o out.svg --scene-out out.scene.json --json`, `vectorai inspect out.scene.json --nodes --json`, and `vectorai preview out.scene.json -o review.png --sheet --json`.
5. Refine incrementally and verify diffs: `vectorai edit out.scene.json --patch patch.json -o out.svg --scene-out out.scene.json --json` and `vectorai preview out.scene.json --against prev.scene.json -o diff.png --json`.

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
