import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import create_app
from detection import pipeline

TOKEN_RE = re.compile(r'name="csrf_token" value="([^"]+)"')
REP = {"module": "reputation_checker", "status": "unavailable", "findings": [], "note": "test"}


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(pipeline, "check_url_reputation", lambda url: REP)
    app = create_app({"TESTING": True, "SECRET_KEY": "test-secret", "DATABASE": str(tmp_path / "t.db")})
    return app.test_client()


def analyze_once(client):
    token = TOKEN_RE.search(client.get("/").get_data(as_text=True)).group(1)
    client.post("/analyze", data={"csrf_token": token, "job_title": "Engineer", "description": "Build software."})


def test_api_stats_returns_zero_counts_when_empty(client):
    r = client.get("/api/stats")
    assert r.status_code == 200
    assert r.get_json() == {"total": 0, "by_level": {"Low": 0, "Medium": 0, "High": 0}}


def test_api_stats_counts_after_analysis_and_exposes_no_text(client):
    analyze_once(client)
    r = client.get("/api/stats")
    data = r.get_json()
    assert data["total"] == 1
    assert sum(data["by_level"].values()) == 1
    assert "Engineer" not in r.get_data(as_text=True)


def test_dashboard_hides_chart_when_empty_and_shows_it_with_data(client):
    assert b"riskChart" not in client.get("/dashboard").data
    analyze_once(client)
    html = client.get("/dashboard").get_data(as_text=True)
    assert "riskChart" in html
    assert re.search(r"chart\.js@\d+\.\d+\.\d+/dist/", html)
    assert "static/js/dashboard.js" in html


def test_dashboard_js_served_and_has_no_inline_code_on_page(client):
    assert client.get("/static/js/dashboard.js").status_code == 200
    analyze_once(client)
    html = client.get("/dashboard").get_data(as_text=True)
    assert " style=" not in html
    assert not re.search(r"<script(?![^>]*\bsrc=)", html)
