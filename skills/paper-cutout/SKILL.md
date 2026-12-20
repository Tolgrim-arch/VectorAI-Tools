---
name: paper-cutout
title: Paper Cutout
category: motion-styles
summary: Estetica de papel recortado por capas con profundidad real, sombras proyectadas suaves y siluetas limpias.
tags: [paper-cutout, papercraft, layers, depth, shadows, editorial]
recommended_ops: [polygon, path, boolean, cast_shadow, linear_gradient]
recommended_commands: [preview, critique]
related_skills: [textured-editorial, flat-editorial, cozy-game]
disciplines: [illustration, motion_design]
capabilities: [paper-cutout, papercraft, layers, depth]
request_types: [vector_illustration, motion_graphics, advertising]
activation_conditions: [paper-cutout, papercraft, layers]
---

# Paper Cutout

## 1. Principios visuales fundamentales
- **Profundidad por capas fisicas:** cada plano se lee como una cartulina recortada superpuesta con una sombra proyectada coherente en direccion y suavidad.
- **Siluetas recortables:** evita lineas sueltas imposibles de cortar en papel; todo forma piezas cerradas con borde nitido.
- **Iluminacion direccional consistente:** una sola fuente de luz define todos los desplazamientos de sombra y sutiles bordes iluminados.

## 2. Descomposicion constructiva
- Orden estricto de capas de atras hacia adelante; debajo de cada pieza principal coloca su sombra desplazada con baja opacidad.

## 3. Operaciones de VectorAI-Tools
- Piezas: `path`, `polygon`, `boolean`, `offset_path`.
- Profundidad: `cast_shadow`, `linear_gradient` sutil, `clip_path`.

## 4. Construccion progresiva
1. Define direccion unica de luz (ej. superior izquierda).
2. Construye de 4 a 6 capas principales de fondo a primer plano.
3. Anade sombra proyectada consistente y sutil brillo de borde en cada capa.
4. Comprueba separacion tonal en `preview --view grayscale`.

## 5. Errores frecuentes de agentes IA
- Sombras apuntando en direcciones contradictorias.
- Sombras demasiado negras que parecen suciedad en lugar de papel.

## 6. Deteccion y correccion
- Verifica coherencia de sombras y separacion de capas en `preview --sheet`.

## 7. Criterios de calidad por estilo
- Sensacion tangible de relieve por capas, limpieza grafica y elegancia editorial.
