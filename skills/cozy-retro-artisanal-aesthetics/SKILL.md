---
name: cozy-retro-artisanal-aesthetics
title: Cozy, Retro Digital & Artisanal Vector Aesthetics
category: motion_editorial
tags: [cozy, retro-digital, pixel-art, artisanal, line-boil, risograph, gouache, halftone]
recommended_ops: [organic_blob, handcrafted_contour, painterly_stroke, apply_identity_profile, remap_palette]
recommended_commands: [vectorai create, vectorai render, vectorai export]
summary: Guide intentional aesthetic direction across cozy illustration, retro digital pixel-art FX, and artisanal handcrafted finishes without over-processing.
disciplines: [motion_design, creative_direction, marketing]
capabilities: [cozy, retro-digital, pixel-art, artisanal]
request_types: [commercial_spot, explainer_video, audiovisual_content, motion_graphics, game_assets]
activation_conditions: [cozy, retro-digital, pixel-art]
---

## 1. Principios visuales fundamentales
- **Cozy:** Formas suaves y redondeadas, paletas cálidas de croma moderado en OKLCH, asimetría orgánica y sensación táctil acogedora.
- **Retro digital:** Siluetas limpias llevadas a resolución virtual con *nearest-neighbor*, paletas limitadas, dithering Bayer 2×2/4×4 ordenado y outlines negros o inteligentes dependientes de luminosidad.
- **Artesanal:** Irregularidad de baja frecuencia (`hand_drawn_wobble`), `line_boil` sutil a 6–12 Hz, grano de papel, risografía, gouache, *ink bleed*, semitonos y sombras de recorte de papel.
- **Moderación estética:** Aplica acabados solo a los elementos que lo necesiten (personajes, objetos, ilustraciones); deja subtítulos, UI y fondos limpios cuando favorezca la legibilidad.

## 2. Descomposicion constructiva
- **Base vectorial limpia:** Construye primero la geometría y paleta en SVG puro (nunca destruyas el SVG fuente).
- **Capa de acabado opcional:** Selecciona el tratamiento no destructivo (`vectorai/fx/` pixel art o artesanal) y fija intensidad + `seed` + `boil_fps` por elemento.

## 3. Operaciones de VectorAI-Tools
- `organic_blob`, `handcrafted_contour`, `painterly_stroke`: construcción orgánica y pintada a mano.
- `apply_identity_profile` y `remap_palette`: coherencia cromática en OKLab.
- Paquete opcional `vectorai.fx` (`PixelArtConfig`, `ArtisanalFXConfig`): acabados retro digitales y artesanales deterministas.

## 4. Construccion progresiva
1. Elige la dirección estética acorde al mensaje (cozy, retro digital o artesanal; no mezcles sin intención).
2. Construye la escena vectorial con siluetas sólidas y paleta limitada.
3. Aplica efectos no destructivos selectivamente con semillas reproducibles.
4. Verifica en renderizado real que no haya parpadeos excesivos, halos ni ruido visual.

## 5. Errores frecuentes de agentes IA
- Aplicar ruido excesivo, `line_boil` demasiado rápido o demasiados efectos simultáneos que destruyen la legibilidad.
- Usar efectos sobre textos, subtítulos o interfaces que deben permanecer nítidos.
- Depender de aleatoriedad sin semilla que rompe el determinismo entre fotogramas.

## 6. Deteccion y correccion
- Compara el render con y sin efecto para confirmar que el acabado suma personalidad sin restar claridad.
- Verifica paridad exacta entre búsqueda temporal directa (`seekTo(t)`) y reproducción secuencial.

## 7. Criterios de calidad por estilo
- Estética coherente, táctil y contenida; SVG originales intactos; acabados deterministas y al servicio de la comunicación.
