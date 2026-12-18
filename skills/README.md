# Specialized Artistic Skills Ecosystem

`VectorAI-Tools` ships with **27 modular, style-agnostic artistic skills** under `skills/<name>/SKILL.md`.

## Selective Low-Token Loading for AI Agents

Never load all skills into context at once. Discover and load only what the current request needs:

```bash
# 1. List lightweight metadata index only
vectorai skills list --json

# 2. Recommend the top 3-4 skills for a natural-language prompt
vectorai skills recommend "personaje anime con espada metalica y manos detalladas" --limit 4 --json

# 3. Load a single skill, or only a specific section (1..7 or keyword)
vectorai skills show hands-feet --json
vectorai skills show hands-feet --section 5 --json
```

## Structure of Every Skill
Each `SKILL.md` provides structured YAML frontmatter (`name`, `title`, `category`, `summary`, `tags`, `recommended_ops`, `recommended_commands`, `related_skills`) and 7 concise, generalizable sections:
1. Principios visuales fundamentales
2. Descomposicion constructiva
3. Operaciones de VectorAI-Tools
4. Construccion progresiva
5. Errores frecuentes de agentes IA
6. Deteccion y correccion
7. Criterios de calidad por estilo
