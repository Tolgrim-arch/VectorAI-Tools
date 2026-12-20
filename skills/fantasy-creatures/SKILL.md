---
name: fantasy-creatures
title: Criaturas fantasticas
category: creatures
summary: Diseno creible de monstruos, dragones y seres ineditos combinando biomecanica real, silueta memorable y ecologia visual.
tags: [criaturas, fantasia, monstruos, dragones, concept-art, hibridos]
recommended_ops: [skeleton_volume, organic_shape, expressive_silhouette, procedural_pattern, material_finish, rim_light]
recommended_commands: [preview, critique, project apply]
related_skills: [animal-anatomy, character-design, visual-effects]
disciplines: [illustration, motion_design]
capabilities: [criaturas, fantasia, monstruos, dragones]
request_types: [vector_illustration, motion_graphics]
activation_conditions: [criaturas, fantasia, monstruos]
---

# Criaturas fantasticas

## 1. Principios visuales fundamentales
- **Anatomia creible para seres imposibles:** ancla cualquier criatura inedita en principios biomecanicos reales (insercion muscular, equilibrio de peso, centro de gravedad).
- **Lectura funcional de rasgos:** cuernos, alas, colas, branquias o caparazones deben parecer adaptados al entorno y modo de movimiento de la criatura.
- **Contraste de formas y texturas:** combina zonas duras/angulosas (escamas, cuernos, hueso) con zonas blandas/curvas (membranas, vientre, musculatura).
- **Punto focal claro:** concentra el mayor contraste de detalle y valor en cabeza, ojos y silueta dorsal.

## 2. Descomposicion constructiva
- Define 1) silueta primaria (esqueleto y masas), 2) estructuras secundarias (alas, colas, crestas), 3) detalles superficiales (escamas, marcas, bioluminiscencia).
- Manten cada apendice en un subgrupo propio (`cabeza`, `alas`, `cola`, `extremidades`) para iterar poses sin romper el cuerpo.

## 3. Operaciones de VectorAI-Tools
- Estructura: `skeleton_volume`, `organic_shape` (`blob`, `branch`), `spline`, `expressive_silhouette`.
- Superficies: `procedural_pattern` (`scales`), `material_finish` (`stone`, `foliage`, `glass`, `metal`), `hatching`, `stippling`.
- Atmosfera: `rim_light`, `cel_shade`, `cast_shadow`, `ambient_occlusion`.

## 4. Construccion progresiva
1. Establece funcion ecologica y proporciones (depredador agil, coloso pesado, ser acuatico/volador).
2. Bloquea silueta con `skeleton_volume` y valida reconocibilidad en `preview --eval`.
3. Incorpora apendices y asimetrias controladas (`expressive_silhouette`, `symmetry`).
4. Aplica iluminacion coherente, texturas vectoriales recortadas y acentos de contraste en el rostro.

## 5. Errores frecuentes de agentes IA
- Pegar partes de animales distintos sin transicion anatomica ni cuello/hombros creibles.
- Sobrecargar toda la criatura con escamas o puas uniformes que destruyen la jerarquia visual.
- Alas demasiado pequenas para sostener el cuerpo o mal ancladas al lomo.

## 6. Deteccion y correccion
- Usa `preview --eval` (silueta y escala de grises) para comprobar si la cabeza y postura destacan de inmediato.
- Reduce densidad de texturas en zonas secundarias y refuerza `rim_light` o `ambient_occlusion` en los puntos de union.

## 7. Criterios de calidad por estilo
- **Concept art / semirrealista:** anatomia convincente, volumen solido y materiales diferenciados.
- **Estilizado / videojuegos:** silueta iconica exagerada, lectura instantanea en combate o miniatura.
- **Editorial / mitologico:** ritmo ornamental y uso expresivo de line art y contraste tonal.
