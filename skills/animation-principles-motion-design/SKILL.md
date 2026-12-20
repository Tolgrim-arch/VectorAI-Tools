---
name: animation-principles-motion-design
title: Animation Principles & Motion-Ready Asset Preparation
category: motion_editorial
tags: [animation, motion-design, squash-and-stretch, anticipation, follow-through, timing, limited-animation]
recommended_ops: [set_pivot, squash_stretch, rubber_hose_limb, cartoon_eye_rig, mouth_rig]
recommended_commands: [vectorai create, vectorai export, vectorai render]
summary: Prepare modular vector assets for animation using squash & stretch, anticipation, follow-through, overlapping action, timing, spacing, and purposeful limited animation.
disciplines: [motion_design, creative_direction, marketing]
capabilities: [animation, motion-design, squash-and-stretch, anticipation]
request_types: [commercial_spot, explainer_video, audiovisual_content, motion_graphics, advertising]
activation_conditions: [animation, motion-design, squash-and-stretch]
---

## 1. Principios visuales fundamentales
- **Diseñar pensando en el movimiento:** Antes de dibujar, decide qué partes rotan, rebotan, parpadean o cambian de expresión, y sepáralas en grupos con pivotes anatómicos reales.
- **Movimiento con propósito comunicativo:** Nunca impongas animaciones constantes, rebotes perpetuos ni efectos decorativos sin función narrativa. Las pausas (*holds*) son parte esencial del ritmo.
- **Principios clásicos aplicados a vectores:**
  - **Anticipación:** pequeño movimiento opuesto antes de una acción principal.
  - **Squash and stretch:** deformación volumen-conservadora (`squash_stretch`) anclada al pivote de apoyo.
  - **Follow-through y overlapping action:** extremidades, accesorios, cabello o ropa llegan ligeramente después del cuerpo principal.
  - **Timing y spacing:** acelera/desacelera (easing) para peso y personalidad; usa **animación limitada** (6–12 fps / poses clave claras) cuando potencie el estilo editorial o artesanal.

## 2. Descomposicion constructiva
- **Jerarquía de rig modular:** `character_root` -> `body_group` (pivote inferior) -> `head_group` (pivote cuello) -> `eye_left`/`eye_right` (pupila y párpado independientes) + `mouth` (visemas intercambiables) + extremidades (`arm_*`, `leg_*` con pivote en hombro/cadera).
- **Variantes limpias:** Exporta expresiones y visemas con correspondencia de IDs y compatibilidad de morphing cuando corresponda.

## 3. Operaciones de VectorAI-Tools
- `set_pivot`: define pivotes anatómicos y `transform_origin` exactos.
- `squash_stretch`: deformación volumen-conservadora.
- `rubber_hose_limb`, `cartoon_eye_rig`, `expressive_brow`, `mouth_rig`: piezas animables independientes.
- Perfil `motion-ready` (`export_motion_ready`): SVG inline prefijado + `motion_manifest.json` sin aplanar grupos.

## 4. Construccion progresiva
1. Lista las acciones exactas del guion (ej. parpadeo, gesto de mano, cambio de expresión).
2. Construye solo las partes móviles necesarias con grupos semánticos e IDs persistentes.
3. Asigna pivotes anatómicos y verifica que no existan huecos al rotar extremidades.
4. Exporta con `motion-ready` y verifica fotogramas reales a distintos tiempos `t`.

## 5. Errores frecuentes de agentes IA
- Aplanar elementos que deben moverse por separado o dejar pivotes por defecto en `(0, 0)`.
- Animar todos los elementos simultáneamente sin pausa ni jerarquía de atención.
- Añadir detalles complejos en piezas que se mueven rápido, generando ruido visual.

## 6. Deteccion y correccion
- Revisa `motion_manifest.json` para confirmar que cada parte animable tiene `prefixed_id`, `pivot` y `transform_origin`.
- Renderiza al menos 3 fotogramas clave (`t0`, acción, reposo) para comprobar claridad de poses y ausencia de cortes.

## 7. Criterios de calidad por estilo
- Movimiento legible, con peso e intención comunicativa; cero movimientos gratuitos; rig limpio y 100% determinista por tiempo `t`.
