import re
import sys
from pathlib import Path
from unittest.mock import patch

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import create_app
from detection import pipeline

TOKEN_RE = re.compile(r'name="csrf_token" value="([^"]+)"')
REP_OFF = {"module": "reputation_checker", "status": "unavailable", "findings": [], "note": "test"}
REP_LISTED = {
    "module": "reputation_checker", "status": "ok", "note": "",
    "findings": [{"id": "URL_REPUTATION_LISTED", "severity": "high", "evidence_type": "verified",
                  "message": "Listed as unsafe.", "detail": "SOCIAL_ENGINEERING"}],
}


def ml(score):
    return lambda title, desc: {"module": "ml_model", "status": "ok", "score": score, "top_terms": [], "note": ""}


@pytest.fixture(autouse=True)
def isolated(monkeypatch):
    monkeypatch.setattr(pipeline, "predict_text", ml(0.05))
    monkeypatch.setattr(pipeline, "check_url_reputation", lambda url: REP_OFF)


def signal_ids(result):
    return [f["id"] for f in result["assessment"]["findings"]]


SCAM_FORM = {
    "job_title": "Data Entry Assistant",
    "company_name": "Acme Technologies",
    "description": "Pay a registration fee of Rs 2000 to confirm. 100% job guarantee.",
    "recruiter_email": "recruiter@gmail.com",
}


def test_legitimate_posting_is_low():
    r = pipeline.analyze_posting({
        "job_title": "Backend Engineer", "company_name": "Acme",
        "description": "We are hiring a backend engineer. Apply through our careers page.",
        "salary": "8-12 LPA", "recruiter_email": "hr@acme.com",
        "company_website": "https://acme.com", "application_url": "https://acme.com/careers",
    })
    assert r["ok"] and r["assessment"]["risk_level"] == "Low"


def test_fraudulent_posting_is_high(monkeypatch):
    monkeypatch.setattr(pipeline, "predict_text", ml(0.7))
    r = pipeline.analyze_posting(SCAM_FORM)
    assert r["assessment"]["risk_level"] == "High"
    assert "TXT_UPFRONT_FEE" in signal_ids(r)


def test_ambiguous_posting_is_visible_but_not_high():
    r = pipeline.analyze_posting({
        "job_title": "Accounts Executive", "company_name": "Sharma and Co",
        "description": "Share your PAN card details with HR after selection during onboarding for payroll.",
    })
    assert "TXT_SENSITIVE_DATA" in signal_ids(r)
    assert r["assessment"]["risk_level"] != "High"


def test_missing_fields_still_work():
    only_title = pipeline.analyze_posting({"job_title": "Engineer"})
    only_description = pipeline.analyze_posting({"description": "Build software."})
    blank = pipeline.analyze_posting({"job_title": "   ", "description": "\n\t "})
    assert only_title["ok"] and only_description["ok"]
    assert blank["ok"] is False


def test_verified_reputation_listing_makes_high_even_when_text_is_clean(monkeypatch):
    monkeypatch.setattr(pipeline, "check_url_reputation", lambda url: REP_LISTED)
    r = pipeline.analyze_posting({
        "job_title": "Engineer", "description": "Build software.",
        "application_url": "https://example.com/apply",
    })
    assert r["assessment"]["risk_level"] == "High"
    assert r["assessment"]["risk_score"] == 60


@pytest.mark.parametrize("url", [
    "javascript:alert(1)", "http://127.0.0.1/admin", "http://192.168.1.5/apply", "https://exa mple.com",
])
def test_unsafe_urls_never_reach_the_network(url, monkeypatch):
    monkeypatch.undo()
    monkeypatch.setattr(pipeline, "predict_text", ml(0.05))
    monkeypatch.setenv("GOOGLE_SAFE_BROWSING_API_KEY", "dummy")
    with patch("detection.reputation_checker.requests.post") as post:
        r = pipeline.analyze_posting({"job_title": "Engineer", "application_url": url})
    post.assert_not_called()
    assert r["ok"] is True


@pytest.mark.parametrize("email", [
    "HR@Company.COM", "  hr@company.com  ", "not-an-email", "a@b",
    "hr@xn--pple-43d.com", "x@mailinator.com",
])
def test_email_formats_never_crash(email):
    r = pipeline.analyze_posting({"job_title": "Engineer", "description": "Build.", "recruiter_email": email})
    assert r["ok"] is True
    if email in ("not-an-email", "a@b"):
        assert "EMAIL_INVALID" in signal_ids(r)


def test_full_web_flow_saves_and_updates_dashboard(tmp_path, monkeypatch):
    monkeypatch.setattr(pipeline, "predict_text", ml(0.7))
    app = create_app({"TESTING": True, "SECRET_KEY": "test-secret", "DATABASE": str(tmp_path / "t.db")})
    client = app.test_client()
    token = TOKEN_RE.search(client.get("/").get_data(as_text=True)).group(1)

    r = client.post("/analyze", data={"csrf_token": token, **SCAM_FORM})
    assert r.status_code == 200 and b"High risk" in r.data

    assert b"Total analyses: 1" in client.get("/dashboard").data
    assert client.get("/api/stats").get_json()["by_level"]["High"] == 1
