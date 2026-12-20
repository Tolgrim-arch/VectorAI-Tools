---
name: weapons-armor-gear
title: Armas, armaduras y equipamiento ficticio
category: games
summary: Construccion funcional de hojas, empunaduras, placas articuladas, biseles metalicos, desgaste y balance de proporciones.
tags: [armas, armaduras, espadas, escudos, equipamiento, metal, sci-fi, fantasia]
recommended_ops: [symmetry, boolean, chamfer, fillet, extrude, material_finish, specular_highlight, rim_light]
recommended_commands: [query, project apply, preview]
related_skills: [game-assets, character-design, vehicles-machinery, color-lighting-materials]
disciplines: [illustration, motion_design]
capabilities: [armas, armaduras, espadas, escudos]
request_types: [vector_illustration, motion_graphics, advertising]
activation_conditions: [armas, armaduras, espadas]
---

# Armas, armaduras y equipamiento ficticio

## 1. Principios visuales fundamentales
- **Funcion antes que ornamento:** toda arma o armadura debe mostrar como se sujeta, balancea y articula (empunadura ergonomica, guarda protectora, bisagras o correas en placas).
- **Planos biselados en metal:** las hojas y placas se leen como metal gracias a aristas nitidas con planos de luz opuestos (cara iluminada vs cara en sombra separados por una linea de cresta).
- **Contraste de materiales:** combina metal frio (`metal`) con cuero/madera calida (`wood`) o gemas/energia (`glass`) para riqueza visual.
- **Jerarquia de silueta:** la silueta del arma debe identificarse al instante (espada, hacha, arco, rifle, baculo, escudo).

## 2. Descomposicion constructiva
- **Arma blanca / fuego:** agrupa en `empunadura`, `guarda_cuerpo`, `hoja_canon`, `detalles_runas`, `brillos`.
- **Armadura:** divide por placas articuladas (`hombrera`, `peto`, `brazal`, `greba`) con `ambient_occlusion` en los solapamientos.

## 3. Operaciones de VectorAI-Tools
- Geometria dura: `polygon`, `chamfer`, `fillet`, `boolean` (`union`/`difference`), `symmetry` (`horizontal`/`custom`), `extrude`.
- Acabado: `material_finish` (`metal`, `wood`, `glass`), `specular_highlight` (`band`), `rim_light`, `ambient_occlusion`.

## 4. Construccion progresiva
1. Define eje central y proporciones funcionales (relacion hoja/empunadura o cobertura de placa).
2. Construye mitades simetricas con `symmetry` y añade biseles (`chamfer`) y recortes booleanos.
3. Aplica planos de luz opuestos en las crestas metalicas y materiales diferenciados en cada grupo.
4. Verifica filo, silueta y contraste en `preview --eval`.

## 5. Errores frecuentes de agentes IA
- Empunaduras demasiado delgadas o cortas para la mano que las sostendria.
- Hojas planas de un solo gris sin linea central de bisel ni contraste especular.
- Sobrecargar con puas aleatorias que rompen la ergonomia y la lectura de la silueta.

## 6. Deteccion y correccion
- Revisa en `preview --eval` (escala de grises) que la cresta metalica tenga un salto claro de valor entre ambos biseles.
- Ajusta partes concretas con `project apply --scope guarda_cuerpo` sin tocar la hoja.

## 7. Criterios de calidad por estilo
- **Fantasia / RPG:** silueta iconica, contraste metal-cuero-gema y biseles limpios.
- **Sci-fi / tactico:** paneles biselados (`chamfer`), lineas de union precisas y acentos emisivos controlados.
