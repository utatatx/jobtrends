"""Fuente Remotive: API pública y oficial de https://remotive.com.

La API recomienda como máximo unas 4 peticiones al día; evita llamadas
en bucle. Documentación: https://remotive.com/api-documentation
"""

import sys
from datetime import date, datetime

import requests

from src.models import Job

NAME = "remotive"
API_URL = "https://remotive.com/api/remote-jobs"


def _parse_date(value: object) -> date | None:
    """Convierte '2026-11-29T18:56:57' en date; None si no es string válida."""
    if not isinstance(value, str):
        return None
    try:
        return datetime.fromisoformat(value).date()
    except ValueError:
        return None


def _text(value: object) -> str:
    """Devuelve el valor como str; '' si es null o de otro tipo."""
    return value if isinstance(value, str) else ""


def _to_job(raw: dict) -> Job:
    """Mapea un dict crudo de la API a nuestro modelo Job.

    Los campos de texto se coercionan: un null explícito ('description':
    null) no debe romper el pipeline ni llegar al extractor.
    """
    return Job(
        id=str(raw["id"]),
        title=_text(raw.get("title")),
        company=_text(raw.get("company_name")),
        location=_text(raw.get("candidate_required_location")),
        description=_text(raw.get("description")),
        url=_text(raw.get("url")),
        source=NAME,
        date=_parse_date(raw.get("publication_date")),
    )


def fetch(
    query: str, location: str | None = None, url: str = API_URL
) -> list[Job]:
    """Devuelve ofertas de Remotive que coinciden con `query`.

    Registros individuales inválidos (sin id o que no son dict) se
    ignoran con un aviso en stderr en lugar de abortar todo el lote.
    Un body con formato inesperado lanza ValueError; los errores de
    red/HTTP propagan como requests.RequestException (los captura el
    registro de fuentes para mostrar un mensaje limpio).

    `location` se acepta por compatibilidad de interfaz, pero la API
    pública de Remotive no permite filtrar por ubicación. `url` permite
    sobrescribir el endpoint desde sources.yaml.
    """
    response = requests.get(
        url,
        params={"search": query},
        timeout=30,
    )
    response.raise_for_status()

    data = response.json()
    if not isinstance(data, dict):
        raise ValueError("formato inesperado: se esperaba un objeto JSON")
    jobs_raw = data.get("jobs", [])
    if not isinstance(jobs_raw, list):
        raise ValueError("formato inesperado: 'jobs' no es una lista")

    jobs: list[Job] = []
    for raw in jobs_raw:
        # id null o ausente: no es una oferta válida (y str(None)
        # fusionaría ofertas distintas en la dedup), se ignora.
        if not isinstance(raw, dict) or raw.get("id") is None:
            print("[aviso] registro inválido ignorado", file=sys.stderr)
            continue
        jobs.append(_to_job(raw))
    return jobs
