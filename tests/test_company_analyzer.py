import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from detection.company_analyzer import analyze_company


def ids(result):
    return [f["id"] for f in result["findings"]]


def test_all_missing_is_skipped():
    assert analyze_company("", "", "")["status"] == "skipped"
    assert analyze_company(None, None, None)["status"] == "skipped"


def test_consistent_company_has_no_findings():
    r = analyze_company("Acme Technologies Pvt Ltd", "https://www.acme.com", "hr@acme.com")
    assert r["findings"] == []


def test_email_website_mismatch():
    r = analyze_company("Acme", "https://acme.com", "hr@other-firm.com")
    assert "CO_EMAIL_WEBSITE_MISMATCH" in ids(r)


def test_freemail_not_treated_as_mismatch():
    r = analyze_company("Acme", "https://acme.com", "hr@gmail.com")
    assert "CO_EMAIL_WEBSITE_MISMATCH" not in ids(r)


def test_lookalike_domain():
    r = analyze_company("Infosys", "https://infosis.com", "")
    assert "CO_LOOKALIKE_DOMAIN" in ids(r)


def test_unrelated_domain_is_low():
    r = analyze_company("Acme", "https://zebra-hiring.com", "")
    found = [f for f in r["findings"] if f["id"] == "CO_NAME_DOMAIN_MISMATCH"]
    assert found and found[0]["severity"] == "low"


def test_missing_website_is_info_not_penalty():
    r = analyze_company("Acme", "", "hr@acme.com")
    found = [f for f in r["findings"] if f["id"] == "CO_WEBSITE_UNVERIFIED"]
    assert found and found[0]["severity"] == "info"


def test_http_website_flagged():
    r = analyze_company("Acme", "http://acme.com", "")
    assert "CO_WEBSITE_NO_HTTPS" in ids(r)


def test_missing_name_is_info():
    r = analyze_company("", "https://acme.com", "hr@acme.com")
    assert "CO_NAME_MISSING" in ids(r)


def test_two_part_suffix_matches():
    r = analyze_company("TCS", "https://tcs.co.in", "hr@tcs.co.in")
    assert r["findings"] == []
