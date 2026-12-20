# Historical Independent Benchmark Findings

This document preserves the factual results and external review findings from independent autonomous audiovisual production tests. All original benchmark artifacts remain untouched in [`benchmarks/`](../benchmarks/) as historical evidence.

For A/B benchmark methodology see [`docs/BENCHMARKS.md`](BENCHMARKS.md); for the formal independent evaluation protocol see [`docs/INDEPENDENT_EVALUATION_PROTOCOL.md`](INDEPENDENT_EVALUATION_PROTOCOL.md).

---

## Test A — VectorAI-Tools 30s Commercial Spot (`Benchmark-A1`)

- **Artifact directory:** [`benchmarks/Benchmark-A1/`](../benchmarks/Benchmark-A1/)
- **Subject:** 30-second advertising spot for `VectorAI-Tools` featuring an original mascot.
- **Model & Effort:** Gemini Hydrogen, Medium effort.
- **Production Time:** 10 minutes.
- **Observed Quota Usage:** 6% of 5-hour quota.
- **Autonomy:** Autonomous production with zero intermediate human creative interventions.
- **Rendering:** Rendered via HyperFrames.

---

## Test B — KUMO & MAME 20s Commercial Spot (`Benchmark-B1`)

- **Artifact directory:** [`benchmarks/Benchmark-B1/`](../benchmarks/Benchmark-B1/)
- **Subject:** 20-second advertising spot for a fictional Japanese artisanal dessert brand, *KUMO & MAME*.
- **Model & Effort:** Gemini Hydrogen, Medium effort.
- **Production Time:** 12 minutes.
- **Observed Quota Usage:** 6% of 5-hour quota.
- **Autonomy:** Autonomous production with zero intermediate human creative interventions.
- **Rendering:** Rendered via HyperFrames.

### External Review Findings (Test B)

An independent external review of the Test B production artifacts identified the following issues:

1. **Partial Engine Adoption:** The agent used `CreativeBrief`, `StyleBible`, `Scene`, vector primitives, and SVG export, but did **not** effectively use `Storyboard`, `Shot`, `Timeline`, `Camera2D`, `BehaviorTracks`, procedural rigging, or VectorAI-Tools' HyperFrames compiler.
2. **Manual Web/Animation Coding:** The agent manually wrote most of the HTML, CSS, and GSAP animation code.
3. **High Boilerplate Volume:** Approximately **1,269 lines** of bespoke production code were generated for a 20-second spot.
4. **API Friction:** Multiple API usage errors occurred before the agent succeeded in generating the SVGs.
5. **Under-Utilized Canvas (30.56%):** The main composition was constrained inside a `660 × 960` container within a `1080 × 1920` canvas—only **30.56%** of the available canvas area.
6. **Safe-Zone Confusion:** Information/UI safe zones were conflated with hard bounding boxes for the entire artistic composition instead of allowing full-bleed artwork.
7. **Art Direction Drift:** Illustrations relied on gradients and systematic outer outlines, diverging from the target professional lineless flat art direction.
8. **Basic Motion Vocabulary:** Animations relied primarily on basic scale, translation, opacity, rotation, and bounce effects.
9. **Limited Character Acting:** The mascot exhibited limited acting range and minimal narrative interaction.
10. **Portability Leaks:** External CDN dependencies, unpackaged fonts, and non-portable absolute file paths were present in the output.
11. **Validation vs. Artistic Quality Gap:** Passing technical validation did not guarantee professional artistic quality.

---

## Epistemic Discipline (Do Not Pre-Judge Root Causes)

> [!IMPORTANT]
> The findings above are **observations of production artifacts**, not yet root-cause diagnoses of `VectorAI-Tools` internals.
>
> Do **not** automatically assume that bypassed subsystems (`Storyboard`, `Shot`, `Timeline`, `Camera2D`, `BehaviorTracks`, procedural rigging, HyperFrames compiler) are broken. **PHASE 01** must investigate whether the root causes lie in discovery friction, documentation gaps, API ergonomics, integration seams, or functional insufficiency.


## PHASE 10 controlled runs A–D (2026-12-20) — not independent

Four isolated sub-agent productions (engine frozen at `main@f04e215`) are recorded in
[`benchmarks/phase10/README.md`](../benchmarks/phase10/README.md). They are **controlled internal
demonstrations**: same operator model family and container as the session that developed PHASE 05–09.
Historical A1/B1 findings above remain unchanged; C and D have no historical baseline.
