---
name: vector-animation
title: Animacion vectorial
category: motion
summary: Principios de animacion (arcos, anticipacion, squash-and-stretch, easing), rigs jerarquicos por pivotes y morphing entre keyframes.
tags: [animacion, motion, keyframes, morphing, rig, pivotes, arcos, ciclos]
recommended_ops: [group, set_anchors, add_constraint, transform, morph, deform, use]
recommended_commands: [project apply, project diff, preview]
related_skills: [character-design, cartoon-chibi, visual-effects]
disciplines: [illustration, motion_design, rigging]
capabilities: [animacion, motion, keyframes, morphing]
request_types: [vector_illustration, motion_graphics, character_animation, advertising]
activation_conditions: [animacion, motion, keyframes]
---

# Animacion vectorial

## 1. Principios visuales fundamentales
- **Rig jerarquico por pivotes:** cada parte movil (`torso` -> `brazo` -> `antebrazo` -> `mano`) debe rotar alrededor de su articulacion real (`pivot`/`anchors`), nunca alrededor del centro del lienzo.
- **Arcos naturales:** las extremidades y objetos en movimiento describen arcos suaves, casi nunca lineas rectas mecanicas.
- **Anticipacion, accion y seguimiento (follow-through):** los elementos secundarios (cabello, capa, cola) reaccionan con ligero retraso respecto al cuerpo principal.
- **Consistencia de volumen:** al aplicar `squash` o `stretch`, compensa el eje opuesto para conservar el area visual.

## 2. Descomposicion constructiva
- Prepara una escena base modular en `.vproj.json` con grupos jerarquicos, `pivot` en cada articulacion y `add_constraint` (`attach_anchor`) para mantener uniones al posar.
- Genera keyframes como recetas que extienden (`extends`) la escena base modificando solo transformaciones y morphs.

## 3. Operaciones de VectorAI-Tools
- Rigging y poses: `group`, `set_anchors` (`pivot`, `anchors`), `add_constraint`, `transform` (`rotate`, `scale`, `translate`).
- Intermedios (in-betweens): `morph` (`steps` entre dos siluetas compatibles), `deform` (`bend`/`wave` con `phase` progresiva).
- Verificacion entre frames: `vectorai preview frame2.json --against frame1.json -o diff.png --json`.

## 4. Construccion progresiva
1. Construye el modelo en pose neutra con pivotes articulares exactos.
2. Crea keyframes extremos (contacto, paso, punto alto, impacto) mediante recetas `extends`.
3. Genera poses intermedias usando `morph` o interpolacion de angulos y `deform`.
4. Compara pares de frames con `preview --against` para verificar arcos, volumen y `changed_pixel_ratio`.

## 5. Errores frecuentes de agentes IA
- Rotar piezas sin `pivot` articular, provocando que las extremidades se despeguen del cuerpo.
- Perder volumen o proporciones entre frames al redibujar la geometria desde cero en vez de transformar/morphear.
- Movimiento lineal uniforme sin aceleracion/desaceleracion (easing).

## 6. Deteccion y correccion
- Usa `preview frame_n --against frame_prev` para detectar saltos bruscos o desprendimientos de extremidades.
- Ejecuta `solve_constraints` tras mover el torso para mantener ancladas cabeza y extremidades.

## 7. Criterios de calidad por estilo
- **UI / motion graphics:** curvas limpias, timing nitido y transiciones geometricas exactas (`morph`).
- **Personajes / videojuegos:** silueta clara en cada keyframe, arcos fluidos y volumen constante.
