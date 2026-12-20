---
name: vector-fundamentals
title: Fundamentos de ilustracion vectorial
category: foundations
summary: Silueta, curvas limpias, economia de nodos, jerarquia de capas y control de forma en SVG.
tags: [vector, svg, silueta, curvas, bezier, fundamentos, composicion]
recommended_ops: [layer, group, spline, bezier, path_edit, boolean, fillet, fit_to_viewbox]
recommended_commands: [validate, inspect, preview, critique]
related_skills: [color-lighting-materials, artistic-evaluation-correction]
disciplines: [illustration, motion_design]
capabilities: [vector, svg, silueta, curvas]
request_types: [vector_illustration, motion_graphics]
activation_conditions: [vector, svg, silueta]
---

# Fundamentos de ilustracion vectorial

## 1. Principios visuales fundamentales
- **Silueta antes que detalle:** toda forma debe leerse primero como silueta cerrada de alto contraste.
- **Economia de puntos de control:** coloca anclas en extremos (maximos/minimos de X e Y) y puntos de inflexion; menos nodos producen curvas mas limpias y editables.
- **Ritmo grande-mediano-pequeno:** combina masas primarias (60%), secundarias (30%) y acentos (10%) para evitar composiciones monotonas.
- **Separacion por planos:** organiza fondo, plano medio, sujeto principal e iluminacion en capas semanticas independientes.

## 2. Descomposicion constructiva
- Reduce cualquier sujeto inedito a bloques simples: envolvente global, ejes de direccion, volumenes primarios y recortes negativos.
- Separa cada subparte editable en su propio `group` con `id`, `name`, `tags` y `anchors` antes de detallar.

## 3. Operaciones de VectorAI-Tools
- Estructura: `layer`, `group`, `set_anchors`, `set_tags`.
- Geometria base: `spline`, `bezier`, `regular_polygon`, `boolean` (`union`/`difference`), `fillet`, `chamfer`, `simplify`.
- Precision local: `path_edit` (`move_anchor`, `set_handle`, `insert_anchor`, `enforce_tangency`).
- Composicion: `align`, `distribute`, `fit_to_viewbox`, `place_relative`.

## 4. Construccion progresiva
1. Define el lienzo y las capas (`background`, `base`, `details`, `lighting`).
2. Bloquea la silueta global con primitivas o `spline` y verifica con `preview --eval`.
3. Refina contornos con `boolean`, `fillet` y `path_edit`.
4. Agrega planos secundarios, color y acabado mediante transacciones aisladas (`project apply --scope`).

## 5. Errores frecuentes de agentes IA
- Calcular curvas Bezier complejas a ciegas con demasiados segmentos y quiebres de tangencia.
- Apilar primitivas desconectadas sin unificar siluetas (`boolean union`) ni recortar sombras (`clip_path`).
- Dejar tangencias accidentales entre bordes cercanos o detalles ilegibles a escala reducida.

## 6. Deteccion y correccion
- Ejecuta `vectorai inspect --json` para detectar segmentos degenerados, auto-intersecciones y desbordamientos.
- Ejecuta `vectorai critique --json` para localizar tangencias accidentales y legibilidad por tamano.
- Usa `path_edit` (`enforce_tangency`) para suavizar quiebres y `simplify` para limpiar nodos redundantes.

## 7. Criterios de calidad por estilo
- **Minimalista / flat:** contornos geometricos precisos, 0 tangencias, lectura clara a 32px.
- **Editorial / ilustrativo:** ritmo asimetrico controlado, jerarquia tonal clara en escala de grises.
- **Tecnico / preciso:** alineacion exacta, radios consistentes y capas limpiamente nombradas.
