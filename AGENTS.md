# Proyecto: jobtrends

## Objetivo
CLI en Python que obtiene ofertas de empleo desde APIs, extrae requisitos
y genera un ranking de los más solicitados.

## Reglas
- Python 3.11+, solo librerías necesarias (requests, pyyaml, pytest).
- Código simple y legible: funciones pequeñas, type hints, docstrings cortos.
  El dueño del proyecto está aprendiendo; explica brevemente cada decisión.
- NUNCA hacer scraping de portales que lo prohíban. Solo APIs/feeds oficiales.
- Claves API en variables de entorno (.env), nunca en el código.
- Cada fuente implementa la misma interfaz: `fetch(query, location) -> list[Job]`.
- Extracción de skills: primero diccionario/regex (data/skills.yaml).
  LLM solo como paso opcional posterior.
- Antes de dar una tarea por terminada: ejecutar pytest.
- Trabajar en pasos pequeños; no tocar archivos fuera de la tarea pedida.

## Orden de trabajo
1. Modelo Job + una fuente  2. Extractor  3. Análisis  4. Informe  5. Más fuentes  6. LLM opcional
