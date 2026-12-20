# RUN_LOG: Phase10 C, "¿Qué es una API?" (vertical, 45 s)

## Timing (measured with `date`)
- Start: 2026-12-20 22:53:02 UTC (epoch 1797807182)
- End of production: 2026-12-20 22:57:32 UTC (epoch 1797807452), so about **4 min 30 s** of wall-clock time. That does not count the time spent writing this log.
- Final MP4 render (`hyperframes render`): **77 s** (measured with epoch seconds around the command).

## Result
- `que-es-una-api-45s.mp4`: H.264, 1080x1920, 30 fps, 45.000 s (checked with ffprobe), about 3.1 MB. There is no audio track and no voice-over.
- Story structure, as an analogy. Hook (0-6 s): "¿Qué es una API?" over a phone full of apps. Restaurant (6-14 s): you, the kitchen, "PROHIBIDO PASAR". The waiter is the API (14-24 s): the order ticket goes to the kitchen and the RESPUESTA comes back. Real example (24-33 s): a weather app asks "¿Tiempo en Madrid?" and gets back "22 °C · Soleado". APIs everywhere (33-40 s): maps, payments, login and messages around an API hub. Recap (40-45 s): "API = el camarero".
- Style: lineless flat art, warm palette (cream, navy, coral, teal, yellow, lilac). A progress bar runs along the bottom.

## Commands / APIs / skills used
- `vectorai skills recommend`, `vectorai skills read motion-vertical-hyperframes --section 3`, `vectorai commands export`, `vectorai examples`
- Python API: `Scene`, `GroupNode/PathNode/RectNode/CircleNode/EllipseNode`, `Style`, `Transform2D`, `export_svg`, `CreativeBrief`, `StyleBible`
- `vectorai validate` (all 10 SVGs valid) and `vectorai contact-sheet` (asset review)
- `npx -y hyperframes@0.10.58 lint`, `snapshot --at ...` (2 review rounds), `render`
- `ffprobe` / `ffmpeg` to check the MP4 and pull frames from it

## Project-specific code
- `scripts/build_vector_assets.py`: builds 10 SVG assets (customer, waiter, kitchen/server, phone, weather, ticket, 4 icons) and `assets/preproduction.json`.
- `scripts/build_hyperframes_project.py`: inlines the SVGs (namespaces their ids and strips `data-layer`) into a single `index.html` with one paused GSAP timeline (`window.__timelines.main`).

## Dependencies
- The engine with no changes. Python stdlib. Node + `hyperframes@0.10.58` through npx. ffmpeg. Chromium (found automatically by HyperFrames).
- GSAP 3.15.1 is vendored at `vendor/gsap.min.js` (taken from the npm registry with `npm pack gsap@3`). **The jsDelivr CDN is blocked by the network proxy (HTTP 403).**

## Problems found and self-corrections
1. Layer ids collided with group ids (`Duplicate node id 'customer'`). Fix: renamed layers with a `_layer` suffix.
2. First asset review: the waiter's tray and the sun's rays were cut off by the viewBox, and the kitchen steam overlapped the server racks. Fix: changed the viewBox and coordinates, then rendered the contact sheet again.
3. The CDN was blocked, so GSAP is vendored locally.
4. HyperFrames lint found 14 errors (each reported twice in the 28-error total): the `data-layer="true"` that VectorAI exports is read by HyperFrames as a track index. Fix: the builder strips that attribute. Lint now shows 0 errors and 1 warning (`composition_file_too_large`, 382 lines). I accepted that warning and did not split the file.
5. Snapshot review 1 found these issues, all fixed and checked in review 2:
   - The "API" label was not sitting on the waiter's badge. I forgot that `preserveAspectRatio` offsets the drawing vertically.
   - The "22°" overlapped the app icons on the phone. The icons now fade out first.
   - The question and answer pills were off-centre.
   - The scene 5 caption broke onto an orphaned line. I shortened the text.
- Total: 2 snapshot passes plus 1 check of frames pulled from the final MP4.

## Known limitations (honest)
- There is no audio or narration, so the explanation relies entirely on on-screen text.
- In scene 3 the ticket travels from the customer to the kitchen and passes near the waiter, but the waiter does not physically carry it. The waiter only moves a little toward the customer.
- The fonts are whatever the system's sans-serif fallback provides. No fonts are embedded.
- The 1 lint warning is still there. I did not run `compare_python_vs_hyperframes` / `audit_storyboard_shots`, so there is no Python-vs-HyperFrames parity check.
- I have not made any artistic quality score.

## Artifacts (benchmarks/phase10/C/)
- `que-es-una-api-45s.mp4`: final video
- `index.html`, `meta.json`, `vendor/gsap.min.js`: HyperFrames project
- `assets/svg/*.svg` (10 files), `assets/preproduction.json`, `assets/previews/assets_sheet.png`, `assets/previews/fix_sheet.png`
- `scripts/build_vector_assets.py`, `scripts/build_hyperframes_project.py`
- `review/snap1/`, `review/snap2/` (HyperFrames snapshots and contact sheets), `review/mp4/mp4_frames.png`
- `compositions/`: empty directory left over from setup
