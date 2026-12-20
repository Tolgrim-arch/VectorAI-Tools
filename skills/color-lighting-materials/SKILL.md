---
name: color-lighting-materials
title: Color, iluminacion y materiales
category: foundations
summary: Teoria perceptual OKLab/OKLCH, valor tonal antes que matiz, temperatura de luz, contraste WCAG y acabados de materiales en vector.
tags: [color, iluminacion, materiales, oklch, contraste, sombras, paletas, gradientes]
recommended_ops: [volume_gradient, cel_shade, rim_light, cast_shadow, contact_shadow, ambient_occlusion, specular_highlight, material_finish]
recommended_commands: [color describe, color harmony, color palette, color ramp, color planes, color contrast, color gamut, preview]
related_skills: [vector-fundamentals, realistic-semirealistic, artistic-evaluation-correction]
disciplines: [illustration, motion_design]
capabilities: [color, iluminacion, materiales, oklch]
request_types: [vector_illustration, motion_graphics, advertising]
activation_conditions: [color, iluminacion, materiales]
---

# Color, iluminacion y materiales

## 1. Principios visuales fundamentales
- **El valor hace el trabajo, el color se lleva el credito:** una ilustracion que funciona en escala de grises funcionara con cualquier paleta armonica.
- **Una luz clave coherente:** fija un `light_angle` principal para toda la escena; luces calidas producen sombras ligeramente frias y luces frias producen sombras mas calidas (desplazamiento de matiz en OKLCH).
- **Jerarquia de saturacion:** reserva el croma alto para el punto focal (10%) y usa tonos mas contenidos en fondos y grandes masas.
- **Respuesta fisica del material:** mate (piel, piedra, tela) dispersa la luz con gradientes suaves y poco brillo; brillante (metal, cristal, agua) muestra alto contraste, bandas especulares nitidas y rim light fuerte.

## 2. Descomposicion constructiva
- Define primero `palette` por tokens semanticos (`bg`, `surface`, `primary`, `accent`, `shadow`, `highlight`).
- Aplica la iluminacion en capas ordenadas: 1) relleno/gradiente base, 2) sombras propias y `ambient_occlusion`, 3) textura recortada, 4) `specular_highlight` y `rim_light`, 5) `contact_shadow` y `cast_shadow`.

## 3. Operaciones de VectorAI-Tools
- Planificacion cromatica: `vectorai color palette`, `color harmony`, `color ramp`, `color planes`, `color contrast`, `color gamut`.
- Ejecucion vectorial: `volume_gradient`, `cel_shade`, `rim_light`, `ambient_occlusion`, `specular_highlight`, `cast_shadow`, `contact_shadow`, `material_finish`.

## 4. Construccion progresiva
1. Genera paleta y planos tonales en OKLCH con `vectorai color`.
2. Aplica colores planos y valida separacion en **GRAYSCALE (VALUES)** de `preview --eval`.
3. Agrega volumen direccional y acabados de material (`material_finish`) manteniendo el mismo `light_angle`.
4. Ajusta intensidad, opacidad o desactiva subcapas innecesarias para evitar sobrecarga visual.

## 5. Errores frecuentes de agentes IA
- Sombras creadas mezclando negro puro (colores lodosos) en lugar de rampas OKLCH con desplazamiento de matiz.
- Brillos especulares iguales en piedra, tela y metal.
- Colores fuera de gamut o contraste insuficiente entre sujeto y fondo.

## 6. Deteccion y correccion
- Ejecuta `vectorai color contrast` y revisa **GRAYSCALE (VALUES)** en `preview --eval`.
- Usa `vectorai color gamut` si calculas colores en OKLCH para evitar recortes bruscos de tono.

## 7. Criterios de calidad por estilo
- **Minimalista / flat:** paleta limitada, separacion clara de valores y cero gradientes innecesarios.
- **Ilustrativo / cinematografico:** temperatura coherente, profundidad por planos tonales y diferenciacion nitida de materiales.
