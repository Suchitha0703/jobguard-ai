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
    return client.post("/analyze", data={
        "csrf_token": token, "job_title": "Engineer", "description": "Build software."})


def test_theme_and_app_scripts_are_served(client):
    assert client.get("/static/js/theme.js").status_code == 200
    assert client.get("/static/js/app.js").status_code == 200


def test_pages_load_theme_and_app_scripts(client):
    html = client.get("/").get_data(as_text=True)
    assert "js/theme.js" in html and "js/app.js" in html
    assert 'id="themeToggle"' in html


def test_index_has_examples_counter_and_form_id(client):
    html = client.get("/").get_data(as_text=True)
    for marker in ('data-sample="low"', 'data-sample="medium"', 'data-sample="high"',
                   'id="descCount"', 'id="analyzeForm"'):
        assert marker in html


def test_result_page_has_gauge(client):
    html = analyze_once(client).get_data(as_text=True)
    assert 'class="gauge-value' in html
    assert "stroke-dasharray=" in html
    assert "data-count=" in html


def test_dashboard_has_live_counters_and_badges(client):
    analyze_once(client)
    html = client.get("/dashboard").get_data(as_text=True)
    assert 'data-level="Low"' in html
    assert "badge text-bg-" in html


def test_csp_still_forbids_inline_code(client):
    csp = client.get("/").headers["Content-Security-Policy"]
    assert "script-src 'self' https://cdn.jsdelivr.net" in csp
    assert "unsafe-inline" not in csp
