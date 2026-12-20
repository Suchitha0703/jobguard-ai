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


def token(client):
    return TOKEN_RE.search(client.get("/").get_data(as_text=True)).group(1)


def assert_no_inline_code(html):
    assert " style=" not in html
    assert not re.search(r"<script(?![^>]*\bsrc=)", html)
    assert not re.search(r"\son(click|load|error)=", html)


def test_static_assets_served(client):
    assert client.get("/static/css/app.css").status_code == 200
    assert client.get("/static/images/logo.svg").status_code == 200


def test_index_has_no_inline_script_or_style(client):
    assert_no_inline_code(client.get("/").get_data(as_text=True))


def test_result_and_dashboard_have_no_inline_script_or_style(client):
    r = client.post("/analyze", data={
        "csrf_token": token(client),
        "job_title": "Engineer",
        "description": "Build software.",
    })
    assert r.status_code == 200
    assert_no_inline_code(r.get_data(as_text=True))
    assert_no_inline_code(client.get("/dashboard").get_data(as_text=True))


def test_bootstrap_is_pinned_to_exact_version(client):
    html = client.get("/").get_data(as_text=True)
    assert re.search(r"bootstrap@\d+\.\d+\.\d+/dist/css/bootstrap\.min\.css", html)
