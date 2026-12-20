# Data flow: one analysis request

```mermaid
sequenceDiagram
    actor U as User
    participant W as Flask app
    participant P as Pipeline
    participant A as Analyzers and ML model
    participant G as Google Safe Browsing
    participant R as Risk engine
    participant D as SQLite
    U->>W: POST analyze with form and CSRF token
    W->>W: verify CSRF token and request size
    W->>P: analyze_posting with the form fields
    P->>P: clean_form applies length limits and removes control characters
    P->>A: text rules, URL, email, company checks and ML score, no network
    A-->>P: findings and model score
    P->>G: URL text only, if a key is set and the address is public
    G-->>P: listed, not listed or unavailable
    P->>R: assess_risk with all module results
    R-->>P: score, level, findings and the not-checked list
    P-->>W: assessment
    W->>D: save title, company, scores and signal ids only
    W-->>U: result page with escaped text
```

What leaves the server: only the URL text sent to Google Safe Browsing, and only when a key is configured and the address is public. Descriptions, emails and the submitted links are never stored.
