# JobGuard AI: Fake Job and Internship Scam Risk Checker

JobGuard AI analyses a job or internship posting (text, recruiter email, company website and application link) and returns an **explainable risk score from 0 to 100** with a Low, Medium or High level, the warning signs behind it, and safety recommendations.

> **It cannot prove that a posting is genuine or fraudulent.** The score is a heuristic risk indicator, not a probability. Always verify an employer independently, and never pay a fee to get a job.

## How it works

```mermaid
flowchart TD
    U[Browser form] --> F[Flask app: CSRF, validation, size limit]
    F --> C[clean_form: limits, control characters]
    C --> T[Text rules]
    C --> M[ML model: TF-IDF + Logistic Regression]
    C --> L[URL analyzer]
    C --> E[Email analyzer]
    C --> O[Company analyzer]
    C --> R[Reputation check: Google Safe Browsing]
    T --> X[Risk engine]
    M --> X
    L --> X
    E --> X
    O --> X
    R --> X
    X --> P[Result page: score, level, findings, advice]
    X --> D[(SQLite history)]
    D --> B[Dashboard and Chart.js]
```

Every analyzer returns findings in one format: an id, a severity, a message, a detail string and an `evidence_type`:

| Evidence type | Meaning |
|---|---|
| `verified` | A checkable fact, such as "the link uses a raw IP address" |
| `heuristic` | A rule-based suspicion, such as registration-fee wording |
| `model` | A statistical signal from the ML model |

The risk engine adds points per finding, counts overlapping rules once, caps each module, and ignores `info` findings. A single heuristic can never set High risk on its own. Only a verified Safe Browsing listing can. Checks that did not run (no data, no API key, service down) are listed as "not checked" and are never treated as safe.

## Security design

- Submitted URLs are **never fetched or opened**. They are analysed as text, so there is no SSRF exposure. If Safe Browsing is enabled, the URL text is sent to Google. Private and local addresses are never sent.
- CSRF protection on every POST, signed sessions, HttpOnly and SameSite cookies, and a strict Content-Security-Policy with no inline scripts.
- Jinja auto-escaping for all user text (tested with script-tag input) and parameterised SQL only (tested with an injection string).
- API keys and the secret key are read from `.env`, which is excluded from Git.
- The database stores only job title, company name, scores and signal ids. It does not store descriptions, emails or links.
- Input length limits, a 256 KB request limit, a 5 second timeout and no redirects on the one outbound call.

## Setup (Windows PowerShell)

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

1. Download `fake_job_postings.csv` (EMSCAD) from Kaggle into `dataset\raw\`.
2. Train the model:
   ```powershell
   python ml_model\preprocess.py
   python ml_model\train.py
   python ml_model\final_report.py
   ```
3. Put a random `SECRET_KEY` in `.env`. Optionally add `GOOGLE_SAFE_BROWSING_API_KEY` to enable reputation checks.
4. Run the app and open http://127.0.0.1:5000:
   ```powershell
   python app.py
   ```
5. Run the tests:
   ```powershell
   python -m pytest tests -q
   ```

## Results (honest numbers)

**ML model** (text only, trained on EMSCAD: 17,880 postings, 4.84% fraudulent; grouped, stratified split with duplicate descriptions kept on one side):

| Measure | Value |
|---|---|
| Test PR-AUC (baseline 0.048) | 0.856 |
| 5-fold CV PR-AUC | 0.868 (std 0.033) |
| Threshold 0.3 on test | precision 0.455, recall 0.936 |
| Threshold 0.6 on test | precision 0.836, recall 0.769 |

The thresholds were confirmed using out-of-fold training results, but a threshold table had already been viewed on the test set during model comparison, so the test figures may be slightly optimistic. The test set holds only 173 fraudulent postings, so these figures are noisy.

**Rule-based detection on EMSCAD:** the rules fired on 6 of 866 fraudulent postings (0.7%) and on 13 of 17,014 genuine ones (0.1%). EMSCAD contains almost none of the fee-demand scams the rules target, so **the rules are not validated by this dataset**.

**Development evaluation (20 postings I wrote, so optimistic):** at Medium or High, 5 of 8 scam-style postings were caught and 0 of 8 genuine-style ones were flagged. At High only, 2 of 8 were caught. Evasive wording and a fee demand with a WhatsApp redirect were missed.

**Second evaluation set (10 postings written by the AI assistant that helped build this project, so synthetic and not independent of the rules; run once, rules not changed afterwards):** at Medium or High, 4 of 6 scam-style postings were caught and 1 of 4 genuine-style postings was flagged. At High only, 0 of 6 were caught. None of the text rules fired on any scam-style posting, so the catches came from the ML score, the free-mail signal and link checks. The two misses had no ML signal and no rule match. The false alarm was a small firm using a Gmail address whose text the model scored high. On the development set rules fired on 6 of 8 scam-style postings, which suggests they fit the wording of those cases and generalise poorly. With 10 cases these figures show behaviour and are not accuracy estimates.

**Tests:** 127 automated tests (unit, security and integration). Safe Browsing was tested only with mocked responses. TODO: live check once an API key is configured.

## Limitations

- EMSCAD is an older, mostly Western dataset. The model learns some dataset artifacts (for example template phrases such as "apply using" and "link"), and it scored fee-style scams low in my tests.
- The form gives the model less text than it was trained on, so its scores on short inputs are less reliable.
- Rule patterns are regular expressions. Scammers can reword around them, and genuine postings can trigger them (for example a paid course that states its fee).
- The negation check looks at the 25 characters before a match, so an unrelated word such as 'no' can hide a real warning sign. In a test, 'Selection is direct with no exam. Submit your Aadhaar copy...' produced no sensitive-data finding, while the same text without 'no exam' did. In the second evaluation set no text rule fired on any scam-style posting, including ones with fee and WhatsApp wording that differed from the patterns.
- Company checks compare names and domains as text. They do not confirm the company exists, and the lookalike check misses patterns such as `brandname-careers.com`.
- Score weights, module caps and level cutoffs are untuned policy choices. The ML score is not calibrated.
- There is no login yet. All visitors share one history, so do not deploy this publicly as is. There is also no rate limiting.
- English-language postings only.

## Project layout

```
app.py, config.py          Flask app factory and settings
detection/                 text, url, email, company, reputation analyzers, risk engine, pipeline
ml_model/                  preprocess, train, evaluate, predict
database/                  schema and SQLite helpers
templates/, static/        Bootstrap pages, Chart.js dashboard
evaluation/                labelled cases and evaluation harness
tests/                     unit, security and integration tests
reports/                   evaluation outputs
```

## Data and privacy

Links you enter may be sent to Google Safe Browsing when that check is enabled. Nothing else leaves the server.





