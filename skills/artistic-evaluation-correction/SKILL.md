---
name: artistic-evaluation-correction
title: Evaluacion y correccion artistica
category: foundations
summary: Ciclo autonomo de inspeccion tecnica, critica perceptual, revision visual multi-modo y correccion quirurgica sin regresiones.
tags: [evaluacion, critica, correccion, qa, diagnostico, revision, iteracion]
recommended_ops: [update, restyle, transform, path_edit, reorder, align, solve_constraints]
recommended_commands: [validate, inspect, critique, preview, query, project apply, project diff, project undo]
related_skills: [vector-fundamentals, color-lighting-materials]
disciplines: [illustration, motion_design]
capabilities: [evaluacion, critica, correccion, qa]
request_types: [vector_illustration, motion_graphics]
activation_conditions: [evaluacion, critica, correccion]
---

# Evaluacion y correccion artistica

## 1. Principios visuales fundamentales
- **Las metricas informan, el ojo decide:** un informe tecnico limpio (`0 errores`) no equivale a aprobacion artistica; inspecciona siempre el resultado visual real.
- **Separa defectos objetivos de decisiones estilisticas:** una tangencia accidental, un dedo extra, una auto-interseccion o texto ilegible son defectos objetivos; una composicion asimetrica, una paleta monocromatica o proporciones exageradas son decisiones estilisticas validas.
- **Corrige estructura antes que acabado:** si falla la silueta, la proporcion o la pose, arreglalo antes de pulir brillos o texturas.
- **Cero regresiones al iterar:** aisla cada correccion a su subarbol y compara siempre el antes y despues.

## 2. Descomposicion constructiva
- Sigue el ciclo de 4 compuertas:
  1. **Integridad tecnica** (`validate --strict` + `inspect --json`).
  2. **Percepcion y composicion** (`critique --json`).
  3. **Inspeccion visual multi-modo** (`preview --eval` y `preview --sheet`).
  4. **Correccion localizada y verificacion** (`query` -> `project apply --scope` -> `preview --against`).

## 3. Operaciones de VectorAI-Tools
- Diagnostico: `vectorai validate --strict`, `vectorai inspect --nodes`, `vectorai critique`.
- Revision visual: `vectorai preview --eval` (claro, oscuro, grises, silueta, miniaturas) y `vectorai preview --against prev` (antes/despues).
- Correccion segura: `vectorai query --group <id>`, `vectorai project apply --scope <id>`, `project diff`, `project undo`.
- Punto de entrada unico: `vectorai self-review <escena|svg> --json --compact` / `va.self_review(scene)` agrupa critica de composicion, direccion de arte, coherencia lineless, capas e ids duplicados; separa errores objetivos de heuristicas, indica `weakest_area` y devuelve la lista `needs_visual_judgement`. No calcula puntuaciones: renderiza y mira antes de entregar.

## 4. Construccion progresiva
1. Tras cada hito importante, genera `preview --eval` y revisa silueta, valores en grises y miniaturas.
2. Lista los problemas por prioridad: 1) silueta/anatomia/perspectiva, 2) valores/contraste, 3) tangencias/alineacion, 4) detalle fino.
3. Consulta solo el grupo afectado con `vectorai query` y aplica una transaccion aislada (`--scope`).
4. Verifica la mejora real con `preview --against`; si empeora, revierte con `project undo`.

## 5. Errores frecuentes de agentes IA
- Dar por terminada una ilustracion tras comprobar que el SVG compila sin mirar el PNG renderizado.
- Reescribir toda la receta desde cero para arreglar un detalle pequeno, introduciendo nuevos errores.
- Tratar avisos descriptivos (asimetria, monocromo) como fallos que hay que "corregir".

## 6. Deteccion y correccion
- Si dos revisiones consecutivas no resuelven un defecto estructural, cambia la estrategia constructiva (p. ej. pasar de primitivas sueltas a `skeleton_volume` o `project_3d`) en lugar de hacer retoques cosmeticos.

## 7. Criterios de calidad por estilo
- **Universal:** cumple la intencion del usuario, lee bien en silueta y escala de grises, carece de defectos objetivos y presenta acabados coherentes con el estilo solicitado.
