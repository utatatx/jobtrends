"""Tests del análisis: ranking por frecuencia y porcentaje."""

from src.analyze import rank_skills


def test_ranking_orden_y_porcentajes():
    skills_by_job = {
        "j1": {"docker", "kubernetes"},
        "j2": {"docker"},
        "j3": set(),
    }
    stats = rank_skills(skills_by_job)
    # docker: 2/3 ofertas (66.7%), kubernetes: 1/3 (33.3%)
    assert [(s.skill, s.count, s.percentage) for s in stats] == [
        ("docker", 2, 66.7),
        ("kubernetes", 1, 33.3),
    ]


def test_empate_orden_alfabetico():
    skills_by_job = {"j1": {"nginx"}, "j2": {"apache"}}
    stats = rank_skills(skills_by_job)
    assert [s.skill for s in stats] == ["apache", "nginx"]


def test_sin_ofertas():
    assert rank_skills({}) == []
