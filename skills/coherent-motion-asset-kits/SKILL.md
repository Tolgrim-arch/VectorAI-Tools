---
name: coherent-motion-asset-kits
title: Coherent Motion Graphics Asset Kits
category: motion_editorial
tags: [asset-kit, consistency, identity-profile, characters, icons, diagrams, motion-graphics]
recommended_ops: [apply_identity_profile, remap_palette, set_pivot, node_graph, rubber_hose_limb]
recommended_commands: [vectorai create, vectorai render, vectorai export]
summary: Build cohesive sets of characters, objects, icons, diagrams, and decorative accents sharing one visual identity profile.
disciplines: [motion_design, creative_direction, marketing, iconography]
capabilities: [asset-kit, consistency, identity-profile, characters]
request_types: [commercial_spot, explainer_video, audiovisual_content, motion_graphics, advertising]
activation_conditions: [asset-kit, consistency, identity-profile]
---

## 1. Principios visuales fundamentales
- **Shared DNA, distinct silhouettes:** Characters, objects, icons, diagrams, and decorative accents must share one `VisualIdentityProfile` (palette, stroke weight, irregularity, and shading language) while remaining instantly distinguishable by silhouette.
- **Visual hierarchy:** Decorative accents stay behind focal layers and below focal contrast so characters and diagrams lead the eye.

## 2. Descomposicion constructiva
Organize every motion asset kit into five clear roles:
1. `character` — expressive focal actor with semantic limb/face pivots.
2. `object` — props and physical metaphors interacting with the character.
3. `icon` — simplified high-contrast badges readable at small sizes.
4. `diagram` — `node_graph`, `git_timeline`, `data_flow_stream`, or `chart_primitive`.
5. `decorative` — low-contrast framing elements (paper edges, organic blobs, subtle textures).

## 3. Operaciones de VectorAI-Tools
- `apply_identity_profile`: Load a portable `VisualIdentityProfile` JSON and harmonize colors in OKLab.
- `remap_palette`: Constrain assets to a limited palette while preserving official brand/logo colors.
- `set_pivot`: Assign explicit anatomical or geometric `transform_origin` pivots for animation.
- `node_graph`, `git_timeline`, `data_flow_stream`, `chart_primitive`: Cohesive technical diagrams.

## 4. Construccion progresiva
1. Select or create an external portable `VisualIdentityProfile`.
2. Plan the kit with `build_asset_kit_plan` mapping each concept to a role and non-cliche metaphor.
3. Build each asset with persistent semantic IDs and shared stroke/irregularity settings.
4. Apply the identity profile while protecting official brand/logo colors via `tags: ["brand"]`.

## 5. Errores frecuentes de agentes IA
- Mixing incompatible stroke widths, palettes, or corner styles across assets in the same video.
- Accidentally remapping official brand/logo colors when harmonizing a scene.
- Reusing prefabricated illustration templates verbatim across unrelated topics.

## 6. Deteccion y correccion
- Verify all assets reference the same `VisualIdentityProfile` and check `preserved_nodes` after OKLab remapping.
- Inspect contact sheets to confirm consistent value hierarchy and silhouette clarity.

## 7. Criterios de calidad por estilo
- All assets share consistent stroke-to-scale ratio, corner roundness, and OKLab palette harmony.
- Official brand and logo colors remain untouched.
- Every animatable element exports with persistent semantic IDs and explicit pivots.
