"""Modelo de datos principal del proyecto."""

from dataclasses import dataclass
from datetime import date


@dataclass
class Job:
    """Una oferta de empleo normalizada, independiente de la fuente."""

    id: str
    title: str
    company: str
    location: str
    description: str
    url: str
    source: str
    date: date | None
