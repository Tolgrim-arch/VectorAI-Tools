---
name: visual-effects
title: Efectos visuales
category: fx
summary: Fuego, humo, energia, rayos, destellos, ondas expansivas y particulas estilizadas en vector puro con alto impacto visual.
tags: [vfx, efectos, fuego, humo, energia, rayos, brillo, particulas]
recommended_ops: [organic_shape, brush_stroke, variable_stroke, radial_array, repeat_along_path, volume_gradient, procedural_variation]
recommended_commands: [color ramp, preview, critique]
related_skills: [game-assets, anime-manga, vector-animation, color-lighting-materials]
disciplines: [illustration, motion_design]
capabilities: [vfx, efectos, fuego, humo]
request_types: [vector_illustration, motion_graphics]
activation_conditions: [vfx, efectos, fuego]
---

# Efectos visuales

## 1. Principios visuales fundamentales
- **Jerarquia de energia (nucleo -> cuerpo -> halo -> particulas):** todo efecto luminoso (fuego, magia, plasma, laser) tiene un nucleo de altisima luminosidad, un cuerpo saturado y un halo exterior mas tenue y difuso (`FilterDef` `blur`).
- **Direccion y ritmo de movimiento:** chispas, llamas y arcos electricos siguen curvas dinamicas de aceleracion (trazos largos en el centro, fragmentos pequenos dispersos al final).
- **Contraste de bordes:** combina nucleos nitidos y afilados con halos suaves o volutas de humo redondeadas.
- **Justificacion visual:** un efecto debe interactuar con la escena proyectando `rim_light` sobre los objetos cercanos.

## 2. Descomposicion constructiva
- Separa en capas de composicion: `fx_glow_back` (halo difuso), `fx_body` (masa principal), `fx_core` (nucleo brillante), `fx_particles` (chispas/escombros).

## 3. Operaciones de VectorAI-Tools
- Formas dinamicas: `organic_shape` (`blob`, `wave`, `branch` para rayos), `brush_stroke` (`taper_end`), `variable_stroke` (`pointed`).
- Dispersion controlada: `radial_array`, `repeat_along_path`, `procedural_variation`.
- Luminosidad: `RadialGradientDef`, `FilterDef` (`blur`), `rim_light` en objetos iluminados por el efecto.

## 4. Construccion progresiva
1. Define origen, trayectoria y paleta emisiva (nucleo casi blanco en OKLCH -> tono vivo -> borde oscuro/translucido).
2. Bloquea la silueta principal del efecto con curvas afiladas u organicas.
3. Anade nucleo interno, halo suave y chispas secundarias con `procedural_variation`.
4. Prueba sobre fondo oscuro y claro con `preview --eval` para verificar lectura del brillo.

## 5. Errores frecuentes de agentes IA
- Usar formas simetricas y rigidas para fuego o humo que parecen plasticos.
- Saturar el fondo con halos borrosos que pierden la silueta del impacto.
- Particulas distribuidas de forma uniforme en vez de concentradas en el foco de accion.

## 6. Deteccion y correccion
- Revisa el contraste del efecto en los paneles **DARK** y **LIGHT** de `preview --eval`.
- Manten cada capa del efecto en un grupo `fx` para poder atenuar opacidad o recolorear sin tocar el sujeto.

## 7. Criterios de calidad por estilo
- **Estilizado / anime / videojuegos:** siluetas afiladas y ritmicas, nucleo claro y lectura explosiva instantanea.
- **Atmosferico / editorial:** transparencias controladas, gradientes radiales suaves y particulas sutiles.
