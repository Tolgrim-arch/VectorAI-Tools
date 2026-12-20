---
name: animal-anatomy
title: Anatomia animal
category: creatures
summary: Biomecanica animal, cuadrupedos, aves, reptiles y peces construidos desde esqueleto, articulaciones y locomocion.
tags: [animales, anatomia, cuadrupedos, aves, fauna, biomecanica]
recommended_ops: [skeleton_volume, spline, expressive_silhouette, brush_stroke, material_finish, hatching]
recommended_commands: [preview, inspect, project apply]
related_skills: [fantasy-creatures, nature-vegetation, human-anatomy]
disciplines: [illustration, motion_design]
capabilities: [animales, anatomia, cuadrupedos, aves]
request_types: [vector_illustration, motion_graphics, advertising]
activation_conditions: [animales, anatomia, cuadrupedos]
---

# Anatomia animal

## 1. Principios visuales fundamentales
- **Mismo plano esqueletico, distintas proporciones:** mamiferos, aves y reptiles comparten columna, escapula, humero, radio, pelvis, femur y tibia, pero cambian las longitudes y el punto de apoyo (plantigrado, digitigrado, unguligrado).
- **Patas traseras no estan "dobladas al reves":** el angulo trasero prominente en perros, gatos y caballos es el **tobillo** elevado, mientras la rodilla esta mas arriba cerca del abdomen.
- **Curva S de columna y cuello:** define el caracter de la especie (elegancia felina, robustez bovina, perfil aerodinamico de aves y peces).
- **Peso y apoyo:** la escapula sobresale al cargar peso en patas delanteras.

## 2. Descomposicion constructiva
- Construye la columna (cuello -> caja toracica -> pelvis -> cola) con `skeleton_volume` (`spine`).
- Anade extremidades respetando la cadena articular real (escapula -> hombro -> codo -> muneca -> garra/pezuna; cadera -> rodilla -> tobillo -> pie).
- Separa extremidades cercanas y lejanas en subgrupos con valor tonal ligeramente mas oscuro en el lado lejano para profundidad.

## 3. Operaciones de VectorAI-Tools
- Volumenes organicos: `skeleton_volume`, `spline`, `expressive_silhouette`.
- Pelaje, plumas y escamas: `brush_stroke`, `procedural_pattern` (`scales`), `hatching`, `cel_shade`, `rim_light`.
- Variaciones de manada/bandada: `procedural_variation`.

## 4. Construccion progresiva
1. Traza la linea de columna y bloquea craneo, caja toracica y pelvis.
2. Anade extremidades en capas `far_limbs` y `near_limbs` con anclajes articulares.
3. Evalua la silueta de la especie en `preview --eval` (debe reconocerse solo por silueta).
4. Agrega rasgos especificos (orejas, hocico, alas, aletas, textura de pelaje/plumas) y sombra de contacto.

## 5. Errores frecuentes de agentes IA
- Confundir rodilla con tobillo en patas traseras de cuadrupedos.
- Patas rigidas como palos verticales sin angulos de amortiguacion.
- Alas de aves construidas como triangulos planos sin articulacion hombro-codo-mano ni capas de plumas.

## 6. Deteccion y correccion
- Revisa el panel **SILHOUETTE** de `preview --eval`: verifica que se distingan cuello, pecho, grupa y los 4 apoyos.
- Usa `project apply --scope near_limbs` para corregir proporciones de patas sin reconstruir el cuerpo.

## 7. Criterios de calidad por estilo
- **Naturalista / semirrealista:** biomecanica fiel, articulaciones precisas y textura direccional de pelaje o plumaje.
- **Estilizado / cartoon:** formas simplificadas que preservan el ritmo de columna y el caracter de la especie.
- **Iconografico:** silueta ultra limpia e inconfundible a 32px.
