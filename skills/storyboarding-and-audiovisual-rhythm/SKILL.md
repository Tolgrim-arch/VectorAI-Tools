---
name: storyboarding-and-audiovisual-rhythm
title: Multi-Shot Storyboarding, Visual Continuity & Audiovisual Rhythm
category: motion_editorial
tags: [storyboard, shots, rhythm, pacing, transitions, continuity, motion]
disciplines: [motion_design, storytelling, directing]
capabilities: [multi_shot_sequencing, variable_pacing, directional_continuity, active_character_staging]
request_types: [commercial_spot, explainer_video, brand_reveal, vertical_9_16, motion_graphics]
activation_conditions: [multi_shot_video, animation_longer_than_2s, commercial_or_narrative_piece]
dependencies: [creative-brief-and-marketing-hooks]
complementary_skills: [art-direction-and-composition, commercial-motion-directing]
related_tools: [Storyboard, Shot, TransitionSpec, audit_storyboard_shots, compile_storyboard_to_hyperframes_html]
validation_criteria: [distinct_shot_framing, varied_pacing_unless_intentional, zero_objective_errors_per_shot]
recommended_ops: [Storyboard, Shot, TransitionSpec, spatial_blueprint]
recommended_commands: [vectorai art-direct grid, vectorai motion compile, vectorai motion render]
summary: Structure multi-shot audiovisual pieces using independent Shot units, variable rhythm, directional transitions, and active subject staging without rigid shot-count rules.
---

## 1. Principios visuales fundamentales
- **Planos independientes (`Shot`), nunca capas apiladas:** Construye cada plano como una unidad `(Scene, Timeline)` limpia dentro de un `Storyboard` con su propia intención narrativa y transición de salida.
- **Ritmo con contraste (no metrónomo involuntario):** Salvo que una estética mecánica/musical exija cortes equidistantes, alterna planos breves de impacto con planos de lectura y un cierre con respiro de absorción.
- **Variedad de escala y encuadre:** Alterna entre plano general, detalle, división asimétrica y primer plano tipográfico para mantener atención visual sin depender de un número fijo de planos.
- **Personaje activo (cuando existe):** Una mascota no es obligatoria; pero si la pieza incluye un personaje, debe *actuar* en la narrativa (interactuar con objetos, reaccionar a transiciones o guiar la mirada), no flotar desconectado como un sticker.

## 2. Descomposicion constructiva
- Cada `Shot` declara: `id`, `duration`, `narrative_role`, `archetype`, `scene`, `timeline`, `transition_out`.
- Las transiciones (`angled_wipe`, `iris_wipe`, `blob_wipe`, `flash_cut`) llevan continuidad direccional entre planos consecutivos.

## 3. Operaciones de VectorAI-Tools
- `Storyboard`, `Shot`, `evaluate_storyboard_scene`, `render_storyboard_media`, `compile_storyboard_to_hyperframes_html` (`vectorai/art/storyboard.py`).
- `audit_storyboard_shots` (`vectorai/inspect/art_direction.py`) y `compare_python_vs_hyperframes` (`vectorai/preview/parity.py`).
- Encuadre y actuacion (API Python): `va.frame_subject` (wide/full/medium/medium_close/close_up, tercios, sin bordes vacios), `va.camera_move`, `va.acting_beat` (breathe/hop/nod/lean/bounce/shiver con anticipacion y asentamiento) y `va.merge_tracks`; ejemplo completo en `portfolio/phase07_motion/film.py`.

## 4. Construccion progresiva
1. Define la lista de `Shot`s desde el `CreativeBrief` (adaptando cantidad y duración al mensaje).
2. Asigna arquetipos espaciales distintos a planos adyacentes.
3. Ejecuta `audit_storyboard_shots(sb)` (revisa entrada, medio y salida de cada plano + transiciones).
4. Renderiza hoja de contacto y valida paridad real con `compare_python_vs_hyperframes` si entregas HyperFrames HTML.

## 5. Errores frecuentes de agentes IA
- Apilar todos los planos en un solo `Scene` ocultándolos con `opacity: 0`.
- Asignar exactamente la misma duración a todos los planos sin intención rítmica.
- Repetir la misma composición centrada en planos consecutivos.

## 6. Deteccion y correccion
- Revisa `objective_errors` (colisiones de texto, recortes, invisibilidad accidental) y evalúa `heuristic_warnings` distinguiendo defectos reales de excepciones estilísticas justificadas.

## 7. Criterios de calidad por estilo
- Fluidez entre cortes, legibilidad instantánea en cada plano, coherencia de marca y paridad verificada entre render Python y exportación HyperFrames.
