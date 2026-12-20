---
name: vertical-mobile-composition
title: Vertical Composition, Mobile Legibility & Cross-Scene Continuity
category: motion_editorial
tags: [vertical, mobile, composition, hierarchy, staging, continuity, palette]
recommended_ops: [apply_identity_profile, remap_palette, set_pivot, align, distribute]
recommended_commands: [vectorai create, vectorai render, vectorai inspect]
summary: Design vertical 9:16 compositions with clear visual hierarchy, mobile legibility, effective staging, and artistic continuity across scenes.
disciplines: [motion_design, creative_direction, marketing]
capabilities: [vertical, mobile, composition, hierarchy]
request_types: [commercial_spot, explainer_video, audiovisual_content, motion_graphics]
activation_conditions: [vertical, mobile, composition]
---

## 1. Principios visuales fundamentales
- **Composición vertical (9:16) y zonas seguras:** Respeta márgenes para subtítulos inferiores, encabezados y controles de UI móvil; concentra el foco principal en el tercio central-superior.
- **Staging y jerarquía visual:** Guía la mirada en orden claro (primario -> secundario -> contexto) usando escala, contraste tonal y espacio negativo generoso.
- **Continuidad entre escenas:** Mantén un mismo perfil visual (`VisualIdentityProfile`), grosor de trazo relativo y familia cromática en OKLab a lo largo de todo el vídeo.

## 2. Descomposicion constructiva
- **Banda superior:** aire visual o titular breve.
- **Zona focal central:** personaje, metáfora o diagrama principal con máximo contraste.
- **Banda inferior:** espacio limpio reservado para subtítulos y apoyo narrativo (evitar elementos críticos aquí).

## 3. Operaciones de VectorAI-Tools
- `apply_identity_profile` y `remap_palette`: garantizar consistencia de paleta entre escenas preservando colores oficiales de marcas (`tags: ["brand"]`).
- `set_pivot`, `align`, `distribute`: organizar composición con precisión y pivotes listos para transiciones.

## 4. Construccion progresiva
1. Define el lienzo vertical (ej. 1080×1920 o proporcional) y reserva las zonas seguras móviles.
2. Coloca las masas principales verificando el balance compositivo y el espacio negativo.
3. Aplica el perfil de identidad visual compartido para unificar paleta y contraste.
4. Previsualiza a tamaño móvil reducido para validar legibilidad instantánea.

## 5. Errores frecuentes de agentes IA
- Colocar elementos clave detrás de subtítulos o bordes recortados en pantallas móviles.
- Cambiar arbitrariamente la paleta o el grosor de líneas entre escenas consecutivas.
- Llenar todo el lienzo sin espacio negativo, destruyendo la jerarquía visual.

## 6. Deteccion y correccion
- Inspecciona la composición a baja resolución y en escala de grises para comprobar separación figura-fondo.
- Revisa que el perfil visual aplicado sea idéntico en todas las escenas del mismo vídeo.

## 7. Criterios de calidad por estilo
- Lectura inmediata en pantalla móvil, staging limpio sin ruido visual, y continuidad cromática y estilística impecable entre escenas.
