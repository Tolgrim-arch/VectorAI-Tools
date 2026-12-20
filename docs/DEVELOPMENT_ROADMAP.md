# Permanent Development Roadmap

This roadmap defines the ordered phases for evolving `VectorAI-Tools` into a professional autonomous vector production engine.

## Execution Rules

- **Strict Ordering:** Execute phases in sequence unless explicitly redirected by the user.
- **Standing Authorization (2026-12-20):** The project owner explicitly authorized consecutive execution of `PHASE 05` → `PHASE 10` without waiting for per-phase approval. Phase-closure checks (tests, ruff, visual inspection, documentation entry) remain mandatory before moving on; the authorization removes waiting, not quality gates. Without such an authorization, completing a phase does not authorize the next one.
- **Mandatory Phase Closure:** At the end of every phase, update [`docs/DEVELOPMENT_STATUS.md`](DEVELOPMENT_STATUS.md) (and [`docs/KNOWN_ISSUES.md`](KNOWN_ISSUES.md) as applicable) using the documentation maintenance convention below.

## Phases

| Phase | Title | Focus |
|---|---|---|
| **PHASE 00** | Context & Documentation Consolidation | Preserve project vision, art direction, benchmark findings, known issues, roadmap, and status conventions in-repo. |
| **PHASE 01** | API Ergonomics, Discovery & Adoption | Investigate why autonomous agents bypassed existing subsystems (`Storyboard`, `Shot`, `Timeline`, `Camera2D`, `BehaviorTracks`, procedural rigging, HyperFrames compiler) and eliminate discovery, documentation, ergonomics, and integration friction. |
| **PHASE 02** | Cross-Cutting Lineless Flat Art System | Establish lineless flat art as the default across preproduction, palettes, style presets, skills, and diagnostics without removing other technical capabilities. |
| **PHASE 03** | Advanced Illustration, Organic Silhouettes & Flat Shading | Strengthen organic Bézier construction, silhouette design, shape composition, and flat-color shadow/light workflows. |
| **PHASE 04** | Professional Graphic Composition & Semantic Safe Zones | Upgrade typography, visual hierarchy, framing, full-bleed canvas usage, and semantic safe zones (separating text/UI safe zones from full-bleed artwork). |
| **PHASE 05** | Professional Character Design | Improve stylized anatomy, expressiveness, poses, acting range, and cross-shot visual consistency. |
| **PHASE 06** | Environments, Perspective & Depth | Strengthen background/environment construction, layered depth, perspective, and atmospheric color separation. |
| **PHASE 07** | Advanced Motion Graphics, Acting & Choreography | Advance procedural rigging, character acting, prop/character interaction, camera choreography, and audiovisual timing. |
| **PHASE 08** | Creative Autonomy, Visual Narrative & Self-Critique | Elevate originality, visual storytelling, brand identity, marketing craft, and adversarial visual self-critique. |
| **PHASE 09** | Context Efficiency, Portability & Code Reduction | Optimize agent context consumption, production time, asset/font portability (zero CDN/absolute-path leaks), and reduce manual boilerplate code. |
| **PHASE 10** | Independent Validation & Benchmark Comparison | Run fresh independent evaluations under [`docs/INDEPENDENT_EVALUATION_PROTOCOL.md`](INDEPENDENT_EVALUATION_PROTOCOL.md) and compare objectively against historical benchmarks (Benchmark A and Benchmark B). |

## Phase Completion Documentation Convention

At the end of **every phase**, update [`docs/DEVELOPMENT_STATUS.md`](DEVELOPMENT_STATUS.md) with a structured entry recording:

1. **Implemented:** What was actually built or changed.
2. **Verified:** What was genuinely tested/verified (commands, tests, visual checks — never invented results).
3. **Resolved Issues:** Which known issues were closed (with references to [`docs/KNOWN_ISSUES.md`](KNOWN_ISSUES.md)).
4. **Remaining Issues:** Which issues remain open or partially addressed.
5. **Limitations:** Honest technical or artistic limitations observed.
6. **Architectural Decisions:** Key design choices and trade-offs made during the phase.
7. **Next Authorized Phase:** Explicit statement of the next phase ready for authorization.
