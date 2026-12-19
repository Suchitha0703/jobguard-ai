import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from detection import risk_engine
from detection.risk_engine import assess_risk, _level


def f(fid, severity, evidence_type="heuristic"):
    return {"id": fid, "severity": severity, "evidence_type": evidence_type, "message": "m", "detail": "d"}


def res(module, *findings, status="ok"):
    return {"module": module, "status": status, "findings": list(findings)}


def ids(result):
    return [x["id"] for x in result["findings"]]


def test_no_findings_is_low_zero():
    r = assess_risk([res("text_analyzer")], ml_score=0.05)
    assert r["risk_score"] == 0 and r["risk_level"] == "Low"


def test_info_findings_carry_no_points():
    r = assess_risk([res("company_analyzer", f("CO_WEBSITE_UNVERIFIED", "info", "verified"))], ml_score=0.0)
    assert r["risk_score"] == 0


def test_overlapping_fee_rules_counted_once():
    r = assess_risk([res("text_analyzer", f("TXT_UPFRONT_FEE", "high"), f("TXT_CERTIFICATE_FEE", "medium"))])
    assert r["risk_score"] == 15


def test_multiple_modules_reach_high():
    results = [
        res("text_analyzer", f("TXT_UPFRONT_FEE", "high"), f("TXT_GUARANTEED_JOB", "medium")),
        res("email_analyzer", f("EMAIL_FREEMAIL", "low")),
    ]
    r = assess_risk(results, ml_score=0.7)
    assert r["risk_score"] == 46 and r["risk_level"] == "High"


def test_single_module_cannot_set_high(monkeypatch):
    monkeypatch.setitem(risk_engine.MODULE_CAPS, "text_analyzer", 100)
    r = assess_risk([res("text_analyzer", f("A", "high"), f("B", "high"), f("C", "high"), f("D", "high"))])
    assert r["risk_level"] == "Medium"
    assert r["risk_score"] <= 44
    assert r["notes"]


def test_verified_reputation_listing_sets_high_alone():
    r = assess_risk([res("reputation_checker", f("URL_REPUTATION_LISTED", "high", "verified"))])
    assert r["risk_level"] == "High" and r["risk_score"] == 60


def test_score_is_clamped_to_100():
    results = [
        res("reputation_checker", f("URL_REPUTATION_LISTED", "high", "verified")),
        res("text_analyzer", f("A", "high"), f("B", "high"), f("C", "high"), f("D", "high")),
        res("url_analyzer", f("E", "high"), f("F", "high")),
    ]
    assert assess_risk(results, ml_score=0.9)["risk_score"] == 100


def test_unavailable_and_skipped_modules_are_not_scored():
    results = [res("reputation_checker", status="unavailable"), res("url_analyzer", status="skipped")]
    r = assess_risk(results, ml_score=None)
    assert r["risk_score"] == 0
    assert set(r["not_checked"]) == {"reputation_checker", "url_analyzer", "ml_model"}


def test_ml_medium_adds_points_and_is_labelled_model():
    r = assess_risk([], ml_score=0.35)
    assert "ML_MEDIUM" in ids(r) and r["risk_score"] == 10
    assert r["evidence_summary"]["model"] == 1


def test_invalid_ml_score_is_treated_as_unavailable():
    r = assess_risk([], ml_score=7)
    assert "ml_model" in r["not_checked"]


def test_level_boundaries():
    assert _level(19) == "Low"
    assert _level(20) == "Medium"
    assert _level(44) == "Medium"
    assert _level(45) == "High"


def test_output_has_recommendations_and_disclaimer():
    r = assess_risk([], ml_score=0.1)
    assert r["recommendations"] and "not a probability" in r["disclaimer"]
