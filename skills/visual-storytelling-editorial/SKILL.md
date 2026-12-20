---
name: visual-storytelling-editorial
title: Visual Storytelling, Graphic Metaphors & Editorial Illustration
category: motion_editorial
tags: [storytelling, editorial, metaphors, simplification, character-design, motion-graphics]
recommended_ops: [unify_masses, abstract_silhouette, shape_language, exaggerate_proportions, organic_blob]
recommended_commands: [vectorai create, vectorai render, vectorai inspect]
summary: Craft memorable editorial illustrations, graphic metaphors, conceptual simplification, and distinctive characters for visual storytelling.
disciplines: [motion_design, creative_direction, marketing]
capabilities: [storytelling, editorial, metaphors, simplification]
request_types: [commercial_spot, explainer_video, audiovisual_content, motion_graphics, advertising]
activation_conditions: [storytelling, editorial, metaphors]
---

## 1. Principios visuales fundamentales
- **Una idea clara por plano:** Cada ilustración editorial debe comunicar su tesis en menos de 1.5 segundos mediante silueta, contraste de valores y una metáfora gráfica memorable.
- **Simplificación conceptual intencional:** Reduce cualquier sujeto a sus atributos distintivos y masas primarias; elimina detalles que no se perciben en un vídeo corto.
- **Puntas ligeramente redondeadas (regla de acabado):** En ilustraciones *geometric cartoon*, *lineless*, *cozy* y editoriales, **nunca dejes puntas realmente puntiagudas (`0px`)** en cabello, codos, pies o polígonos; usa siempre puntas ligeramente redondeadas (`soften_corners` o curvas `Q` en vértices).
- **Personajes memorables:** Diferencia personalidad mediante lenguaje de formas (redondo = cálido, cuadrado = estable, triangular = dinámico), proporciones exageradas con intención y asimetría controlada.

## 2. Descomposicion constructiva
- **Historia en 3 capas:** (1) Sujeto focal que encarna el conflicto o concepto, (2) objeto/metáfora que explica el mecanismo, (3) fondo editorial de bajo contraste que aporta contexto sin competir.
- **Diseño modular:** Separa cabeza, torso, extremidades, accesorios y expresiones en grupos semánticos independientes pensados desde el inicio para animarse.

## 3. Operaciones de VectorAI-Tools
- `unify_masses` y `abstract_silhouette`: consolidar siluetas limpias y reconocibles.
- `shape_language` y `exaggerate_proportions`: reforzar personalidad y lectura rápida.
- `organic_blob`, `handcrafted_contour`, `rubber_hose_limb`, `cartoon_eye_rig`, `mouth_rig`: construir personajes y metáforas sin plantillas rígidas.

## 4. Construccion progresiva
1. Formula la metáfora gráfica (evitando clichés repetitivos) y el beatsheet del plano.
2. Bloquea las masas primarias y valida la silueta en escala de grises.
3. Añade solo detalles secundarios que refuercen la lectura o el movimiento posterior.
4. Organiza los grupos semánticos y pivotes antes de exportar.

## 5. Errores frecuentes de agentes IA
- Sobrecargar la ilustración con micro-detalles invisibles en vídeo corto que además dificultan la animación.
- Ensamblar personajes como círculos y rectángulos desconectados sin intención estilística.
- Usar metáforas literales o clichés en lugar de representar la idea central.

## 6. Deteccion y correccion
- Evalúa la escena a tamaño reducido (miniatura móvil) y en vista de silueta; si el concepto no se lee de inmediato, simplifica masas y aumenta el contraste focal.
- Usa `prune_details` si existen micro-elementos sin aporte comunicativo.

## 7. Criterios de calidad por estilo
- Silueta inconfundible, intención editorial clara, economía de formas y cero detalles superfluos que entorpezcan la animación.
