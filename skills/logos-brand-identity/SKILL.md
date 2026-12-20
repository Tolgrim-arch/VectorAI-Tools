---
name: logos-brand-identity
title: Logotipos e identidad visual
category: design
summary: Sintesis conceptual, distintividad, escalabilidad, espacio negativo, equilibrio optico y version monocromatica.
tags: [logo, logotipo, marca, identidad, branding, isotipo, minimalismo]
recommended_ops: [boolean, fillet, chamfer, compound_path, symmetry, align, fit_to_viewbox, offset]
recommended_commands: [color palette, critique, preview, optimize]
related_skills: [professional-iconography, typography-lettering, geometric-abstract]
disciplines: [graphic_design, branding, iconography]
capabilities: [logo, logotipo, marca, identidad]
request_types: [logo_design, iconography, ui_components, typography, advertising]
activation_conditions: [logo, logotipo, marca]
---

# Logotipos e identidad visual

## 1. Principios visuales fundamentales
- **Distintividad y simplicidad:** un logotipo debe ser memorable, unico y reproducible en un solo color (prueba de silueta negra) antes de agregar gradientes o efectos.
- **Escalabilidad extrema:** debe funcionar igual de bien en un favicon de 16px que en un cartel gigante.
- **Uso inteligente del espacio negativo:** los huecos y recortes booleanos crean marcas iconicas sin anadir ruido.
- **Equilibrio optico marca-tipografia:** cuando se combina isotipo + nombre, establece proporciones claras, alineacion optica y zona de respeto.

## 2. Descomposicion constructiva
- Parte de una idea conceptual (1-2 atributos clave de la marca) traducida a una construccion geometrica u organica limpia.
- Mantiene el isotipo y el logotipo textual en grupos separados (`isotipo`, `wordmark`) con restricciones o alineacion relativa.

## 3. Operaciones de VectorAI-Tools
- Forma de marca: `boolean` (`union`/`difference`/`xor`), `compound_path`, `fillet`, `chamfer`, `symmetry`, `radial_array`, `offset`.
- Color de marca: `vectorai color palette`, `vectorai color contrast`.
- Verificacion: `preview --eval` (revisa **SILHOUETTE**, **LIGHT**, **DARK** y **32px**) y `optimize`.

## 4. Construccion progresiva
1. Define concepto y construye la forma principal en monocromo puro.
2. Evalua silueta y legibilidad a 32px en `preview --eval`; elimina cualquier detalle fragil.
3. Ajusta proporciones, radios de esquina y balance optico (`critique --json`).
4. Aplica paleta de marca verificando contraste WCAG en fondo claro y oscuro, y exporta SVG optimizado.

## 5. Errores frecuentes de agentes IA
- Acumular multiples cliches genericos o demasiado detalle ilustrativo en lugar de sintetizar una marca.
- Depender de sombras o gradientes debiles para que la forma se entienda (falla en monocromo).
- Espaciado irregular o tangencias incomodas entre el simbolo y el texto.

## 6. Deteccion y correccion
- Prueba siempre el panel **SILHOUETTE** de `preview --eval`: si la marca deja de leerse en negro plano, simplifica la geometria.
- Ejecuta `vectorai color contrast` para validar contraste sobre fondos claros y oscuros.

## 7. Criterios de calidad por estilo
- **Geometrico / tech:** precision matematica, radios coherentes y simetria o ritmo intencional.
- **Organico / artesanal:** curvas fluidas con `spline` y `path_edit` (`enforce_tangency`) sin nodos redundantes.
- **Emblema / sello:** jerarquia clara, margenes equilibrados y legibilidad garantizada en tamano medio y pequeno.
