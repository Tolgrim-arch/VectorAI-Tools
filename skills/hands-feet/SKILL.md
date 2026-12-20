---
name: hands-feet
title: Manos y pies
category: figure
summary: Estructura anatomica de palma, nudillos, falanges, pulgar oponible, pies y perspectiva sin dedos extra ni deformaciones.
tags: [manos, dedos, pies, anatomia, articulaciones, falanges, palma]
recommended_ops: [skeleton_volume, polygon, spline, set_anchors, add_constraint, boolean, foreshorten]
recommended_commands: [query, project apply, preview, inspect]
related_skills: [human-anatomy, character-design]
disciplines: [illustration, motion_design]
capabilities: [manos, dedos, pies, anatomia]
request_types: [vector_illustration, motion_graphics]
activation_conditions: [manos, dedos, pies]
---

# Manos y pies

## 1. Principios visuales fundamentales
- **La palma es una caja/trapezoide flexible, no un circulo:** los nudillos forman un arco suave (el dedo medio es el punto mas alto), nunca una linea recta horizontal.
- **Cinco dedos con roles distintos:** 4 dedos (indice, medio, anular, menique) con 3 falanges cada uno + 1 pulgar oponible que nace desde la base lateral de la palma (eminencia tenar) en plano distinto.
- **Proporciones clave:** la longitud del dedo medio equivale aproximadamente a la longitud de la palma; las falanges se acortan progresivamente hacia la punta.
- **Superposicion y agrupacion:** en poses naturales los dedos se agrupan en ritmos (indice solo, medio+anular juntos, menique abierto) y se superponen en perspectiva.
- **Pies como cunas con arco:** talon (bloque posterior), empeine inclinado, arco plantar interno y bloque unificado de dedos (dedo gordo mas ancho y alineado).

## 2. Descomposicion constructiva
- **Mano:** construye 1) muneca (`anchor: wrist`), 2) palma trapezoidal, 3) almohadilla del pulgar, 4) 4 cadenas de falanges desde el arco de nudillos, 5) pulgar en plano frontal/oblicuo.
- **Pie:** construye 1) tobillo (`anchor: ankle`), 2) talon redondeado, 3) cuna del empeine, 4) bloque de dedos con solapamiento segun angulo.

## 3. Operaciones de VectorAI-Tools
- Dedos y palma: `skeleton_volume` (`spine` de 3-4 nodos por dedo con radio decreciente), `polygon` + `fillet` para la palma.
- Articulacion y posicion: `set_anchors` (`wrist`, `knuckles`), `add_constraint` (`attach_anchor`), `foreshorten` para dedos apuntando a camara.
- Limpieza: `boolean` (`union`) para fusionar palma y dedos en una silueta limpia o mantener dedos separados en Z-order para superposicion.

## 4. Construccion progresiva
1. Fija la orientacion de la palma (dorso vs interior) y su anclaje en `wrist`.
2. Coloca el pulgar primero para definir el lado interno de la mano.
3. Traza los 4 dedos como cadenas de falanges respetando el arco de nudillos y el Z-order (dedos cercanos delante).
4. Verifica conteo de dedos y claridad de silueta con `preview --sheet` y `query --group mano_derecha`.

## 5. Errores frecuentes de agentes IA
- **Dedos adicionales o faltantes** (6 dedos o 3 dedos en manos realistas) por duplicaciones sin control.
- **Pulgar en el lado equivocado** (mano izquierda puesta en brazo derecho) o naciendo a la misma altura que el indice.
- **Dedos tipo "salchicha" sin articulaciones** ni variacion de grosor entre nudillo y yema.
- **Articulaciones dobladas hacia atras** o fusionadas en una masa amorfa sin lectura de silueta.

## 6. Deteccion y correccion
- Ejecuta `vectorai query --group mano_derecha --json` y verifica exactamente 1 palma + 4 dedos + 1 pulgar (o el conteo estilistico definido).
- Revisa el panel **SILHOUETTE** en `preview --eval` para confirmar que el pulgar y el gesto se leen sin confusion.
- Corrige dedos individuales con `project apply --scope mano_derecha` sin tocar el brazo ni el torso.

## 7. Criterios de calidad por estilo
- **Realista / semirrealista:** nudillos, pliegues de falanges, unas sutiles y oclusion entre dedos adyacentes.
- **Anime / comic:** dedos estilizados y ahusados, agrupacion ritmica (2+1+1) y silueta muy limpia.
- **Cartoon / chibi:** simplificacion deliberada (4 dedos o miton estilizado) manteniendo siempre pulgar oponible y orientacion correcta.
