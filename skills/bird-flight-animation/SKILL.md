---
name: bird-flight-animation
title: Aves en vuelo animadas (paloma, pichon) con rig articulado y aleteo en bucle
category: creatures
summary: Crea pajaros lineless flat (paloma, pichon) con rig de alas articulado y un ciclo de aleteo biomecanico en bucle perfecto, listo para GIF/MP4/HyperFrames con un solo comando.
tags: [paloma, dove, pichon, pigeon, pajaro, bird, ave, aves, vuelo, flight, aleteo, flap, alas, wings]
recommended_ops: [set_pivot, group, path, ellipse, mirror]
recommended_commands: [vectorai motion bird, vectorai motion render, vectorai motion compile]
related_skills: [animal-anatomy, vector-animation, cinematic-motion-polish]
disciplines: [illustration, motion_design]
capabilities: [paloma, pajaro, aleteo, vuelo, bird, dove, flap]
request_types: [motion_graphics, vector_illustration, audiovisual_content, advertising]
activation_conditions: [paloma, dove, pajaro, bird, aleteo, vuelo]
---

## 1. Principios visuales fundamentales
- **El ala no es una paleta que gira:** en vista lateral el ala sube por encima del cuerpo, pasa de canto hacia la camara (escorzo) y baja por debajo mostrando la cara inferior. Se modela con `scale_y` positivo -> ~0.1 -> negativo sobre el pivote del hombro, no solo con rotacion.
- **Golpe descendente mas rapido que el ascendente** (~45 % / 55 % del ciclo) y con el ala barriendo hacia delante-abajo.
- **Las primarias (mano) llegan tarde:** se curvan en contra del movimiento en cada inversion (follow-through).
- **El cuerpo sube en el golpe descendente** (bob a contrafase), la cabeza se estabiliza y la cola cabecea con retraso.
- **Lineless flat:** sin contornos; la forma se separa por valor (blanco calido del cuerpo, sombras lavanda frias, ala lejana mas oscura).

## 2. Descomposicion constructiva
Rig de `build_bird` (vista lateral, mirando a la derecha, IDs semanticos con pivotes anatomicos en `metadata["pivot"]`):
`<id>` (raiz) > `<id>_wing_far` > `<id>_wing_far_hand` | `<id>_tail` | `<id>_feet` | `<id>_body` | `<id>_head` | `<id>_wing_near` > `<id>_wing_near_hand`.
El ala esta dibujada en pose "arriba"; el ala lejana va detras del cuerpo y desplazada.

## 3. Operaciones de VectorAI-Tools
- Un comando (escena + timeline + render + hoja de revision):
  `vectorai motion bird -o paloma.gif --species dove --review-sheet review.png --scene-out paloma.scene.json --timeline-out paloma.timeline.json --html-out paloma.html --json --compact`
- Especies: `dove` (paloma blanca), `pigeon` (pichon gris). Opciones: `--cycles`, `--period`, `--width/--height`, `--fps`, `--bird-scale`, `--no-render`.
- Python: `va.build_bird(species, id, x, y, scale, facing)`, `va.bird_flap_tracks(bird_id, duration, period, amplitude, phase_offset)`, `va.build_bird_flight_scene(...) -> (Scene, Timeline)`, `va.sample_cyclic_track(...)` para cualquier movimiento periodico portable.
- Varias aves: construye varios rigs con IDs distintos y `phase_offset` distinto en `bird_flap_tracks` para que no aleteen al unisono.

## 4. Construccion progresiva
1. `vectorai motion bird ... --review-sheet review.png` y mira la hoja de contactos (pose arriba, de canto, abajo).
2. Ajusta `--bird-scale` para que la punta del ala en pose alta no salga del lienzo.
3. Para otra escena: usa `build_bird` + `bird_flap_tracks` dentro de tu propio `Scene`/`Timeline` y anade trayectorias con pistas `tx`/`ty` sobre la raiz.
4. Duracion = multiplo exacto del periodo => bucle perfecto (las nubes del escenario se desplazan un numero entero de anchos de lienzo).

## 5. Errores frecuentes de agentes IA
- Rotar el ala 180 grados para bajarla (queda del reves y cruza el cuerpo).
- Aleteo senoidal simetrico y sin retraso de las primarias: parece mecanico.
- Ala blanca sobre nube blanca: coloca las nubes cercanas fuera de la trayectoria del ave.
- Duracion no multiplo del periodo: salto visible al reiniciar el bucle.

## 6. Deteccion y correccion
- `--review-sheet` y `review_animation_frames`: sin `frozen_frame_pairs` ni `sudden_jumps`.
- `edge_clipping_frames` sale en todos los fotogramas cuando el fondo es un degradado a sangre: es una heuristica contextual (fondo full-bleed), no un error del ave; comprueba visualmente que la punta del ala no se corta.

## 7. Criterios de calidad por estilo
- Flat lineless: 3 valores por masa (luz, medio, sombra fria), acentos calidos solo en pico y patas.
- La silueta debe leerse en las tres poses clave (arriba, de canto, abajo).
