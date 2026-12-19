import os

import requests
from dotenv import load_dotenv

from detection.url_analyzer import _finding, analyze_url, normalize_url

load_dotenv()

ENDPOINT = "https://safebrowsing.googleapis.com/v4/threatMatches:find"
TIMEOUT_SECONDS = 5
THREAT_TYPES = ["MALWARE", "SOCIAL_ENGINEERING", "UNWANTED_SOFTWARE", "POTENTIALLY_HARMFUL_APPLICATION"]


def _result(status, findings, note=""):
    return {"module": "reputation_checker", "status": status, "findings": findings, "note": note}


def check_url_reputation(raw_url):
    url, _error = normalize_url(raw_url)
    if url is None:
        return _result("skipped", [], "No valid URL to check.")

    local_ids = [f["id"] for f in analyze_url(url)["findings"]]
    if "URL_PRIVATE_IP" in local_ids:
        return _result("skipped", [], "Private or local addresses are never sent to external services.")

    api_key = os.getenv("GOOGLE_SAFE_BROWSING_API_KEY", "").strip()
    if not api_key:
        return _result("unavailable", [], "No Safe Browsing API key is configured.")

    body = {
        "client": {"clientId": "jobguard-ai", "clientVersion": "1.0"},
        "threatInfo": {
            "threatTypes": THREAT_TYPES,
            "platformTypes": ["ANY_PLATFORM"],
            "threatEntryTypes": ["URL"],
            "threatEntries": [{"url": url}],
        },
    }

    try:
        resp = requests.post(
            ENDPOINT,
            json=body,
            headers={"x-goog-api-key": api_key},
            timeout=TIMEOUT_SECONDS,
            allow_redirects=False,
        )
    except requests.RequestException:
        return _result("unavailable", [], "The reputation service could not be reached.")

    if resp.status_code != 200:
        return _result("unavailable", [], f"The reputation service returned HTTP {resp.status_code}.")

    try:
        data = resp.json()
    except ValueError:
        return _result("unavailable", [], "The reputation service returned an unreadable response.")

    matches = data.get("matches", []) if isinstance(data, dict) else []
    if matches:
        types = sorted({m.get("threatType", "UNKNOWN") for m in matches if isinstance(m, dict)})
        finding = _finding(
            "URL_REPUTATION_LISTED", "high", "verified",
            "Google Safe Browsing lists this link as unsafe.", ", ".join(types))
        return _result("ok", [finding])

    finding = _finding(
        "URL_REPUTATION_NOT_LISTED", "info", "verified",
        "Google Safe Browsing did not list this link. This does not prove it is safe: "
        "new malicious sites are often not listed yet.", url[:100])
    return _result("ok", [finding])
