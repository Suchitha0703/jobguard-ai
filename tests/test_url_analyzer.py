import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from detection.url_analyzer import analyze_url


def ids(result):
    return [f["id"] for f in result["findings"]]


def test_empty_is_skipped():
    assert analyze_url("")["status"] == "skipped"
    assert analyze_url(None)["status"] == "skipped"


def test_clean_https_url_has_no_findings():
    assert analyze_url("https://careers.example.com/apply")["findings"] == []


def test_missing_scheme_is_normalized():
    r = analyze_url("careers.example.com/apply")
    assert r["normalized_url"] == "https://careers.example.com/apply"
    assert r["findings"] == []


def test_http_is_flagged():
    assert "URL_NO_HTTPS" in ids(analyze_url("http://careers.example.com/apply"))


def test_ip_host_is_flagged():
    assert "URL_IP_HOST" in ids(analyze_url("http://203.0.113.10/apply"))


def test_private_ip_is_flagged():
    r = analyze_url("http://127.0.0.1/admin")
    assert "URL_PRIVATE_IP" in ids(r)


def test_integer_ip_is_flagged():
    assert "URL_IP_HOST" in ids(analyze_url("http://3232235777/apply"))


def test_unsafe_scheme_rejected():
    assert "URL_INVALID" in ids(analyze_url("javascript:alert(1)"))


def test_userinfo_trick():
    assert "URL_USERINFO" in ids(analyze_url("https://google.com@evil.example/apply"))


def test_shortener():
    assert "URL_SHORTENER" in ids(analyze_url("https://bit.ly/abc123"))


def test_punycode():
    assert "URL_PUNYCODE" in ids(analyze_url("https://xn--pple-43d.com/jobs"))


def test_many_subdomains():
    assert "URL_MANY_SUBDOMAINS" in ids(analyze_url("https://login.verify.secure.careers.example.com"))


def test_spaces_rejected():
    assert "URL_INVALID" in ids(analyze_url("https://exa mple.com"))


def test_two_part_suffix_not_counted_as_subdomain():
    assert "URL_MANY_SUBDOMAINS" not in ids(analyze_url("https://careers.tcs.co.in/apply"))
