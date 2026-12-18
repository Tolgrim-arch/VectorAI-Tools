# Specialized Artistic Skills

This directory hosts modular, on-demand artistic skills for AI agents using `VectorAI-Tools`.

## Design Conventions
- **Style-agnostic core:** Skills teach domain craft (e.g., typography hierarchy, icon grid balance, technical diagrams, organic Bézier flow, color harmony) without locking `VectorAI-Tools` into a single artistic style.
- **No prefabricated templates:** Skills guide how to construct, inspect, and refine geometry with `vectorai` operations—not how to stamp fixed clipart.
- **Low token footprint:** Each skill lives in its own subdirectory (`skills/<skill-name>/SKILL.md`) so agents load only what the current task requires.
