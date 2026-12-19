import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from detection.email_analyzer import analyze_email


def ids(result):
    return [f["id"] for f in result["findings"]]


def test_empty_and_none_skipped():
    assert analyze_email("")["status"] == "skipped"
    assert analyze_email(None)["status"] == "skipped"


def test_corporate_email_clean():
    assert analyze_email("hr@example.com")["findings"] == []


def test_freemail_is_low_severity():
    r = analyze_email("recruiter@gmail.com")
    assert ids(r) == ["EMAIL_FREEMAIL"]
    assert r["findings"][0]["severity"] == "low"


def test_disposable():
    assert "EMAIL_DISPOSABLE" in ids(analyze_email("hr@mailinator.com"))


def test_invalid_formats():
    for bad in ["not-an-email", "a@@b.com", "a b@x.com", "user@nodot", "user@-bad.com", "@example.com"]:
        assert "EMAIL_INVALID" in ids(analyze_email(bad)), bad


def test_normalizes_case():
    assert analyze_email("HR@Example.COM")["normalized_email"] == "hr@example.com"


def test_punycode_domain():
    assert "EMAIL_PUNYCODE" in ids(analyze_email("hr@xn--pple-43d.com"))


def test_suspicious_tld():
    assert "EMAIL_SUSPICIOUS_TLD" in ids(analyze_email("hr@company.xyz"))


def test_two_part_suffix_clean():
    assert analyze_email("hr@tcs.co.in")["findings"] == []


def test_digit_letter_mix():
    assert "EMAIL_DIGIT_MIX" in ids(analyze_email("hr@c0mpany.com"))


def test_returns_domain_and_flag():
    r = analyze_email("x@yahoo.com")
    assert r["domain"] == "yahoo.com"
    assert r["is_freemail"] is True


def test_many_hyphens():
    assert "EMAIL_MANY_HYPHENS" in ids(analyze_email("hr@a-b-c-d.com"))
