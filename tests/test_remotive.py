"""Tests de la fuente Remotive con respuestas simuladas (sin red)."""

from datetime import date

import pytest

from src.sources.remotive import _parse_date, _to_job, fetch


def test_to_job_mapea_campos():
    raw = {
        "id": 2091165,
        "title": "DevOps Engineer",
        "company_name": "Acme",
        "candidate_required_location": "Worldwide",
        "description": "<p>Docker, Kubernetes y Terraform.</p>",
        "url": "https://remotive.com/remote-jobs/x-2091165",
        "publication_date": "2026-11-29T18:56:57",
    }
    job = _to_job(raw)
    assert job.id == "2091165"
    assert job.company == "Acme"
    assert job.location == "Worldwide"
    assert job.source == "remotive"
    assert job.date == date(2026, 11, 29)


def test_parse_date_invalido_devuelve_none():
    # La API puede devolver null, strings basura o incluso números.
    assert _parse_date(None) is None
    assert _parse_date("no-fecha") is None
    assert _parse_date(1732900000) is None


def test_to_job_campos_null_se_coercionan():
    # Un null explícito no debe romper el pipeline ni llegar al extractor.
    raw = {
        "id": 9,
        "title": None,
        "company_name": None,
        "candidate_required_location": None,
        "description": None,
        "url": None,
        "publication_date": None,
    }
    job = _to_job(raw)
    assert job.title == ""
    assert job.company == ""
    assert job.description == ""
    assert job.url == ""
    assert job.date is None


def test_fetch_devuelve_lista_de_jobs(monkeypatch):
    payload = {"job-count": 1, "jobs": [
        {
            "id": 1,
            "title": "Sysadmin",
            "company_name": "Acme",
            "candidate_required_location": "Remote",
            "description": "Linux y bash",
            "url": "https://remotive.com/remote-jobs/x-1",
            "publication_date": "2026-11-29T00:00:00",
        }
    ]}

    class FakeResponse:
        def raise_for_status(self):
            pass

        def json(self):
            return payload

    captured = {}

    def fake_get(url, params=None, timeout=None):
        captured["url"] = url
        captured["params"] = params
        return FakeResponse()

    monkeypatch.setattr("src.sources.remotive.requests.get", fake_get)
    jobs = fetch("devops")

    assert captured["params"] == {"search": "devops"}
    assert len(jobs) == 1
    assert jobs[0].title == "Sysadmin"


def test_fetch_sin_resultados(monkeypatch):
    payload = {"job-count": 0, "jobs": []}

    class FakeResponse:
        def raise_for_status(self):
            pass

        def json(self):
            return payload

    monkeypatch.setattr("src.sources.remotive.requests.get",
                        lambda *a, **kw: FakeResponse())
    assert fetch("nada") == []


def test_fetch_error_http(monkeypatch):
    import requests as real_requests

    class BadResponse:
        def raise_for_status(self):
            raise real_requests.HTTPError("500")

    monkeypatch.setattr("src.sources.remotive.requests.get",
                        lambda *a, **kw: BadResponse())
    with pytest.raises(real_requests.HTTPError):
        fetch("devops")


def test_fetch_json_invalido(monkeypatch):
    class BadJSONResponse:
        def raise_for_status(self):
            pass

        def json(self):
            raise ValueError("Expecting value")

    monkeypatch.setattr("src.sources.remotive.requests.get",
                        lambda *a, **kw: BadJSONResponse())
    with pytest.raises(ValueError):
        fetch("devops")


def test_fetch_body_no_es_dict(monkeypatch):
    for bad_body in ([], None):
        class FakeResponse:
            def raise_for_status(self):
                pass

            def json(self):
                return bad_body

        monkeypatch.setattr("src.sources.remotive.requests.get",
                            lambda *a, **kw: FakeResponse())
        with pytest.raises(ValueError):
            fetch("devops")


def test_fetch_jobs_no_es_lista(monkeypatch):
    class FakeResponse:
        def raise_for_status(self):
            pass

        def json(self):
            return {"jobs": "no-una-lista"}

    monkeypatch.setattr("src.sources.remotive.requests.get",
                        lambda *a, **kw: FakeResponse())
    with pytest.raises(ValueError):
        fetch("devops")


def test_fetch_ignora_registros_invalidos(monkeypatch, capsys):
    # Un registro sin id, con id null o que no es dict no debe abortar
    # el lote; los válidos sobreviven.
    payload = {"jobs": [
        {"titulo_sin_id": "x"},
        "no-soy-un-dict",
        {"id": None, "title": "sin id"},
        {
            "id": 7,
            "title": "Sysadmin",
            "company_name": "Acme",
            "candidate_required_location": "Remote",
            "description": "Linux",
            "url": "https://remotive.com/remote-jobs/x-7",
            "publication_date": "2026-11-29T00:00:00",
        },
    ]}

    class FakeResponse:
        def raise_for_status(self):
            pass

        def json(self):
            return payload

    monkeypatch.setattr("src.sources.remotive.requests.get",
                        lambda *a, **kw: FakeResponse())
    jobs = fetch("devops")
    assert len(jobs) == 1
    assert jobs[0].id == "7"
    # Cada registro inválido genera un aviso en stderr.
    assert capsys.readouterr().err.count("[aviso]") == 3
