# PHASE 10 benchmark A: run log

Brief: a 30 s vertical spot for VectorAI-Tools made with VectorAI-Tools and HyperFrames, starring an original mascot, meant to get developers to visit the GitHub repo.

## Timing (measured with `date -u +%s`)
- Start: 1797807181 (Sun Dec 20 22:53:01 UTC 2026)
- End: 1797807653 (Sun Dec 20 23:00:53 UTC 2026)
- **Wall-clock production time: 472 s (about 7 min 52 s)**
- Python pipeline (`python spot.py`: Python MP4, preview GIF, review sheet, HyperFrames HTML, audit): 50.0 s real (`time`)
- HyperFrames render (`npx hyperframes render`, 720 frames at 24 fps): 104 s on the first render and 99 s on the final one. Both times include waiting on the shared render lock, because other benchmark agents were rendering at the same time.

## Concept
- Mascot **NODO**: an original lineless flat mint "anchor point" squircle. Its two antennae are bezier handles with coral and yellow knobs, and it has a diamond anchor emblem on its belly. The face comes from `va.build_face` with a custom `FaceStyle`.
- Six shots, 9:16 at 540x960, 24 fps, 30.0 s:
  1. hook (0–4.5 s): "Your AI agent writes SVG... but can it SEE it?"
  2. problem (4.5–9): "Valid XML. Broken art." Tilted shapes scatter and NODO shivers.
  3. solution (9–15): "Meet VectorAI-Tools". A terminal types `vectorai render` and `preview`, then "Build. Render. See it." NODO waves.
  4. features (15–21): three cards, "Render > Observe > Fix", "Lineless flat art" and "SVG PNG MP4 + HyperFrames".
  5. proof (21–25): `dependencies = []`, stdlib-only, deterministic and offline.
  6. CTA (25–30): a star, "Give your agent eyes.", a pulsing "Star it on GitHub" button, and `github.com/Tolgrim-arch/VectorAI-Tools`.
- Transitions: engine `flash_cut` and `iris_wipe`.

## Commands, APIs and skills used
- Discovery: `vectorai commands --json --compact`, `vectorai skills recommend ...`, `vectorai skills read motion-vertical-hyperframes --section 3`, `vectorai examples`, `vectorai motion compile -h`
- Reference pipeline read: `portfolio/phase07_motion/film.py`, `portfolio/phase05_characters/v2/characters.py`
- Python API: `Scene`, `add_layer`, `RectNode`, `EllipseNode`, `CircleNode`, `PolygonNode`, `PathNode`, `TextNode`, `GroupNode`, `Transform2D`, `FaceStyle`, `build_face`, `Track`, `Keyframe` (ease_out, spring, ease_in_out, linear), `acting_beat` (breathe, hop, nod, lean, bounce, shiver), `macro_punch_in`, `merge_tracks`, `Timeline`, `TransitionSpec`, `Shot`, `Storyboard`, `evaluate_timeline_scene`, `write_svg`, `render_storyboard_media`, `compile_storyboard_to_hyperframes_html`, `vectorai.inspect.art_direction.audit_storyboard_shots`
- CLI: `vectorai contact-sheet` for still review
- HyperFrames: `npx -y hyperframes@0.10.58 lint`, which reported 0 errors and 1 warning (`composition_file_too_large`, a single 1044-line file), and `npx -y hyperframes@0.10.58 render hyperframes -o spot_hyperframes.mp4 --fps 24 --quiet`
- ffmpeg/ffprobe: duration checks and the frame grabs for the parity sheet

## Project-specific code written
- `spot.py` (about 330 lines). It contains the mascot builder, text, card and terminal helpers, small track helpers (fade_in, pop, wave, antenna_wiggle), six shot builders and `main()`.
- A throwaway stills script in the session scratchpad. It sampled each shot at 50% and 95% of its duration for `vectorai contact-sheet`.
- No engine code was modified.

## Validation
- `audit_storyboard_shots`: ok=true, 6 shots, 30.0 s, `objective_errors` = [], `sequence_warnings` = [] (see `spot_report.json`).
- ffprobe: both MP4s are 540x960, 24 fps, 30.000 s.
- Python and HyperFrames parity was checked by eye only, using `parity_hf_top_python_bottom.png` (HyperFrames on top, Python below, at t = 2/7/12/18/23/28 s). The frames match visually. No numeric MAE was computed.

## Problems found and self-corrections
1. `PolygonNode.points` expects `Point2D`. I added a `pts()` helper instead of passing raw tuples.
2. First still review: the face was small relative to the body, so I raised the face scale from 1.15 to 1.45. The mascot in the features shot was too small (0.62), so I raised it to 0.8 and moved the cards up. The mint background in the proof shot hid the mint mascot.
3. I then changed the proof background to yellow, which hid the yellow antenna knob, so I changed it again to cream.
4. HyperFrames frame review: on the cream background the cream antenna bars disappeared and the knobs looked like they were floating. I recoloured the bars to `mint_dark` and re-rendered both pipelines, then confirmed the fix on frame t = 23 s (`stills/hf_23_fixed.png`).
5. HyperFrames printed non-blocking messages: a `HeadlessExperimental.beginFrame` probe failed, so it fell back to screenshot mode, and there were 404s for resources. Neither stopped the render.

## Known limitations (honest)
- There is no audio, music or voice-over; the spot is silent.
- In the proof shot the lower third of the frame is empty, which is weak composition.
- The mascot acts with engine beats only. It has no hand-animated lip sync and no gestures beyond a waving arm.
- The HyperFrames output is a single large composition rather than sub-compositions, which is why lint gives its warning.
- The copy is English only.
- There is no artistic quality score. A human or multimodal review would still be needed.

## Dependencies
Python with `vectorai` (stdlib core, resvg_py backend for previews), ffmpeg, Node and npx `hyperframes@0.10.58`, Chromium at /opt/pw-browsers.

## Artifacts (all in `benchmarks/phase10/A/`)
- `spot_hyperframes.mp4`: **final deliverable**, rendered by HyperFrames (30 s, 540x960, 24 fps)
- `spot_python.mp4`: the same storyboard rendered by the VectorAI Python renderer
- `hyperframes/index.html`: the HyperFrames composition (`nodo-spot`)
- `spot_preview.gif`: low-resolution preview (8 fps, 0.4 scale)
- `review_sheet.png`: per-shot review sheet from the engine
- `parity_hf_top_python_bottom.png`: parity frames
- `nodo_mascot.svg`: mascot still
- `spot_report.json`: render report and storyboard audit
- `stills/`: iteration stills and contact sheets
- `spot.py`: the production script

## Result
I produced a real 30 s vertical MP4 through HyperFrames (`spot_hyperframes.mp4`), plus a Python-rendered twin. The mascot NODO carries a six-beat ad from hook to problem, solution, features and proof, ending on a GitHub call to action with the repo URL. Technical checks passed: the audit found 0 objective errors and HyperFrames lint found 0 errors. The limitations listed above remain.
