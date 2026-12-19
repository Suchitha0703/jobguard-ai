import re

from detection.url_analyzer import SUSPICIOUS_TLDS, _finding, _registered_domain

MAX_EMAIL_LENGTH = 254

FREE_MAIL = {
    "gmail.com", "googlemail.com", "yahoo.com", "yahoo.in", "yahoo.co.in",
    "outlook.com", "hotmail.com", "live.com", "rediffmail.com",
    "proton.me", "protonmail.com", "icloud.com", "aol.com",
}
DISPOSABLE = {
    "mailinator.com", "guerrillamail.com", "10minutemail.com", "tempmail.com",
    "temp-mail.org", "yopmail.com", "sharklasers.com", "trashmail.com",
}
LABEL_RE = re.compile(r"^[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?$")


def normalize_email(raw):
    """Return (email, error). email is None when empty or invalid."""
    if not isinstance(raw, str) or not raw.strip():
        return None, None
    email = raw.strip().lower()
    if len(email) > MAX_EMAIL_LENGTH:
        return None, "The email address is unreasonably long."
    if re.search(r"[\s\x00-\x1f]", email):
        return None, "The email address contains spaces or control characters."
    if email.count("@") != 1:
        return None, "The email address must contain exactly one '@'."
    local, domain = email.split("@")
    if not local or len(local) > 64 or not re.fullmatch(r"[a-z0-9._%+\-]+", local):
        return None, "The part before '@' is empty or has unusual characters."
    if local.startswith(".") or local.endswith(".") or ".." in local:
        return None, "The part before '@' has misplaced dots."
    labels = domain.split(".")
    if len(labels) < 2 or not all(LABEL_RE.match(label) for label in labels):
        return None, "The email domain is not a valid domain name."
    if len(labels[-1]) < 2:
        return None, "The email domain suffix is too short."
    return email, None


def analyze_email(raw_email):
    email, error = normalize_email(raw_email)
    base = {"module": "email_analyzer", "normalized_email": None, "domain": None, "is_freemail": False}

    if email is None and error is None:
        return {**base, "status": "skipped", "findings": []}
    if error:
        return {**base, "status": "ok", "findings": [
            _finding("EMAIL_INVALID", "medium", "verified", error, str(raw_email)[:100])]}

    domain = email.split("@")[1]
    findings = []
    result = {**base, "status": "ok", "normalized_email": email, "domain": domain, "findings": findings}

    if domain in FREE_MAIL:
        result["is_freemail"] = True
        findings.append(_finding(
            "EMAIL_FREEMAIL", "low", "heuristic",
            "The recruiter uses a free email provider. Genuine small employers sometimes do this too, "
            "but established companies usually use their own domain.", domain))
        return result

    if domain in DISPOSABLE:
        findings.append(_finding(
            "EMAIL_DISPOSABLE", "medium", "verified",
            "The recruiter uses a disposable email service, which has no legitimate recruiting use.", domain))
        return result

    labels = domain.split(".")
    registered, _ = _registered_domain(domain)
    name = registered.split(".")[0]

    if any(label.startswith("xn--") for label in labels):
        findings.append(_finding("EMAIL_PUNYCODE", "medium", "verified",
                                 "The email domain uses punycode, which can disguise lookalike characters.", domain))
    if re.search(r"[a-z]\d|\d[a-z]", name):
        findings.append(_finding("EMAIL_DIGIT_MIX", "low", "heuristic",
                                 "The email domain mixes letters and digits, a pattern used in lookalike domains.", domain))
    if domain.count("-") >= 3:
        findings.append(_finding("EMAIL_MANY_HYPHENS", "low", "heuristic",
                                 "The email domain contains many hyphens.", domain))
    if labels[-1] in SUSPICIOUS_TLDS:
        findings.append(_finding("EMAIL_SUSPICIOUS_TLD", "low", "heuristic",
                                 "The email domain ends in a suffix that is frequently abused. Many genuine sites also use it.",
                                 f".{labels[-1]}"))
    return result
