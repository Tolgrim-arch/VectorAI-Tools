---
name: commercial-motion-directing
title: Commercial Motion Directing (VectorAI-Tools x HyperFrames)
category: motion_editorial
tags: [motion, commercial, directing, storyboard, choreography, hyperframes, lineless]
description: Direct agency-grade commercial 2D motion graphics, lineless mascot spots, kinetic typography, deterministic vector particles, beat-synced choreography, and FX Studio shaders in VectorAI-Tools & HyperFrames.
summary: Direct agency-grade commercial 2D motion graphics, lineless mascot spots, kinetic typography, beat-synced choreography, and HyperFrames compilations.
disciplines: [illustration, motion_design]
capabilities: [commercial_motion_directing]
request_types: [vector_illustration, motion_graphics, advertising]
activation_conditions: [general]
recommended_ops: [Storyboard, Timeline, Production, compile_storyboard_to_hyperframes_html]
recommended_commands: [vectorai api Storyboard --json --compact, vectorai motion --help]
---

# Commercial Motion Directing (VectorAI-Tools × HyperFrames)

## 1. Fundamental Visual Principles
- **The 1.5-Second Dopamine Rule:** Every 1.2–1.8 seconds (2–4 beats at 120–132 BPM), introduce a clear visual beat: a masked headline reveal, a mascot reaction, a universal shape morph, a camera punch-in, or a particle accent.
- **Contrast of Calm vs. Impact:** High-energy bursts (`confetti_burst`, `shockwave_ring`, `CameraShake`) only feel punchy when framed by clean, readable negative space and crisp typographic hierarchy.
- **Lineless Clarity + Slightly Rounded Tips:** For modern branding and corporate mascots, prefer lineless shapes with generous contrast, zero razor-sharp corners (`soften_corners` / `rounded_polygon_d`), and 2.5D depth separation (`metadata={"depth": 0.3 | 1.0 | 1.3}`).
- **Vertical 9:16 Mobile Safe Zones:** Keep hero headlines, mascots, and CTAs inside the central safe box (`x: 6%..85%`, `y: 14%..80%`) so social UI chrome never obscures the message.

## 2. Structural Decomposition
Decompose every commercial spot into 5 independent layers:
1. **Backdrop & Depth Layer (`depth: 0.25–0.5`):** Rich dark or brand-colored canvas, OKLab animated background shifts, and `floating_bokeh` or subtle geometric grids.
2. **Hero Subject / Lineless Mascot (`depth: 1.0`):** Semantic groups (`body`, `head`, `eyes`, `pupils`, `mouth_shapes`, `limbs`) with explicit pivots and `BehaviorTrack`s (`breathe`, `blink`, `gaze`, `walk_cycle`, `viseme_script`).
3. **Kinetic Typography Layer (`depth: 1.0`):** Per-word or per-character `build_kinetic_text_group(..., masked=True, highlight_pill=...)` synced to `BeatGrid`.
4. **Dopamine VFX Layer:** Stateless `ParticleEmitter`s (`confetti_burst`, `sparkle_twinkle`, `pop_burst`, `shockwave_ring`, `speed_lines`) triggered on exact impact beats.
5. **Camera & Transitions Layer:** `Camera2D` (`cam_zoom`, `cam_x`, `cam_y`, `cam_rot`), `CameraShake`, and full-screen `TransitionSpec` (`iris_wipe`, `angled_wipe`, `blob_wipe`, `flash_cut`).

## 3. Core VectorAI-Tools Operations & CLI
- **Python / JSON Timeline:** `Timeline`, `Track`, `ColorTrack` (OKLab), `MorphTrack` (`morph_any_paths_d`), `ParticleEmitter`, `TransitionSpec`, `CameraShake`.
- **Rhythm & Macros:** `BeatGrid(bpm=128)`, `macro_punch_in`, `macro_stomp_impact`, `macro_beat_pulse`, `macro_orbit_float`.
- **Typography:** `build_kinetic_text_group`, `kinetic_pop_tracks`, `kinetic_mask_reveal_tracks`, `kinetic_wave_tracks`, `kinetic_typewriter_tracks`.
- **SVG Commercial Shaders:** `FilterDef(effect="neon_glow" | "hard_shadow" | "chromatic_split")`.
- **FX Studio Presets:** `load_fx_presets()`, `apply_fx_preset_image()`, and CLI:
  - `vectorai motion presets --json`
  - `vectorai motion compile --scene scene.json --timeline tl.json --out index.html --json`
  - `vectorai motion render --scene scene.json --timeline tl.json --out spot.gif --fx-preset handmade-3fps-mejor-preajuste --review-sheet review.png --json`

## 4. Progressive Construction Workflow
1. Build the static hero scene with clean layer hierarchy and run `audit_layer_coherence(scene)`.
2. Define a `BeatGrid(bpm)` and map narrative beats (Hook → Value/Mascot Action → Climax Morph/Burst → CTA).
3. Attach `Timeline` tracks, `BehaviorTrack`s, `MorphTrack`s, and `ParticleEmitter`s.
4. Render a fast draft GIF + contact sheet (`review_animation_frames`) via `vectorai motion render`.
5. Visually inspect the contact sheet for clipping, timing, legibility, and pivot accuracy; iterate if needed.
6. Compile the final seekable HyperFrames HTML via `vectorai motion compile`.

## 5. Frequent AI Agent Mistakes
- Applying heavy `edge_jitter` or `pixel_art` FX on small body text, ruining mobile legibility.
- Triggering particles continuously for the whole video instead of punctuating 1–2 climax beats.
- Animating scale/rotation without verifying `pivot` (fixed automatically by `to_dom_inline_svg` bbox fallback, but explicit anatomical pivots are still required for limbs).
- Placing text or mascots inside bottom 20% or right 15% of 9:16 frames.

## 6. Visual Diagnosis & Correction
- Always inspect the 12-tile contact sheet from `review_animation_frames`.
- Verify `frozen_ratio < 0.15`, clean masked text reveals (no letters peeking outside clip box), and zero detached feet/limbs during `walk_cycle`.

## 7. Style-Adapted Quality Criteria
- **Branding / SaaS / Developer Commercials:** High-contrast palette (dark slate or crisp off-white + 2–3 vibrant accents), snappy `spring` (`stiffness=220–260, damping=13–15`), crisp `neon_glow` or `hard_shadow`, and unmistakable focal hierarchy at phone thumbnail size.
