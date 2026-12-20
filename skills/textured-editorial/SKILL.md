---
name: textured-editorial
title: Textured Editorial Illustration
category: motion-styles
summary: Ilustracion editorial con riqueza tactil 100% vectorial: tramas, punteado, hatching y capas de color sin rasters incrustados.
tags: [textured, editorial, grain, stipple, hatching, craft]
recommended_ops: [path, boolean, stipple, hatching, pattern_fill, clip_path]
recommended_commands: [preview, critique, export --profile browser]
related_skills: [flat-editorial, retro-print, paper-cutout]
disciplines: [illustration, motion_design]
capabilities: [textured, editorial, grain, stipple]
request_types: [vector_illustration, motion_graphics]
activation_conditions: [textured, editorial, grain]
---

# Textured Editorial Illustration

## 1. Principios visuales fundamentales
- **Textura vectorial con proposito:** usa `stipple`, `hatching` y `pattern_fill` recortados con `clip_path` solo en zonas de sombra o transicion tonal.
- **Cero rasters incrustados:** toda la riqueza tactil permanece escalable y ligera como geometria vectorial pura.
- **Contraste entre zonas lisas y texturizadas:** deja areas de descanso visual para que la textura luzca sofisticada.

## 2. Descomposicion constructiva
- Base editorial *lineless* limpia + mascaras `clip_path` por volumen + capa sutil de textura vectorial.

## 3. Operaciones de VectorAI-Tools
- Base: `path`, `polygon`, `boolean`.
- Textura: `stipple`, `hatching`, `pattern_fill`, `clip_path`.

## 4. Construccion progresiva
1. Termina primero una ilustracion *flat-editorial* solida.
2. Identifica 2-3 superficies clave donde la textura aporte volumen o materialidad.
3. Aplica `stipple` o `hatching` con opacidad controlada y recorte limpio.
4. Revisa peso del SVG (`inspect --json`) para evitar complejidad excesiva.

## 5. Errores frecuentes de agentes IA
- Cubrir toda la imagen con miles de puntos que inflan el SVG y ensucian la lectura.

## 6. Deteccion y correccion
- Vigila `excessive_complexity` en `inspect --json` y reduce densidad de textura si supera lo necesario.

## 7. Criterios de calidad por estilo
- Acabado editorial sofisticado, tactil y 100% vectorial sin sobrecarga de nodos.
