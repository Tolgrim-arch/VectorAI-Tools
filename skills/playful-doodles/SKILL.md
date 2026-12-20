---
name: playful-doodles
title: Playful Doodles
category: motion-styles
summary: Trazos sueltos, expresivos y dinamicos ideales para videos explicativos, anotaciones animadas y graficos con personalidad.
tags: [doodles, sketch, hand-drawn, explainer, playful, line-art]
recommended_ops: [spline, brush_stroke, taper_stroke, path, organic_shape]
recommended_commands: [preview, export --profile hyperframes]
related_skills: [naive-art, geometric-cartoon, motion-vertical-hyperframes]
disciplines: [illustration, motion_design]
capabilities: [doodles, sketch, hand-drawn, explainer]
request_types: [vector_illustration, motion_graphics]
activation_conditions: [doodles, sketch, hand-drawn]
---

# Playful Doodles

## 1. Principios visuales fundamentales
- **Energia de trazo manual:** lineas fluidas con `stroke_linecap="round"`, extremos ligeramente ahusados y curvas abiertas.
- **Relleno desplazado (*offset fill*):** desplaza sutilmente el bloque de color 2-4 px respecto al trazo para dar frescura editorial.
- **Ideal para animacion *draw-on*:** trazos limpios y continuos que se dibujan progresivamente en video (`stroke-dashoffset` / `pathLength="100"`).

## 2. Descomposicion constructiva
- Separa capa de rellenos suaves debajo y capa de trazos gestuales arriba.
- Manten cada elemento con pocos nodos para que el trazo respire.

## 3. Operaciones de VectorAI-Tools
- Trazos: `spline`, `brush_stroke`, `taper_stroke`, `path`.
- Simplificacion: `simplify`, `smooth_path`.

## 4. Construccion progresiva
1. Traza los gestos principales con curvas amplias y pocos puntos de control.
2. Anade rellenos planos o pastel ligeramente desplazados detras de la linea.
3. Incluye micro-acentos gestuales (chispas, flechas, ondas) con moderacion.
4. Verifica grosor consistente con `inspect --json`.

## 5. Errores frecuentes de agentes IA
- Generar rutas con cientos de nodos temblorosos que parecen ruido digital.
- Variar arbitrariamente el grosor del trazo entre elementos vecinos.

## 6. Deteccion y correccion
- Usa `preview --view nodes` para confirmar curvas limpias y economicas.

## 7. Criterios de calidad por estilo
- Frescura inmediata, alta legibilidad en movimiento y trazos listos para animacion *draw-on*.
