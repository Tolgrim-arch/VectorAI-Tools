---
name: professional-iconography
title: Iconografia profesional
category: design
summary: Reticula optica, consistencia de trazo, metafora clara, compensacion optica y legibilidad garantizada a 16-64px.
tags: [iconos, iconografia, ui, grid, minimalista, svg, legibilidad]
recommended_ops: [rect, circle, regular_polygon, boolean, fillet, align, distribute, fit_to_viewbox, compound_path]
recommended_commands: [critique, preview, optimize, validate]
related_skills: [logos-brand-identity, ui-components, geometric-abstract]
disciplines: [graphic_design, branding, iconography]
capabilities: [iconos, iconografia, ui, grid]
request_types: [logo_design, iconography, ui_components, typography, advertising]
activation_conditions: [iconos, iconografia, ui]
---

# Iconografia profesional

## 1. Principios visuales fundamentales
- **Reticula y area segura:** disena sobre un lienzo base estandar (p. ej. `24x24` o `64x64`) con margen de seguridad uniforme (8-12%) para que todos los iconos de una familia compartan peso visual.
- **Compensacion optica:** circulos y triangulos necesitan sobresalir ligeramente (~3-5%) respecto a un cuadrado para percibirse del mismo tamano; un triangulo de "play" debe desplazarse ligeramente a la derecha de su centro geometrico.
- **Consistencia de familia:** mantiene `stroke_width`, `stroke_linecap`, `stroke_linejoin` y radios de `fillet` constantes en todo el set.
- **Economia maxima:** cada trazo o recorte debe aportar a la metafora; elimina microdetalles que colapsen a 16px.

## 2. Descomposicion constructiva
- Reduce la metafora a 1-3 primitivas geometricas limpias combinadas con `boolean` (`union`/`difference`) o `compound_path`.
- Mantiene huecos interiores y separaciones entre trazos >= 1.5x el grosor de linea.

## 3. Operaciones de VectorAI-Tools
- Construccion: `rect`, `circle`, `regular_polygon`, `arc`, `boolean`, `fillet`, `chamfer`, `compound_path`.
- Precision: `align`, `distribute`, `fit_to_viewbox`, `vectorai optimize`.
- Verificacion: `vectorai critique --sizes 16,24,32,64 --json` y `vectorai preview --eval`.

## 4. Construccion progresiva
1. Define lienzo, margen de seguridad y parametros de familia (grosor de trazo, estilo `round` o `sharp`).
2. Bloquea la metafora con primitivas alineadas y operaciones booleanas.
3. Revisa `critique` para detectar trazos subpixel, tangencias y desplazamiento optico (`suggested_optical_center_shift`).
4. Valida lectura real en la tira de miniaturas (`32px`) de `preview --eval` y exporta con `--optimize`.

## 5. Errores frecuentes de agentes IA
- Detalles excesivos que se convierten en manchas borrosas a 16px o 24px.
- Centrar geometricamente formas asimetricas (flechas, triangulos) que visualmente parecen descentradas.
- Tangencias accidentales donde dos trazos casi se tocan sin fusionarse ni separarse claramente.

## 6. Deteccion y correccion
- Revisa `legibility.16px` y `objective_defects` en `vectorai critique --json`.
- Aplica `suggested_optical_center_shift` cuando una forma asimetrica se perciba cargada hacia un lado.

## 7. Criterios de calidad por estilo
- **Lineal (outline):** grosor constante, terminaciones coherentes y separacion limpia entre trazos.
- **Solido / duotono:** silueta contundente, recortes booleanos nitidos y excelente lectura a 16px sobre fondo claro y oscuro.
