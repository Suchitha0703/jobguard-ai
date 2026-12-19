import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from detection.reputation_checker import check_url_reputation

POST = "detection.reputation_checker.requests.post"


def fake_response(status=200, payload=None, bad_json=False):
    resp = MagicMock()
    resp.status_code = status
    if bad_json:
        resp.json.side_effect = ValueError("bad json")
    else:
        resp.json.return_value = payload if payload is not None else {}
    return resp


def ids(result):
    return [f["id"] for f in result["findings"]]


def test_no_key_is_unavailable_and_makes_no_request(monkeypatch):
    monkeypatch.delenv("GOOGLE_SAFE_BROWSING_API_KEY", raising=False)
    with patch(POST) as post:
        r = check_url_reputation("https://example.com")
    assert r["status"] == "unavailable"
    post.assert_not_called()


def test_listed_url_is_high(monkeypatch):
    monkeypatch.setenv("GOOGLE_SAFE_BROWSING_API_KEY", "dummy")
    payload = {"matches": [{"threatType": "SOCIAL_ENGINEERING"}]}
    with patch(POST, return_value=fake_response(payload=payload)):
        r = check_url_reputation("https://example.com")
    assert ids(r) == ["URL_REPUTATION_LISTED"]
    assert r["findings"][0]["severity"] == "high"


def test_not_listed_is_info_only(monkeypatch):
    monkeypatch.setenv("GOOGLE_SAFE_BROWSING_API_KEY", "dummy")
    with patch(POST, return_value=fake_response(payload={})):
        r = check_url_reputation("https://example.com")
    assert r["status"] == "ok"
    assert ids(r) == ["URL_REPUTATION_NOT_LISTED"]
    assert r["findings"][0]["severity"] == "info"


def test_timeout_is_unavailable_and_hides_key(monkeypatch):
    monkeypatch.setenv("GOOGLE_SAFE_BROWSING_API_KEY", "secret-key-123")
    with patch(POST, side_effect=requests.exceptions.Timeout("took too long secret-key-123")):
        r = check_url_reputation("https://example.com")
    assert r["status"] == "unavailable"
    assert "secret-key-123" not in str(r)


def test_http_error_is_unavailable(monkeypatch):
    monkeypatch.setenv("GOOGLE_SAFE_BROWSING_API_KEY", "dummy")
    with patch(POST, return_value=fake_response(status=403)):
        r = check_url_reputation("https://example.com")
    assert r["status"] == "unavailable"


def test_bad_json_is_unavailable(monkeypatch):
    monkeypatch.setenv("GOOGLE_SAFE_BROWSING_API_KEY", "dummy")
    with patch(POST, return_value=fake_response(bad_json=True)):
        r = check_url_reputation("https://example.com")
    assert r["status"] == "unavailable"


def test_invalid_url_skipped_without_request(monkeypatch):
    monkeypatch.setenv("GOOGLE_SAFE_BROWSING_API_KEY", "dummy")
    with patch(POST) as post:
        r = check_url_reputation("javascript:alert(1)")
    assert r["status"] == "skipped"
    post.assert_not_called()


def test_private_ip_never_sent(monkeypatch):
    monkeypatch.setenv("GOOGLE_SAFE_BROWSING_API_KEY", "dummy")
    with patch(POST) as post:
        r = check_url_reputation("http://127.0.0.1/admin")
    assert r["status"] == "skipped"
    post.assert_not_called()
