---
name: artistic-simplification
title: Simplificacion Artistica y Lenguaje de Formas
category: fundamentals
summary: Metodologia profesional para abstraer siluetas, construir por masas visuales, exagerar proporciones y distinguir minimalismo experto de pobreza grafica.
tags: [simplificacion, silueta, masas, lenguaje-de-formas, caricaturizacion, espacio-negativo, jerarquia]
recommended_ops: [unify_masses, abstract_silhouette, shape_language, exaggerate_proportions, prune_details, boolean, fillet]
recommended_commands: [preview --view silhouette, preview --eval, critique]
related_skills: [vector-fundamentals, geometric-cartoon, minimalist-mascot, flat-editorial]
disciplines: [illustration, graphic_design]
capabilities: [simplificacion, silueta, masas, lenguaje-de-formas]
request_types: [vector_illustration, general_artwork]
activation_conditions: [simplificacion, silueta, masas]
---

# Simplificacion Artistica y Lenguaje de Formas

## 1. Principios visuales fundamentales
- **Complejidad adaptada al proposito:** no existe un limite universal de nodos ni formas. Un icono de 24px exige sintesis extrema; una ilustracion editorial o personaje detallado admite mas planos si cada uno cumple una funcion narrativa.
- **Simple profesional vs. pobre amateur:**
  - *Simple profesional:* silueta inconfundible, proporciones con intencion, lenguaje de formas coherente, espacio negativo activo y jerarquia 70/20/10 (primaria/secundaria/terciaria).
  - *Pobre por falta de habilidad:* ensamblaje rigido de circulos y rectangulos desconectados, simetria mecanica sin gesto, rasgos genericos y cero intencion estilistica.
- **Lenguaje de formas:** elige una familia dominante (**redonda** = amable/cozy, **cuadrada** = estable/firme, **triangular** = dinamica/aguda, **organica** = viva/expresiva) y mantenla coherente.
- **Atributos distintivos:** representa objetos y anatomia por los 2-3 rasgos que los hacen inconfundibles (ej. silueta de pico/cresta en un ave, asa y vapor en una taza, cintura y gesto en un personaje).

## 2. Descomposicion constructiva
- **Jerarquia de masas:**
  1. **Primarias (60-70%):** 1-3 masas unificadas que definen la silueta global (`unify_masses`).
  2. **Secundarias (20-30%):** planos de soporte que articulan volumen, direccion o vestimenta.
  3. **Terciarias (5-15%):** acentos expresivos (ojos, brillo, patron sutil, cierre) que aportan personalidad.
- **Espacio negativo:** usa recortes (`boolean` `difference`) y pausas vacias para sugerir forma sin dibujar cada borde.

## 3. Operaciones de VectorAI-Tools
- Unificacion y abstraccion: `unify_masses`, `abstract_silhouette`, `shape_language` (`round|square|triangular|organic`).
- Exageracion y limpieza: `exaggerate_proportions` (caricaturizacion por pivote), `prune_details` (elimina micro-detalles irrelevantes por proporcion visual), `fillet`, `boolean`.

## 4. Construccion progresiva
1. Bloquea las masas primarias y unificalas con `unify_masses` para evitar el aspecto de piezas pegadas.
2. Verifica la silueta pura (`preview --view silhouette`) y la lectura a 32px/64px (`preview --eval`).
3. Aplica `shape_language` y `exaggerate_proportions` para inyectar personalidad y asimetria controlada.
4. Anade formas secundarias y solo los acentos terciarios necesarios; poda ruido visual con `prune_details`.

## 5. Errores frecuentes de agentes IA
- Construir personajes como un muneco de nieve de circulos y rectangulos sin unificar ni curvar transiciones.
- Reproducir detalles anatomicos microscopicos que se convierten en ruido a tamano real.
- Confundir simplificacion con vaciar la escena de expresividad o contraste.

## 6. Deteccion y correccion
- Ejecuta `analyze_shape_hierarchy` (o `critique --json`) para detectar riesgo de *primitive assembly* y desequilibrio de detalles terciarios.
- Usa `preview --view silhouette`: si la silueta no comunica el sujeto sin color ni lineas internas, vuelve a las masas primarias.

## 7. Criterios de calidad por estilo
- **Minimalista / Icono / Mascota:** reconocimiento instantaneo en silueta, lenguaje de formas unificado y cero micro-ruido.
- **Editorial / Personaje estilizado:** proporciones expresivas, asimetria controlada, espacio negativo intencional y acabado limpio.
