import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from detection import pipeline

REP_UNAVAILABLE = {"module": "reputation_checker", "status": "unavailable", "findings": [], "note": "no key"}


def ml(score, status="ok"):
    return {"module": "ml_model", "status": status, "score": score, "top_terms": [], "note": ""}


@pytest.fixture(autouse=True)
def no_external_calls(monkeypatch):
    monkeypatch.setattr(pipeline, "predict_text", lambda title, desc: ml(0.05))
    monkeypatch.setattr(pipeline, "check_url_reputation", lambda url: REP_UNAVAILABLE)


def test_empty_form_returns_errors():
    r = pipeline.analyze_posting({})
    assert r["ok"] is False and r["errors"]


def test_non_dict_and_non_string_values_do_not_crash():
    assert pipeline.analyze_posting(None)["ok"] is False
    assert pipeline.analyze_posting({"job_title": 123, "description": None})["ok"] is False


def test_clean_posting_is_low():
    r = pipeline.analyze_posting({
        "job_title": "Python Developer",
        "company_name": "Acme",
        "description": "We are hiring a Python developer. Apply through our careers page.",
        "recruiter_email": "hr@acme.com",
        "company_website": "https://acme.com",
        "application_url": "https://acme.com/careers",
    })
    assert r["ok"] is True
    assert r["assessment"]["risk_level"] == "Low"
    assert r["assessment"]["risk_score"] == 0


def test_scam_style_posting_is_high(monkeypatch):
    monkeypatch.setattr(pipeline, "predict_text", lambda title, desc: ml(0.7))
    r = pipeline.analyze_posting({
        "job_title": "Data Entry Assistant",
        "company_name": "Acme Technologies",
        "description": "Pay a registration fee of Rs 2000 to confirm. 100% job guarantee.",
        "recruiter_email": "recruiter@gmail.com",
    })
    assert r["assessment"]["risk_level"] == "High"


def test_unavailable_model_is_listed_as_not_checked(monkeypatch):
    monkeypatch.setattr(pipeline, "predict_text",
                        lambda title, desc: {**ml(None, "unavailable"), "score": None})
    r = pipeline.analyze_posting({"job_title": "Engineer", "description": "Build software."})
    assert "ml_model" in r["assessment"]["not_checked"]


def test_reputation_only_called_for_provided_urls(monkeypatch):
    calls = []

    def fake(url):
        calls.append(url)
        return REP_UNAVAILABLE

    monkeypatch.setattr(pipeline, "check_url_reputation", fake)
    pipeline.analyze_posting({"job_title": "Engineer", "description": "Build software."})
    assert calls == []
    pipeline.analyze_posting({"job_title": "Engineer", "application_url": "https://acme.com/apply"})
    assert calls == ["https://acme.com/apply"]


def test_oversized_description_is_truncated_with_warning():
    r = pipeline.analyze_posting({"job_title": "Engineer", "description": "x" * 100000})
    assert len(r["input"]["description"]) == pipeline.FIELD_LIMITS["description"]
    assert r["warnings"]


def test_control_characters_are_removed():
    r = pipeline.analyze_posting({"job_title": "Dev\x00eloper\x07", "description": "Build software."})
    assert r["input"]["job_title"] == "Developer"
