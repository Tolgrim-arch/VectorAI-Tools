---
name: game-assets
title: Assets de videojuegos
category: games
summary: Lectura en pantalla, silueta de gameplay, consistencia de perspectiva, modularidad y materiales estilizados para juegos 2D.
tags: [videojuegos, games, assets, props, items, sprites-vectoriales, 2d]
recommended_ops: [boolean, fillet, cel_shade, rim_light, contact_shadow, material_finish, project_3d, procedural_variation]
recommended_commands: [preview, critique, project apply, optimize]
related_skills: [weapons-armor-gear, isometric-illustration, ui-components, visual-effects]
disciplines: [illustration, motion_design]
capabilities: [videojuegos, games, assets, props]
request_types: [vector_illustration, motion_graphics, game_assets]
activation_conditions: [videojuegos, games, assets]
---

# Assets de videojuegos

## 1. Principios visuales fundamentales
- **Lectura inmediata en gameplay:** los objetos interactivos (items, enemigos, pickups) deben tener mayor contraste y saturacion que el terreno/fondo (`color planes`).
- **Silueta funcional:** el jugador debe distinguir una pocion, llave, cofre o proyectil en fracciones de segundo y a escala reducida.
- **Coherencia de camara y luz:** todos los assets de un mismo juego comparten angulo de camara (top-down, 3/4, lateral, isometrico) y direccion de luz (`light_angle`).
- **Modularidad y variantes:** disena piezas separadas en grupos con `palette` por tokens para generar variantes de rareza o bioma sin rehacer geometria.

## 2. Descomposicion constructiva
- Separa `shadow` (contacto/proyectada), `base_silhouette`, `material_layers`, `details` y `fx_glow` en capas distintas.
- Define un `pivot` en el punto de apoyo (base del prop o empunadura del item) para facilitar colocacion en motor de juego.

## 3. Operaciones de VectorAI-Tools
- Construccion: `boolean`, `fillet`, `chamfer`, `project_3d`, `symmetry`.
- Acabado: `cel_shade`, `material_finish` (`metal`, `wood`, `glass`, `stone`, `foliage`), `rim_light`, `contact_shadow`.
- Variantes: `set_palette` + `extends`, `procedural_variation`.

## 4. Construccion progresiva
1. Fija perspectiva, `light_angle` y `pivot` de anclaje del asset.
2. Bloquea silueta y comprueba lectura a 32px y 64px con `preview --eval`.
3. Aplica materiales vectoriales y oclusion/sombra de contacto.
4. Genera variantes de color/desgaste extendiendo la receta base (`extends`) y exporta SVG optimizado.

## 5. Errores frecuentes de agentes IA
- Fondo y props con el mismo valor tonal, haciendo que los objetos se pierdan en el escenario.
- Microdetalles invisibles a tamano de juego que solo anaden peso al SVG.
- Sombras integradas de forma rigida que impiden recolocar o rotar el asset.

## 6. Deteccion y correccion
- Revisa **DARK**, **LIGHT** y **32px/64px** en `preview --eval` para comprobar contraste sobre distintos escenarios.
- Manten las sombras en capa propia etiquetada `shadow` para poder ajustarlas o desactivarlas por separado.

## 7. Criterios de calidad por estilo
- **Estilizado / indie:** silueta audaz, cel shading limpio y materiales legibles.
- **Vector HD / flash-moderno:** trazos limpios, gradientes de volumen controlados y modularidad impecable para animacion.
