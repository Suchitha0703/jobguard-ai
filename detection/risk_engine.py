SEVERITY_POINTS = {"info": 0, "low": 3, "medium": 8, "high": 15}
POINTS_OVERRIDE = {"URL_REPUTATION_LISTED": 60}
MODULE_CAPS = {
    "text_analyzer": 40,
    "url_analyzer": 30,
    "email_analyzer": 15,
    "company_analyzer": 20,
    "reputation_checker": 60,
}
DEFAULT_CAP = 20

ML_MEDIUM_THRESHOLD = 0.3
ML_HIGH_THRESHOLD = 0.6
ML_POINTS = {"medium": 10, "high": 20}

OVERLAP_GROUPS = [{"TXT_UPFRONT_FEE", "TXT_CERTIFICATE_FEE"}]

LOW_MAX = 19
MEDIUM_MAX = 44

DISCLAIMER = (
    "This score is a heuristic risk indicator, not a probability. It cannot prove that an "
    "opportunity is genuine or fraudulent. Always verify the employer independently."
)

RECOMMENDATIONS = {
    "Low": [
        "Few warning signs were found by the checks that ran. Read any listed warning signs carefully, because Low is not a guarantee.",
        "Verify the employer on its official website and careers page before sharing personal documents.",
        "Never pay any fee to get a job, internship, or certificate.",
    ],
    "Medium": [
        "Some warning signs were found. Verify the company independently before continuing.",
        "Find the company's official website yourself (do not use links from the posting) and check that the opportunity is listed there.",
        "Do not pay any fee, and do not share Aadhaar, PAN, or bank details at this stage.",
        "Contact the company using details from its official website to confirm the recruiter's identity.",
    ],
    "High": [
        "Several warning signs were found. Treat this opportunity with strong caution.",
        "Do not pay money, share identity or banking documents, or click the application link.",
        "Confirm the opportunity directly with the company through its official website or phone number.",
        "If you have already paid or shared documents, contact your bank and report it at cybercrime.gov.in or helpline 1930.",
    ],
}


def _level(score):
    if score <= LOW_MAX:
        return "Low"
    if score <= MEDIUM_MAX:
        return "Medium"
    return "High"


def _score_findings(findings):
    """Return [[finding, points], ...] with overlapping findings counted once."""
    scored = [[f, POINTS_OVERRIDE.get(f["id"], SEVERITY_POINTS.get(f["severity"], 0))]
              for f in findings]
    for group in OVERLAP_GROUPS:
        members = [i for i, (f, _) in enumerate(scored) if f["id"] in group]
        if len(members) > 1:
            keep = max(members, key=lambda i: scored[i][1])
            for i in members:
                if i != keep:
                    scored[i][1] = 0
    return scored


def _ml_result(ml_score):
    """Return (finding_or_None, points). None means the model was not available."""
    valid = isinstance(ml_score, (int, float)) and not isinstance(ml_score, bool) and 0 <= ml_score <= 1
    if not valid:
        return None, 0
    if ml_score >= ML_HIGH_THRESHOLD:
        return {"id": "ML_HIGH", "severity": "high", "evidence_type": "model",
                "message": "The text resembles fraudulent postings the model learned from an older public dataset. "
                           "This is a statistical pattern match, not verified evidence.",
                "detail": f"model score {ml_score:.2f}"}, ML_POINTS["high"]
    if ml_score >= ML_MEDIUM_THRESHOLD:
        return {"id": "ML_MEDIUM", "severity": "medium", "evidence_type": "model",
                "message": "The text partly resembles fraudulent postings the model learned from an older public dataset. "
                           "This is a statistical pattern match, not verified evidence.",
                "detail": f"model score {ml_score:.2f}"}, ML_POINTS["medium"]
    return {"id": "ML_LOW", "severity": "info", "evidence_type": "model",
            "message": "The text does not strongly resemble the fraud patterns the model knows. "
                       "This does not confirm the posting is genuine.",
            "detail": f"model score {ml_score:.2f}"}, 0


def assess_risk(module_results, ml_score=None):
    breakdown = []
    module_points = {}
    not_checked = []
    notes = []

    for res in module_results:
        module = res.get("module", "unknown")
        if res.get("status") != "ok":
            not_checked.append(module)
            continue
        scored = _score_findings(res.get("findings", []))
        raw_total = sum(p for _, p in scored)
        cap = MODULE_CAPS.get(module, DEFAULT_CAP)
        module_points[module] = min(raw_total, cap)
        if raw_total > cap:
            notes.append(f"{module} points were capped at {cap}.")
        for f, p in scored:
            breakdown.append({**f, "module": module, "points": p})

    ml_finding, ml_points = _ml_result(ml_score)
    if ml_finding is None:
        not_checked.append("ml_model")
    else:
        module_points["ml_model"] = ml_points
        breakdown.append({**ml_finding, "module": "ml_model", "points": ml_points})

    score = min(100, sum(module_points.values()))
    level = _level(score)

    contributing = [m for m, p in module_points.items() if p > 0]
    has_override = any(f["id"] in POINTS_OVERRIDE and f["points"] > 0 for f in breakdown)
    if level == "High" and len(contributing) < 2 and not has_override:
        level = "Medium"
        score = min(score, MEDIUM_MAX)
        notes.append("Capped at Medium: High risk needs warning signs from at least two independent modules.")

    evidence_summary = {"verified": 0, "heuristic": 0, "model": 0}
    for f in breakdown:
        if f["points"] > 0 and f.get("evidence_type") in evidence_summary:
            evidence_summary[f["evidence_type"]] += 1

    breakdown.sort(key=lambda f: -f["points"])

    return {
        "risk_score": score,
        "risk_level": level,
        "findings": breakdown,
        "module_points": module_points,
        "not_checked": not_checked,
        "evidence_summary": evidence_summary,
        "notes": notes,
        "recommendations": RECOMMENDATIONS[level],
        "disclaimer": DISCLAIMER,
    }

