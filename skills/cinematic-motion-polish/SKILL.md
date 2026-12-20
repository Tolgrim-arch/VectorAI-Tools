---
name: cinematic-motion-polish
title: Cinematic 2D Motion Polish (Springs, Arcs, Smears & Secondary Action)
category: motion_editorial
tags: [springs, easing, smear-frames, dust-puffs, secondary-motion, follow-through, blink, on-twos]
recommended_ops: [silicone_limb, squash_stretch, set_pivot, pointing_arm, flexible_tail]
recommended_commands: [vectorai create, vectorai render, vectorai export]
summary: Elevate vector animations from mechanical loops to studio-grade 2D motion using damped springs, anticipation/overshoot, 2D arcs, smear frames, impact dust, secondary follow-through, and living idle holds.
disciplines: [motion_design, creative_direction, marketing]
capabilities: [springs, easing, smear-frames, dust-puffs]
request_types: [commercial_spot, explainer_video, audiovisual_content, motion_graphics, advertising]
activation_conditions: [springs, easing, smear-frames]
---

## 1. Principios visuales fundamentales
- **Peso y físico real sobre senoides planas:** Usa resortes amortiguados (`spring_eval`) y curvas de anticipación + *overshoot* (`anticipation_overshoot_ease`) en lugar de interpolación lineal o `sin(t)` uniforme.
- **Todo se mueve en arcos:** Las manos, saltos y objetos lanzados viajan en arcos parabólicos (`motion_arc_point`), nunca en líneas rectas robóticas.
- **Vida en las pausas (*living holds*):** Incluso cuando un personaje está quieto, respira sutilmente (`idle_breathe`) y parpadea de forma orgánica con parpadeos dobles ocasionales (`deterministic_blink`).
- **Energía en movimientos rápidos:** Usa *smear frames* (`build_smear_arc_d`) durante giros o golpes rápidos y nubes de polvo (`build_impact_dust_ops`) en pisadas o aterrizajes.

## 2. Descomposicion constructiva
- **Capa primaria:** torso/pelvis/cabeza dirigida por `spring_eval` o `anticipation_overshoot_ease`.
- **Capa secundaria (con inercia):** cabello, orejas, bufanda o accesorios evaluados mediante `secondary_follow_through(primary_fn, t, lag=0.08)` para llegar ligeramente después.
- **Capa de impacto y velocidad:** `build_smear_arc_d` (1–2 fotogramas en el pico de velocidad) y `build_impact_dust_ops` en el punto de contacto con el suelo.
- **Ritmo artesanal ("on twos"):** `step_hold_time(t, hold_fps=12.0)` para estética editorial/anime dentro de vídeos de 30 o 60 fps.

## 3. Operaciones de VectorAI-Tools
- `Timeline`, `Track`, `Keyframe`, `stagger_tracks`: coreografía declarativa multipista (cascadas de tipografía cinética, badges e iconos con `spring` y `anticipation_overshoot`).
- `CameraShake` y pistas `__camera__` (`cam_x`, `cam_y`, `cam_zoom`, `cam_rot`): cámara virtual 2D con paneo, zoom, inclinación y *shake* de impacto.
- `trim_path_d`: dibujado progresivo exacto (subdivisión de Casteljau) para *logo reveals*, subrayados y flechas.
- `morph_paths_d`: interpolación vectorial entre formas topológicamente compatibles.
- `compile_timeline_to_hyperframes_html`: compila directamente `Scene + Timeline` a HTML/JS seekable de HyperFrames sin escribir JS manual.
- `spring_eval`, `anticipation_overshoot_ease`, `motion_arc_point`, `secondary_follow_through`, `deterministic_blink`, `idle_breathe`, `build_smear_arc_d`, `build_impact_dust_ops`, `step_hold_time`.

## 4. Construccion progresiva
1. Construye la escena con pivotes semánticos (`set_pivot`) y organiza la coreografía declarativa en un `Timeline` usando `stagger_tracks` y easings `spring` / `anticipation_overshoot`.
2. Añade movimientos de cámara virtual (`__camera__` + `CameraShake` en impactos) y revelados de trazos con `trim_end` (`trim_path_d`) o *morphing* (`morph_paths_d`).
3. Incorpora `secondary_follow_through`, `deterministic_blink` e `idle_breathe` para dar vida orgánica.
4. Compila directo a HyperFrames con `compile_timeline_to_hyperframes_html` y valida la hoja de contacto con `review_animation_frames`.

## 5. Errores frecuentes de agentes IA
- Animar todas las propiedades con la misma fase y el mismo `sin(t)`, haciendo que todo se sienta mecánico.
- Dejar personajes completamente congelados durante las pausas entre acciones.
- Abusar de *smear frames* en movimientos lentos (solo deben aparecer 1–2 fotogramas en movimientos rápidos).

## 6. Deteccion y correccion
- Revisa la hoja de contacto (`review_animation_frames`) para confirmar que existe anticipación antes de la acción, arco en el recorrido y *follow-through* en los elementos secundarios.

## 7. Criterios de calidad por estilo
- Movimiento con peso, personalidad y ritmo cinematográfico; 100% determinista por tiempo `t` para HyperFrames; cero aspecto robótico.
