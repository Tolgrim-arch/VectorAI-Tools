"""Progressive 18-category unseen benchmark suite for rigorous A (raw SVG) vs B (VectorAI-Tools) evaluation."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any

# Independent visual/human rubric criteria (1..5 scale, NEVER auto-filled by math).
VISUAL_RUBRIC_CRITERIA: tuple[dict[str, Any], ...] = (
    {"key": "prompt_fidelity", "label": "Fidelidad a la petición humana", "scale": "1..5", "requires_human_or_vlm": True},
    {"key": "silhouette_quality", "label": "Calidad de silueta", "scale": "1..5", "requires_human_or_vlm": True},
    {"key": "recognizability", "label": "Reconocibilidad", "scale": "1..5", "requires_human_or_vlm": True},
    {"key": "anatomical_accuracy", "label": "Precisión anatómica (o null si no aplica)", "scale": "1..5|null", "requires_human_or_vlm": True},
    {"key": "geometric_accuracy", "label": "Precisión geométrica visual", "scale": "1..5", "requires_human_or_vlm": True},
    {"key": "composition", "label": "Composición", "scale": "1..5", "requires_human_or_vlm": True},
    {"key": "color_quality", "label": "Color", "scale": "1..5", "requires_human_or_vlm": True},
    {"key": "lighting_quality", "label": "Iluminación", "scale": "1..5", "requires_human_or_vlm": True},
    {"key": "stylistic_coherence", "label": "Coherencia estilística", "scale": "1..5", "requires_human_or_vlm": True},
    {"key": "originality", "label": "Originalidad", "scale": "1..5", "requires_human_or_vlm": True},
    {"key": "finish_level", "label": "Nivel de acabado", "scale": "1..5", "requires_human_or_vlm": True},
)


@dataclass(frozen=True)
class BenchmarkBudget:
    max_seconds: int
    max_tokens: int
    max_iterations: int

    def to_dict(self) -> dict[str, int]:
        return asdict(self)


@dataclass(frozen=True)
class BenchmarkTask:
    id: str
    category: str
    tier: int  # 1 (foundational) .. 5 (expert/multi-system)
    title: str
    prompt: str
    canvas: tuple[int, int]
    budget: BenchmarkBudget
    organic_anatomy: bool = False
    animated: bool = False
    unseen: bool = True

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "category": self.category,
            "tier": self.tier,
            "title": self.title,
            "prompt": self.prompt,
            "canvas": list(self.canvas),
            "budget": self.budget.to_dict(),
            "organic_anatomy": self.organic_anatomy,
            "animated": self.animated,
            "unseen": self.unseen,
        }


BENCHMARK_TASKS: tuple[BenchmarkTask, ...] = (
    # Tier 1: Foundational precision & iconography
    BenchmarkTask(
        id="t01_simple_icon",
        category="simple_icons",
        tier=1,
        title="Icono de brújula alpina",
        prompt="Diseña un icono vectorial minimalista de una brújula alpina con bisel limpio y aguja bimetálica legible a 24px y 256px, sin texto.",
        canvas=(256, 256),
        budget=BenchmarkBudget(max_seconds=90, max_tokens=6000, max_iterations=3),
    ),
    BenchmarkTask(
        id="t02_gestural_symbol",
        category="gestural_symbols",
        tier=1,
        title="Símbolo gestual de patinador",
        prompt="Crea un símbolo gestual dinámico de un patinador inclinado en curva cerrada usando trazos fluidos de grosor variable y silueta inmediatamente reconocible.",
        canvas=(256, 256),
        budget=BenchmarkBudget(max_seconds=120, max_tokens=8000, max_iterations=3),
        organic_anatomy=True,
    ),
    BenchmarkTask(
        id="t03_original_logo",
        category="original_logos",
        tier=1,
        title="Logotipo editorial astronómica Nadir",
        prompt="Diseña un isotipo geométrico original para una editorial astronómica llamada 'Nadir', combinando un meridiano, un eclipse parcial y espacio negativo equilibrado.",
        canvas=(320, 320),
        budget=BenchmarkBudget(max_seconds=120, max_tokens=8000, max_iterations=3),
    ),
    # Tier 2: UI, objects, materials, vegetation
    BenchmarkTask(
        id="t04_ui_interface",
        category="ui_interfaces",
        tier=2,
        title="Componente de reproductor modular",
        prompt="Crea una tarjeta vectorial de interfaz para un reproductor de audio modular con dial rotatorio, barras de ecualizador, indicador de progreso y tres botones táctiles alineados ópticamente.",
        canvas=(480, 280),
        budget=BenchmarkBudget(max_seconds=150, max_tokens=10000, max_iterations=4),
    ),
    BenchmarkTask(
        id="t05_objects_materials",
        category="objects_materials",
        tier=2,
        title="Frasco de cristal ámbar sobre madera",
        prompt="Ilustra un frasco boticario de cristal ámbar con tapón de corcho, líquido interior, brillos especulares estilizados y sombra de contacto sobre una tabla de madera veteada.",
        canvas=(400, 400),
        budget=BenchmarkBudget(max_seconds=180, max_tokens=12000, max_iterations=4),
    ),
    BenchmarkTask(
        id="t06_vegetation",
        category="vegetation",
        tier=2,
        title="Araucaria solitaria en colina",
        prompt="Dibuja una araucaria solitaria de tronco escamoso y ramas escalonadas con masas de follaje orgánico en capas tonales claras, medias y oscuras.",
        canvas=(400, 480),
        budget=BenchmarkBudget(max_seconds=180, max_tokens=12000, max_iterations=4),
    ),
    # Tier 3: Architecture, vehicles, isometric, animals
    BenchmarkTask(
        id="t07_buildings",
        category="buildings",
        tier=3,
        title="Faro octagonal costero",
        prompt="Ilustra un faro octagonal de piedra con linterna acristalada, balcón metálico y casa anexa del guardafaros sobre un promontorio rocoso.",
        canvas=(480, 480),
        budget=BenchmarkBudget(max_seconds=210, max_tokens=14000, max_iterations=4),
    ),
    BenchmarkTask(
        id="t08_vehicles",
        category="vehicles",
        tier=3,
        title="Tranvía histórico en tres cuartos",
        prompt="Dibuja un tranvía histórico costero en vista tres cuartos con pantógrafo, ventanas alineadas en perspectiva, faro frontal cálido y rieles.",
        canvas=(512, 384),
        budget=BenchmarkBudget(max_seconds=240, max_tokens=16000, max_iterations=5),
    ),
    BenchmarkTask(
        id="t09_isometric",
        category="isometric",
        tier=3,
        title="Invernadero isométrico de vidrio",
        prompt="Construye una ilustración isométrica precisa de un pequeño invernadero acristalado con estructura metálica, mesas de cultivo con macetas y una regadera de cobre.",
        canvas=(512, 512),
        budget=BenchmarkBudget(max_seconds=240, max_tokens=16000, max_iterations=5),
    ),
    BenchmarkTask(
        id="t10_animals",
        category="animals",
        tier=3,
        title="Zorro andino en alerta",
        prompt="Ilustra un zorro andino de perfil tres cuartos en postura de alerta sobre una roca inclinada, con anatomía creíble, pelaje por planos de volumen y cola frondosa.",
        canvas=(512, 420),
        budget=BenchmarkBudget(max_seconds=240, max_tokens=16000, max_iterations=5),
        organic_anatomy=True,
    ),
    # Tier 4: Anatomy, faces, hands, characters, creatures, perspective
    BenchmarkTask(
        id="t11_hands_poses",
        category="hands_poses",
        tier=4,
        title="Mano sosteniendo un pincel fino",
        prompt="Dibuja una mano izquierda en vista tres cuartos sosteniendo un pincel fino de artista; los cinco dedos deben mostrar articulaciones naturales, superposición correcta y silueta clara.",
        canvas=(400, 400),
        budget=BenchmarkBudget(max_seconds=240, max_tokens=16000, max_iterations=5),
        organic_anatomy=True,
    ),
    BenchmarkTask(
        id="t12_expressive_faces",
        category="expressive_faces",
        tier=4,
        title="Rostro expresivo de relojero",
        prompt="Crea un retrato vectorial de un relojero anciano con lupa monocular levantada, ceja arqueada de asombro, barba estructurada e iluminación direccional cálida.",
        canvas=(440, 440),
        budget=BenchmarkBudget(max_seconds=240, max_tokens=18000, max_iterations=5),
        organic_anatomy=True,
    ),
    BenchmarkTask(
        id="t13_full_characters",
        category="full_characters",
        tier=4,
        title="Exploradora botánica de cuerpo completo",
        prompt="Diseña una exploradora botánica de cuerpo completo en postura de marcha, con mochila de lona, linterna de latón, sombrero de ala ancha y proporciones anatómicas equilibradas.",
        canvas=(420, 640),
        budget=BenchmarkBudget(max_seconds=300, max_tokens=20000, max_iterations=5),
        organic_anatomy=True,
    ),
    BenchmarkTask(
        id="t14_fantastic_creatures",
        category="fantastic_creatures",
        tier=4,
        title="Dragón marino bioluminiscente",
        prompt="Crea una criatura fantástica original: un dragón marino esbelto con aletas traslúcidas, escamas rítmicas y marcas bioluminiscentes cian en aguas profundas.",
        canvas=(512, 512),
        budget=BenchmarkBudget(max_seconds=300, max_tokens=20000, max_iterations=5),
        organic_anatomy=True,
    ),
    BenchmarkTask(
        id="t15_perspective",
        category="perspective",
        tier=4,
        title="Puente colgante en perspectiva de un punto",
        prompt="Ilustra un puente colgante visto desde la calzada en perspectiva de un punto de fuga al atardecer, con torres simétricas, cables tensores convergentes y profundidad atmosférica.",
        canvas=(640, 420),
        budget=BenchmarkBudget(max_seconds=240, max_tokens=18000, max_iterations=5),
    ),
    # Tier 5: Complex scenes, multi-style mastery, vector animations
    BenchmarkTask(
        id="t16_complex_scenes",
        category="complex_scenes",
        tier=5,
        title="Callejón nocturno lluvioso con faroles",
        prompt="Compón una escena vectorial compleja de un callejón empedrado bajo lluvia nocturna, con faroles cálidos, reflejos sobre adoquines húmedos, arquitectura escalonada y un gato observando desde un umbral.",
        canvas=(640, 480),
        budget=BenchmarkBudget(max_seconds=360, max_tokens=24000, max_iterations=6),
    ),
    BenchmarkTask(
        id="t17_art_styles",
        category="art_styles",
        tier=5,
        title="Colibrí en estilo cel-shading editorial",
        prompt="Ilustra un colibrí suspendido frente a una flor tubular en un estilo cel-shading editorial con line art de grosor variable, iluminación de contorno (rim light) y paleta armónica limitada.",
        canvas=(512, 512),
        budget=BenchmarkBudget(max_seconds=300, max_tokens=20000, max_iterations=5),
        organic_anatomy=True,
    ),
    BenchmarkTask(
        id="t18_vector_animations",
        category="vector_animations",
        tier=5,
        title="Mecanismo animado de péndulo y engranaje",
        prompt="Crea una ilustración vectorial animada (SVG estándar compatible con navegadores) de un péndulo de reloj mecánico oscilando junto a un engranaje de latón en rotación continua.",
        canvas=(400, 400),
        budget=BenchmarkBudget(max_seconds=240, max_tokens=16000, max_iterations=5),
        animated=True,
    ),
)

TASKS_BY_ID: dict[str, BenchmarkTask] = {t.id: t for t in BENCHMARK_TASKS}


def list_benchmark_tasks(*, tier: int | None = None, category: str | None = None) -> list[dict[str, Any]]:
    items = list(BENCHMARK_TASKS)
    if tier is not None:
        items = [t for t in items if t.tier == tier]
    if category is not None:
        items = [t for t in items if t.category == category]
    return [t.to_dict() for t in items]


def get_benchmark_task(task_id: str) -> BenchmarkTask:
    if task_id not in TASKS_BY_ID:
        available = ", ".join(TASKS_BY_ID)
        raise ValueError(f"Unknown benchmark task {task_id!r}; available: {available}")
    return TASKS_BY_ID[task_id]
