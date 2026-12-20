---
name: architecture
title: Arquitectura
category: hard-surface
summary: Volumetria arquitectonica, ritmo de fachadas, perspectiva, escala humana, profundidad de vanos y materiales constructivos.
tags: [arquitectura, edificios, fachadas, perspectiva, urbanismo, interiores]
recommended_ops: [project_3d, foreshorten, grid_array, linear_array, align, distribute, material_finish, cast_shadow, ambient_occlusion]
recommended_commands: [color planes, preview, critique]
related_skills: [isometric-illustration, vehicles-machinery, nature-vegetation]
disciplines: [illustration, motion_design]
capabilities: [arquitectura, edificios, fachadas, perspectiva]
request_types: [vector_illustration, motion_graphics, advertising]
activation_conditions: [arquitectura, edificios, fachadas]
---

# Arquitectura

## 1. Principios visuales fundamentales
- **Jerarquia estructural:** base/zocalo (peso), cuerpo/fachada (ritmo de vanos) y remate/cubierta (silueta contra el cielo).
- **Profundidad real en vanos:** ventanas, puertas y arcos estan remetidos en el muro; mostrar el grosor del marco y la sombra proyectada del dintel da solidez instantanea.
- **Escala y ritmo:** la repeticion regular de columnas, ventanas o balcones (`grid_array`/`linear_array`) junto a elementos de referencia (puertas, barandillas, escalones) comunica escala real.
- **Separacion por planos:** usa perspectiva atmosferica (`color planes`) para distinguir edificios cercanos de fondos urbanos.

## 2. Descomposicion constructiva
- Divide en `volumenes_principales`, `cubiertas`, `vanos_ventanas`, `detalles_estructurales`, `sombras_proyectadas`, `entorno`.
- Modela una ventana o arco limpio y replicalo con `grid_array` / `linear_array` o `use`.

## 3. Operaciones de VectorAI-Tools
- Estructura: `project_3d`, `foreshorten`, `rect`, `polygon`, `extrude`, `grid_array`, `linear_array`, `use`.
- Materiales y luz: `material_finish` (`stone`, `wood`, `glass`, `metal`), `cast_shadow`, `ambient_occlusion` bajo aleros y cornisas.
- Perspectiva lineal (API Python): `va.Perspective` (`room` 1 punto, `box` 2 puntos, `face_point_proj` para ventanas/puertas), `va.ground_node` + `scale_at(y)` para integrar personajes a escala; ejemplo en `portfolio/phase06_environments/scenes.py`.

## 4. Construccion progresiva
1. Define linea de horizonte/proyeccion y bloquea las masas principales del edificio.
2. Distribuye vanos y ritmos estructurales con `grid_array`, `align` y `distribute`.
3. Anade espesor de marcos, aleros y sombras proyectadas coherentes con `light_angle`.
4. Aplica texturas sutiles de piedra/madera/cristal y verifica alineacion con `preview --sheet --grid`.

## 5. Errores frecuentes de agentes IA
- Ventanas pegadas como rectangulos planos sin profundidad ni sombra bajo el dintel.
- Filas de ventanas con espaciado desigual por calculo manual en lugar de `grid_array`/`distribute`.
- Techos que no sobresalen ni proyectan sombra sobre el muro inferior.

## 6. Deteccion y correccion
- Activa `--grid` y `--rulers` en `vectorai preview` para verificar verticalidad y paralelismo de fachadas.
- Usa `critique --json` para eliminar tangencias entre ventanas y bordes de muros.

## 7. Criterios de calidad por estilo
- **Arquitectonico / editorial:** limpieza geometrica, ritmo impecable y luz direccional nitida.
- **Fantasia / historico:** asimetria controlada en tejados y piedra, desgaste sutil y vegetacion integrada.
