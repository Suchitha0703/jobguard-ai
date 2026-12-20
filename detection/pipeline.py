import re

from detection.company_analyzer import analyze_company
from detection.email_analyzer import analyze_email
from detection.reputation_checker import check_url_reputation
from detection.risk_engine import assess_risk
from detection.text_analyzer import analyze_text
from detection.url_analyzer import analyze_url
from ml_model.predict import predict_text

FIELD_LIMITS = {
    "job_title": 200,
    "company_name": 200,
    "description": 20000,
    "salary": 100,
    "recruiter_email": 254,
    "company_website": 2048,
    "application_url": 2048,
}
SINGLE_LINE_FIELDS = {"job_title", "company_name", "salary", "recruiter_email", "company_website", "application_url"}
CONTROL_CHARS = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def clean_form(form):
    """Return (cleaned_dict, warnings). Every field is always a string."""
    cleaned, warnings = {}, []
    source = form if isinstance(form, dict) else {}
    for field, limit in FIELD_LIMITS.items():
        value = source.get(field, "")
        value = value if isinstance(value, str) else ""
        value = CONTROL_CHARS.sub("", value).strip()
        if field in SINGLE_LINE_FIELDS:
            value = " ".join(value.split())
        if len(value) > limit:
            value = value[:limit]
            warnings.append(f"The {field.replace('_', ' ')} was longer than {limit} characters and was shortened.")
        cleaned[field] = value
    return cleaned, warnings


def _check_reputation(urls):
    """Check each distinct URL and merge the answers into one module result."""
    seen, results = set(), []
    for url in urls:
        if url and url not in seen:
            seen.add(url)
            results.append(check_url_reputation(url))

    base = {"module": "reputation_checker", "findings": [], "note": ""}
    if not results:
        return {**base, "status": "skipped", "note": "No URL to check."}

    ok = [r for r in results if r.get("status") == "ok"]
    if ok:
        note = "Some links could not be checked." if len(ok) < len(results) else ""
        return {**base, "status": "ok", "findings": [f for r in ok for f in r["findings"]], "note": note}

    unavailable = any(r.get("status") == "unavailable" for r in results)
    return {**base, "status": "unavailable" if unavailable else "skipped", "note": results[0].get("note", "")}


def analyze_posting(form):
    data, warnings = clean_form(form)

    if not data["job_title"] and not data["description"]:
        return {"ok": False, "errors": ["Enter at least a job title or a job description."],
                "warnings": warnings}

    text_res = analyze_text(data["job_title"], data["description"], data["salary"])
    url_res = analyze_url(data["application_url"])
    email_res = analyze_email(data["recruiter_email"])
    company_res = analyze_company(data["company_name"], data["company_website"], data["recruiter_email"])
    rep_res = _check_reputation([data["application_url"], data["company_website"]])
    ml_res = predict_text(data["job_title"], data["description"])

    results = [text_res, url_res, email_res, company_res, rep_res]
    assessment = assess_risk(results, ml_score=ml_res.get("score"))

    modules = {r["module"]: r["status"] for r in results}
    modules["ml_model"] = ml_res.get("status", "unavailable")

    return {
        "ok": True,
        "input": data,
        "warnings": warnings,
        "assessment": assessment,
        "ml": ml_res,
        "modules": modules,
    }
