---
name: retro-print
title: Retro Print Illustration
category: motion-styles
summary: Ilustracion de impresion retro (risografia, serigrafia, cartel mid-century): tintas limitadas, semitonos y registro expresivo.
tags: [retro, print, risograph, screenprint, mid-century, poster]
recommended_ops: [polygon, path, boolean, stipple, hatching, pattern_fill]
recommended_commands: [preview, color palette, export --profile print]
related_skills: [japanese-retro, textured-editorial, flat-editorial]
disciplines: [illustration, motion_design]
capabilities: [retro, print, risograph, screenprint]
request_types: [vector_illustration, motion_graphics]
activation_conditions: [retro, print, risograph]
---

# Retro Print Illustration

## 1. Principios visuales fundamentales
- **Tintas limitadas (2-4 colores + papel):** simula serigrafia o risografia sobre fondo crema/papel calido.
- **Desfase de registro sutil (*misregistration*):** desplaza 1-3 px una capa de tinta respecto a otra para autenticidad grafica.
- **Formas audaces de cartel:** siluetas fuertes, diagonales dinamicas y semitonos vectoriales (`stipple` / `pattern_fill`).

## 2. Descomposicion constructiva
- Fondo papel -> tintas base por capa -> tramas de semitono -> detalles en tinta oscura.

## 3. Operaciones de VectorAI-Tools
- Formas: `polygon`, `path`, `boolean`, `regular_polygon`.
- Impresion: `stipple`, `hatching`, `color palette` limitada.

## 4. Construccion progresiva
1. Elige fondo papel (ej. `#f5efe0`) y 2-3 tintas de alto contraste.
2. Bloquea la composicion audaz tipo cartel.
3. Anade semitono o leve desfase de registro en 1 capa secundaria.
4. Exporta a SVG o PDF vectorial (`export --profile print`).

## 5. Errores frecuentes de agentes IA
- Usar 12 colores y degradados suaves que destruyen la estetica de impresion por tintas.

## 6. Deteccion y correccion
- Revisa `colors` en `inspect --json`: manten la paleta estrictamente acotada.

## 7. Criterios de calidad por estilo
- Impacto de cartel, economia cromatica real y autenticidad grafica.
