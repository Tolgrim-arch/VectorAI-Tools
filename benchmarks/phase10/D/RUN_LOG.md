# RUN_LOG — phase10/D: tráiler vertical 25 s "CAFÉ BOO — Turno de Noche"

Brief: «Utilizando VectorAI-Tools y HyperFrames, crea un tráiler publicitario vertical de 25 segundos para un videojuego cozy en el que un pequeño fantasma administra una cafetería durante la noche».

## Timing (measured with `date -u`)
- Start: 2026-12-20T22:53:02Z
- End:   2026-12-20T23:00:17Z
- Wall-clock production time: ~7 min 15 s (includes discovery, coding, 2 HyperFrames renders, review).
- HyperFrames render #1: 22:56:46 → 22:58:45 (`time` real 1m59s; first run includes `npx` package download; CLI reported "rendered in 43.4s").
- HyperFrames render #2 (final, after fixes): `time` real 1m10s; CLI reported "rendered in 47.3s" (capture 45.1s, software GPU, screenshot-capture mode).
- Python key-frame preview + audits (`scripts/review.py`): ~0.6 s for 11 frames at 0.25x.

## Final result
- `cafe-boo-trailer-25s.mp4`: H.264, 1080x1920, 24 fps, 600 frames, 25.000 s, ~5.7–5.8 MB. No audio track (no audio was authored; engine has no music/SFX source and none was invented).
- 6 shots: hook (0–4 s, ciudad dormida, neón CAFÉ BOO parpadea, Boo se asoma) → meet (4–8.5, Boo sube detrás de la barra y saluda) → brew (8.5–13, máquina de espresso, vertido, latte art corazón, vapor) → guests (13–17.5, gato y búho piden, Boo sirve, corazón) → decor (17.5–21.5, guirnalda, alfombra, planta, librería, mesa pop-in, "NIVEL 3") → CTA (21.5–25, logo CAFÉ BOO / TURNO DE NOCHE / "AÑÁDELO A TU WISHLIST" / "PRÓXIMAMENTE · PC Y CONSOLAS").
- Transitions: iris_wipe, blob_wipe, angled_wipe, blob_wipe, iris_wipe. Lineless flat art (no strokes), palette índigo/ámbar/miel/rosa.

## Commands / APIs / skills used
- Discovery: `vectorai examples`, `vectorai skills recommend "cozy game trailer vertical ghost cafe night"`, `vectorai skills read cozy-game --section 1`, `vectorai api`, `vectorai commands`.
- Python API: `Scene`, `RectNode/CircleNode/EllipseNode/PathNode/GroupNode/TextNode`, `Style`, `LinearGradientDef/RadialGradientDef/GradientStop`, `Transform2D`, `Timeline` (tracks tx/ty/scale/rotation/opacity, camera `cam_zoom/cam_y`, `ColorKeyframe` OKLab track, `blink` behavior), `ParticleEmitter` (floating_bokeh, sparkle_twinkle, confetti_burst), `TransitionSpec`, `Shot`, `Storyboard`, `CreativeBrief`, `StyleBible`, `evaluate_storyboard_scene`, `export_svg`, `compile_storyboard_to_hyperframes_html`, `audit_storyboard_shots`, `audit_storyboard_lineless_coherence`.
- HyperFrames: `npx -y hyperframes@0.10.58 lint`, `npx -y hyperframes@0.10.58 render --fps 24 --output ../cafe-boo-trailer-25s.mp4` (with `PUPPETEER_EXECUTABLE_PATH=/opt/pw-browsers/chromium-1243/chrome-linux64/chrome`).
- ffmpeg/ffprobe: output verification and frame contact sheet of the real MP4.

## Project-specific code written
- `scripts/build_trailer.py` (580 lines): palette, Boo character builder, cup/cat/owl/bubble props, café exterior/interior, 6 shot builders with timelines, preproduction JSON, storyboard JSON, HyperFrames HTML compile.
- `scripts/review.py` (50 lines): Python-side key-frame contact sheet + storyboard audits.
- No engine (`vectorai/`, `tests/`, `skills/`, `docs/`) files modified.

## Problems found
1. `audit_storyboard_shots` objective error: `text_viewport_clipping` on `hook_1` — camera push-in (zoom 1.14, cam_y +120) moved the hook headline off the top; the crescent moon also overlapped the headline (seen visually).
2. Visual: "☾" glyph in the UI chip fell back to a serif font (font coverage) in the Python render.
3. Visual: black-purple cat nearly invisible on the plum wall (low contrast).
4. Visual: rug overlapping caption plate in decor shot.
5. Visual (HyperFrames MP4): brew shot camera zoom 1.12 cropped the "PEDIDO: LATTE" chip and caption at the frame edge; love-heart bubble overlapped the ghost in the guests shot.
6. HyperFrames lint warning `composition_file_too_large` (1074-line single-file composition produced by the engine compiler). Not blocking; left as is (engine frozen).
7. HyperFrames used slower screenshot capture ("BeginFrame did not run", software GL) with the given Chromium; render still completed.

## Self-corrections
- Pass 1 (after Python contact sheet + audit): moved moon and hook text, reduced hook camera move (zoom 1.08, cam_y +50), removed "☾", lightened cat to `#8A7FC0`, moved rug up. Audit re-run: 0 objective errors.
- Pass 2 (after inspecting frames extracted from the real HyperFrames MP4): brew zoom 1.12→1.05, host ghost travel −90→−40, heart bubble x 250→220; re-rendered MP4 and re-inspected a 12-frame contact sheet. Python preview and HyperFrames frames matched visually (no formal pixel parity metric was computed; `compare_python_vs_hyperframes` was not run).

## Dependencies
- Python 3.13 with repo engine + `resvg_py`, `Pillow` (for previews only).
- Node + `npx hyperframes@0.10.58`, Chromium 1243 at `/opt/pw-browsers`, ffmpeg/ffprobe.
- Fonts: system Inter (fallback DejaVu Sans). No network assets/CDN required by the composition (engine HTML is self-contained).

## Artifacts (benchmarks/phase10/D/)
- `cafe-boo-trailer-25s.mp4` — final HyperFrames render.
- `hyperframes/index.html` — self-contained HyperFrames composition (+ `.hyperframes/` CLI state files).
- `assets/storyboard.json` — serialized 6-shot Storyboard; `assets/preproduction.json` — CreativeBrief + StyleBible.
- `previews/python_contact_sheet.png` (last Python preview run, 4 frames), `previews/hyperframes_contact_sheet.png` (12 frames from the final MP4), `previews/audit.json`.
- `render.log` — final HyperFrames render log.
- `scripts/build_trailer.py`, `scripts/review.py`.

## Honest limitations
- No audio/music/SFX.
- Character animation is simple (float bob, blink, arm rotation, pop-ins); no walk/serve gesture rig; customers are static except entry/squash.
- Copy is short and text-heavy captions sit on plates; no sophisticated kinetic typography.
- No numeric quality score is claimed; review was visual inspection of contact sheets plus the engine's objective audits.
