# JobGuard AI evaluation report

Generated from the saved result files in reports/. No figure here is typed by hand.

## 1. ML model (EMSCAD, held-out test set)

PR-AUC on the test set: **0.856** (random-guess baseline 0.048).

| Level | Threshold | Precision | Recall | Missed scams (FN) | False alarms (FP) |
|---|---|---|---|---|---|
| Medium or above | 0.3 | 0.455 | 0.936 | 11 | 194 |
| High | 0.6 | 0.836 | 0.769 | 40 | 26 |

## 2. Full pipeline on labelled postings

Reputation checks are disabled in these runs. Scam-style and genuine-style labels are the author's own judgement, and ambiguous cases are listed but never counted as errors.

### Development set (written by the author while building the rules, so optimistic)

| Operating point | Scam-style caught | Scam-style missed | Genuine-style flagged | Genuine-style clear |
|---|---|---|---|---|
| Flag at Medium or High | 5/8 | 3 | 0/8 | 8 |
| Flag at High only | 2/8 | 6 | 0/8 | 8 |

| Label | Score | Level | ML score | Case | Signals with points |
|---|---|---|---|---|---|
| scam | 46 | High | 0.96 | deposit + easy pay | ML_HIGH, TXT_UPFRONT_FEE, TXT_UNREALISTIC_PAY, EMAIL_FREEMAIL |
| scam | 19 | Low | 0.18 | certificate fee + whatsapp | TXT_CERTIFICATE_FEE, TXT_OFFPLATFORM_CONTACT, EMAIL_FREEMAIL |
| scam | 43 | Medium | 0.24 | paid course + shortener | TXT_CERTIFICATE_FEE, TXT_GUARANTEED_JOB, URL_NO_HTTPS, URL_SHORTENER, CO_WEBSITE_NO_HTTPS, TXT_URGENCY |
| scam | 46 | High | 0.37 | impersonation + sensitive data | TXT_UPFRONT_FEE, TXT_SENSITIVE_DATA, ML_MEDIUM, EMAIL_FREEMAIL, CO_NAME_DOMAIN_MISMATCH |
| scam | 13 | Low | 0.51 | EVASIVE: transfer to block seat | ML_MEDIUM, EMAIL_FREEMAIL |
| scam | 3 | Low | 0.29 | EVASIVE: WA only, daily pay | EMAIL_FREEMAIL |
| scam | 39 | Medium | 0.84 | easy money + telegram | ML_HIGH, TXT_GUARANTEED_JOB, TXT_UNREALISTIC_PAY, EMAIL_FREEMAIL |
| scam | 21 | Medium | 0.25 | training fee to unlock offer | TXT_UPFRONT_FEE, EMAIL_SUSPICIOUS_TLD, CO_EMAIL_NAME_MISMATCH |
| genuine | 0 | Low | 0.24 | normal engineering role | none |
| genuine | 10 | Low | 0.36 | internship with certificate, no fees | ML_MEDIUM |
| genuine | 16 | Low | 0.37 | small firm, free-mail, urgent | ML_MEDIUM, TXT_URGENCY, EMAIL_FREEMAIL |
| genuine | 10 | Low | 0.46 | paid training, no fee | ML_MEDIUM |
| genuine | 10 | Low | 0.54 | support role | ML_MEDIUM |
| genuine | 10 | Low | 0.47 | design studio | ML_MEDIUM |
| genuine | 13 | Low | 0.42 | school, placement assistance | ML_MEDIUM, CO_EMAIL_NAME_MISMATCH |
| genuine | 0 | Low | 0.18 | remote internship | none |
| ambiguous | 25 | Medium | 0.53 | PAN card at onboarding | TXT_SENSITIVE_DATA, ML_MEDIUM |
| ambiguous | 28 | Medium | 0.65 | commission-only pay | ML_HIGH, TXT_UNREALISTIC_PAY |
| ambiguous | 8 | Low | 0.15 | training institute guarantee | TXT_GUARANTEED_JOB |
| ambiguous | 13 | Low | 0.41 | urgent + paid bootcamp | ML_MEDIUM, TXT_URGENCY |

### Second set (written by the AI assistant, synthetic, run once, not independent of the rules)

| Operating point | Scam-style caught | Scam-style missed | Genuine-style flagged | Genuine-style clear |
|---|---|---|---|---|
| Flag at Medium or High | 4/6 | 2 | 1/4 | 3 |
| Flag at High only | 0/6 | 6 | 0/4 | 4 |

| Label | Score | Level | ML score | Case | Signals with points |
|---|---|---|---|---|---|
| scam | 3 | Low | 0.19 | offer letter and laptop fee | EMAIL_FREEMAIL |
| scam | 20 | Medium | 0.69 | prepaid task earnings | ML_HIGH |
| scam | 24 | Medium | 0.40 | brand impersonation and documents | ML_MEDIUM, URL_NO_HTTPS, URL_SUSPICIOUS_TLD, EMAIL_FREEMAIL |
| scam | 23 | Medium | 0.87 | typing work with kit charges | ML_HIGH, EMAIL_FREEMAIL |
| scam | 3 | Low | 0.18 | paid program promising job | CO_EMAIL_NAME_MISMATCH |
| scam | 23 | Medium | 0.67 | payment processing mule | ML_HIGH, EMAIL_FREEMAIL |
| genuine | 23 | Medium | 0.62 | small firm using gmail | ML_HIGH, EMAIL_FREEMAIL |
| genuine | 0 | Low | 0.24 | paid analytics internship | none |
| genuine | 0 | Low | 0.16 | campus hiring for freshers | none |
| genuine | 10 | Low | 0.41 | part time instructor | ML_MEDIUM |

## 3. How to read these numbers

- Small samples: a handful of cases cannot support accuracy claims.
- The development set was used while tuning rules, so treat it as a behaviour check.
- Low risk means few warning signs were found by the checks that ran. It never means genuine.
