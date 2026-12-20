---
name: typography-lettering
title: Tipografia y lettering
category: design
summary: Jerarquia tipografica, lettering vectorial a medida, trazos caligraficos, contraste, ritmo y alineacion optica.
tags: [tipografia, lettering, caligrafia, texto, titulos, logotipos, editorial]
recommended_ops: [text, brush_stroke, variable_stroke, bezier, spline, extrude, offset, align, distribute]
recommended_commands: [color contrast, critique, preview]
related_skills: [logos-brand-identity, ui-components, infographics-diagrams]
disciplines: [graphic_design, branding, iconography]
capabilities: [tipografia, lettering, caligrafia, texto]
request_types: [logo_design, iconography, ui_components, typography]
activation_conditions: [tipografia, lettering, caligrafia]
---

# Tipografia y lettering

## 1. Principios visuales fundamentales
- **Jerarquia clara:** diferencia titulo, subtitulo y cuerpo mediante saltos claros de tamano (escala >= 1.5x), peso y contraste, no cambios timidos de 1-2px.
- **Construccion de lettering vectorial:** mantiene consistencia de altura de x, linea base, inclinacion y contraste entre astas gruesas (trazos descendentes) y finas (ascendentes/transversales).
- **Compensacion optica (overshoot):** letras curvas (`O`, `C`, `S`) y puntas (`A`, `V`) deben sobresalir ligeramente (~3%) de la linea base y altura de mayusculas para verse alineadas.
- **Espaciado (kerning/tracking):** busca areas de espacio negativo equivalentes entre pares de letras, no distancias fijas entre cajas.

## 2. Descomposicion constructiva
- Para texto informativo: usa `text` con `font_family`, `font_size`, `font_weight` y `text_anchor` claros.
- Para lettering personalizado/monogramas: construye cada glifo como un grupo de trazos con `brush_stroke` (`calligraphic`), `bezier` o `boolean` sobre una reticula de guias.

## 3. Operaciones de VectorAI-Tools
- Texto y lettering: `text`, `brush_stroke` (`calligraphic`, `nib_angle`), `variable_stroke`, `spline`, `path_edit`.
- Efectos tipograficos: `extrude`, `offset` (contornos/halos limpios), `FilterDef` (`drop_shadow`), `volume_gradient`.
- Composicion y contraste: `align`, `distribute`, `vectorai color contrast`.

## 4. Construccion progresiva
1. Define jerarquia, linea base y margenes de seguridad.
2. Bloquea composicion textual o esqueletos de glifos en lettering.
3. Ajusta espesor caligrafico, `offset`/extrusion y contraste WCAG contra el fondo.
4. Verifica legibilidad a tamanos reducidos con `critique --json` y `preview --eval`.

## 5. Errores frecuentes de agentes IA
- Texto demasiado pequeno que se vuelve ilegible o desborda su contenedor.
- Bajo contraste entre texto y fondo con textura o degradado.
- Lettering con grosores incoherentes entre letras vecinas.

## 6. Deteccion y correccion
- Revisa `legibility` en `vectorai critique --json` y valida contraste con `vectorai color contrast`.
- Aplica `offset` o sombra sutil si el lettering cruza un fondo complejo.

## 7. Criterios de calidad por estilo
- **Editorial / UI:** alineacion impecable, contraste >= 4.5:1 y ritmo limpio.
- **Caligrafico / display:** transiciones grueso-fino fluidas, curvas sin quiebres y fuerte personalidad visual.
