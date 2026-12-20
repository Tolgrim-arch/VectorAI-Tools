---
name: motion-vertical-hyperframes
title: Motion Graphics Vertical (9:16) y Perfil Opcional HyperFrames
category: animation
summary: Especializacion opcional para videos verticales de 30-60s (9:16), rigging de SVG por IDs y exportacion compatible con HyperFrames (HTML/CSS/GSAP).
tags: [motion, vertical, 9:16, hyperframes, explainer, reels, shorts, animation]
recommended_ops: [layer, group, clip_path, path, export --profile hyperframes]
recommended_commands: [export --profile hyperframes, preview --eval, critique]
related_skills: [vector-animation, flat-editorial, geometric-cartoon, character-design]
disciplines: [illustration, motion_design]
capabilities: [motion, vertical, 9:16, hyperframes]
request_types: [vector_illustration, motion_graphics, advertising]
activation_conditions: [motion, vertical, 9:16]
---

# Motion Graphics Vertical (9:16) y Perfil Opcional HyperFrames

## 1. Principios visuales fundamentales
- **Especializacion opcional:** VectorAI-Tools sigue siendo universal; usa este perfil cuando produzcas assets para motion graphics, videos explicativos verticales (30-60s) o composiciones opcionales de HyperFrames.
- **Zonas seguras 9:16 (`1080x1920`):** mantiene sujetos clave y texto dentro de la zona segura (margen superior 14%, inferior 20%, derecho 15% para evitar UI de TikTok/Reels/Shorts).
- **Dos ramas complementarias:** soporta tanto **simplificacion estilizada** (iconos, mascotas, editorial, cozy) como **personajes y fondos detallados** (*lineless* o con linea, con ojos/boca/cabello riggeables).

## 2. Descomposicion constructiva
- Agrupa cada parte animable con `id` persistente y semantico (`head`, `eye_left`, `eye_right`, `mouth_cavity`, `braid_front`, `prop_1`, `background`).
- Usa `<clipPath>` en ojos y boca para seguimiento ocular y sincronizacion labial limpia.
- Prefija IDs (`prefix_svg_ids`) si vas a incrustar multiples SVGs inline en una misma composicion HTML.

## 3. Operaciones de VectorAI-Tools
- **Ruta recomendada para video animado:** `Scene` por plano → `Timeline` (`Track`, `acting_beat`, `camera_move`, `TransitionSpec`) → `Shot` → `Storyboard` → `compile_storyboard_to_hyperframes_html(sb, 'proyecto/index.html')` → `npx hyperframes lint` / `render`. El HTML compilado registra `window.__timelines` sin GSAP ni CDN, no usa `data-layer` y tiene paridad medida con `render_storyboard_media` (Python). Escribir GSAP a mano obliga a vendorizar GSAP (CDN bloqueado sin red), quitar `data-layer` y renunciar a la comparacion de paridad.
- Rigging estructural: `layer`, `group`, `clip_path`, `anchors`, `transform`.
- Exportacion opcional (escena estatica, sin timeline): `export --profile hyperframes`, `export --animation spec.json --anim-mode css`, `export --format frames`, `export --format spritesheet`.
- Verificado con la CLI real (`npx hyperframes@0.10.58 lint` → 0 errores, `render` → MP4) y paridad por fotograma con Python (`portfolio/phase07_motion/parity.py`, MAE < 0.01). Personajes repetidos en una escena: `ground_node(namespace=...)` para ids unicos (el audit los marca como error objetivo).

## 4. Construccion progresiva
1. Define el lienzo (`1080x1920` o `540x960` borrador) respetando zonas seguras verticales.
2. Construye la escena con grupos semanticos limpios y verifica con `inspect --json` y `preview --view silhouette`.
3. Exporta SVG limpio (`--profile hyperframes`) o plantilla HTML opcional (`export_hyperframes_html`).
4. En HyperFrames (opcional), anima mediante CSS `@keyframes` o `gsap.timeline({ paused: true })` registrado en `window.__timelines["<id>"]` usando `fromTo` (nunca `from`).

## 5. Errores frecuentes de agentes IA
- Colocar elementos criticos en el 20% inferior donde quedan tapados por subtitulos.
- Aplanar toda la ilustracion en un solo `<path>` impidiendo animar ojos, boca o props.
- Usar `window.__hf.onSeek` sin registrar `@keyframes` o `gsap.timeline` (produce video estatico).

## 6. Deteccion y correccion
- Verifica la jerarquia animable con `query --kind group --json`.
- Comprueba legibilidad movil con `preview --eval`.

## 7. Criterios de calidad por estilo
- Silueta legible en pantalla movil, cero errores tecnicos, IDs limpios para rigging y compatibilidad total como SVG estandar con o sin HyperFrames.
