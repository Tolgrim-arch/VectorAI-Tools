# Known Issues & Open Investigations

This register tracks known issues surfaced by independent production tests ([`docs/BENCHMARK_FINDINGS.md`](BENCHMARK_FINDINGS.md)) and maps each issue to its target roadmap phase ([`docs/DEVELOPMENT_ROADMAP.md`](DEVELOPMENT_ROADMAP.md)).

Issues marked **Needs Investigation** reflect observed symptoms in production artifacts whose internal causes inside `VectorAI-Tools` have not yet been diagnosed.

| ID | Category | Observed Issue | Status | Target Phase |
|---|---|---|---|---|
| `KI-01` | Adoption / Ergonomics | Autonomous agent bypassed `Storyboard`, `Shot`, `Timeline`, camera/shake tracks, `BehaviorTracks`, procedural rigging, and the HyperFrames compiler in Test B, falling back to manual HTML/CSS/GSAP. | Partially Resolved (PHASE 01): exposed unified top-level `vectorai` API, `vectorai.art` exports, `Production` workflow facade, and live `vectorai api` CLI introspection; independent autonomy re-validation remains for PHASE 10. (Note: `Camera2D` is not a separate class; camera motion uses `CameraShake` + `Timeline`/`Shot`.) | PHASE 01 / PHASE 10 |
| `KI-02` | API Ergonomics | Multiple API usage errors occurred while authoring SVGs in Test B before succeeding. | Resolved (PHASE 01): added `Scene.add_layer`, `Scene.to_svg`/`save_svg`, optional `output_path` on `export_svg`, unpackable `Point2D` + `normalize_point(s)`, actionable errors, and live `vectorai api` signature introspection. | PHASE 01 |
| `KI-03` | Boilerplate / Efficiency | ~1,269 lines of bespoke production code were required for a 20-second spot in Test B. | Open | PHASE 01 / PHASE 09 |
| `KI-04` | Art Direction | Autonomous productions defaulted to gradients and systematic outer outlines instead of professional lineless flat art. | Resolved (PHASE 02): defaulted `StyleBible` & `Production` to `lineless_flat_art`, added `lineless_flat_profile`, perceptual OKLCH flat-color ramps (`build_material_ramp`, `build_depth_plane_colors`, `build_semantic_flat_palette`), `build_flat_volume`, and `audit_lineless_coherence`. | PHASE 02 |
| `KI-05` | Illustration Craft | Need stronger organic Bézier silhouette construction, shape composition, and flat-color shading workflows. | Resolved for geometric tooling (PHASE 03): added `PathBuilder`, `axial_profile_d`, `deform_path_d`, `add_clipped_shadow_plane`, and exposed `vectorai/geometry/` tools. Note: professional artistic polish remains tracked under `KI-09` and `PHASE 05`–`PHASE 08`. | PHASE 03 / KI-09 |
| `KI-06` | Composition / Safe Zones | Main composition in Test B was confined to `660 × 960` inside `1080 × 1920` (30.56% area), conflating text/UI safe zones with full-bleed artwork bounds. | Resolved (PHASE 04): added `SafeZoneProfile`, `safe_zone_profile`, semantic roles (`ESSENTIAL_INFO_ROLES` vs `FULL_BLEED_ART_ROLES`), `fit_node_to_region`, `place_multiline_text`, `adapt_composition_aspect`, and role-aware `audit_composition_safe_zones`. | PHASE 04 |
| `KI-07` | Character Acting | Mascot exhibited limited acting range and minimal narrative interaction. | Partially Resolved (PHASE 05): added `CharacterIdentity`, `CharacterModel`, `CharacterPose`, `ExpressionSpec`, semantic prop anchors (`attach_prop`), silhouette export, and `audit_character_structure` for static character design & expressiveness; temporal acting & animation remain for `PHASE 07`. | PHASE 05 / PHASE 07 |
| `KI-08` | Motion Vocabulary | Animations relied primarily on basic scale, translate, opacity, rotation, and bounce rather than rich choreography, rigging, and camera work. | Open | PHASE 07 |
| `KI-09` | Quality Gap | Passing technical validation did not guarantee professional artistic quality; stronger visual self-critique and artistic diagnostics are needed. | Open (Phase 04 external review confirmed safe-zone/full-bleed gains while noting elemental illustrations, contrast loss on overlapping shapes, and text/art overlap in 1:1 adaptation despite passing technical audits). | PHASE 08 |
| `KI-10` | Portability | Production output contained external CDN dependencies, unpackaged fonts, and non-portable absolute paths. | Open | PHASE 09 |
| `KI-11` | Engine/Demo Gap | `ExpressionSpec` existed but no engine function rendered it; faces were hand-coded per script, so every character got the same face (found in PR #51 output). | Resolved (PHASE 05 corrective revision): `build_face` + `FaceStyle`. | PHASE 05 |
| `KI-12` | Diagnostics | `review_animation_frames` reports `edge_clipping_frames` on every frame whenever the background is a full-bleed gradient (it compares edge pixels to one background sample). False positive, not a clipping error. | Open | PHASE 08 |
| `KI-13` | Character Views | Alternative views are face turns + offsets; no body turnaround construction (and no 3D reconstruction is promised). | Open | PHASE 05 follow-up / PHASE 07 |
| `KI-14` | Character Construction | Hands are mittens; no finger/hand-pose primitive. | Open | PHASE 07 |
| `KI-15` | Environments | `Perspective.box`/`room` are linear-perspective helpers only: no curved surfaces, no 3-point perspective, no automatic occlusion/clipping of props against walls (authors order layers). | Open | Future |
| `KI-17` | Motion / HyperFrames | HyperFrames warns `composition_file_too_large` for multi-shot storyboards (single-file compile, no sub-compositions); in this container Chrome lacks `HeadlessExperimental` so HF falls back to screenshot capture (correct, slower). | Open | PHASE 09 |
| `KI-18` | Motion / Acting | Acting beats animate a character as a whole (squash, hop, lean, nod); pose-to-pose limb acting inside one shot still needs the author to swap poses between shots (no per-limb IK tracks yet). | Open | Future |
| `KI-16` | Environments | Characters placed in environments have no automatic lighting/color integration (rim/ambient tint must be authored); scale comes from `Perspective.scale_at` but the foot anchor is supplied by the author. | Open | PHASE 08 |

## Maintenance Rule

- Never silently delete an issue; mark it `Resolved (PHASE XX)` with a brief summary of verification when closed.
- Add newly discovered issues with the next sequential `KI-XX` ID during phase execution.
