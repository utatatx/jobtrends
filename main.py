"""CLI principal.

Uso:
    python main.py --query "devops" --limit 200

Las fuentes se configuran en data/sources.yaml; el script lee ese
archivo y ejecuta los adaptadores activados (ver src/sources/registry.py).
"""

import argparse
import sys
from pathlib import Path

import requests

from src.analyze import SkillStat, rank_skills
from src.extract import extract_from_jobs
from src.models import Job
from src.report import write_csv, write_markdown
from src.sources import fetch_all

REPORTS_DIR = Path("reports")


def dedup_jobs(jobs: list[Job]) -> list[Job]:
    """Elimina ofertas repetidas por (source, id); gana la primera.

    La fuente entra en la clave: ids iguales de fuentes distintas son
    ofertas distintas.
    """
    seen: set[tuple[str, str]] = set()
    unique: list[Job] = []
    for job in jobs:
        key = (job.source, job.id)
        if key not in seen:
            seen.add(key)
            unique.append(job)
    return unique


def build_reports(jobs: list[Job], out_dir: Path) -> list[SkillStat]:
    """Pipeline completo sobre `jobs` (sin red): ranking + informes."""
    skills_by_job = extract_from_jobs(jobs)
    stats = rank_skills(skills_by_job)
    out_dir.mkdir(parents=True, exist_ok=True)
    write_csv(out_dir / "skills.csv", stats)
    write_markdown(out_dir / "skills.md", stats)
    return stats


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Ranking de skills más solicitadas en ofertas de empleo."
    )
    parser.add_argument("--query", required=True, help="Término de búsqueda")
    parser.add_argument(
        "--limit", type=int, default=200,
        help="Nº máximo de ofertas a analizar (por defecto 200)",
    )
    args = parser.parse_args()

    print(f"Buscando '{args.query}' en las fuentes activadas...")
    try:
        jobs = fetch_all(args.query)
    except ValueError as exc:
        sys.exit(f"Error en la configuración de fuentes: {exc}")
    except requests.RequestException as exc:
        sys.exit(f"Error de red al contactar las fuentes: {exc}")

    # Recorte y dedup antes de analizar: el total mostrado y el
    # denominador de los porcentajes son siempre el mismo nº.
    jobs = dedup_jobs(jobs)[: max(args.limit, 0)]
    print(f"Ofertas obtenidas: {len(jobs)}")

    stats = build_reports(jobs, REPORTS_DIR)
    print(f"\nTop 10 skills (de {len(jobs)} ofertas):")
    for stat in stats[:10]:
        print(f"  {stat.skill:<20} {stat.count:>4} ofertas  {stat.percentage}%")
    print(f"\nInformes generados en {REPORTS_DIR}/skills.csv y skills.md")


if __name__ == "__main__":
    main()
