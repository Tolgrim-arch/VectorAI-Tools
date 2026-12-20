---
name: character-design
title: Diseno de personajes
category: figure
summary: Lenguaje de formas, silueta iconica, jerarquia de vestuario, paleta de roles y personalidad visual.
tags: [personajes, character-design, silueta, forma, vestuario, narrativa]
recommended_ops: [skeleton_volume, group, set_anchors, add_constraint, material_finish, cel_shade, rim_light]
recommended_commands: [color palette, project init, project apply, query, preview, critique]
related_skills: [human-anatomy, faces-expressions, hands-feet, hair-clothing, color-lighting-materials]
disciplines: [illustration, motion_design]
capabilities: [personajes, character-design, silueta, forma]
request_types: [vector_illustration, motion_graphics]
activation_conditions: [personajes, character-design, silueta]
---

# Diseno de personajes

## 1. Principios visuales fundamentales
- **Lenguaje de formas:** circulos comunican amabilidad/dinamismo, cuadrados estabilidad/fuerza y triangulos agilidad/peligro; combinalos con una forma dominante.
- **Prueba de silueta:** un personaje bien disenado debe reconocerse unicamente por su silueta negra.
- **Regla 60-30-10 de color y detalle:** 60% color dominante en grandes masas, 30% secundario y 10% acento en puntos focales (rostro, emblema, arma); deja areas de descanso visual.
- **Jerarquia narrativa:** cada prenda, cicatriz o accesorio comunica rol, historia y personalidad.

## 2. Descomposicion constructiva
- Estructura el proyecto versionado (`.vproj.json`) en grupos semanticos: `cabeza`, `cabello`, `torso`, `brazo_izq`, `brazo_der`, `mano_izq`, `mano_der`, `piernas`, `equipamiento`, `iluminacion`, `sombras`.
- Conecta articulaciones con `set_anchors` y `add_constraint` (`attach_anchor`).

## 3. Operaciones de VectorAI-Tools
- Paleta: `vectorai color palette <base> --mode extended --json` y `vectorai color planes`.
- Construccion: `skeleton_volume`, `spline`, `fillet`, `boolean`, `use`, `place_relative`.
- Python (recomendado): `va.CharacterModel` + `va.CharacterIdentity` (partes, anclas, `attach_prop`, `to_silhouette_scene`); caras sin contorno con `va.build_face(id, cx, cy, expresion, va.FaceStyle(...))` (un `FaceStyle` distinto por personaje); extremidades conectadas posables con `d, ik = va.limb_volume_d(hombro, objetivo_mano, l1, l2, radii=...)`; auditoria `va.audit_character_structure`.
- Ejemplo completo: `portfolio/phase05_characters/v2/characters.py`.
- Acabado: `cel_shade`, `volume_gradient`, `rim_light`, `contact_shadow`, `material_finish`.

## 4. Construccion progresiva
1. Define paleta de roles y proporciones base en un proyecto versionado (`project init`).
2. Bloquea pose y silueta general; valida con `preview --eval`.
3. Construye rostro, manos, vestimenta y accesorios por grupos aislados (`project apply --scope`).
4. Aplica iluminacion direccional consistente, sombra de contacto y revision final con `critique`.

## 5. Errores frecuentes de agentes IA
- Disenos saturados de accesorios simetricos sin areas de descanso ni foco en el rostro.
- Paletas con demasiados colores de igual saturacion y luminosidad que compiten entre si.
- Reconstruir todo el personaje cuando solo habia que ajustar una mano o un ojo.

## 6. Deteccion y correccion
- Usa `preview --eval` (escala de grises) para confirmar que el rostro y el torso lideran el contraste.
- Usa `query --group <parte>` + `project apply --scope <parte>` para correcciones quirurgicas con historial undo/redo.

## 7. Criterios de calidad por estilo
- **Cualquier estilo:** silueta memorable, jerarquia de color 60-30-10, anatomia coherente con el canon elegido y 0 tangencias accidentales.
