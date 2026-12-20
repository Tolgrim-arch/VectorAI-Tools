# RUN_LOG — Phase 10 benchmark B: TSUKI USAGI (月うさぎ) 20s vertical spot

## Timing (measured with `date -u`)
- Start: 2026-12-20T22:53:01Z
- End (last render finished): 2026-12-20T23:02:10Z, about 9 min of wall clock time. The agent's thinking time between tool calls is included. Clock times come straight from the shell.
- HyperFrames render (the CLI's own "rendered in" figure): 38.4 s (first render), 35.6 s (second), 35.9 s (final). The final `npx` call took 38 s end to end. The first `npx` call took 169 s, mostly package resolution and startup.

## Concept
A fictional Kyoto wagashi brand, "TSUKI USAGI / 月うさぎ" (moon rabbit). The logo is the full moon with rabbit ears. The moon circle carries the identity and doubles as the iris-wipe transition between scenes.
Palette: indigo night #1D2550, moon cream #FFF0CF, sakura #FF9FB7, matcha #7FB24E, persimmon #FF7A3D, anko, ichigo. The art is flat and lineless (fills only).
Shots: 0–3.25 s hook (the moon rises and grows ears, "今夜の、おやつ。 / TONIGHT'S SWEET RITUAL") → 3.25–7.65 s hanami dango (the balls drop onto the skewer with squash and stretch, sakura petals fall) → 7.65–11.9 s ichigo daifuku (a white slash cuts it and the halves split apart) → 11.9–15.5 s matcha kakigori (the bowl rises, ice grows, syrup pours, anko and shiratama drop) → 15.5–20 s end card (moon logo, the usagi-manju mascot hops and blinks, brand name, tagline, handle chip).

## Commands / APIs / skills used
- `vectorai skills recommend` (it suggested motion-vertical-hyperframes and commercial-motion-directing). I read `commercial-motion-directing` section 3.
- `vectorai examples`, `vectorai commands motion`, `vectorai validate <svg>` (5/5 valid), `vectorai contact-sheet` (asset review).
- Python API: `Scene`, `GroupNode`/`CircleNode`/`EllipseNode`/`PathNode`/`RectNode`, `Style`, `export_svg`, `CreativeBrief`, `StyleBible` (saved to `assets/preproduction.json`).
- HyperFrames 0.10.58: `lint`, `snapshot --at ...`, `render` (PUPPETEER_EXECUTABLE_PATH=/opt/pw-browsers/chromium-1243/chrome-linux64/chrome).
- ffmpeg/ffprobe for frame review sheets and to check the output.
- Not used: `vectorai motion compile/render` (Timeline v2). I wrote the GSAP timeline in HTML by hand instead.

## Project-specific code
- `scripts/build_assets.py` (~230 lines): builds the 5 SVG assets with semantic ids, plus the preproduction JSON.
- `scripts/build_hyperframes.py` (~200 lines): inlines the SVGs with namespaced ids, generates seeded star, petal and flake particles, and writes `index.html` with one paused GSAP timeline (`window.__timelines["main"]`).

## Dependencies
Python with the repo's `vectorai` (unmodified), Node/npx hyperframes@0.10.58, Chromium 1243, and ffmpeg. GSAP 3.15.0 is copied locally from the hyperframes npx cache, so the render makes no CDN request. The fonts are copied from the system: InterDisplay-Black, Inter-ExtraBold, and IPAGothic (ipag.ttf) for Japanese.

## Problems found and self-corrections
1. Asset review (contact sheet): the moon shade path spilled outside the disc, so I replaced it with a two-circle crescent. The daifuku rim shade left a stray tail, so I removed it. The usagi shade looked wrong, so I made it a right-hand crescent. The kakigori cream dollop sat oddly on the rim, so I removed it.
2. HyperFrames lint, 14 errors:
   - `data-layer="true"`, which VectorAI's exporter puts on layer groups, is read as an invalid track index. I stripped it when inlining.
   - Fonts were used without @font-face. I bundled them under `assets/fonts`.
3. Lint: animating `letterSpacing` is flagged as non-transform motion. I replaced it with scale and opacity.
4. Snapshot review: the hook moon was small, so I enlarged it. The shiratama were invisible white-on-white, so I recolored them sakura.
5. MP4 review:
   - The 15.05–15.7 s transition held a fully blank indigo frame for about 0.6 s, so I shortened the iris and started the end card at 15.5 s.
   - The mascot was visible at its `from` offset before its entrance, so I added opacity 0 to the from-state.
   - Each fix was followed by a re-render.

## Known limitations (honest)
- About 0.15–0.2 s of near-empty frames remain at the matcha→end-card wipe (indigo iris over the indigo sky). This is intentional but plain.
- There is no audio or music track.
- Lint still warns: index.html is a single file over its size threshold, and I did not split it into sub-compositions.
- The render ran in HyperFrames' slower "screenshot capture" mode: BeginFrame did not run, because the full Chromium is used instead of chrome-headless-shell. The output is still correct.
- I did not run `compare_python_vs_hyperframes` or `vectorai motion` parity checks, because the timeline was hand-authored in GSAP.
- The illustration is simple flat geometry. It has no texture or food photography realism. Artistic quality is not scored here.

## Artifacts (benchmarks/phase10/B/)
- `tsuki-usagi-spot-20s.mp4`: final, H.264, 1080x1920, 30 fps, 20.000 s, about 2.6 MB, no audio
- `index.html`, `hyperframes.json`, `assets/gsap.min.js`, `assets/fonts/*`: HyperFrames project
- `assets/svg/*.svg` + `*.scene.json`: logo_moon_rabbit, dango, ichigo_daifuku, kakigori, usagi_manju
- `assets/preproduction.json`: CreativeBrief + StyleBible
- `previews/assets_sheet.png`, `previews/snap1/contact-sheet.jpg`, `previews/mp4_review.png` (before fixes), `previews/mp4_endcard_seam.png`, `previews/mp4_contact_1fps.png`
- `scripts/build_assets.py`, `scripts/build_hyperframes.py`

## Rebuild
`python scripts/build_assets.py && python scripts/build_hyperframes.py && PUPPETEER_EXECUTABLE_PATH=/opt/pw-browsers/chromium-1243/chrome-linux64/chrome npx -y hyperframes@0.10.58 render . -o tsuki-usagi-spot-20s.mp4`
