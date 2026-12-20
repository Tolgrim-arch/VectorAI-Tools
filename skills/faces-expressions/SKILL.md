---
name: faces-expressions
title: Rostros y expresiones
category: figure
summary: Estructura craneal, ejes faciales, proporcion de rasgos, mirada y expresividad emocional coherente.
tags: [rostro, cara, expresion, ojos, boca, retrato, cabeza]
recommended_ops: [ellipse, spline, bezier, mirror, use, path_edit, cel_shade, specular_highlight]
recommended_commands: [query, project apply, preview]
related_skills: [human-anatomy, hair-clothing, anime-manga, realistic-semirealistic]
disciplines: [illustration, motion_design]
capabilities: [rostro, cara, expresion, ojos]
request_types: [vector_illustration, motion_graphics]
activation_conditions: [rostro, cara, expresion]
---

# Rostros y expresiones

## 1. Principios visuales fundamentales
- **Craneo + mandibula:** la cabeza no es un circulo plano; combina esfera craneal con cuna mandibular que sigue la perspectiva.
- **Ejes curvos en 3/4:** la linea central facial y la linea de los ojos se curvan sobre la superficie del rostro; el ojo lejano se acorta horizontalmente por escorzo.
- **Coherencia emocional global:** una expresion involucra cejas, parpados, mejillas y boca simultaneamente, no solo la boca.
- **Alineacion de la mirada:** ambas pupilas deben converger hacia el mismo punto focal.

## 2. Descomposicion constructiva
- Organiza el grupo `cabeza` en subgrupos independientes: `craneo_rostro`, `orejas`, `ojos`, `cejas`, `nariz`, `boca`, `sombras_faciales`.
- Usa la linea de ojos cerca de la mitad vertical del craneo (o mas baja en estilos juveniles/chibi) y alinea orejas entre cejas y base nasal.

## 3. Operaciones de VectorAI-Tools
- Base y rasgos: `spline`, `bezier`, `ellipse`, `use` o `mirror` para simetria controlada en vista frontal.
- Refinamiento: `path_edit` (`move_anchor`, `set_handle`) para microajustes de parpados y comisuras.
- Volumen facial: `cel_shade`, `volume_gradient` (`radial`), `specular_highlight` (`dot` en iris), `ambient_occlusion` bajo menton y flequillo.

## 4. Construccion progresiva
1. Bloquea contorno de cabeza y mandibula; define ejes de ojos y linea media.
2. Posiciona ojos y cejas primero (definen la expresion principal), luego nariz y boca.
3. Verifica lectura en `preview --eval` (especial atencion a miniaturas de 64px).
4. Aplica sombra bajo el cuello, rubor/planos de mejilla y brillos especulares en los ojos.

## 5. Errores frecuentes de agentes IA
- Ojos demasiado separados, desalineados o con bizquera accidental.
- Rasgos "pegados" planos en vista 3/4 sin acortar el lado lejano.
- Boca sonriente con cejas neutras o rigidas que producen expresion inexpresiva.

## 6. Deteccion y correccion
- Consulta el subgrupo `ojos` con `vectorai query --group ojos --json` para comprobar simetria y alineacion vertical.
- Corrige un solo ojo o ceja mediante `project apply --scope ojos` sin alterar el craneo ni el cabello.
- Usa `foreshorten` ligero en el ojo lejano en vistas 3/4.

## 7. Criterios de calidad por estilo
- **Realista / semirrealista:** planos de pomulo, puente nasal y oclusion en cuencas oculares.
- **Anime / manga:** ojos expresivos con jerarquia de pestanas, nariz sintetica y boca economica.
- **Cartoon / minimalista:** formas iconicas limpias, silueta de expresion legible incluso a 32px.
