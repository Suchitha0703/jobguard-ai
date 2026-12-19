import re

# Each rule: id, severity, regex patterns, and a plain-English explanation.
RULES = [
    {
        "id": "TXT_UPFRONT_FEE",
        "severity": "high",
        "message": "The posting asks the applicant to pay money (fee, deposit or charge).",
        "patterns": [
            r"(pay|paying|deposit|submit|send|transfer)\s+(a\s+|an\s+|the\s+)?(small\s+)?(registration|processing|training|security|refundable|application|joining|kit|onboarding)\s*(fee|fees|deposit|charge|charges|amount)",
            r"(registration|processing|training|security|joining|onboarding)\s+(fee|fees|deposit|charges?)\s+(of|is|are|required|applicable|to be paid)",
            r"refundable\s+(security\s+)?deposit",
                        r"(pay|deposit|submit|send|transfer)\s+(rs\.?|inr|₹|\$)\s*\d[\d,]*\s+(as|towards|for)\s+(a\s+|an\s+|the\s+)?(registration|processing|training|security|joining|onboarding|application)\s*(fee|fees|deposit|charge|charges)",
        ],
    },
    {
        "id": "TXT_CERTIFICATE_FEE",
        "severity": "medium",
        "message": "The posting mentions paying for a certificate, training or kit, which is a common internship-scam pattern.",
        "patterns": [
            r"(pay|paid|fee|charge)\s+(?:(?:rs\.?|inr|₹|\$)\s*\d[\d,]*\s+)?\w*\s*(for\s+)?(the\s+)?(internship\s+)?certificate",
            r"certificate\s+(fee|charges?|cost)",
            r"(training|course)\s+(fee|charges?)\s+(of|is|required)",
        ],
    },
    {
        "id": "TXT_GUARANTEED_JOB",
        "severity": "medium",
        "message": "The posting promises a guaranteed job or placement, which genuine employers rarely do.",
        "patterns": [
            r"100\s*%\s*(job|placement)\s*(guarantee|guaranteed|assurance)",
            r"guaranteed\s+(job|placement|selection|offer)",
            r"(job|placement)\s+guarantee",
            r"no\s+interview\s+(required|needed)",
        ],
    },
    {
        "id": "TXT_SENSITIVE_DATA",
        "severity": "high",
        "message": "The posting asks for sensitive personal or financial details up front.",
        "patterns": [
            r"(send|share|provide|submit|give)\s+(your\s+)?(aadhaar|aadhar|pan\s+card|passport|bank\s+(account|details)|debit\s+card|credit\s+card|atm|cvv|otp|ssn|social\s+security)",
            r"(bank\s+account|account)\s+(number|details)\s+(is\s+)?(required|needed)",
        ],
    },
    {
        "id": "TXT_URGENCY",
        "severity": "low",
        "message": "The posting uses urgency or pressure language. This alone is common in genuine ads.",
        "patterns": [
            r"(limited\s+seats|only\s+\d+\s+(seats|vacancies|slots)\s+left)",
            r"(apply|register|pay)\s+(immediately|today\s+only|right\s+now|within\s+24\s+hours)",
            r"(offer|seats?)\s+(expires?|closing)\s+(today|soon|tonight)",
        ],
    },
    {
        "id": "TXT_UNREALISTIC_PAY",
        "severity": "medium",
        "message": "The posting advertises unusually high or easy earnings.",
        "patterns": [
            r"earn\s+(up\s+to\s+)?(rs\.?|inr|\$|₹)?\s*\d[\d,]*\s*(per|a|/)\s*(day|week)",
            r"(easy|quick|fast)\s+(money|income|earning)",
            r"no\s+(experience|skills?|qualification)s?\s+(required|needed).{0,40}(earn|salary|income)",
        ],
    },
    {
        "id": "TXT_OFFPLATFORM_CONTACT",
        "severity": "medium",
        "message": "The posting pushes you to continue the process through WhatsApp or Telegram instead of an official channel.",
        "patterns": [
            r"(contact|message|text|apply\s+(on|via|through)|join)\s+(us\s+)?(on\s+|via\s+|through\s+)?(whatsapp|telegram)",
            r"(whatsapp|telegram)\s+(number|group|only)",
        ],
    },
]

NEGATIONS = ["no ", "not ", "never ", "without ", "free of ", "zero ", "don't ", "do not ", "nor "]


def _is_negated(text, match_start):
    """True if a negation word appears shortly before the match."""
    window = text[max(0, match_start - 25):match_start]
    return any(neg in window for neg in NEGATIONS)

def _to_str(value):
    """Convert any input (None, NaN, numbers) to a safe string."""
    if isinstance(value, str):
        return value
    return ""

def analyze_text(title="", description="", salary=""):
    combined = " ".join([_to_str(title), _to_str(description), _to_str(salary)])
    text = re.sub(r"\s+", " ", combined.lower())

    if not text.strip():
        return {"module": "text_analyzer", "status": "skipped", "findings": []}

    findings = []
    for rule in RULES:
        for pattern in rule["patterns"]:
            match = re.search(pattern, text)
            if match and not _is_negated(text, match.start()):
                start = max(0, match.start() - 30)
                end = min(len(text), match.end() + 30)
                findings.append({
                    "id": rule["id"],
                    "severity": rule["severity"],
                    "evidence_type": "heuristic",
                    "message": rule["message"],
                    "detail": "..." + text[start:end] + "...",
                })
                break   # one finding per rule is enough

    return {"module": "text_analyzer", "status": "ok", "findings": findings}