# AGENTS.md

`VectorAI-Tools` is a deterministic, offline-capable Python CLI and vector scene engine for autonomous AI coding agents. Do **not** build chatbots, web UIs, servers, human editors, or mandatory AI API integrations.

## Canonical Project Context (Read On Demand)
Consult these canonical docs before planning or modifying the engine (do not duplicate them):
- Vision & constraints: `docs/PROJECT_VISION.md`
- Default art direction (**professional lineless flat art**): `docs/ART_DIRECTION.md`
- Active phase & completion log: `docs/DEVELOPMENT_STATUS.md`
- Permanent roadmap (`PHASE 00`–`PHASE 10`) & phase-closure convention: `docs/DEVELOPMENT_ROADMAP.md`
- Known issues & open investigations: `docs/KNOWN_ISSUES.md`
- Historical independent benchmark findings: `docs/BENCHMARK_FINDINGS.md`

Always update `docs/DEVELOPMENT_STATUS.md` (and `docs/KNOWN_ISSUES.md` when applicable) upon completing a roadmap phase. Start the next phase only under explicit authorization (a standing authorization for PHASE 05–10 is recorded in `docs/DEVELOPMENT_ROADMAP.md`); keep `docs/AUTONOMOUS_DEVELOPMENT_LOG.md` current as a recovery checkpoint.

## Discover On Demand (Low-Token)
Pass `--json --compact` on any command for single-line machine-readable output:
- CLI tree & error codes: `vectorai commands --json --compact` (or `vectorai commands <cmd> --json --compact`)
- Live Python API & signatures: `vectorai api [Symbol] --json --compact` (or `import vectorai as va`)
- Recipe & edit op schema: `vectorai schema [op] --json --compact`
- Minimal runnable examples: `vectorai examples [name] --json --compact`
- Artistic skills (load only what you need): `vectorai skills list --json --compact`, `vectorai skills recommend "<task>" --json`, `vectorai skills read <name> [--section 1..7]`
- Environment check: `vectorai doctor --json --compact`

## Autonomous Workflow (10-Step Loop)
**Interpret → Plan → Build → Render → Observe → Identify defects → Fix → Re-render → Validate → Deliver**

1. **Preproduction (Internal — Zero Human Forms):** For ambiguous or audiovisual briefs, autonomously infer an internal `CreativeBrief`, `StyleBible`, and multi-shot `Storyboard` (`vectorai/art/preproduction.py`, `vectorai/art/storyboard.py`) and load only relevant skills via `vectorai skills recommend "<task>" --json --compact`. Only ask the human if essential factual info cannot be responsibly inferred.
2. **Create / Build:** Author deterministic scenes/recipes (`vectorai create`, `vectorai render`, `vectorai batch`) or multi-shot `Storyboard`s with persistent semantic `id`s.
3. **Observe Visually:** Never trust SVG syntax alone. Render PNG previews (`vectorai preview --sheet`, `--view silhouette|wireframe|nodes|bboxes|grayscale`, `vectorai contact-sheet`) or per-shot contact sheets (`review_animation_frames`).
4. **Inspect & Adversarial Self-Critique:** Run objective diagnostics (`validate`, `inspect`, `audit_storyboard_shots`, `compare_python_vs_hyperframes` when exporting HyperFrames). Separate **objective errors** from **contextual heuristics** (respect justified stylistic exceptions). Before delivering, critically identify the weakest visual/narrative flaw and fix it.
5. **Export:** Deliver clean SVG/PNG/GIF/MP4/HyperFrames via `vectorai export` or `vectorai motion`.

### Validation, Budgets & Honesty
- Never invent fake numeric artistic quality scores. Distinguish technical validation from multimodal artistic judgment.
- Cap refinement at **3–5 localized passes** per milestone (pivot strategy after 2 failed attempts on the same flaw). Report real limitations and parity gaps honestly.

## Engineering & Git Rules
- Keep core stdlib-only (`dependencies = []`), deterministic, non-interactive, and cross-platform; fix missing primitives in the engine with tests (`ruff check` + `pytest`) instead of one-off scripts.
- Use feature branches + Pull Requests into `main` with trailers:
  ```text
  Co-authored-by: Claude <noreply@anthropic.com>
  Co-authored-by: Codex <noreply@openai.com>
  ```
