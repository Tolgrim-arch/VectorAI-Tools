---
name: hair-clothing
title: Cabello y vestimenta
category: figure
summary: Volumen del cabello por mechones, gravedad en telas, puntos de tension, pliegues y materiales textiles.
tags: [cabello, pelo, ropa, vestimenta, telas, pliegues, diseno]
recommended_ops: [spline, bezier, brush_stroke, material_finish, ambient_occlusion, cel_shade, clip_path]
recommended_commands: [project apply, query, preview]
related_skills: [human-anatomy, faces-expressions, character-design, color-lighting-materials]
disciplines: [illustration, motion_design]
capabilities: [cabello, pelo, ropa, vestimenta]
request_types: [vector_illustration, motion_graphics]
activation_conditions: [cabello, pelo, ropa]
---

# Cabello y vestimenta

## 1. Principios visuales fundamentales
- **El cabello es volumen, no hilos sueltos:** nace con raiz/remolino, envuelve el craneo con espesor propio y cae en mechones grandes, medianos y acentos sueltos.
- **La ropa sigue al cuerpo y a la gravedad:** toda tela se apoya en puntos de tension (hombros, codos, cintura, rodillas) y cuelga o forma pliegues entre ellos.
- **Tipos de pliegues:** tubo (caida libre), zig-zag (compresion en codos/tobillos), espiral (mangas/pantalones) y panal (tela suspendida entre dos puntos).
- **Grosor y solapamiento:** cuellos, punos y dobladillos rodean el cilindro del cuerpo con elipses en perspectiva, nunca con lineas rectas planas.

## 2. Descomposicion constructiva
- **Cabello:** separa en `cabello_trasero` (detras del rostro/cuello), `masa_principal` (envuelve el craneo) y `flequillo_mechones` (delante del rostro).
- **Vestimenta:** construye por capas de uso real (prenda interior -> camisa/tunica -> chaqueta/armadura -> cinturon/accesorios) con Z-order coherente.

## 3. Operaciones de VectorAI-Tools
- Contornos fluidos: `spline`, `bezier`, `brush_stroke` (`taper_end`/`taper_both`) para mechones afilados y lineas de pliegue.
- Acabado y volumen: `material_finish` (`hair`, `cloth`), `cel_shade`, `ambient_occlusion` en cuellos y bajo flequillo, `specular_highlight` (`streak` para halo capilar).

## 4. Construccion progresiva
1. Bloquea la silueta general del peinado y las prendas sobre el cuerpo ya validado.
2. Subdivide en mechones principales y grandes planos de pliegues desde puntos de tension.
3. Agrega sombras de oclusion donde el cabello toca la frente y la ropa toca la piel.
4. Refina brillos direccionales y acentos finos con `project apply --scope cabello` o `--scope ropa`.

## 5. Errores frecuentes de agentes IA
- Cabello pegado al craneo sin volumen superior o dibujado como decenas de lineas paralelas sin masa.
- Pliegues aleatorios que no nacen de ningun punto de tension ni respetan la gravedad.
- Mangas y cuellos cortados con lineas rectas que aplanan el volumen cilindrico.

## 6. Deteccion y correccion
- Verifica en `preview --eval` (escala de grises) que el cabello no compita en valor con los ojos o el rostro.
- Usa `path_edit` (`enforce_tangency`) para suavizar curvas de mechones y pliegues.
- Revisa `inspect --json` para asegurar que el cabello trasero quede en Z-order detras del rostro.

## 7. Criterios de calidad por estilo
- **Anime / manga:** grandes bloques de mechones afilados, halo de brillo limpio y pliegues sinteticos en V/Y.
- **Realista / semirrealista:** transiciones de volumen con `volume_gradient`, pliegues organicos y textura sutil de tejido.
- **Cartoon / minimalista:** silueta iconica de peinado y vestimenta con minimo numero de pliegues clave.
