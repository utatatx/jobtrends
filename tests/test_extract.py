"""Tests del extractor de skills: mayúsculas, sinónimos y falsos positivos."""

from src.extract import extract_from_jobs, extract_skills, load_patterns
from src.models import Job

PATTERNS = load_patterns()


def test_case_insensitive_y_limites_de_palabra():
    text = "Experience with Docker, KUBERNETES and Go programming"
    assert extract_skills(text, PATTERNS) == {"docker", "kubernetes", "go"}


def test_sinonimos_mapean_a_skill_canonica():
    text = "Hands-on k8s, RHEL and CI/CD pipelines; we use Golang too"
    assert extract_skills(text, PATTERNS) == {
        "kubernetes", "linux", "ci/cd", "go"
    }


def test_falso_positivo_go_en_google():
    # "google" NO debe detectar "go"; "Google Cloud" sí debe detectar gcp
    text = "Work at Google using Google Cloud and MongoDB"
    assert extract_skills(text, PATTERNS) == {"gcp", "mongodb"}
    assert "go" not in extract_skills(text, PATTERNS)


def test_acentos_y_variantes():
    text = "Se requiere experiencia en Virtualización y balanceo (load balancer)"
    assert extract_skills(text, PATTERNS) == {"virtualization", "load balancing"}


def test_texto_sin_skills_devuelve_set_vacio():
    text = "Great team, free coffee and a nice office. Salesforce experience is a plus."
    assert extract_skills(text, PATTERNS) == set()


def test_html_no_genera_falsos_positivos():
    # Skills dentro de URLs/etiquetas no cuentan; las entidades sí se
    # desescapan (&amp; -> &) y el texto visible se analiza.
    text = ('<img src="https://cdn.example.com/aws-logo.png"> '
            'Req: <a href="/python-jobs">Docker &amp; Kubernetes</a>')
    assert extract_skills(text, PATTERNS) == {"docker", "kubernetes"}


def test_verbo_go_no_es_skill():
    text = "Ready to go the extra mile in a go-to team"
    assert extract_skills(text, PATTERNS) == set()


def test_extract_from_jobs_directo_y_dedup():
    job1 = Job("1", "t", "c", "l", "Docker and Docker", "u", "remotive", None)
    job1_dup = Job("1", "t", "c", "l", "Kubernetes", "u", "remotive", None)
    job2 = Job("2", "t", "c", "l", "Nginx", "u", "remotive", None)
    result = extract_from_jobs([job1, job1_dup, job2])
    # El duplicado no crea entrada nueva: gana la primera descripción.
    assert result == {("remotive", "1"): {"docker"}, ("remotive", "2"): {"nginx"}}


def test_extract_from_jobs_ids_iguales_de_fuentes_distintas():
    # El mismo id en dos fuentes son dos ofertas distintas: no se fusionan.
    job_a = Job("1", "t", "c", "l", "Docker", "u", "remotive", None)
    job_b = Job("1", "t", "c", "l", "Nginx", "u", "otra_fuente", None)
    result = extract_from_jobs([job_a, job_b])
    assert result == {
        ("remotive", "1"): {"docker"},
        ("otra_fuente", "1"): {"nginx"},
    }
