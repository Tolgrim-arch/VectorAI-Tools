---
name: ui-components
title: Interfaces y componentes graficos
category: design
summary: Tarjetas, botones, barras, badges, paneles HUD, jerarquia tipografica, contraste WCAG y espaciado sistematico.
tags: [ui, interfaz, componentes, botones, paneles, hud, dashboard, ux]
recommended_ops: [rect, fillet, align, distribute, place_relative, add_constraint, volume_gradient, clip_path]
recommended_commands: [color palette, color contrast, critique, preview]
related_skills: [professional-iconography, typography-lettering, infographics-diagrams]
disciplines: [graphic_design, branding]
capabilities: [ui, interfaz, componentes, botones]
request_types: [logo_design, iconography, ui_components, typography]
activation_conditions: [ui, interfaz, componentes]
---

# Interfaces y componentes graficos

## 1. Principios visuales fundamentales
- **Sistema de espaciado (escala de 4px/8px):** padding, margenes y separaciones consistentes generan orden profesional inmediato.
- **Jerarquia por elevacion y contraste:** distingue fondo, superficie, elementos interactivos primarios y secundarios usando luminosidad OKLCH y sombras sutiles (`FilterDef` `drop_shadow`).
- **Accesibilidad de contraste:** texto normal >= 4.5:1 y controles/texto grande >= 3.0:1 en contraste WCAG.
- **Estados visuales claros:** diferencia estados `normal`, `hover`, `active`, `disabled` o `selected` mediante variaciones coherentes de valor y borde.

## 2. Descomposicion constructiva
- Construye cada componente como un grupo autocontenido (`panel`, `header`, `body`, `cta_button`, `badge`) con `anchors` y restricciones `align_with` / `keep_inside`.
- Usa `palette` semantica (`bg`, `surface`, `primary`, `accent`, `ink`, `muted`) para cambiar temas sin reconstruir la geometria.

## 3. Operaciones de VectorAI-Tools
- Layout: `rect` (con `rx`), `align`, `distribute`, `place_relative`, `add_constraint` (`keep_inside`, `align_with`).
- Acabado: `FilterDef` (`drop_shadow`), `volume_gradient`, `clip_path`, `use` para iconos o slots repetidos.
- Color: `vectorai color palette --dark`, `vectorai color contrast`.

## 4. Construccion progresiva
1. Define tokens semanticos en `palette` y valida contraste de texto con `color contrast`.
2. Construye contenedores base y alinea/distribuye hijos con `align` y `distribute`.
3. Inserta tipografia e iconos respetando margenes internos uniformes.
4. Revisa `critique --json` para confirmar 0 tangencias, margenes limpios y legibilidad de texto.

## 5. Errores frecuentes de agentes IA
- Texto pegado a los bordes de botones o paneles por falta de padding.
- Elementos desalineados por calculos manuales de coordenadas en vez de `align`/`distribute`.
- Contraste insuficiente entre texto secundario y fondo.

## 6. Deteccion y correccion
- Usa `vectorai critique --json` para detectar margenes apretados y texto ilegible.
- Usa `vectorai color contrast <fg> <bg> --json` antes de aprobar cualquier etiqueta o boton.

## 7. Criterios de calidad por estilo
- **Moderno / limpio:** radios coherentes, elevacion sutil y jerarquia tipografica nitida.
- **HUD / videojuegos:** marco tematico con alto contraste, lectura instantanea de barras/estados y cero ruido sobre los datos.
