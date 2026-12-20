# JobGuard AI: slide outline and demo script

## Slides (about 12, 10 to 12 minutes)

1. Title. JobGuard AI, explainable fake job and internship scam risk checker. Your name, course, guide.
2. The problem. Advance-fee, identity-harvesting, impersonation and phishing-link scams aimed at students. Add current figures from FTC, FBI IC3 or I4C/NCRP, with the source on the slide.
3. Why one keyword or one model is not enough. Genuine ads say "urgent hiring"; scams can have perfect grammar. Goal: a risk indicator with reasons, never a verdict.
4. Architecture. Use the Mermaid diagram from README.md. Say that every analyzer returns the same finding format.
5. Evidence types. Verified fact, rule-based suspicion, statistical model. Show one finding of each kind from the result page.
6. The ML model. EMSCAD: 17,880 postings, 4.84% fraudulent. TF-IDF plus Logistic Regression. Grouped, stratified split so duplicate descriptions cannot leak. Test PR-AUC 0.856 against a 0.048 baseline. Cross-validation 0.868 with std 0.033.
7. Thresholds and honesty about them. Confirmed with out-of-fold training results, but a threshold table had already been viewed on the test set, so test figures may be slightly optimistic. At 0.3: precision 0.455, recall 0.936. At 0.6: precision 0.836, recall 0.769. Only 173 fraud cases in the test set, so these are noisy.
8. Rules, URL, email and company checks. Never fetch a submitted URL (no SSRF). Free-mail is only a low signal. Missing data is "not checked", never safe. Rules fired on only 0.7% of EMSCAD fraud, so EMSCAD does not validate them.
9. Evaluation. Development set (20 postings I wrote): 5 of 8 scam-style caught at Medium or High, 0 of 8 genuine-style flagged. SECOND SYNTHETIC SET (10 postings written by the AI assistant, not independent): 4 of 6 scam-style caught at Medium or High, 1 of 4 genuine-style flagged, 0 of 6 caught at High only. No text rule fired on any scam-style posting.
10. What it gets wrong. Evasive wording (transfer to block a seat, "WA only") scored Low. A fee demand plus a WhatsApp redirect scored 19, one point under Medium. The model scored fee-style scams low, because EMSCAD has few. Lookalike check misses names like brand-careers.com.
11. Security. CSRF on every POST, CSP with no inline scripts, escaped output, parameterised SQL, secrets in .env, request and field limits, outbound timeout and no redirects. 127 automated tests.
12. Limitations and future work. Login and per-user history, rate limiting, calibration, a newer and larger dataset including Indian internship scams, live reputation checks, multilingual support.

## Demo script (about 4 minutes)

Before recording: run python app.py, open http://127.0.0.1:5000, have the dashboard open in a second tab. Copy the three cases below from evaluation\eval_cases.py so the wording is identical. The scores shown are from your own evaluation run. They should match when the same text is entered with no Safe Browsing key; if a number differs, say what you observe instead of the number in this file.

1. Say what the tool is and what it is not: a risk indicator, not a verdict.
2. Case "normal engineering role". Expected: score 0, Low. Point out the footer note: Low does not mean genuine.
3. Case "deposit + easy pay". Expected: score 46, High. Walk through the findings table, the evidence badges, the model words that raised the score, and the recommendations.
4. Case "PAN card at onboarding". Expected: score 25, Medium. Explain that sharing a PAN card at payroll onboarding can be normal, which is why a single rule never sets High.
5. Case "EVASIVE: WA only, daily pay". Expected: score 3, Low. Say plainly that the tool missed this one and why; this is the limitation slide.
6. Open the dashboard. Show the counts and the doughnut. Point out that the labels say Low risk, never genuine.
7. Show the "Not checked" box on a result. Explain that a check that did not run is never evidence of safety.
8. Close with the limitations, then take questions.

## Likely viva questions

- Why is accuracy a bad metric here? Because 95.16% of postings are genuine, so answering "genuine" every time scores 95% and catches no scams.
- Why group duplicates before splitting? Identical descriptions in train and test would let the model be tested on text it has already seen.
- Why do you never open submitted URLs? A server that fetches user-supplied links can be tricked into reaching internal addresses (SSRF), and fetching a malicious page is itself a risk.
- What does the score mean? A weighted heuristic. It is not a probability and has not been calibrated.
- What would you change first? Collect and label recent Indian internship scam postings, then re-evaluate the model and rules on data that matches the target scams.


