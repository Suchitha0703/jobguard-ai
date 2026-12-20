import ipaddress
import re
from urllib.parse import urlparse

MAX_URL_LENGTH = 2048

SHORTENERS = {"bit.ly", "tinyurl.com", "t.co", "goo.gl", "is.gd", "cutt.ly", "rb.gy", "shorturl.at"}
SUSPICIOUS_TLDS = {"xyz", "top", "click", "work", "tk", "gq", "ml", "cf", "ga", "buzz", "icu", "cam"}
TWO_PART_SUFFIXES = {"co.in", "org.in", "net.in", "ac.in", "gov.in", "co.uk", "com.au", "co.nz", "com.br"}
UNSAFE_SCHEMES = ("javascript:", "data:", "file:", "vbscript:", "mailto:")


def normalize_url(raw):
    """Return (url, error). url is None when empty or invalid."""
    if not isinstance(raw, str) or not raw.strip():
        return None, None
    url = raw.strip()
    if len(url) > MAX_URL_LENGTH:
        return None, "The URL is unreasonably long."
    if re.search(r"[\s\x00-\x1f]", url):
        return None, "The URL contains spaces or control characters."
    if url.lower().startswith(UNSAFE_SCHEMES):
        return None, "The URL uses an unsafe scheme (not http or https)."
    if "://" not in url:
        url = "https://" + url
    parsed = urlparse(url)
    if parsed.scheme.lower() not in ("http", "https"):
        return None, "The URL uses an unsafe scheme (not http or https)."
    try:
        parsed.port
    except ValueError:
        return None, "The URL has an invalid port."
    if not parsed.hostname:
        return None, "The URL has no valid host name."
    return url, None


def _finding(fid, severity, evidence_type, message, detail):
    return {"id": fid, "severity": severity, "evidence_type": evidence_type,
            "message": message, "detail": detail}


def _registered_domain(host):
    labels = host.split(".")
    if len(labels) >= 3 and ".".join(labels[-2:]) in TWO_PART_SUFFIXES:
        return ".".join(labels[-3:]), 3
    return ".".join(labels[-2:]), 2


def analyze_url(raw_url):
    url, error = normalize_url(raw_url)
    if url is None and error is None:
        return {"module": "url_analyzer", "status": "skipped", "normalized_url": None, "findings": []}
    if error:
        return {"module": "url_analyzer", "status": "ok", "normalized_url": None, "findings": [
            _finding("URL_INVALID", "medium", "verified", error, str(raw_url)[:100])]}

    if url is None:
        return {"module": "url_analyzer", "status": "skipped", "normalized_url": None, "findings": []}

    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()
    findings = []

    if parsed.scheme.lower() == "http" and "http://" in url.lower():
        findings.append(_finding("URL_NO_HTTPS", "medium", "verified",
                                 "The link does not use HTTPS, so data you enter is not encrypted in transit.", url[:100]))
    if parsed.username is not None:
        findings.append(_finding("URL_USERINFO", "medium", "verified",
                                 "The link contains an '@' before the host, a trick used to disguise the real destination.",
                                 f"Real host is: {host}"))
    if parsed.port not in (None, 80, 443):
        findings.append(_finding("URL_ODD_PORT", "low", "verified",
                                 "The link uses an unusual port number.", f"port {parsed.port}"))
    if len(url) > 200:
        findings.append(_finding("URL_LONG", "low", "heuristic",
                                 "The link is unusually long.", f"{len(url)} characters"))

    is_numeric_host = bool(re.fullmatch(r"\d+|0x[0-9a-f]+", host))
    ip = None
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        pass

    if ip is not None or is_numeric_host:
        findings.append(_finding("URL_IP_HOST", "high", "verified",
                                 "The link uses a raw IP address instead of a domain name.", host))
        if ip is not None and not ip.is_global:
            findings.append(_finding("URL_PRIVATE_IP", "high", "verified",
                                     "The link points to a private or local address. JobGuard never connects to submitted links.",
                                     host))
        return {"module": "url_analyzer", "status": "ok", "normalized_url": url, "findings": findings}

    labels = host.split(".")
    registered, reg_len = _registered_domain(host)

    if registered in SHORTENERS or host in SHORTENERS:
        findings.append(_finding("URL_SHORTENER", "medium", "verified",
                                 "The link uses a URL shortener, which hides the real destination.", host))
    if any(label.startswith("xn--") for label in labels):
        findings.append(_finding("URL_PUNYCODE", "medium", "verified",
                                 "The domain uses punycode, which can disguise lookalike characters.", host))
    if len(labels) - reg_len >= 3:
        findings.append(_finding("URL_MANY_SUBDOMAINS", "low", "heuristic",
                                 "The domain has many subdomain levels, a pattern used to imitate real sites.", host))
    if host.count("-") >= 3:
        findings.append(_finding("URL_MANY_HYPHENS", "low", "heuristic",
                                 "The domain contains many hyphens.", host))
    if labels[-1] in SUSPICIOUS_TLDS:
        findings.append(_finding("URL_SUSPICIOUS_TLD", "low", "heuristic",
                                 "The domain ends in a suffix that is frequently abused. Many genuine sites also use it.",
                                 f".{labels[-1]}"))

    return {"module": "url_analyzer", "status": "ok", "normalized_url": url, "findings": findings}

