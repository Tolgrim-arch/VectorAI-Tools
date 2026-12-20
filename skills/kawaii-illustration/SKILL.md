---
name: kawaii-illustration
title: Kawaii Illustration
category: motion-styles
summary: Ilustracion kawaii adorable con proporciones suaves, ojos brillantes expresivos, paletas pastel y formas redondeadas.
tags: [kawaii, cute, pastel, chibi, mascot, cozy]
recommended_ops: [circle, ellipse, fillet, specular_highlight, radial_gradient]
recommended_commands: [preview --eval, color palette]
related_skills: [cozy-game, minimalist-mascot, cartoon-chibi]
disciplines: [illustration, motion_design]
capabilities: [kawaii, cute, pastel, chibi]
request_types: [vector_illustration, motion_graphics, game_assets]
activation_conditions: [kawaii, cute, pastel]
---

# Kawaii Illustration

## 1. Principios visuales fundamentales
- **Proporciones tiernas:** formas rechonchas, cabeza grande, rasgos faciales bajos y centrados (ojos separados, boca pequena entre los ojos).
- **Brillos y rubor sutil:** ojos con `specular_highlight` limpio y mejillas ovaladas suaves con baja opacidad.
- **Paletas dulces y limpias:** tonos pastel armonicos con contornos suaves de color oscuro calido (marron/ciruela) o estilo *lineless*.

## 2. Descomposicion constructiva
- Base redondeada (`ellipse` / `rect` con `rx` alto) + rostro agrupado en la mitad inferior + detalles simples.

## 3. Operaciones de VectorAI-Tools
- Formas: `ellipse`, `circle`, `fillet`, `spline`.
- Acabado: `specular_highlight`, `contact_shadow`, `color palette`.

## 4. Construccion progresiva
1. Bloquea la forma principal mullida y simetrica.
2. Coloca ojos, boca pequena y rubor en proporcion armonica.
3. Aplica paleta pastel con contraste suficiente para lectura movil.
4. Verifica limpieza visual con `preview --bg light` y `--bg dark`.

## 5. Errores frecuentes de agentes IA
- Colocar ojos y boca demasiado altos (pierde el efecto kawaii).
- Usar contornos negros puros demasiado duros sobre colores pastel.

## 6. Deteccion y correccion
- Inspecciona la proporcion facial con `preview --region` en el rostro.

## 7. Criterios de calidad por estilo
- Ternura autentica, formas limpias, colores armoniosos y cero saturacion.
