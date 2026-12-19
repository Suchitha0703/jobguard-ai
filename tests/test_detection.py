import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from detection.text_analyzer import analyze_text


def ids(result):
    return [f["id"] for f in result["findings"]]


def test_flags_registration_fee():
    r = analyze_text(description="Selected candidates must pay a registration fee of Rs. 2000.")
    assert "TXT_UPFRONT_FEE" in ids(r)


def test_negated_fee_not_flagged():
    r = analyze_text(description="There is no registration fee for applicants.")
    assert "TXT_UPFRONT_FEE" not in ids(r)


def test_guaranteed_job():
    r = analyze_text(description="Join our course with 100% job guarantee.")
    assert "TXT_GUARANTEED_JOB" in ids(r)


def test_sensitive_data_request():
    r = analyze_text(description="Please send your Aadhaar and bank details to confirm.")
    assert "TXT_SENSITIVE_DATA" in ids(r)


def test_clean_posting_has_no_findings():
    r = analyze_text(description="We are hiring a Python developer. Apply with your resume through our careers page.")
    assert r["findings"] == []


def test_empty_text_is_skipped():
    assert analyze_text()["status"] == "skipped"