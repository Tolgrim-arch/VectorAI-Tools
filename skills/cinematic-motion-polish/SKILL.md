---
name: cinematic-motion-polish
title: Cinematic 2D Motion Polish (Springs, Arcs, Smears & Secondary Action)
category: motion_editorial
tags: [springs, easing, smear-frames, dust-puffs, secondary-motion, follow-through, blink, on-twos]
recommended_ops: [silicone_limb, squash_stretch, set_pivot, pointing_arm, flexible_tail]
recommended_commands: [vectorai create, vectorai render, vectorai export]
summary: Elevate vector animations from mechanical loops to studio-grade 2D motion using damped springs, anticipation/overshoot, 2D arcs, smear frames, impact dust, secondary follow-through, and living idle holds.
---

## 1. Principios visuales fundamentales
- **Peso y físico real sobre senoides planas:** Usa resortes amortiguados (`spring_eval`) y curvas de anticipación + *overshoot* (`anticipation_overshoot_ease`) en lugar de interpolación lineal o `sin(t)` uniforme.
- **Todo se mueve en arcos:** Las manos, saltos y objetos lanzados viajan en arcos parabólicos (`motion_arc_point`), nunca en líneas rectas robóticas.
- **Vida en las pausas (*living holds*):** Incluso cuando un personaje está quieto, respira sutilmente (`idle_breathe`) y parpadea de forma orgánica con parpadeos dobles ocasionales (`deterministic_blink`).
- **Energía en movimientos rápidos:** Usa *smear frames* (`build_smear_arc_d`) durante giros o golpes rápidos y nubes de polvo (`build_impact_dust_ops`) en pisadas o aterrizajes.

## 2. Descomposicion constructiva
- **Capa primaria:** torso/pelvis/cabeza dirigida por `spring_eval` o `anticipation_overshoot_ease`.
- **Capa secundaria (con inercia):** cabello, orejas, bufanda o accesorios evaluados mediante `secondary_follow_through(primary_fn, t, lag=0.08)` para llegar ligeramente después.
- **Capa de impacto y velocidad:** `build_smear_arc_d` (1–2 fotogramas en el pico de velocidad) y `build_impact_dust_ops` en el punto de contacto con el suelo.
- **Ritmo artesanal ("on twos"):** `step_hold_time(t, hold_fps=12.0)` para estética editorial/anime dentro de vídeos de 30 o 60 fps.

## 3. Operaciones de VectorAI-Tools
- `spring_eval(t, stiffness, damping, mass)`: resorte físico determinista.
- `anticipation_overshoot_ease(u, anticipation, overshoot)`: curva clásica de anticipación, impulso y asentamiento.
- `motion_arc_point(start, end, u, arc_height)`: trayectoria en arco 2D.
- `secondary_follow_through(primary_fn, t, lag, damping)`: acción secundaria automática.
- `deterministic_blink(t)` e `idle_breathe(t)`: micro-vida orgánica determinista.
- `build_smear_arc_d` y `build_impact_dust_ops`: *smear frames* y polvo de impacto vectoriales.

## 4. Construccion progresiva
1. Define la acción principal con `spring_eval` o `anticipation_overshoot_ease` (evita linealidad).
2. Añade `secondary_follow_through` a cabello, orejas, bufandas o extremidades libres.
3. Incorpora `deterministic_blink` e `idle_breathe` para que las pausas tengan vida.
4. Añade `build_impact_dust_ops` en pisadas/aterrizajes y `build_smear_arc_d` solo en picos de velocidad.

## 5. Errores frecuentes de agentes IA
- Animar todas las propiedades con la misma fase y el mismo `sin(t)`, haciendo que todo se sienta mecánico.
- Dejar personajes completamente congelados durante las pausas entre acciones.
- Abusar de *smear frames* en movimientos lentos (solo deben aparecer 1–2 fotogramas en movimientos rápidos).

## 6. Deteccion y correccion
- Revisa la hoja de contacto (`review_animation_frames`) para confirmar que existe anticipación antes de la acción, arco en el recorrido y *follow-through* en los elementos secundarios.

## 7. Criterios de calidad por estilo
- Movimiento con peso, personalidad y ritmo cinematográfico; 100% determinista por tiempo `t` para HyperFrames; cero aspecto robótico.
