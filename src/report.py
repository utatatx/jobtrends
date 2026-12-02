"""Informes: salida del ranking a CSV y Markdown."""

import csv
from pathlib import Path

from src.analyze import SkillStat


def write_csv(path: Path, stats: list[SkillStat]) -> None:
    """Escribe el ranking como CSV: skill,count,percentage."""
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["skill", "count", "percentage"])
        for stat in stats:
            writer.writerow([stat.skill, stat.count, stat.percentage])


def write_markdown(path: Path, stats: list[SkillStat]) -> None:
    """Escribe el ranking como tabla Markdown."""
    lines = [
        "# Ranking de skills",
        "",
        "| Skill | Ofertas | % |",
        "|-------|---------|---|",
    ]
    for stat in stats:
        lines.append(f"| {stat.skill} | {stat.count} | {stat.percentage}% |")
    lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")
