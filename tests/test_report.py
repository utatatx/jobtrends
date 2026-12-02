"""Tests de los reportes CSV y Markdown (sin red)."""

from src.analyze import SkillStat
from src.report import write_csv, write_markdown


def test_write_csv(tmp_path):
    stats = [SkillStat("docker", 2, 66.7), SkillStat("nginx", 1, 33.3)]
    path = tmp_path / "out.csv"
    write_csv(path, stats)
    content = path.read_text(encoding="utf-8")
    assert content.splitlines() == [
        "skill,count,percentage",
        "docker,2,66.7",
        "nginx,1,33.3",
    ]


def test_write_markdown(tmp_path):
    stats = [SkillStat("docker", 2, 66.7)]
    path = tmp_path / "out.md"
    write_markdown(path, stats)
    content = path.read_text(encoding="utf-8")
    assert "| Skill | Ofertas | % |" in content
    assert "| docker | 2 | 66.7% |" in content
