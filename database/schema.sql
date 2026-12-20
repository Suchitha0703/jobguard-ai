CREATE TABLE IF NOT EXISTS analysis_history (
    analysis_id      INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id          INTEGER,
    company_name     TEXT NOT NULL DEFAULT '',
    job_title        TEXT NOT NULL DEFAULT '',
    ml_prediction    REAL,
    risk_score       INTEGER NOT NULL CHECK (risk_score BETWEEN 0 AND 100),
    risk_level       TEXT NOT NULL CHECK (risk_level IN ('Low', 'Medium', 'High')),
    detected_signals TEXT NOT NULL DEFAULT '[]',
    created_at       TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_history_created ON analysis_history (created_at);
