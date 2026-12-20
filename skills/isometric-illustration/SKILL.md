---
name: isometric-illustration
title: Ilustracion isometrica
category: hard-surface
summary: Ejes isometricos exactos (30 grados), caras superior/izquierda/derecha con valores diferenciados, dioramas y encaje modular.
tags: [isometrico, 3d, diorama, arquitectura, proyeccion, ejes, modular]
recommended_ops: [project_3d, extrude, grid_array, linear_array, align, cast_shadow, ambient_occlusion]
recommended_commands: [color ramp, preview, inspect]
related_skills: [architecture, vehicles-machinery, game-assets]
disciplines: [illustration, motion_design]
capabilities: [isometrico, 3d, diorama, arquitectura]
request_types: [vector_illustration, motion_graphics]
activation_conditions: [isometrico, 3d, diorama]
---

# Ilustracion isometrica

## 1. Principios visuales fundamentales
- **Tres ejes invariantes:** verticales puras (90°) y dos ejes horizontales a +30° y -30° sin puntos de fuga; las lineas paralelas nunca convergen.
- **Tres valores tonales por bloque:** cara superior (mas iluminada), cara frontal-izquierda (tono medio) y cara frontal-derecha (sombra), o viceversa segun `light_dir_3d`, para leer volumen instantaneamente sin depender de contornos negros.
- **Encaje y orden de profundidad (Z-order):** dibuja siempre de atras hacia adelante y de abajo hacia arriba (algoritmo del pintor).
- **Dioramas con base cortada:** un bloque de suelo con espesor enmarca la escena y refuerza la lectura tridimensional.

## 2. Descomposicion constructiva
- Construye la escena sobre una cuadricula isometrica base: `base_diorama`, `estructuras_fondo`, `elementos_medios`, `props_primer_plano`, `sombras_proyectadas`.
- Usa `project_3d` (`mode: "isometric"`) para bloques, prismas y mallas 3D con iluminacion coherente por cara.

## 3. Operaciones de VectorAI-Tools
- Volumenes: `project_3d` (`mode: "isometric"`, `solid: "box"|"pyramid"|"prism"` o `vertices`/`faces`), `extrude`.
- Repeticion modular: `linear_array` y `grid_array` usando pasos isometricos `[dx*cos(30), dx*0.5]`.
- Acabado: `ambient_occlusion` en esquinas interiores, `cast_shadow`, `material_finish`.

## 4. Construccion progresiva
1. Define el bloque base del diorama y la direccion de luz 3D (`light_dir_3d`).
2. Coloca volumenes principales ordenados de fondo a frente.
3. Anade detalles alineados a los 3 ejes (ventanas, escaleras, vegetacion, vehiculos) respetando el solapamiento.
4. Verifica uniones y aristas limpias con `preview --sheet` e `inspect --json`.

## 5. Errores frecuentes de agentes IA
- Mezclar objetos en vista frontal plana dentro de una escena isometrica.
- Angulos aproximados a ojo (25° o 45°) que rompen el paralelismo de la cuadricula.
- Errores de Z-order donde un objeto trasero se dibuja encima de uno delantero.

## 6. Deteccion y correccion
- Genera todos los bloques base mediante `project_3d` (`mode: "isometric"`) en lugar de calcular vertices manualmente.
- Corrige Z-order rapidamente con `reorder` (`front`/`back`/`index`) dentro de `project apply`.

## 7. Criterios de calidad por estilo
- **Tecnico / diagrama isometrico:** aristas limpias, separacion tonal clara entre las 3 caras y etiquetas ordenadas.
- **Diorama ilustrativo:** rica variedad de alturas, sombras proyectadas coherentes y materiales diferenciados.
