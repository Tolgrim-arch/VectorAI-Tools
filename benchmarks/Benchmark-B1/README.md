# Benchmark-B1

Benchmark record for the autonomous generation of a 20-second vertical (`9:16`) commercial spot for a fictional artisanal Japanese dessert brand (**KUMO & MAME / 雲と豆**) using **VectorAI-Tools** + **HyperFrames**.

<p align="center">
  <a href="kumo-mame-spot-20s.gif">
    <img src="kumo-mame-spot-20s.gif" alt="Benchmark-B1 — 20s Vertical Spot KUMO & MAME" width="320" />
  </a>
</p>

## Execution Configuration & Resource Usage

- **Model / Agent**: Gemini Hydrogen (Google Antigravity)
- **Effort level**: `medium`
- **Generation time**: `12 minutes`
- **Quota consumption**: `6%` of the 5-hour Google Antigravity usage window
- **Date**: `2026-12-20`

## Overall Evaluation

| Metric | Score |
| :--- | :--- |
| **Original spot** | `2.6 / 10` |
| **Test A (Benchmark-A1)** | `4.3 / 10` |
| **Test B (Benchmark-B1)** | `4.6 / 10` |

## Detailed Evaluation Breakdown

| Criterion | Score |
| :--- | :--- |
| **Creative autonomy** | `9 / 10` |
| **Color identity** | `7.5 / 10` |
| **Illustration quality** | `5.5 / 10` |
| **Mascot design** | `4.5 / 10` |
| **Art direction** | `5.5 / 10` |
| **Graphic composition** | `2.5 / 10` |
| **Typography** | `5.5 / 10` |
| **Brand identity** | `6 / 10` |
| **Advertising narrative** | `4.5 / 10` |
| **Visual variety** | `3 / 10` |
| **Originality** | `4 / 10` |
| **Advertising impact** | `3 / 10` |

> **EXPERT OPINION:** Subjective and indicative artistic evaluations, not automated engine measurements. The overall score excludes operational autonomy.

Test B achieves a more interesting art direction than Test A, yet its graphic composition is even weaker. It reads like an animated digital dessert catalog rather than a visually irresistible culinary ad campaign. If an advertising agency delivered this result as a finished product, a substantial redesign would be requested.

## 1. What Went Well

### 1.1 Ability to Switch Art Direction

This is a positive signal for **VectorAI-Tools**: the agent did not reuse the tech aesthetic from the previous spot. Instead, it built a visual identity coherent with the Japanese culinary domain:

| Role | Swatch | Hex |
| :--- | :--- | :--- |
| **Washi Paper** | Warm cream | `#FAF5EC` |
| **Ink** | Deep matcha-charcoal | `#1B3022` |
| **Matcha** | Uji green | `#5C8D4E` |
| **Sakura** | Soft cherry blossom pink | `#F2A7B5` |
| **Yuzu** | Citrus / kinako gold | `#E6B86A` |
| **Hanko** | Traditional seal crimson | `#C83E37` |

The color palette is arguably the strongest artistic decision of the entire production. The agent also autonomously invented a brand name (**KUMO & MAME / 雲と豆**), tagline, hanko seal, product names, mascot (**Kumo-chan**), and an appropriate font pairing (`Playfair Display`, `Noto Sans JP`, `Outfit`) without requiring any human creative input.

### 1.2 Increased Illustration Complexity

In Test A, the agent primarily built a mascot and an emblem. Here, it produced multi-layered desserts featuring distinct ingredients, shading gradients, shadows, specular highlights, and props (e.g., bamboo *chasen* whisk, ceramic plate, cedar tray).

The exploded cross-section of the *Ichigo Sakura Daifuku* demonstrates that it can represent an object using separated, semantic visual components — a promising signal for future infographics, technical explainers, and educational assets. However, these illustrations still fall short of high-craft commercial reference art.

## 2. Most Critical Defect: Graphic Composition

The scale issue detected in Test A recurs here and is more severe. Across virtually every shot, content is clustered in the upper-middle portion of the frame, leaving vast expanses of background with no visual purpose.

- **Current approach**: Small hero product, excessive unintentional negative space, catalog-card pacing.
- **Alternative advertising approach**: Dominant hero product framing, stronger foreground/background depth hierarchy, bolder scale contrast, and higher visual impact.

While negative space is a legitimate artistic tool, in this run there is no compositional intent justifying such imbalance. Having observed the same pattern across two independent benchmark tests points to a systemic cause worth investigating.

### Suspected Technical Causes

- Overly conservative interpretation of vertical `9:16` safe zones (`left: 120px; top: 288px; width: 660px; height: 960px` leaves a large lower/right margin completely empty).
- Excessively conservative layout guidance in the HyperFrames skills/references.
- Confusion between viewport coordinates (`1080×1920`) and sub-composition container dimensions.
- Lack of visual-scale and hero-coverage evaluation metrics.
- Auditors verifying clips, overflows, and collisions without flagging weak or under-filled compositions.

## Included Artifacts

- [`kumo-mame-spot-20s.gif`](kumo-mame-spot-20s.gif) — Animated vertical spot preview (`20.0 s`, `480×854`, `12 fps`, `2.0 MB`)
- [`index.html`](index.html) & [`compositions/`](compositions/) — Root composition and 5 modular HyperFrames scenes
- [`assets/`](assets/) — Preproduction metadata (`preproduction.json`), 6 validated VectorAI-Tools SVGs, and review contact sheet (`review-beats.jpg`)
- [`scripts/`](scripts/) — Procedural asset generator (`build_vector_assets.py`) and HyperFrames assembler (`build_hyperframes_project.py`)
- [`REVIEW.md`](REVIEW.md) — Technical validation and review notes
- [`benchmark_report.json`](benchmark_report.json) — Structured benchmark evaluation report
- [`meta.json`](meta.json) — Composition metadata
