---
name: infographics-diagrams
title: Infografias y diagramas
category: design
summary: Claridad informativa, arquitectura visual, conectores limpios, codificacion de color accesible y flujo de lectura.
tags: [infografias, diagramas, graficos, arquitectura, flujo, datos, tecnico]
recommended_ops: [rect, circle, arc, line, polyline, spline, text, align, distribute, place_relative, add_constraint, grid_array]
recommended_commands: [color palette, color contrast, critique, preview]
related_skills: [ui-components, typography-lettering, professional-iconography]
disciplines: [graphic_design, branding]
capabilities: [infografias, diagramas, graficos, arquitectura]
request_types: [logo_design, iconography, ui_components, typography]
activation_conditions: [infografias, diagramas, graficos]
---

# Infografias y diagramas

## 1. Principios visuales fundamentales
- **Flujo de lectura evidente:** guia el ojo de izquierda a derecha o de arriba hacia abajo mediante alineacion, numeracion y conectores limpios sin cruces innecesarios.
- **Proporcion fiel a los datos:** barras, sectores (`arc` `close: "pie"`), radios y escalas deben corresponder matematicamente a los valores representados.
- **Codificacion semantica del color:** cada color representa una categoria o estado; usa paletas distinguibles en escala de grises y alto contraste para texto.
- **Aire y agrupacion (Gestalt):** la proximidad agrupa conceptos relacionados; los margenes amplios separan secciones.

## 2. Descomposicion constructiva
- Organiza en capas: `background`, `grid_axes`, `connectors`, `nodes_charts`, `labels_annotations`, `legend`.
- Conecta nodos mediante `anchors` (`right_center`, `left_center`, `bottom_center`) y `place_relative` para evitar desconexiones al editar.

## 3. Operaciones de VectorAI-Tools
- Graficos y bloques: `rect`, `arc` (`pie`/`chord`), `polyline`, `spline`, `text`, `fillet`.
- Layout preciso: `align`, `distribute`, `place_relative`, `add_constraint`, `grid_array`, `linear_array`.
- Color y validacion: `vectorai color palette`, `vectorai color contrast`, `vectorai critique`.

## 4. Construccion progresiva
1. Define estructura de secciones, margenes y paleta semantica.
2. Posiciona bloques/nodos principales con `align` y `distribute`.
3. Traza conectores en capa inferior (`connectors`) para que nunca tapen etiquetas.
4. Inserta titulos, cifras y leyenda; verifica cero solapamientos ni tangencias con `critique` y `preview --sheet`.

## 5. Errores frecuentes de agentes IA
- Etiquetas de texto que se superponen con flechas, bordes o nodos vecinos.
- Flechas desconectadas de sus cajas o con cruces caoticos evitables.
- Decoracion excesiva que distrae de los datos principales.

## 6. Deteccion y correccion
- Usa `preview --sheet` (panel **ANNOTATED**) para inspeccionar bounding boxes de texto y detectar colisiones.
- Usa `critique --json` para verificar legibilidad de etiquetas y ausencia de tangencias.

## 7. Criterios de calidad por estilo
- **Tecnico / arquitectura:** alineacion exacta, conectores ortogonales o suaves limpios y leyenda inequivoca.
- **Infografia editorial:** jerarquia visual atractiva, iconografia limpia y lectura rapida en menos de 5 segundos.
