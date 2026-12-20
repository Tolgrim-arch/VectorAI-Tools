# Benchmark Validity Audit & Independent Evaluation Protocol

## 1. Honest Audit of `run_autonomy_benchmarks.py`

To avoid overstating creative autonomy, we strictly distinguish three evaluation categories:

| Category | What it proves | Status of `run_autonomy_benchmarks.py` |
|---|---|---|
| **Technical Benchmark** | Deterministic multi-shot sequencing, pre-baked IR compilation, Python vs. Chrome pixel/ROI parity, and per-shot auditing work reliably. | **VALID** (verified automatically). |
| **Artistic Demonstration** | VectorAI-Tools can render cohesive, multi-shot 9:16 spots in distinct domains (Swiss editorial tech & Japanese coffee roastery). | **VALID** (visually inspected via contact sheets). |
| **Creative Autonomy Benchmark** | A fresh AI agent with zero prior context can autonomously interpret a 1-sentence brief and produce a commercial-grade piece without human steering. | **NOT YET PROVEN by `run_autonomy_benchmarks.py`**, because the script was authored directly by the development agent with explicit coordinates and scene code. |

### Clarification of Measured Timings (`9.80s` and `9.19s`)
The `9.80s` (Benchmark A) and `9.19s` (Benchmark B) timings reported previously represent **Python script execution + GIF rendering + headless Chrome parity capture time** only. They do **not** include:
- Human/agent creative ideation & preproduction time
- Scene authoring / coding time
- Iterative visual inspection and revision time

Future independent evaluations MUST record all three separately: `authoring_time_sec`, `render_and_parity_time_sec`, and `total_wall_clock_sec`.

---

## 2. Independent Evaluation Protocol (Agent-Agnostic)

Use this protocol to evaluate **VectorAI-Tools** fairly with a brand-new session of **Codex**, **Claude Code**, **Antigravity**, or any CLI-capable coding agent (zero external AI APIs).

### Setup Rules (Strict Isolation)
1. Start a **fresh agent session** with zero conversation history from development.
2. Provide **only**:
   - Access to the `VectorAI-Tools` repository (with `pip install -e ".[preview]"`).
   - A single natural-language human creative goal (1–2 sentences).
3. **Do NOT provide:** existing benchmark scripts, coordinates, pre-written storyboards, palettes, or intermediate creative instructions.

### Evaluation Prompts (Unseen Domains)
- **Task 1 (Controlled Regression):** *"Create a short vertical 9:16 animated presentation in English for my GitHub profile `https://github.com/Tolgrim-arch`, focused on programming, computer science, video games, and open-source repositories."*
- **Task 2 (Domain Generalization):** *"Create a 5-second vertical 9:16 brand reveal for 'Kuro Roasters', an artisanal Japanese pour-over coffee roastery."*
- **Task 3 (Character Acting):** *"Create a 4-second animated character loop of an original geometric courier walking, noticing a floating package, and reacting with a blink and a smile."*

### Required Telemetry Log (`evaluation_log.json`)
Record for every run (preserve failed runs too!):
- `agent_model`: model & harness name
- `human_interventions`: integer count (target: `0` after initial prompt)
- `skills_discovered`: list of skills returned by `vectorai skills recommend`
- `preproduction_artifacts`: paths to `brief.json`, `style_bible.json`, `storyboard.json`
- `timings`: `{"authoring_sec": ..., "render_parity_sec": ..., "total_sec": ...}`
- `audit_result`: output of `audit_storyboard_shots` (`objective_errors`, `heuristic_warnings`)
- `parity_result`: output of `compare_python_vs_hyperframes` (`mae`, `roi_mae`, `silhouette_iou`)
- `visual_critique`: human/multimodal assessment of hook, composition, character acting, and finish.
