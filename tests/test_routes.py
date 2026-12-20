import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import create_app
from database.db import get_stats
from detection import pipeline

TOKEN_RE = re.compile(r'name="csrf_token" value="([^"]+)"')
REP = {"module": "reputation_checker", "status": "unavailable", "findings": [], "note": "test"}


@pytest.fixture
def app(tmp_path, monkeypatch):
    monkeypatch.setattr(pipeline, "check_url_reputation", lambda url: REP)
    return create_app({"TESTING": True, "SECRET_KEY": "test-secret", "DATABASE": str(tmp_path / "t.db")})


@pytest.fixture
def client(app):
    return app.test_client()


def token(client):
    return TOKEN_RE.search(client.get("/").get_data(as_text=True)).group(1)


def total(app):
    return get_stats(app.config["DATABASE"])["total"]


def test_index_has_form_and_csrf_token(client):
    html = client.get("/").get_data(as_text=True)
    assert 'action="/analyze"' in html
    assert TOKEN_RE.search(html)


def test_analyze_without_token_is_rejected(app, client):
    r = client.post("/analyze", data={"job_title": "Engineer", "description": "Build software."})
    assert r.status_code == 400
    assert total(app) == 0


def test_valid_post_shows_result_and_saves(app, client):
    r = client.post("/analyze", data={
        "csrf_token": token(client),
        "job_title": "Data Entry Assistant",
        "company_name": "Acme",
        "description": "Pay a registration fee of Rs 2000. 100% job guarantee.",
        "recruiter_email": "recruiter@gmail.com",
    })
    assert r.status_code == 200
    assert b"Risk score" in r.data
    assert total(app) == 1


def test_empty_form_returns_error_and_saves_nothing(app, client):
    r = client.post("/analyze", data={"csrf_token": token(client)})
    assert r.status_code == 400
    assert b"Enter at least" in r.data
    assert total(app) == 0


def test_html_in_input_is_escaped(client):
    r = client.post("/analyze", data={
        "csrf_token": token(client),
        "job_title": "<script>alert(1)</script>",
        "company_name": "<img src=x onerror=alert(1)>",
        "description": "Build software.",
    })
    body = r.get_data(as_text=True)
    assert "<script>alert(1)</script>" not in body
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in body
    assert "<img src=x" not in body


def test_dashboard_works_empty_and_after_analysis(client):
    assert b"Total analyses: 0" in client.get("/dashboard").data
    client.post("/analyze", data={"csrf_token": token(client), "job_title": "Engineer", "description": "Build software."})
    assert b"Total analyses: 1" in client.get("/dashboard").data


def test_get_on_analyze_is_not_allowed(client):
    assert client.get("/analyze").status_code == 405
