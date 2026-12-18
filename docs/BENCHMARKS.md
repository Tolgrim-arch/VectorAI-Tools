# VectorAI-Tools Rigorous A/B Benchmark Methodology

This benchmark suite measures whether **VectorAI-Tools** produces real artistic and technical improvements over an AI agent writing raw SVG directly—without cherry-picking, synthetic inflation, or unverified claims.

## Experimental Design

- **Condition A (Baseline):** AI agent generates raw SVG directly from code.
- **Condition B (Treatment):** The **exact same model** solves the **exact same prompt** using `VectorAI-Tools`.
- **Controlled Budgets:** Both conditions share identical limits per task for wall-clock time (`max_seconds`), token budget (`max_tokens`), and refinement passes (`max_iterations`).
- **18 Progressive Unseen Categories (Tiers 1–5):** Every prompt is novel and absent from `examples/`, `skills/`, and repo recipes. An automated SHA-256 novelty guard flags any reuse of repository assets.

## Strict Separation of Metrics

### 1. Automated Objective Metrics (`vectorai benchmark evaluate`)
Computed deterministically without pretending to measure aesthetics:
- **SVG validity** (XML parsing + scene diagnostics + export compatibility).
- **Editability (0–100):** `viewBox`, persistent semantic IDs, group hierarchy.
- **Compatibility (0–100):** zero embedded rasters, zero remote URLs, zero broken internal refs.
- **Geometric precision (0–100):** penalizes degenerate paths, self-intersections, precision loss, clipping, and overflow.
- **Composition telemetry & performance:** balance, coverage, tangents, node count, SVG bytes, elapsed ms, tokens, iterations, and budget compliance.

### 2. Independent Visual / Human Rubric (`vectorai benchmark score`)
Evaluated on blinded side-by-side sheets (`vectorai benchmark sheet --blind` showing Normal + Silhouette + Grayscale for Condition X vs Y) using a 1–5 scale across 11 criteria:
1. Prompt fidelity (`prompt_fidelity`)
2. Silhouette quality (`silhouette_quality`)
3. Recognizability (`recognizability`)
4. Anatomical accuracy (`anatomical_accuracy`, `null` if non-organic)
5. Geometric accuracy (`geometric_accuracy`)
6. Composition (`composition`)
7. Color quality (`color_quality`)
8. Lighting quality (`lighting_quality`)
9. Stylistic coherence (`stylistic_coherence`)
10. Originality (`originality`)
11. Finish level (`finish_level`)

## Scientific Honesty & Improvement Loop

- **Preserve every failure:** All runs—including invalid SVGs, poor visual results, and budget overruns—are appended to `evaluations.jsonl` and included in aggregate statistics.
- **Never claim unproven capability:** Automated scores never replace human/multimodal visual critique.
- **Failure-to-Improvement Backlog:** `vectorai benchmark report` aggregates recurring failure codes into prioritized engineering tasks across geometry, skills, diagnostics, export, and CLI ergonomics.

## Quick CLI Workflow

```bash
vectorai benchmark list --json --compact
vectorai benchmark init-run ./bench_run --model "model-id" --json --compact
vectorai benchmark evaluate cand_a.svg --run-dir ./bench_run --task t01_simple_icon --condition A --model "model-id" --tokens-in 1200 --tokens-out 1800 --iterations 2 --elapsed-ms 14000 --json --compact
vectorai benchmark evaluate cand_b.svg --run-dir ./bench_run --task t01_simple_icon --condition B --model "model-id" --tokens-in 1100 --tokens-out 1500 --iterations 2 --elapsed-ms 15000 --json --compact
vectorai benchmark sheet ./bench_run --task t01_simple_icon --svg-a cand_a.svg --svg-b cand_b.svg -o ./bench_run/sheets/t01.png --blind --json --compact
vectorai benchmark score ./bench_run --task t01_simple_icon --condition B --rubric scores_b.json --evaluator "reviewer-1" --json --compact
vectorai benchmark report ./bench_run -o ./bench_run/report.md --json --compact
```
