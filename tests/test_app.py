import sys
from pathlib import Path

import pytest
from flask_wtf.csrf import generate_csrf

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import create_app


@pytest.fixture
def app():
    application = create_app({"TESTING": True, "SECRET_KEY": "test-secret"})
    application.add_url_rule("/_token", "token", lambda: generate_csrf())
    application.add_url_rule("/_probe", "probe", lambda: "ok", methods=["POST"])
    return application


@pytest.fixture
def client(app):
    return app.test_client()


def test_home_page_ok(client):
    r = client.get("/")
    assert r.status_code == 200
    assert b"JobGuard AI" in r.data


def test_security_headers_present(client):
    h = client.get("/").headers
    assert "default-src 'self'" in h["Content-Security-Policy"]
    assert h["X-Content-Type-Options"] == "nosniff"
    assert h["X-Frame-Options"] == "DENY"


def test_post_without_csrf_token_is_rejected(client):
    assert client.post("/_probe").status_code == 400


def test_post_with_csrf_token_is_accepted(client):
    token = client.get("/_token").get_data(as_text=True)
    r = client.post("/_probe", headers={"X-CSRFToken": token})
    assert r.status_code == 200


def test_cookie_and_debug_settings(app):
    assert app.config["SESSION_COOKIE_HTTPONLY"] is True
    assert app.config["SESSION_COOKIE_SAMESITE"] == "Lax"
    assert app.debug is False
