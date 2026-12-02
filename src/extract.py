"""Extracción de skills a partir de la descripción de un Job.

Carga data/skills.yaml y detecta skills con coincidencia
case-insensitive y límites de palabra (evita 'sql' dentro de 'mysql').
Las descripciones de Remotive llegan en HTML: se limpian antes de
buscar para no detectar skills dentro de etiquetas, URLs o atributos.
"""

import html
import re
from functools import lru_cache
from pathlib import Path

import yaml

from src.models import Job

SKILLS_FILE = Path(__file__).resolve().parent.parent / "data" / "skills.yaml"


@lru_cache(maxsize=1)
def load_patterns() -> dict[str, tuple[re.Pattern, ...]]:
    """Lee skills.yaml una sola vez y devuelve {skill_canonica: (regex, ...)}.

    Cada patrón usa lookarounds (?<!\\w)...(?!\\w) como límites de
    palabra, más seguros que \\b con sinónimos que contienen '-' o '/'.
    El resultado se cachea: no modificar el dict devuelto.
    """
    with open(SKILLS_FILE, encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    return {
        skill: tuple(
            re.compile(rf"(?<!\w){re.escape(pattern)}(?!\w)", re.IGNORECASE)
            for pattern in patterns
        )
        for skill, patterns in data.items()
    }


def _strip_html(text: str) -> str:
    """Elimina etiquetas HTML y desescapa entidades (&amp; -> &)."""
    without_tags = re.sub(r"<[^>]+>", " ", text)
    return html.unescape(without_tags)


def extract_skills(text: str, patterns: dict[str, tuple[re.Pattern, ...]] | None = None) -> set[str]:
    """Devuelve el set de skills canónicas detectadas en `text`."""
    if patterns is None:
        patterns = load_patterns()
    clean = _strip_html(text)
    found: set[str] = set()
    for skill, regexes in patterns.items():
        if any(regex.search(clean) for regex in regexes):
            found.add(skill)
    return found


def extract_from_jobs(jobs: list[Job]) -> dict[tuple[str, str], set[str]]:
    """Extrae skills de cada Job: {(job.source, job.id): {skills}}.

    La clave incluye la fuente: dos ofertas de fuentes distintas con
    el mismo id no deben fusionarse. Si la lista contiene duplicados,
    gana la primera aparición (main.py deduplica antes de llegar aquí,
    así que el denominador del ranking coincide con el nº de ofertas).
    """
    patterns = load_patterns()
    skills_by_job: dict[tuple[str, str], set[str]] = {}
    for job in jobs:
        key = (job.source, job.id)
        if key not in skills_by_job:
            skills_by_job[key] = extract_skills(job.description, patterns)
    return skills_by_job
