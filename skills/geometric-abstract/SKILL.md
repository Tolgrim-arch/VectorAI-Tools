---
name: geometric-abstract
title: Diseno geometrico y abstracto
category: design
summary: Sistemas proporcionales, ritmo modular, simetria radial/dihedral, morphing, patrones generativos y balance espacial.
tags: [geometrico, abstracto, patrones, simetria, generativo, bauhaus, minimalismo]
recommended_ops: [regular_polygon, star, arc, symmetry, radial_array, grid_array, morph, boolean, compound_path, deform]
recommended_commands: [color harmony, critique, preview]
related_skills: [logos-brand-identity, vector-fundamentals, color-lighting-materials]
disciplines: [graphic_design, branding]
capabilities: [geometrico, abstracto, patrones, simetria]
request_types: [logo_design, iconography, ui_components, typography]
activation_conditions: [geometrico, abstracto, patrones]
---

# Diseno geometrico y abstracto

## 1. Principios visuales fundamentales
- **Reglas simples, riqueza emergente:** las mejores composiciones geometricas nacen de 2-3 primitivas repetidas con variacion controlada de escala, rotacion, fase o color.
- **Tension y equilibrio:** alterna zonas densas con espacio negativo generoso; usa balance simetrico para solemnidad o asimetrico dinamico para energia.
- **Continuidad y alineacion exacta:** en arte geometrico cualquier desajuste de 1-2px se nota de inmediato; usa operadores exactos en vez de aproximaciones manuales.
- **Interaccion cromatica:** armonias OKLCH (`triadic`, `split_complementary`, `monochromatic`) y opacidades superpuestas generan profundidad sin ruido.

## 2. Descomposicion constructiva
- Define una reticula o centro polar, construye un modulo base limpio y aplica transformaciones sistematicas (`symmetry`, `radial_array`, `grid_array`, `morph`, `repeat_along_path`).

## 3. Operaciones de VectorAI-Tools
- Primitivas y modulos: `regular_polygon`, `star`, `arc`, `boolean` (`xor`/`difference`), `compound_path`, `fillet`, `chamfer`.
- Sistemas generativos: `symmetry` (`radial`/`dihedral`/`custom`), `radial_array`, `grid_array`, `repeat_along_path`, `morph`, `deform` (`twist`/`wave`/`lattice`).

## 4. Construccion progresiva
1. Elige esquema de color en OKLCH (`color harmony` o `color palette`).
2. Construye el modulo generador y aplicalo con simetria, arrays o `morph`.
3. Ajusta ritmo, margenes y balance optico usando `fit_to_viewbox` y `critique --json`.
4. Valida en `preview --eval` que la jerarquia tonal y el espacio negativo funcionen a cualquier escala.

## 5. Errores frecuentes de agentes IA
- Acumular formas aleatorias sin sistema proporcional ni relacion de alineacion.
- Tangencias involuntarias entre bordes de circulos y rectangulos.
- Paletas caoticas donde todos los colores compiten con maxima saturacion.

## 6. Deteccion y correccion
- Ejecuta `vectorai critique --json` para detectar `element_tangent` y medir `balance` y `negative_space_ratio`.
- Usa `align`, `distribute` y `fit_to_viewbox` para precision matematica absoluta.

## 7. Criterios de calidad por estilo
- **Bauhaus / suizo:** reticula rigurosa, espacio negativo fuerte y paleta limitada de alto contraste.
- **Op-art / generativo:** progresiones matematicas suaves (`morph`, `radial_array`) y precision sub-unidad.
