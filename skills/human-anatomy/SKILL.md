---
name: human-anatomy
title: Anatomia humana
category: figure
summary: Proporciones, gesto, linea de accion, caja toracica, pelvis y extremidades construidas desde esqueleto y masas.
tags: [anatomia, figura, cuerpo, proporciones, gesto, esqueleto, pose]
recommended_ops: [skeleton_volume, spline, add_constraint, set_anchors, mirror, foreshorten, brush_stroke]
recommended_commands: [project apply, query, preview, critique]
related_skills: [faces-expressions, hands-feet, hair-clothing, character-design]
disciplines: [illustration, motion_design]
capabilities: [anatomia, figura, cuerpo, proporciones]
request_types: [vector_illustration, motion_graphics]
activation_conditions: [anatomia, figura, cuerpo]
---

# Anatomia humana

## 1. Principios visuales fundamentales
- **Linea de accion y contrapposto:** el ritmo del torso y la inclinacion opuesta entre hombros y caderas crean peso y vida; evita poses rigidas en "T" o simetria mecanica salvo en vistas tecnicas.
- **Bloques de masa:** cabeza, caja toracica y pelvis son volumenes rigidos unidos por cuello y cintura flexibles.
- **Proporciones flexibles segun estilo:** usa la altura de la cabeza como modulo (7.5-8 realista, 6-7 anime/estilizado, 2-4 chibi) manteniendo coherencia interna en extremidades.
- **Centro de gravedad:** en poses estaticas, la proyeccion vertical del centro de masa debe caer sobre el pie de apoyo o entre ambos pies.

## 2. Descomposicion constructiva
- Define anclajes articulares (`neck`, `shoulder_l/r`, `elbow_l/r`, `wrist_l/r`, `hip_l/r`, `knee_l/r`, `ankle_l/r`).
- Construye torso y pelvis como masas diferenciadas; luego une extremidades con `skeleton_volume` (radios mayores en hombro/muslo y menores en muneca/tobillo).
- Agrupa por subarboles editables (`cabeza`, `torso`, `brazo_izq`, `brazo_der`, `piernas`).

## 3. Operaciones de VectorAI-Tools
- Estructura articulada: `skeleton_volume` (`bones`/`spine`), `set_anchors`, `add_constraint` (`attach_anchor`).
- Gesto y volumen: `expressive_silhouette`, `foreshorten` (extremidades hacia camara), `cel_shade`, `ambient_occlusion`.
- Edicion aislada: `project apply --scope brazo_der` para corregir una extremidad sin mover el torso.

## 4. Construccion progresiva
1. Traza la linea de accion y posiciona cabeza, caja toracica y pelvis.
2. Coloca anclajes articulares y bloquea extremidades con `skeleton_volume`.
3. Verifica silueta y equilibrio con `preview --eval` antes de anadir ropa o detalles.
4. Ajusta solapamientos (overlap) de musculos/articulaciones y agrega oclusion en pliegues.

## 5. Errores frecuentes de agentes IA
- Extremidades de longitudes desiguales sin justificacion de escorzo.
- Articulaciones dobladas en sentido anatomico imposible (codos o rodillas invertidos).
- Hombros desconectados del torso o cuello desalineado respecto a la columna.

## 6. Deteccion y correccion
- Consulta cotas exactas con `vectorai query --group brazo_izq --json` y compara longitudes contra el lado opuesto.
- Revisa el panel **SILHOUETTE** de `preview --eval`: si un brazo se funde con el torso, separa la pose o refuerza el contraste/rim light.
- Usa `add_constraint` (`attach_anchor`) para mantener cabeza y extremidades unidas al mover el torso.

## 7. Criterios de calidad por estilo
- **Realista / semirrealista:** anatomia creible, transiciones suaves en articulaciones y peso gravitacional claro.
- **Anime / comic:** simplificacion de masas musculares, silueta dinamica y lineas de accion amplificadas.
- **Cartoon / estilizado:** exageracion intencional de proporciones manteniendo continuidad articular y lectura inmediata.
