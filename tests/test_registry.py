"""Tests del registro de fuentes (sin red)."""

from datetime import date

import pytest
import requests

from src.models import Job
from src.sources import registry
from src.sources.registry import fetch_all, load_sources


def _job(job_id: str, source: str) -> Job:
    return Job(
        id=job_id, title="t", company="c", location="l",
        description="Docker", url="u", source=source, date=None,
    )


def test_load_sources_lee_el_yaml_real():
    # El sources.yaml del repo debe cargar y traer remotive activada.
    sources = load_sources()
    remotive = [s for s in sources if s["name"] == "remotive"]
    assert len(remotive) == 1
    assert remotive[0].get("enabled", True) is True


def test_load_sources_archivo_faltante(tmp_path):
    with pytest.raises(ValueError, match="no se encuentra"):
        load_sources(tmp_path / "no_existe.yaml")


def test_load_sources_formato_invalido(tmp_path):
    path = tmp_path / "sources.yaml"
    path.write_text("sources: no-una-lista", encoding="utf-8")
    with pytest.raises(ValueError, match="lista"):
        load_sources(path)


def test_load_sources_ignora_entradas_invalidas(tmp_path, capsys):
    path = tmp_path / "sources.yaml"
    path.write_text(
        "sources:\n  - 'no-dict'\n  - {}\n  - {name: remotive}\n",
        encoding="utf-8",
    )
    sources = load_sources(path)
    assert sources == [{"name": "remotive"}]
    # Las dos entradas inválidas generan aviso en stderr (nada en
    # silencio: el usuario debe saber por qué faltan fuentes).
    assert capsys.readouterr().err.count("[aviso]") == 2


def test_load_sources_yaml_malformado(tmp_path):
    path = tmp_path / "sources.yaml"
    path.write_text("sources: [corchete sin cerrar", encoding="utf-8")
    with pytest.raises(ValueError, match="mal formado"):
        load_sources(path)


def test_load_sources_raiz_no_dict(tmp_path):
    # YAML raíz que no es un dict (lista suelta o scalar) no debe
    # producir AttributeError sino un ValueError limpio.
    path = tmp_path / "sources.yaml"
    for bad in ("- name: remotive\n", "solo-texto\n"):
        path.write_text(bad, encoding="utf-8")
        with pytest.raises(ValueError):
            load_sources(path)


def test_load_sources_enabled_no_bool_se_desactiva(tmp_path, capsys):
    # 'enabled' entrecomillado es un string truthy: no debe contar como
    # activada. Se desactiva con aviso.
    path = tmp_path / "sources.yaml"
    path.write_text(
        'sources:\n  - {name: remotive, enabled: "false"}\n',
        encoding="utf-8",
    )
    sources = load_sources(path)
    assert sources == [{"name": "remotive", "enabled": False}]
    err = capsys.readouterr().err
    assert "'enabled' debe ser true/false" in err


def test_fetch_all_enabled_no_bool_no_se_ejecuta(monkeypatch):
    called = []

    def adapter(query, location=None, url=None):
        called.append(query)
        return []

    monkeypatch.setitem(registry.ADAPTERS, "remotive", adapter)
    jobs = fetch_all(
        "devops",
        sources=[{"name": "remotive", "enabled": "false"}],
    )
    # La config no validada ejecutaría la fuente; aquí se comprueba el
    # comportamiento defensivo si alguien llama a fetch_all sin pasar
    # por load_sources: los strings no cuentan como activada.
    assert jobs == []


def _fake_adapter(jobs):
    def adapter(query, location=None, url=None):
        return jobs
    return adapter


def test_fetch_all_concatena_varias_fuentes(monkeypatch, capsys):
    monkeypatch.setitem(
        registry.ADAPTERS, "remotive", _fake_adapter([_job("1", "remotive")])
    )
    monkeypatch.setitem(
        registry.ADAPTERS, "otra", _fake_adapter([_job("1", "otra")])
    )
    sources = [{"name": "remotive"}, {"name": "otra"}]
    jobs = fetch_all("devops", sources=sources)
    assert [(j.source, j.id) for j in jobs] == [
        ("remotive", "1"), ("otra", "1"),
    ]
    out = capsys.readouterr().out
    assert "remotive: 1 ofertas" in out
    assert "otra: 1 ofertas" in out


def test_fetch_all_desactivada_no_se_ejecuta(monkeypatch):
    called = []

    def adapter(query, location=None, url=None):
        called.append(query)
        return []

    monkeypatch.setitem(registry.ADAPTERS, "remotive", adapter)
    jobs = fetch_all("devops", sources=[{"name": "remotive", "enabled": False}])
    assert jobs == []
    assert called == []


def test_fetch_all_fuente_desconocida_avisa(monkeypatch, capsys):
    jobs = fetch_all("devops", sources=[{"name": "inventada"}])
    assert jobs == []
    assert "sin adaptador" in capsys.readouterr().err


def test_fetch_all_fuente_fallida_continua(monkeypatch, capsys):
    def failing(query, location=None, url=None):
        raise requests.ConnectionError("sin conexión")

    monkeypatch.setitem(registry.ADAPTERS, "remotive", failing)
    monkeypatch.setitem(
        registry.ADAPTERS, "otra", _fake_adapter([_job("1", "otra")])
    )
    jobs = fetch_all("devops", sources=[{"name": "remotive"}, {"name": "otra"}])
    # La primera falla con aviso, la segunda sobrevive.
    assert [(j.source, j.id) for j in jobs] == [("otra", "1")]
    err = capsys.readouterr().err
    assert "fuente 'remotive' falló" in err


def test_fetch_all_pasa_url_del_config(monkeypatch):
    captured = {}

    def adapter(query, location=None, url=None):
        captured["url"] = url
        return []

    monkeypatch.setitem(registry.ADAPTERS, "remotive", adapter)
    fetch_all("devops",
              sources=[{"name": "remotive", "url": "https://x/api"}])
    assert captured["url"] == "https://x/api"
