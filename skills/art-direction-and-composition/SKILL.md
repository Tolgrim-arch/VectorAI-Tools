---
name: art-direction-and-composition
title: Studio Art Direction, Editorial Grids & Anti-PowerPoint Composition
category: motion_editorial
tags: [art-direction, composition, grid, typography, 60-30-10, hierarchy, anti-powerpoint, staging]
recommended_ops: [CompositionGrid, spatial_blueprint, type_scale, allocate_palette_roles, audit_art_direction]
recommended_commands: [vectorai art-direct grid, vectorai art-direct palette-roles, vectorai art-direct type-scale, vectorai art-direct audit]
summary: Apply agency-grade art direction, Swiss/golden grids, 60-30-10 OKLCH color discipline, visual tension, and studio self-critique to eliminate generic PowerPoint layouts.
disciplines: [motion_design, creative_direction, marketing]
capabilities: [art-direction, composition, grid, typography]
request_types: [commercial_spot, explainer_video, audiovisual_content, motion_graphics]
activation_conditions: [art-direction, composition, grid]
---

# Studio Art Direction & Composition (Anti-PowerPoint Protocol)

## 1. Fundamental Visual Principles
- **Variety Inside a Fixed Frame (Duolingo / Buck / Ordinary Folk principle):** Hold 2–3 brand constants rock-steady (a 4–5 color palette, 1–2 typefaces, and one consistent mascot/card language) while aggressively varying **framing, split ratios, camera angles, and plane colors** across every 1.1–1.5s beat.
- **1:2 / Golden Split over Dead-Center 50/50:** Split space roughly 38% / 62% (`split_screen_tension`) or place eyes/focal anchors on Rule-of-Thirds power lines (`thirds_points`). Never stack Title → Icon → Subtitle down the exact vertical centerline across consecutive planes.
- **Active Negative Space & Gaze / Lead Room:** Negative space is an active compositional element (aim for 30–55%), not leftover background. Always leave open lead room in the direction a character faces or moves.
- **60-30-10 Color Discipline:** 60% calm dominant ground, 30% structural secondary, 10% high-chroma focal accent. Never let 6+ saturated hues compete at equal area.
- **Modular Typographic Contrast:** Display headlines should be at least 2.2×–3.5× larger than supporting body/caption text (`type_scale(..., ratio="perfect_fourth" | "golden")`).

## 2. Constructive Decomposition
Before placing a single coordinate:
1. Run `vectorai art-direct palette-roles ... --json` to lock 60-30-10 roles and guaranteed WCAG inks.
2. Run `vectorai art-direct type-scale --base 20 --ratio perfect_fourth --json` to lock strict font tiers.
3. Choose distinct `spatial_blueprint` archetypes across consecutive planes (`asymmetric_editorial` → `split_screen_tension` → `diagonal_dynamic` → `rule_of_thirds_hero`) so no two adjacent shots share the same silhouette.

## 3. VectorAI-Tools Operations & CLI
- `CompositionGrid(w, h)`: `.cell(col, row, col_span, row_span)`, `.thirds_points()`, `.golden_lines()`, `.safe_zone("vertical_9_16")`.
- `spatial_blueprint(archetype, w, h)`: returns non-template anchor zones (`headline`, `focal`, `support`, `negative_space`).
- `type_scale(base_size, ratio)`: returns `display`, `h1`, `h2`, `body`, `caption` with optical `line_height` & `letter_spacing`.
- `allocate_palette_roles(hexes)`: OKLCH 60-30-10 allocator with `ink_on_ground` and `ink_on_accent`.
- `audit_art_direction(scene, timeline=tl)` / `vectorai art-direct audit --scene s.json --timeline t.json --json`.

## 4. Progressive Workflow
1. Lock palette roles (60-30-10) and typographic scale first.
2. Assign a different spatial archetype to each narrative plane (minimum 4–6 planes for a 6–10s commercial).
3. Connect adjacent planes via element-carried transitions (`angled_wipe`, `iris_wipe`, sliding split-screens, or match-cuts), never bare fade-outs.
4. Run `audit_art_direction(scene, timeline=tl)` and inspect the contact sheet via `review_animation_frames`.
5. Fix the `weakest_dimension` and `top_fixes` first before delivering.

## 5. Frequent AI Agent Mistakes
- **PowerPoint Syndrome:** Center-aligning every title, icon, and caption on `x = W/2` in every single shot.
- **Flat Type Hierarchy:** Using 36px titles and 28px subtitles (ratio 1.28×) so nothing pops at phone thumbnail size.
- **Orphaned Mascot:** Dropping a tiny character in a corner without interacting with the layout, or letting dark legs vanish on a dark background.
- **Robotic Linear Motion:** Leaving >70% of keyframes on `linear` instead of `spring` / `anticipation_overshoot`.

## 6. Visual Diagnosis & Correction
- Treat any `audit_art_direction` score `< 7.5` or `powerpoint_risk: true` as a mandatory layout revision.
- Verify on the contact sheet that every plane has a different dominant color, different reading axis, and unmistakable focal point in under 1 second.

## 7. Quality Criteria by Style
- **8–9/10 Agency Standard:** Intentional asymmetry, crisp 60-30-10 discipline, tactile depth/parallax, zero accidental tangents, snappy spring timing, and cohesive brand identity across every plane.
