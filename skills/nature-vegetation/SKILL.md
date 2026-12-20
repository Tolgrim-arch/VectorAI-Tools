---
name: nature-vegetation
title: Naturaleza y vegetacion
category: environment
summary: Crecimiento organico, ramificacion, masas de follaje, rocas, agua, nubes y perspectiva atmosferica sin repeticion mecanica.
tags: [naturaleza, vegetacion, arboles, plantas, rocas, agua, paisajes, organico]
recommended_ops: [organic_shape, skeleton_volume, expressive_silhouette, procedural_variation, repeat_along_path, material_finish, stippling]
recommended_commands: [color planes, color variations, preview]
related_skills: [color-lighting-materials, architecture, animal-anatomy]
disciplines: [illustration, motion_design]
capabilities: [naturaleza, vegetacion, arboles, plantas]
request_types: [vector_illustration, motion_graphics]
activation_conditions: [naturaleza, vegetacion, arboles]
---

# Naturaleza y vegetacion

## 1. Principios visuales fundamentales
- **Masas de follaje, no hojas sueltas:** agrupa el follaje en racimos/nubes de volumen (luz, medio tono, sombra profunda) y reserva hojas individuales solo para romper la silueta exterior.
- **Ramificacion y ahusamiento:** troncos, ramas y raices se afinan progresivamente en cada bifurcacion (`organic_shape` `branch`, `skeleton_volume`) con angulos asimetricos.
- **Asimetria y variacion natural:** la naturaleza evita repeticiones identicas; varia escala, inclinacion y matiz (`procedural_variation`, `color variations`).
- **Rocas por planos fracturados:** construye piedras con 3 planos claramente iluminados (superior claro, lateral medio, sombra profunda) y textura sutil de `stippling`.

## 2. Descomposicion constructiva
- Separa en planos de profundidad (`cielo`, `montanas_lejanas`, `plano_medio`, `vegetacion_principal`, `primer_plano`) aplicando `color planes` para perspectiva atmosferica.
- En arboles: `raices_tronco`, `ramas_internas`, `copa_sombra`, `copa_media`, `copa_luz`, `sombra_suelo`.

## 3. Operaciones de VectorAI-Tools
- Formas organicas: `organic_shape` (`blob`, `wave`, `branch`), `skeleton_volume`, `expressive_silhouette`.
- Distribucion natural: `procedural_variation`, `repeat_along_path` (hojas a lo largo de tallos).
- Materiales: `material_finish` (`foliage`, `wood`, `stone`, `water`), `stippling`, `cel_shade`.
- Profundidad y dispersion (API Python): `va.build_depth_stage` (planos atmosfericos con `depth` para parallax), `va.scatter_points` (semilla, distancia minima, zonas a evitar, orden de atras a delante).

## 4. Construccion progresiva
1. Establece paleta atmosferica con `vectorai color planes --planes 4`.
2. Bloquea terrenos, cuerpos de agua y siluetas de arboles/rocas.
3. Introduce racimos de follaje por capas de valor (oscuro atras, claro arriba/frente) y variaciones con `seed` determinista.
4. Valida separacion de planos en **GRAYSCALE (VALUES)** de `preview --eval`.

## 5. Errores frecuentes de agentes IA
- Arboles tipo "piruleta" (circulo perfecto sobre rectangulo recto) sin asimetria ni ramificacion.
- Repetir la misma hoja o arbol con identica escala y rotacion en fila mecanica.
- Mezclar verdes de igual saturacion en fondo y primer plano destruyendo la profundidad.

## 6. Deteccion y correccion
- Revisa `preview --eval` en escala de grises para asegurar que los planos de profundidad se separen claramente.
- Aplica `procedural_variation` y `expressive_silhouette` para romper simetrias artificiales.

## 7. Criterios de calidad por estilo
- **Paisaje editorial / flat:** planos atmosfericos limpios, siluetas organicas elegantes y ritmo de color.
- **Botanico / ilustrativo:** ramificacion fiel, nervaduras sutiles y contraste de luz filtrada.
