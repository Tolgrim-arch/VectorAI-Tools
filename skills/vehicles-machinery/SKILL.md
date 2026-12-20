---
name: vehicles-machinery
title: Vehiculos y maquinaria
category: hard-surface
summary: Perspectiva rigurosa, elipses de ruedas, carrocerias aerodinamicas, paneles mecanicos y reflejos de superficie dura.
tags: [vehiculos, coches, naves, maquinaria, hard-surface, perspectiva, mecanica]
recommended_ops: [project_3d, foreshorten, boolean, fillet, chamfer, radial_array, material_finish, specular_highlight]
recommended_commands: [preview, inspect, critique, project apply]
related_skills: [architecture, isometric-illustration, weapons-machinery, color-lighting-materials]
disciplines: [illustration, motion_design]
capabilities: [vehiculos, coches, naves, maquinaria]
request_types: [vector_illustration, motion_graphics]
activation_conditions: [vehiculos, coches, naves]
---

# Vehiculos y maquinaria

## 1. Principios visuales fundamentales
- **Perspectiva consistente y caja envolvente:** todo vehiculo o maquina se inscribe en un prisma 3D coherente antes de esculpir curvas aerodinamicas.
- **Elipses de ruedas y ejes:** el eje menor de la elipse de una rueda siempre apunta a lo largo del eje de rotacion (axil); nunca pongas circulos perfectos en vistas en 3/4.
- **Lineas de panel y funcionalidad:** puertas, escotillas, tomas de aire, pistones y engranajes siguen la curvatura de la superficie y se alinean con los puntos de fuga.
- **Reflejos duros:** carrocerias pintadas y cristales muestran bandas especulares continuas que siguen la forma del volumen.

## 2. Descomposicion constructiva
- Organiza en grupos funcionales: `chasis_carroceria`, `cabina_cristales`, `ruedas_tren`, `detalles_mecanicos`, `luces_reflejos`, `sombra_suelo`.
- Usa `radial_array` + `boolean` para rines, turbinas y engranajes precisos.

## 3. Operaciones de VectorAI-Tools
- Perspectiva y volumen: `project_3d` (`conic`/`isometric`/`orthographic`), `foreshorten`, `extrude`.
- Detalle mecanico: `boolean`, `fillet`, `chamfer`, `radial_array`, `linear_array`, `offset`.
- Superficies: `material_finish` (`metal`, `glass`), `specular_highlight` (`band`), `cast_shadow`, `contact_shadow`.

## 4. Construccion progresiva
1. Establece perspectiva y bloquea el volumen envolvente del chasis y cabina.
2. Posiciona ruedas/propulsores con elipses correctamente orientadas y sombra de contacto en `ground_y`.
3. Recorta ventanas, faros y lineas de panel respetando los ejes de fuga.
4. Aplica acabados de pintura/metal/cristal y reflejos direccionales coherentes.

## 5. Errores frecuentes de agentes IA
- Ruedas con distinto angulo o tamano inconsistente respecto a la perspectiva del chasis.
- Faros o parabrisas asimetricos que no convergen hacia el mismo horizonte.
- Maquinaria flotando sin sombra de contacto oscura bajo los neumaticos/soportes.

## 6. Deteccion y correccion
- Usa `preview --sheet --grid 64` para verificar alineacion de ejes, horizonte y lineas de contacto con el suelo.
- Revisa `inspect --json` para confirmar que no haya arcos o booleanas degeneradas en piezas mecanicas.

## 7. Criterios de calidad por estilo
- **Tecnico / industrial:** aristas precisas, proporciones ingenieriles y componentes mecanicos legibles.
- **Estilizado / retro-futurista:** silueta aerodinamica exagerada, reflejos graficos nitidos y paleta cohesiva.
