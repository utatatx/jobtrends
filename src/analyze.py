"""Análisis: ranking de skills por frecuencia y porcentaje de ofertas."""

from collections import Counter
from dataclasses import dataclass


@dataclass
class SkillStat:
    """Estadística de una skill en el conjunto de ofertas analizadas."""

    skill: str
    count: int      # nº de ofertas que la piden
    percentage: float  # % de ofertas que la piden


def rank_skills(skills_by_job: dict[tuple[str, str], set[str]]) -> list[SkillStat]:
    """Ranking de skills a partir de {(job.source, job.id): {skills}}.

    Orden: más ofertas primero; empates por orden alfabético.
    percentage = count / nº total de ofertas * 100 (redondeado a 1 dec).
    """
    total = len(skills_by_job)
    counter: Counter[str] = Counter()
    for skills in skills_by_job.values():
        counter.update(skills)

    return sorted(
        (
            SkillStat(
                skill=skill,
                count=count,
                percentage=round(count * 100 / total, 1) if total else 0.0,
            )
            for skill, count in counter.items()
        ),
        key=lambda s: (-s.count, s.skill),
    )
