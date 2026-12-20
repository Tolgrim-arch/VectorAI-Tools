---
name: cartoon-chibi
title: Cartoon y chibi
category: styles
summary: Exageracion expresiva, squash-and-stretch, proporciones compactas, apelacion visual y siluetas claras.
tags: [cartoon, chibi, estilizado, exageracion, expresivo, mascota]
recommended_ops: [ellipse, fillet, spline, skeleton_volume, deform, cel_shade, contact_shadow]
recommended_commands: [preview, critique, color palette]
related_skills: [character-design, faces-expressions, vector-animation]
disciplines: [illustration, art_direction]
capabilities: [cartoon, chibi, estilizado, exageracion]
request_types: [stylized_illustration, editorial_art, game_assets, advertising]
activation_conditions: [cartoon, chibi, estilizado]
---

# Cartoon y chibi

## 1. Principios visuales fundamentales
- **Exageracion con claridad:** amplifica el rasgo principal del personaje (cabeza grande 1:2 o 1:3 en chibi, torso heroico o extremidades elasticas en cartoon) eliminando detalles anatomicos redundantes.
- **Squash and stretch:** comprime y estira volumenes manteniendo el area percibida constante para transmitir elasticidad y peso.
- **Lineas de contorno amigables:** curvas amplias, esquinas redondeadas (`fillet`) y ritmo de curvas en C y S que favorecen la lectura instantanea.
- **Expresion legible en miniatura:** ojos y boca grandes, cejas claras y gestos de manos sintetizados.

## 2. Descomposicion constructiva
- **Chibi:** cabeza grande (45-55% de la altura total), torso compacto en forma de pera/frijol y extremidades cortas y ahusadas.
- **Cartoon:** combina 2-3 formas geometricas dominantes con un eje de accion muy curvo.

## 3. Operaciones de VectorAI-Tools
- Formas: `ellipse`, `spline`, `fillet`, `skeleton_volume`, `deform` (`bend`, `taper`, `lattice`).
- Acabado: `cel_shade` (`bands: 2`), `specular_highlight` (`dot`), `contact_shadow`, `brush_stroke` (`round`).

## 4. Construccion progresiva
1. Bloquea la proporcion cabeza/cuerpo y la silueta de la pose.
2. Verifica lectura inmediata a 32px y 64px con `preview --eval`.
3. Construye rostro expresivo y accesorios clave con formas simples y redondeadas.
4. Aplica color vibrante armonizado (`color palette`) y sombra de contacto limpia.

## 5. Errores frecuentes de agentes IA
- Mezclar anatomia realista detallada (dedos complejos, nariz realista) dentro de un cuerpo chibi.
- Contornos demasiado finos que desaparecen en miniaturas o demasiado gruesos que aplastan el rostro.
- Simetria rigida sin linea de accion que hace que la mascota parezca un diagrama.

## 6. Deteccion y correccion
- Evalua el panel de miniaturas de `preview --eval`: si los rasgos se pierden a 64px, simplifica y aumenta el contraste tonal.
- Usa `critique --json` para detectar trazos subpixel y tangencias entre accesorios.

## 7. Criterios de calidad por estilo
- **Chibi:** proporcion compacta consistente, rostro limpio y encanto inmediato.
- **Cartoon editorial / TV:** silueta dinamica, arcos limpios y paleta de alto atractivo visual.
