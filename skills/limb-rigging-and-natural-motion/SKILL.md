---
name: limb-rigging-and-natural-motion
title: Limb Rigging, Bones, IK & Silicone-Rod Natural Motion
category: motion_editorial
tags: [rigging, bones, ik, walk-cycle, silicone-limb, rubber-hose, tail, pointing-arm, animation]
recommended_ops: [silicone_limb, pointing_arm, flexible_tail, set_pivot, squash_stretch]
recommended_commands: [vectorai create, vectorai render, vectorai export]
summary: Animate natural walk cycles, circular-bending knees/elbows, silicone-rod pointing arms (e.g. pointing at a chalkboard), and follow-through tails using bones, 2-bone IK, and flexible splines.
disciplines: [motion_design, creative_direction, marketing, rigging, iconography]
capabilities: [rigging, bones, ik, walk-cycle]
request_types: [commercial_spot, explainer_video, audiovisual_content, motion_graphics, character_animation, advertising]
activation_conditions: [rigging, bones, ik]
---

## 1. Principios visuales fundamentales
- **Caminar natural ≠ péndulo rígido:** Al caminar, el pie en fase de apoyo (*stance*) se apoya plano en el suelo deslizándose hacia atrás respecto a la cadera, mientras el pie en fase de avance (*swing*) se levanta en arco parabólico doblando la rodilla de forma circular hacia delante.
- **Curvatura tipo barra de silicona:** Para estilos *cartoon*, *cozy* o *editorial*, las extremidades no necesitan bisagras angulosas: al acortarse la distancia entre hombro/cadera y mano/pie, la extremidad se arquea suavemente conservando su longitud (`silicone_limb` con `roundness=0.85..0.95`).
- **Follow-through y acción superpuesta:** Colas, bufandas, cabello y brazos que apuntan deben responder con onda viajera y desfase temporal (`flexible_tail`, `phase_lag`), nunca moverse como tablas rígidas.

## 2. Descomposicion constructiva
- **Caminata (2 piernas):**
  - `leg_back` (desfasada `+0.5` del ciclo, tono ligeramente más oscuro para profundidad) pintada **detrás** del cuerpo.
  - `body_group` con rebote vertical doble por ciclo (punto más bajo en contacto, más alto en *passing*) e inclinación sutil hacia la dirección de avance.
  - `leg_front` pintada **delante** o integrada con el cuerpo, usando el mismo `ground_y`.
- **Brazo señalando texto en pizarrón:**
  - `shoulder` anclado al torso + `target` en la palabra/elemento del pizarrón -> `pointing_arm` curva el brazo como barra de silicona y alinea automáticamente palma + dedo índice hacia el objetivo.
- **Colas y cintas:** cadena multi-segmento (`flexible_tail`) cuya amplitud crece progresivamente desde la raíz hasta la punta.

## 3. Operaciones de VectorAI-Tools
- `solve_two_bone_ik(root, target, len1, len2, bend_dir)`: cinemática inversa analítica de 2 huesos.
- `SkeletonRig` / `Bone`: cadena jerárquica con cinemática directa (`solve_fk`).
- `silicone_limb` / `silicone_limb_d`: curva Bézier cúbica con curvatura circular y conservación de longitud.
- `pointing_arm` / `build_pointing_arm`: brazo flexible de silicona + mano y dedo índice apuntando a cualquier coordenada objetivo.
- `flexible_tail` / `flexible_tail_d`: cola o cinta orgánica con onda viajera determinista por `time_sec`.
- `evaluate_walk_cycle(phase, ...)`: evaluador determinista de caminata (apoyo plano, arco de paso, rodilla circular y rebote de pelvis).

## 4. Construccion progresiva
1. Fija `ground_y`, `hip_y`, `stride_length`, `step_height` y **`limb_thickness`** coherentes con las proporciones del personaje.
2. Evalúa `evaluate_walk_cycle(phase, ..., limb_thickness=...)`: el tobillo (`ankle`) se eleva automáticamente `limb_thickness / 2` sobre `ground_y` y devuelve `foot_d` listo para renderizar sin que el extremo redondeado de la pierna se trague el pie.
3. Adjunta pies o manos alineados con `foot_angle_deg` / `end_tangent_deg` y redondea cualquier esquina aguda (`soften_corners`).
4. Valida capas con `audit_layer_coherence` y revisa la hoja de contacto con `review_animation_frames`.

## 5. Errores frecuentes de agentes IA
- Rotar piernas rígidas como un compás sin doblar rodillas ni levantar el pie en el *swing*.
- **Omitir `limb_thickness` en piernas gruesas con `stroke_linecap="round"`:** el semicírculo de radio `thickness / 2` sobresale por debajo del tobillo, atraviesa el suelo y **se traga visualmente el pie**. Pasa siempre `limb_thickness` a `evaluate_walk_cycle` y usa `foot_d` / `build_aligned_foot_d`.
- Doblar la rodilla hacia atrás (revisa `bend_dir`: en SVG con Y hacia abajo, caminar hacia `+x` usa `bend_dir=-1`).
- Apuntar con un brazo recto y rígido en lugar de curvarlo suavemente con `pointing_arm`.

## 6. Deteccion y correccion
- Genera una hoja de contacto con `review_animation_frames` y verifica que en la fase de apoyo el pie toca `ground_y` plano y en la fase de paso la rodilla forma una curva circular limpia.
- Confirma que la longitud visual de la pierna/brazo no se estira ni encoge de forma antinatural.

## 7. Criterios de calidad por estilo
- Paso con peso real, rodillas y codos con curvatura orgánica/circular fluida, manos y dedos índice claramente orientados al objetivo, y colas con onda continua y determinista.
