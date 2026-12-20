---
name: geometric-cartoon
title: Geometric Cartoon
category: motion-styles
summary: Personajes y objetos expresivos construidos con primitivas geometricas limpias, siluetas memorables y rig facil para motion graphics.
tags: [geometric, cartoon, motion, explainer, shapes, lineless]
recommended_ops: [rect, circle, ellipse, polygon, fillet, boolean, cel_shade]
recommended_commands: [preview, critique, export --profile hyperframes]
related_skills: [minimalist-mascot, flat-editorial, motion-vertical-hyperframes]
disciplines: [illustration, motion_design]
capabilities: [geometric, cartoon, motion, explainer]
request_types: [vector_illustration, motion_graphics, advertising]
activation_conditions: [geometric, cartoon, motion]
---

# Geometric Cartoon

## 1. Principios visuales fundamentales
- **Sintesis geometrica intencional:** reduce cada sujeto a 3-6 primitivas claras (circulo, capsula, trapecio, triangulo redondeado) que sigan leyendose en 0.5 segundos.
- **Jerarquia de proporciones:** contrasta una masa dominante grande con extremidades o rasgos sintetizados y ritmicos.
- **Lineless o contorno controlado:** prioriza bloques de color limpio (*lineless*) con planos tonales bien separados para escalar sin ruido en video vertical.

## 2. Descomposicion constructiva
- Cabeza, torso y accesorios en grupos independientes (`id`s semanticos como `head`, `eyes`, `mouth`, `arm_l`) listos para rotacion y pivote.
- Usa `fillet` y `rx/ry` consistentes para unificar el lenguaje formal.

## 3. Operaciones de VectorAI-Tools
- Primitivas: `rect`, `circle`, `ellipse`, `regular_polygon`, `fillet`, `boolean`.
- Acabado: `cel_shade`, `contact_shadow`, `color palette`.

## 4. Construccion progresiva
1. Bloquea la silueta principal en escala de grises y verificala con `preview --view silhouette`.
2. Separa partes moviles en grupos con `id`s limpios.
3. Aplica paleta limitada de 4-6 colores armonicos (`color palette`).
4. Verifica legibilidad a tamano movil (`preview --eval`).

## 5. Errores frecuentes de agentes IA
- Acumular micro-detalles anatomicos que rompen la sintesis geometrica.
- Mezclar esquinas afiladas y muy redondeadas sin intencion.

## 6. Deteccion y correccion
- Revisa `preview --view silhouette`: si el sujeto no se reconoce sin color, simplifica la silueta.
- Usa `critique --json` para eliminar tangencias y exceso de elementos.

## 7. Criterios de calidad por estilo
- Silueta inconfundible, cero ruido visual y grupos listos para animacion fluida.
