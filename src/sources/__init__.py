"""Fuentes de ofertas de empleo.

El punto de entrada es fetch_all(query, location=None) -> list[Job]:
lee data/sources.yaml y ejecuta los adaptadores activados. Cada
adaptador implementa fetch(query, location=None, url=...) -> list[Job].
"""

from src.models import Job
from src.sources.registry import fetch_all, load_sources

__all__ = ["Job", "fetch_all", "load_sources"]
