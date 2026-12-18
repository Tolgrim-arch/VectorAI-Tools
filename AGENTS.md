# AGENTS.md

`VectorAI-Tools` is a deterministic, offline-capable Python CLI and vector scene engine for autonomous AI coding agents. Do **not** build chatbots, web UIs, servers, human editors, or mandatory AI API integrations.

## Discover On Demand (Low-Token)
Pass `--json --compact` on any command for single-line machine-readable output:
- CLI tree & error codes: `vectorai commands --json --compact` (or `vectorai commands <cmd> --json --compact`)
- Recipe & edit op schema: `vectorai schema [op] --json --compact`
- Minimal runnable examples: `vectorai examples [name] --json --compact`
- Artistic skills (load only what you need): `vectorai skills list --json --compact`, `vectorai skills recommend "<task>" --json`, `vectorai skills read <name> [--section 1..7]`
- Environment check: `vectorai doctor --json --compact`

## Autonomous Workflow (10-Step Loop)
**Interpret → Plan → Build → Render → Observe → Identify defects → Fix → Re-render → Validate → Deliver**

1. **Create / Build:** Author a deterministic recipe (`vectorai create`, `vectorai render`) or run multi-step pipelines in one call via `vectorai batch manifest.json --json --compact`. Assign semantic persistent `id`s to every part.
2. **Observe Visually:** Never trust SVG syntax alone. Render PNG previews (`vectorai preview --sheet`, `--view silhouette|wireframe|nodes|bboxes|grayscale`, `--target <id>`, `--region x,y,w,h`, `--bg light|dark|checker|transparent`, `vectorai contact-sheet`).
3. **Inspect & Edit Incrementally:** Query slices (`vectorai query`), run diagnostics (`vectorai inspect`, `vectorai validate`, `vectorai critique`), patch only offending `node_id`s (`vectorai edit` / `vectorai project commit`), and verify changes with `vectorai preview --against prev.scene.json --diff-map` and `vectorai diff`.
4. **Export:** Deliver clean SVG/PNG/scene via `vectorai export source -o out.svg --optimize --json --compact`.

### Validation, Budgets & Honesty
- Separate **technical validation** (`validate`, `inspect`) from **artistic/multimodal evaluation** (`preview`, `critique`, `contact-sheet`). Respect intentional stylistic choices.
- Cap refinement at **3–5 localized passes** per milestone (pivot strategy after 2 failed attempts on the same flaw). Never loop infinitely; report real limitations honestly instead of claiming perfection.

## Engineering & Git Rules
- Keep core stdlib-only (`dependencies = []`), deterministic, non-interactive, and cross-platform; fix missing primitives in the engine with tests (`ruff check` + `pytest`) instead of one-off scripts.
- Use feature branches + Pull Requests into `main` with trailers:
  ```text
  Co-authored-by: Claude <noreply@anthropic.com>
  Co-authored-by: Codex <noreply@openai.com>
  ```
