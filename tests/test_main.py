"""Tests del pipeline y de la CLI (sin red): main.py."""

import sys
from datetime import date

import pytest

import main
from main import build_reports, dedup_jobs, main as cli_main
from src.models import Job


def _job(job_id: str, description: str, source: str = "remotive") -> Job:
    return Job(
        id=job_id, title="t", company="c", location="l",
        description=description, url="u", source=source,
        date=date(2026, 1, 1),
    )


def test_build_reports_pipeline(tmp_path):
    jobs = [
        _job("1", "Docker and Kubernetes required"),
        _job("2", "Docker experience"),
        _job("3", "Nothing relevant here"),
    ]
    stats = build_reports(jobs, tmp_path)
    assert [s.skill for s in stats[:2]] == ["docker", "kubernetes"]
    assert (tmp_path / "skills.csv").exists()
    assert (tmp_path / "skills.md").exists()
    assert "docker,2," in (tmp_path / "skills.csv").read_text(encoding="utf-8")


def test_dedup_jobs_gana_la_primera_aparicion():
    jobs = [
        _job("1", "Docker"),
        _job("2", "Nginx"),
        _job("1", "Kubernetes"),  # duplicado
    ]
    result = dedup_jobs(jobs)
    assert [(job.source, job.id) for job in result] == [
        ("remotive", "1"), ("remotive", "2"),
    ]
    assert result[0].description == "Docker"


def test_dedup_jobs_ids_iguales_fuentes_distintas():
    # Mismo id en dos fuentes = dos ofertas distintas, no se fusionan.
    jobs = [_job("1", "Docker"), _job("1", "Nginx", source="otra")]
    assert len(dedup_jobs(jobs)) == 2


def _run_cli(monkeypatch, tmp_path, argv, fake_jobs):
    monkeypatch.setattr(sys, "argv", ["main.py"] + argv)
    monkeypatch.setattr(main, "fetch_all",
                        lambda query, location=None: fake_jobs)
    monkeypatch.setattr(main, "REPORTS_DIR", tmp_path)
    cli_main()


def test_cli_end_to_end(monkeypatch, tmp_path, capsys):
    fake_jobs = [
        _job("1", "Docker and Kubernetes"),
        _job("2", "Docker"),
    ]
    _run_cli(monkeypatch, tmp_path, ["--query", "devops", "--limit", "10"],
             fake_jobs)
    out = capsys.readouterr().out
    assert "Ofertas obtenidas: 2" in out
    assert "docker" in out
    assert (tmp_path / "skills.csv").exists()


def test_cli_limit_recorta(monkeypatch, tmp_path, capsys):
    fake_jobs = [_job("1", "Docker"), _job("2", "Nginx"), _job("3", "Nfs")]
    _run_cli(monkeypatch, tmp_path,
             ["--query", "x", "--limit", "1"], fake_jobs)
    out = capsys.readouterr().out
    assert "Ofertas obtenidas: 1" in out
    assert "docker" in out
    assert "nginx" not in out


def test_cli_limit_cero_o_negativo(monkeypatch, tmp_path, capsys):
    for limit in ("0", "-5"):
        fake_jobs = [_job("1", "Docker")]
        _run_cli(monkeypatch, tmp_path,
                 ["--query", "x", "--limit", limit], fake_jobs)
        out = capsys.readouterr().out
        assert "Ofertas obtenidas: 0" in out
        csv_text = (tmp_path / "skills.csv").read_text(encoding="utf-8")
        assert "skill" in csv_text.splitlines()[0]
        assert "docker" not in csv_text


def test_cli_error_de_red_mensaje_limpio(monkeypatch, tmp_path, capsys):
    import requests

    def failing_fetch(query, location=None):
        raise requests.ConnectionError("sin conexión")

    monkeypatch.setattr(sys, "argv", ["main.py", "--query", "devops"])
    monkeypatch.setattr(main, "fetch_all", failing_fetch)
    monkeypatch.setattr(main, "REPORTS_DIR", tmp_path)
    with pytest.raises(SystemExit) as exc:
        cli_main()
    assert "Error de red" in str(exc.value)


def test_cli_config_invalida_mensaje_limpio(monkeypatch, tmp_path, capsys):
    # fetch_all solo deja escapar ValueError si sources.yaml es inválido.
    def failing_fetch(query, location=None):
        raise ValueError("no se encuentra el archivo de fuentes")

    monkeypatch.setattr(sys, "argv", ["main.py", "--query", "devops"])
    monkeypatch.setattr(main, "fetch_all", failing_fetch)
    monkeypatch.setattr(main, "REPORTS_DIR", tmp_path)
    with pytest.raises(SystemExit) as exc:
        cli_main()
    assert "configuración de fuentes" in str(exc.value)
