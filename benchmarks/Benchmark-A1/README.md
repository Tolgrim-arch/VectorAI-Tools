# Benchmark-A1

Registro de prueba de benchmark de generación autónoma de un spot publicitario vertical de 30 segundos (`1080×1920`, `30 fps`) usando **VectorAI-Tools** + **HyperFrames**.

## Configuración y Consumo de Ejecución

- **Modelo / Agente**: Gemini Hydrogen (Google Antigravity)
- **Nivel de esfuerzo**: `medium`
- **Tiempo de trabajo**: `10 minutos`
- **Consumo de cuota**: `6%` del usage de 5 horas
- **Fecha**: `2026-12-20`

## Evaluación General

| Métrica | Puntaje |
| :--- | :--- |
| **Spot original** | `2.6 / 10` |
| **Prueba A (Benchmark-A1)** | `4.3 / 10` |

## Desglose de Evaluación

| Criterio | Puntaje |
| :--- | :--- |
| **Autonomía creativa** | `9 / 10` |
| **Diseño de mascota** | `5.5 / 10` |
| **Dirección artística** | `4 / 10` |
| **Composición gráfica** | `3.5 / 10` |
| **Tipografía** | `5 / 10` |
| **Identidad de marca** | `4.5 / 10` |
| **Narrativa publicitaria** | `5 / 10` |
| **Variedad visual** | `3 / 10` |
| **Originalidad** | `3.5 / 10` |
| **Impacto publicitario** | `3.5 / 10` |

> **OPINIÓN EXPERTA:** Evaluación artística subjetiva. La nota global no incluye la autonomía técnica y no representa una medición estadística.

## Artefactos incluidos

- [`vectorai-promo-30s.mp4`](vectorai-promo-30s.mp4) — Spot vertical renderizado (30.0 s, 1080×1920, 30 fps)
- [`index.html`](index.html) & [`compositions/`](compositions/) — Composición raíz y 6 escenas modulares en HyperFrames
- [`assets/`](assets/) — Recetas JSON, SVGs validados (`bez_mascot.svg`, `showcase_emblem.svg`) y previews PNG de VectorAI-Tools
- [`scripts/`](scripts/) — Scripts de generación de activos y escenas
- [`REVIEW.md`](REVIEW.md) — Notas técnicas de revisión y validación
- [`benchmark_report.json`](benchmark_report.json) — Reporte estructurado en JSON
