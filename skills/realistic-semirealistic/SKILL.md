---
name: realistic-semirealistic
title: Ilustracion realista y semirrealista
category: styles
summary: Planos de volumen, luz reflejada, transiciones tonales en OKLCH, oclusion ambiental y riqueza de materiales en vector puro.
tags: [realista, semirrealista, volumen, iluminacion, materiales, editorial]
recommended_ops: [volume_gradient, material_finish, ambient_occlusion, rim_light, cast_shadow, specular_highlight, spline]
recommended_commands: [color ramp, color planes, preview, critique]
related_skills: [color-lighting-materials, human-anatomy, faces-expressions]
disciplines: [illustration, art_direction]
capabilities: [realista, semirrealista, volumen, iluminacion]
request_types: [stylized_illustration, editorial_art, game_assets]
activation_conditions: [realista, semirrealista, volumen]
---

# Ilustracion realista y semirrealista

## 1. Principios visuales fundamentales
- **Volumen por planos, no por contornos negros:** el realismo vectorial nace de la transicion entre luz clave, medio tono, sombra propia, luz reflejada y oclusion ambiental; evita outlines gruesos uniformes.
- **Separacion atmosferica:** reduce contraste y croma en planos lejanos (`color planes`) para crear profundidad espacial real.
- **Bordes duros vs suaves:** usa bordes nitidos en cambios de plano bruscos y sombras proyectadas cercanas; usa gradientes (`volume_gradient`) y blur sutil en superficies curvas y sombras lejanas.
- **Diferenciacion de materiales:** piel, metal, tela y cristal responden de forma distinta al mismo foco de luz.

## 2. Descomposicion constructiva
- Organiza cada volumen en: 1) silueta base con `volume_gradient`, 2) planos secundarios de sombra/luz recortados con `clip_path`, 3) `ambient_occlusion` en pliegues y uniones, 4) texturas sutiles y `specular_highlight`.

## 3. Operaciones de VectorAI-Tools
- Tono y color: `vectorai color ramp`, `vectorai color planes`, `volume_gradient` (`linear`/`radial`).
- Luz y materiales: `material_finish`, `ambient_occlusion`, `rim_light`, `cast_shadow` (con `blur`), `specular_highlight`.
- Modelado de formas: `spline`, `path_edit` (`enforce_tangency`), `boolean`.

## 4. Construccion progresiva
1. Establece direccion de luz global (`light_angle`) y separa planos tonales en escala de grises.
2. Bloquea siluetas y aplica `volume_gradient` base a cada masa principal.
3. Introduce planos secundarios de sombra/luz reflejada y `ambient_occlusion` en hendiduras.
4. Valida los valores en el panel **GRAYSCALE (VALUES)** de `preview --eval` y ajusta materiales.

## 5. Errores frecuentes de agentes IA
- Usar degradados genericos de blanco puro a negro puro que producen apariencia "plastica".
- Mezclar direcciones de luz contradictorias entre objetos de la misma escena.
- Olvidar la oclusion ambiental y las sombras de contacto, dejando objetos flotando.

## 6. Deteccion y correccion
- Inspecciona **GRAYSCALE (VALUES)** en `preview --eval`: si dos planos adyacentes se funden en gris, ajusta su luminosidad en OKLCH.
- Revisa que todos los `volume_gradient`, `rim_light` y `cast_shadow` compartan el mismo `light_angle`.

## 7. Criterios de calidad por estilo
- **Semirrealista:** formas estilizadas con modelado de luz rico, materiales legibles y composicion limpia.
- **Realista vectorial:** proporciones fieles, transiciones tonales sutiles, cero bordes negros artificiales y coherencia luminica total.
