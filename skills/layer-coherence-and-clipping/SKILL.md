---
name: layer-coherence-and-clipping
title: Layer Coherence, Anatomical Z-Order & Containment Clipping
category: quality_control
tags: [layers, z-order, clipping, containment, connectivity, animation-qa, diagnostics]
recommended_ops: [set_pivot, cartoon_eye_rig, mouth_rig, rubber_hose_limb]
recommended_commands: [vectorai inspect, vectorai render, vectorai validate]
summary: Prevent inverted layers (back hair over body, body over head), overflowing tongues/pupils, and disconnected joints in vector illustrations and animations.
disciplines: [illustration, motion_design]
capabilities: [layers, z-order, clipping, containment]
request_types: [vector_illustration, motion_graphics]
activation_conditions: [layers, z-order, clipping]
---

## 1. Principios visuales fundamentales
- **El orden de pintado SVG es sagrado:** Lo que se declara primero se dibuja detrás; lo que se declara después se dibuja encima. Un error de Z-order destruye instantáneamente la credibilidad de un personaje.
- **Orden anatómico canónico (de atrás hacia adelante):**
  1. `background` (fondo)
  2. `hair_back` / `cape` (pelo trasero siempre detrás del torso y cuello)
  3. `back_limb` (extremidades traseras)
  4. `lower_body` (`pants`, piernas) y `torso` (`sweater`, `jacket`, `body`)
  5. `neck` (cuello detrás de la cabeza, encima del torso)
  6. `front_limb` (brazos/manos frontales)
  7. `head` / `face` y `ear`
  8. `facial_feature` (`eye`, `nose`, `mouth`, `brow`)
  9. `hair_front` / `bangs` (flequillo por encima de la frente, sin tapar nariz ni boca)
  10. `accessory` (`glasses`, `hat`, `headband`)
- **Contención estricta:** Las lenguas nunca deben salirse de la cavidad de la boca, ni las pupilas/párpados de la esclerótica del ojo.

## 2. Descomposicion constructiva
- **Nunca metas `hair_back` dentro de `head_group` si `head_group` se dibuja después del torso:** si el pelo trasero debe quedar detrás del suéter/hombros, colócalo en un grupo `hair_back_group` **antes** del torso y sincroniza su pivote/rotación con la cabeza.
- **Conectividad sin huecos:** El cuello debe solaparse tanto con la parte superior del torso como con la base de la cabeza para que al inclinar la cabeza nunca aparezca un espacio vacío.

## 3. Operaciones de VectorAI-Tools
- `audit_layer_coherence(scene, connections=..., containment=...)`: detecta automáticamente inversiones de Z-order, desbordamientos de contención (`mouth_tongue`, `pupil_core`) y piezas desconectadas.
- `enforce_anatomical_z_order(container)`: ordena automáticamente los hijos según prioridad anatómica.
- `review_animation_frames(gif_path, contact_sheet_path=...)`: inspecciona visualmente fotogramas clave para confirmar que ninguna capa se cruza durante la animación.

## 4. Construccion progresiva
1. Define primero las capas traseras (`bg`, `hair_back`, `back_limb`).
2. Construye el cuerpo (`pants`, `torso`, `neck`, `front_limb`).
3. Construye la cabeza (`head`, `ear`, `eye`, `nose`, `mouth`, `hair_front`, `accessory`).
4. Ejecuta `audit_layer_coherence` en la pose base y en los extremos de la animación antes de entregar.

## 5. Errores frecuentes de agentes IA
- Poner `hair_back` dentro de `head_group` encima del suéter, haciendo que el pelo trasero tape los hombros.
- Dejar que la lengua sobresalga por debajo de la boca al abrirla (`open_a`, `open_e`).
- Rotar la cabeza sin solapamiento suficiente con el cuello, creando una brecha visible.

## 6. Deteccion y correccion
- Ejecuta `audit_layer_coherence(scene)` y resuelve el 100% de `z_order_violations`, `containment_violations` y `disconnections`.
- Revisa la hoja de contacto de `review_animation_frames` para validar visualmente que el orden de capas se mantiene en todos los fotogramas.

## 7. Criterios de calidad por estilo
- Cero inversiones de capas (pelo trasero siempre detrás del torso, cabeza siempre encima del cuello/cuerpo), cero desbordamientos de lengua/pupilas y cero piezas desconectadas en toda la animación.
