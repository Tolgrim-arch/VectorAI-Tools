---
name: flat-editorial
title: Flat Editorial Illustration
category: motion-styles
summary: Ilustracion editorial plana contemporanea para articulos, videos explicativos y narrativa conceptual con alto impacto visual.
tags: [editorial, flat, explainer, conceptual, lineless, modern]
recommended_ops: [rect, circle, path, polygon, boolean, linear_gradient]
recommended_commands: [preview, critique, color palette]
related_skills: [textured-editorial, geometric-cartoon, motion-vertical-hyperframes]
disciplines: [illustration, motion_design]
capabilities: [editorial, flat, explainer, conceptual]
request_types: [vector_illustration, motion_graphics]
activation_conditions: [editorial, flat, explainer]
---

# Flat Editorial Illustration

## 1. Principios visuales fundamentales
- **Metafora visual clara:** comunica una idea compleja mediante una escena limpia y directa, sin texto redundante.
- **Sin outlines (*lineless*):** separa figuras mediante contraste de valor tonal y temperatura de color, no mediante bordes negros.
- **Paleta disciplinada:** 1 color dominante, 1 secundario, 1 acento focal y neutros limpios.

## 2. Descomposicion constructiva
- Fondo limpio -> plano medio contextual -> sujeto/metafora principal en foco.
- Formas amplias con curvas seguras y cortes limpios (`boolean`).

## 3. Operaciones de VectorAI-Tools
- Formas: `path`, `polygon`, `boolean`, `fillet`, `mirror`.
- Color: `color palette`, `color planes`, `color contrast`.

## 4. Construccion progresiva
1. Define la metafora visual y el punto focal unico.
2. Separa 3 planos tonales con `color planes`.
3. Construye las formas en capas limpias sin contornos innecesarios.
4. Verifica legibilidad a 64px y composicion con `critique --json`.

## 5. Errores frecuentes de agentes IA
- Caer en composiciones genericas o iconos desconectados flotando en el lienzo.
- Falta de contraste entre planos adyacentes al quitar los contornos.

## 6. Deteccion y correccion
- Comprueba `preview --view grayscale`: cada plano debe distinguirse claramente por luminosidad.

## 7. Criterios de calidad por estilo
- Claridad conceptual inmediata, elegancia *lineless* y jerarquia visual impecable.
