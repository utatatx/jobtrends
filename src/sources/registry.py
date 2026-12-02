"""Registro de fuentes: carga data/sources.yaml y ejecuta adaptadores.

Una entrada es válida si es dict y tiene 'name'. Cada fuente activada
se ejecuta con su adaptador registrado; si falla (red o formato) se
salta con un aviso en stderr y el resto del pipeline continúa.

Para añadir una fuente nueva: crea un adaptador con la interfaz
fetch(query, location=None, url=...) -> list[Job], regístralo en
ADAPTERS y añade su entrada en data/sources.yaml.
"""

import sys
from pathlib import Path

import requests
import yaml

from src.models import Job
from src.sources import remotive

SOURCES_FILE = (
    Path(__file__).resolve().parent.parent.parent / "data" / "sources.yaml"
)

# name de sources.yaml -> función adaptadora
ADAPTERS = {remotive.NAME: remotive.fetch}


def load_sources(path: Path = SOURCES_FILE) -> list[dict]:
    """Lee sources.yaml y devuelve las entradas válidas.

    Lanza ValueError si el archivo falta, si el YAML no parsea o si la
    estructura no es la esperada. Las entradas sin 'name' se ignoran y
    los 'enabled' que no son bool se desactivan, ambos con aviso en
    stderr (un campo cuyo propósito es apagar fuentes no debe fallar
    hacia encendido).
    """
    if not path.exists():
        raise ValueError(f"no se encuentra el archivo de fuentes: {path}")
    try:
        with open(path, encoding="utf-8") as f:
            data = yaml.safe_load(f)
    except yaml.YAMLError as exc:
        raise ValueError(f"sources.yaml mal formado: {exc}") from exc
    if data is None:
        data = {}
    if not isinstance(data, dict):
        raise ValueError("sources.yaml debe empezar por 'sources:'")
    sources = data.get("sources")
    if not isinstance(sources, list):
        raise ValueError("'sources' debe ser una lista en sources.yaml")

    valid: list[dict] = []
    for entry in sources:
        if not isinstance(entry, dict) or not entry.get("name"):
            print(
                "[aviso] entrada sin 'name' o inválida, se ignora",
                file=sys.stderr,
            )
            continue
        if "enabled" in entry and not isinstance(entry["enabled"], bool):
            print(
                f"[aviso] fuente '{entry['name']}': 'enabled' debe ser "
                "true/false; se desactiva",
                file=sys.stderr,
            )
            entry = {**entry, "enabled": False}
        valid.append(entry)
    return valid


def fetch_all(
    query: str,
    location: str | None = None,
    sources: list[dict] | None = None,
) -> list[Job]:
    """Ejecuta todas las fuentes activadas y concatena sus ofertas.

    `sources` permite inyectar la configuración (lo usan los tests);
    por defecto se lee data/sources.yaml.
    """
    if sources is None:
        sources = load_sources()

    jobs: list[Job] = []
    for source in sources:
        # Estricto: solo un True real (o clave ausente) activa la fuente;
        # un string 'false' entrecomillado no cuenta como activada.
        if source.get("enabled", True) is not True:
            continue
        name = source["name"]
        adapter = ADAPTERS.get(name)
        if adapter is None:
            print(
                f"[aviso] fuente '{name}': sin adaptador, se ignora",
                file=sys.stderr,
            )
            continue
        try:
            # Solo se pasa 'url' si el config la define: el valor por
            # defecto de cada adaptador manda en caso contrario.
            extra = {"url": source["url"]} if source.get("url") else {}
            found = adapter(query, location=location, **extra)
        except (requests.RequestException, ValueError) as exc:
            print(f"[aviso] fuente '{name}' falló: {exc}", file=sys.stderr)
            continue
        print(f"{name}: {len(found)} ofertas")
        jobs.extend(found)
    return jobs
