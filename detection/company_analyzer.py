import re

from detection.url_analyzer import _finding, _registered_domain, analyze_url
from detection.email_analyzer import analyze_email

LEGAL_SUFFIXES = {"pvt", "ltd", "limited", "inc", "llc", "corp", "corporation", "llp", "co", "company", "private", "technologies", "technology", "solutions", "services", "group", "india"}


def _name_key(company):
    """Lowercase alphanumeric key from a company name, without legal suffixes."""
    words = re.findall(r"[a-z0-9]+", company.lower())
    core = [w for w in words if w not in LEGAL_SUFFIXES] or words
    return "".join(core)


def _edit_distance(a, b):
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def _domain_core(registered):
    return registered.split(".")[0]


def analyze_company(company_name, website, email):
    findings = []
    notes = []

    name = company_name.strip() if isinstance(company_name, str) else ""
    url_res = analyze_url(website)
    email_res = analyze_email(email)

    site_registered = None
    if url_res["normalized_url"]:
        from urllib.parse import urlparse
        host = urlparse(url_res["normalized_url"]).hostname.lower()
        site_registered, _ = _registered_domain(host)
        if url_res["normalized_url"].lower().startswith("http://") and "http://" in str(website).lower():
            findings.append(_finding("CO_WEBSITE_NO_HTTPS", "medium", "verified",
                                     "The company website was given as an http:// link (no HTTPS).",
                                     url_res["normalized_url"][:100]))

    email_domain = email_res["domain"]
    email_registered = None
    if email_domain and not email_res["is_freemail"]:
        email_registered, _ = _registered_domain(email_domain)

    if not name:
        notes.append("Company name not provided, so name-to-domain checks were skipped.")
        findings.append(_finding("CO_NAME_MISSING", "info", "verified",
                                 "No company name was given, so the company could not be compared with its website or email.",
                                 ""))
    if not site_registered:
        notes.append("Company website not provided or invalid.")
        findings.append(_finding("CO_WEBSITE_UNVERIFIED", "info", "verified",
                                 "No usable company website was given. This is unverified, not suspicious by itself.",
                                 ""))

    # name vs website
    if name and site_registered:
        key = _name_key(name)
        core = _domain_core(site_registered)
        if key and core:
            if key == core or key in core or core in key:
                pass  # consistent
            else:
                dist = _edit_distance(key, core)
                if 0 < dist <= 2 and len(key) >= 5:
                    findings.append(_finding("CO_LOOKALIKE_DOMAIN", "medium", "heuristic",
                                             "The website domain is very close to, but not the same as, the company name, "
                                             "a pattern used by lookalike sites.", f"{name} vs {site_registered}"))
                else:
                    findings.append(_finding("CO_NAME_DOMAIN_MISMATCH", "low", "heuristic",
                                             "The website domain does not resemble the company name. "
                                             "Many genuine brands use different domains, so this alone proves nothing.",
                                             f"{name} vs {site_registered}"))

    # email vs website
    if email_registered and site_registered and email_registered != site_registered:
        findings.append(_finding("CO_EMAIL_WEBSITE_MISMATCH", "medium", "heuristic",
                                 "The recruiter's email domain differs from the company website domain.",
                                 f"{email_registered} vs {site_registered}"))

    # email vs company name (when no website)
    if name and email_registered and not site_registered:
        key = _name_key(name)
        core = _domain_core(email_registered)
        if key and core and not (key == core or key in core or core in key):
            findings.append(_finding("CO_EMAIL_NAME_MISMATCH", "low", "heuristic",
                                     "The recruiter's email domain does not resemble the company name.",
                                     f"{name} vs {email_registered}"))

    status = "skipped" if not name and not site_registered and not email_registered else "ok"
    return {"module": "company_analyzer", "status": status, "findings": findings, "notes": notes}
