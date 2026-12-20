# PHASE 10 — Controlled validation runs A–D (2026-12-20)

**Classification: controlled internal demonstrations, NOT independent benchmarks.**
The four productions were made by isolated sub-agents (fresh context, own git worktree, engine frozen at
`main@f04e215`, only the creative instruction + repository access, no solutions, no previous evaluations, no
human intervention). They are *not* independent because: the operator model is from the same family as the
agent that developed PHASE 05–09 in the same session; they ran in the same container; and the engine was
written by that same session. Differences against the historical A1/B1 runs (`benchmarks/Benchmark-A1`,
`Benchmark-B1`, made with a different operator and engine version) must not be attributed to the engine alone.
Historical benchmarks were left untouched. C and D had never been run before; no historical results exist for them.

![overview](overview.png) — six frames per video sampled at the middle of each sixth.

| Run | Brief | Output (ffprobe) | Production (agent-measured) | Render | Pipeline used | HF lint |
|---|---|---|---|---|---|---|
| A | 30 s vertical spot for VectorAI-Tools with an original mascot | 540×960, 24 fps, 30.0 s | 472 s | ~100 s (incl. queue) | `Storyboard` → `compile_storyboard_to_hyperframes_html` (+ Python twin) | 0 errors, 1 warning |
| B | 20 s vertical spot, fictional Japanese artisanal dessert brand | 1080×1920, 30 fps, 20.0 s | ~9 min | 35–38 s / pass | VectorAI SVG assets + **hand-written GSAP** | 0 errors, 1 warning (after fixes) |
| C | 45 s vertical video explaining an API to a non-programmer | 1080×1920, 30 fps, 45.0 s | ~4.5 min | 77 s | VectorAI SVG assets + **hand-written GSAP** | 0 errors, 1 warning (after fixes) |
| D | 25 s vertical trailer, cozy game: little ghost runs a night café | 1080×1920, 24 fps, 25.0 s | ~7 min 15 s | 47 s (HF-reported) | `Storyboard` → `compile_storyboard_to_hyperframes_html` | 0 errors, 1 warning |

All four produced a real MP4 through the HyperFrames CLI (`npx hyperframes@0.10.58`), with no human
intervention and no API errors. No audio in any run. Per-run details: `*/RUN_LOG.md` (written by each agent).

## Descriptive evaluation (reviewer: the developing agent — not independent; no numeric scores)

- **A — "NODO".** Mascot concept is original and on-message (anchor point with bezier-handle antennae) and is
  present in every shot; hook ("…but can it SEE it?") is clear. Weaknesses persist from the historical A1
  critique: reliance on cards/terminal/badges, landing-page feel, mascot small relative to frame, limited
  character–type interaction; rendered at half the usual vertical resolution (540×960).
- **B — "TSUKI USAGI / 月うさぎ".** Strongest graphic identity: moon-rabbit logo reused as the wipe, consistent
  indigo/cream/sakura/matcha palette, appetising lineless desserts, bilingual type. Weaknesses: motion is
  simple pops/squashes; ~0.15–0.2 s near-empty frame at the cut to the end card (reported by the agent).
- **C — "API = el camarero".** Clear, well-paced explanation with a sound metaphor and a concrete example
  (weather app → "22 °C · Soleado"); clean layout and legible type. Weaknesses: characters are static
  illustrations; the order ticket travels on its own instead of being carried (acting gap); no narration.
- **D — "CAFÉ BOO — Turno de noche".** Coherent cozy night palette, readable ghost character, staged
  environments (exterior, counter, guests, décor), captions legible. Weaknesses: animation limited to float,
  blink, wave and pop-ins; acting is mostly whole-body.

Common to all: no audio; acting is whole-body (KI-18); the single-file composition warning (KI-17).

## Engine findings from these runs (→ fixed after the frozen run unless noted)

1. **`export_hyperframes_html` emitted `data-layer`** (B and C hit HyperFrames lint errors and stripped it
   themselves). Fixed: now `data-vai-layer`; minimal export → HF lint 0 errors / 0 warnings, render OK; test added.
2. **Adoption: 2/4 agents bypassed the Storyboard compiler** and hand-wrote GSAP, which forced them to vendor
   GSAP (CDN blocked here), strip `data-layer`, and skip parity checks. Root cause: the skill they were routed
   to (`motion-vertical-hyperframes`, section 3) did not mention `Storyboard` / `compile_storyboard_to_hyperframes_html`
   at all. Fixed the skill; effect not re-measured (would need a new run).
3. `audit_storyboard_shots` caught a real defect in D (`text_viewport_clipping` from a camera push) that the
   agent then fixed — the PHASE 07/08 audits were used and useful.
4. No agent measured numeric Python↔HyperFrames parity (A and D compared by eye); `parity.py` from PHASE 07 is a
   portfolio script, not an engine API (recommendation, not done).

## Excluded from the repository

Third-party binaries copied by the agents were **not committed** (licences not reviewed; no licence changes
without authorisation): `B/assets/gsap.min.js`, `B/assets/fonts/{Inter-ExtraBold.otf, InterDisplay-Black.otf, ipag.ttf}`,
`C/vendor/gsap.min.js`. To re-render B or C, restore them from the npm `gsap@3` package and the system fonts
named in their RUN_LOGs. The MP4s here are the agents' original renders.
