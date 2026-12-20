---
name: creative-brief-and-marketing-hooks
title: Autonomous Creative Brief, Anti-Cliché Ideation & Retention Hooks
category: motion_editorial
tags: [brief, marketing, hooks, copywriting, positioning, storytelling, commercial]
disciplines: [creative_direction, marketing, copywriting]
capabilities: [infer_brief_from_ambiguous_prompt, craft_scroll_stopping_hooks, anti_cliche_ideation]
request_types: [commercial_spot, brand_reveal, product_launch, explainer_video, social_ad]
activation_conditions: [ambiguous_creative_request, marketing_or_promo_goal, short_form_video]
dependencies: []
complementary_skills: [storyboarding-and-audiovisual-rhythm, art-direction-and-composition]
related_tools: [CreativeBrief, StyleBible, allocate_palette_roles]
validation_criteria: [hook_stops_scroll_in_1_5s, concrete_proof_present, clear_cta_benefit]
recommended_ops: [CreativeBrief, StyleBible, Production]
recommended_commands: [vectorai art-direct palette-roles, vectorai skills recommend]
summary: Turn brief, ambiguous human goals into a sharp internal CreativeBrief, scroll-stopping hook, and non-cliché visual concept without asking the user to fill out forms.
---

## 1. Principios visuales fundamentales
- **Cero formularios al humano:** Cuando el usuario entrega un objetivo breve (1–2 frases), el agente infiere responsablemente audiencia, tono, promesa central, formato y ángulo visual en un `CreativeBrief` interno. Solo pregunta si falta un dato imprescindible que no pueda inferirse (p. ej. nombre de marca inexistente).
- **Hook que detiene el scroll (0–1.5s):** Abre con contraste, tensión, transformación o una promesa concreta — evita aperturas genéricas como `"MEET X"` o `"WELCOME TO Y"`.
- **Antídoto contra clichés:** Descarta los primeros 2 clichés visuales obvios del dominio (p. ej. robot genérico para IA, bombilla para ideas, taza genérica flotando para café) y busca una metáfora o detalle material específico del sujeto.

## 2. Descomposicion constructiva
- **CreativeBrief interno:** `goal`, `subject`, `audience`, `core_promise`, `hook_concept`, `tone`, `cta`, `anti_cliche_notes`.
- **StyleBible interna:** `aesthetic_direction`, `palette`, `type_scale_ratio`, `shape_language`, `motion_personality`, `intentional_exceptions`.

## 3. Operaciones de VectorAI-Tools
- `CreativeBrief`, `StyleBible` (`vectorai/art/preproduction.py`).
- `allocate_palette_roles` y `type_scale` (`vectorai/art/layout_grid.py`) como guías contextuales, no restricciones rígidas.

## 4. Construccion progresiva
1. Extrae del prompt el sujeto, propósito y formato.
2. Redacta el `CreativeBrief` interno con un hook concreto y 2 clichés a evitar.
3. Define la `StyleBible` coherente con el dominio (no reutilices la estética de otro proyecto).
4. Pasa el brief directamente al `Storyboard` multi-plano sin pausar para aprobación rutinaria.

## 5. Errores frecuentes de agentes IA
- Pedir al humano que elija paleta, número de planos o tipografía cuando el encargo ya es suficiente para decidir con criterio.
- Usar copy genérico tipo catálogo de etiquetas sin hilo narrativo ni beneficio claro en el CTA.

## 6. Deteccion y correccion
- Pregúntate: *"Si viera los primeros 1.5 segundos sin sonido en un teléfono, ¿entendería de qué trata y me quedaría mirando?"* Si no, reescribe el hook visual y verbal.

## 7. Criterios de calidad por estilo
- Claridad inmediata de propuesta de valor, identidad visual propia del dominio (no plantilla reutilizada) y coherencia entre promesa, demostración y cierre.
