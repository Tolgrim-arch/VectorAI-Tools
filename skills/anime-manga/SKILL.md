---
name: anime-manga
title: Ilustracion anime y manga
category: styles
summary: Line art expresivo, cel shading limpio, dinamismo capilar, ojos expresivos y composicion grafica japonesa.
tags: [anime, manga, cel-shading, line-art, estilizado, dinamico]
recommended_ops: [spline, brush_stroke, cel_shade, rim_light, specular_highlight, hatching, speed_lines]
recommended_commands: [color ramp, preview, critique]
related_skills: [faces-expressions, hair-clothing, character-design, visual-effects]
disciplines: [illustration, art_direction]
capabilities: [anime, manga, cel-shading, line-art]
request_types: [stylized_illustration, editorial_art, game_assets, advertising]
activation_conditions: [anime, manga, cel-shading]
---

# Ilustracion anime y manga

## 1. Principios visuales fundamentales
- **Line art con peso intencional:** lineas ligeramente mas gruesas en la silueta exterior y zonas de sombra/oclusion; mas finas en rasgos internos y zonas iluminadas.
- **Cel shading de bordes nitidos:** 2 a 3 planos tonales bien definidos (base, sombra principal con desplazamiento frio y acento de luz/rim light), evitando degradados borrosos innecesarios.
- **Sintesis facial:** ojos detallados y expresivos contrastan con nariz y boca minimas pero precisas.
- **Energia en cabello y ropa:** mechones afilados con direccion clara y pliegues sinteticos que refuerzan la linea de accion.

## 2. Descomposicion constructiva
- Separa `lineart`, `base_fills`, `cel_shadows`, `highlights_rim` y `fx` en capas ordenadas.
- Construye el ojo en subcapas: esclerotica, iris con degradado radial, pupila, sombra del parpado superior y 1-2 brillos especulares limpios.

## 3. Operaciones de VectorAI-Tools
- Trazos: `brush_stroke` (`taper_both`, `calligraphic`), `spline`, `path_edit`.
- Sombreado: `cel_shade` (`bands: 2` o `3`), `rim_light`, `specular_highlight` (`dot`, `streak`), `ambient_occlusion`.
- Manga monocromo: `hatching` (`cross: true`) y `stippling` para tramas tonales vectoriales.

## 4. Construccion progresiva
1. Bloquea pose dinamica y silueta limpia.
2. Traza masas de color plano con `palette` coherente (`color ramp`).
3. Aplica `cel_shade` y `rim_light` desde una unica `light_angle`.
4. Refina line art de peso variable y brillos focales en ojos y cabello.

## 5. Errores frecuentes de agentes IA
- Contornos de grosor uniforme y pesado que hacen el dibujo rigido o infantil.
- Sombras grises sucias (bajar solo luminosidad sin desplazar matiz en OKLCH).
- Ojos sobrecargados de brillos aleatorios que pierden la direccion de la mirada.

## 6. Deteccion y correccion
- Genera rampas en OKLCH con `vectorai color ramp <base> --json` para sombras ricas y limpias.
- Inspecciona en `preview --eval` que las formas de cel shading sigan el volumen 3D y no parezcan manchas planas.

## 7. Criterios de calidad por estilo
- **Anime moderno:** cel shading limpio, rim light sutil, color armonico y line art coloreado (tinta oscura armonizada con el plano, no siempre negro puro).
- **Manga clasico:** alto contraste blanco/negro, reservas de blanco estrategicas y tramas vectoriales (`hatching`/`stippling`) controladas.
