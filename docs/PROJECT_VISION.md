# Project Vision — VectorAI-Tools

## Mission

`VectorAI-Tools` is a deterministic, offline-capable Python CLI and vector scene engine designed specifically to be operated by **autonomous AI coding agents** to produce **professional-grade vector art and motion graphics**.

A human user should be able to provide a brief creative instruction and receive a complete, publication-ready artistic production—without manually acting as creative director, illustrator, graphic designer, animator, or programmer.

## Scope of Production

`VectorAI-Tools` must enable autonomous agents to create:

- Illustrations and editorial artwork
- Expressive characters and mascots
- Environments, backgrounds, and architectural/natural scenes
- Video game assets and sprites
- Brand identities, logos, and visual systems
- Advertising and marketing creatives
- Motion graphics and multi-shot animated productions

## Independence & Integrations

- **Universal Vector Engine First:** `VectorAI-Tools` must retain its independence as a universal vector production tool capable of delivering clean, portable SVG, PNG, GIF, and MP4 outputs on its own.
- **HyperFrames Integration:** HyperFrames is a powerful audiovisual compilation and rendering integration, not a replacement for the core engine. VectorAI-Tools must never become coupled to HyperFrames to the detriment of static or standalone vector workflows.

## Non-Negotiable Engineering Constraints

- **Zero External AI APIs:** No mandatory external AI APIs, paid cloud services, or unnecessary remote dependencies.
- **Offline & Deterministic:** Core engine remains Python stdlib-only (`dependencies = []`), deterministic, non-interactive, and cross-platform.
- **No Human-Editor Scope Creep:** Do not build chatbots, web UIs, servers, or interactive human vector editors.
- **Engine-First Fixes:** When a capability is missing or ergonomic friction blocks autonomous agents, fix the engine and its tests (`ruff check` + `pytest`) rather than relying on one-off production scripts.
