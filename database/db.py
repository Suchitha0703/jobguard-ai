import json
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

SCHEMA_PATH = Path(__file__).resolve().parent / "schema.sql"
LEVELS = ("Low", "Medium", "High")


def _connect(db_path):
    conn = sqlite3.connect(db_path, timeout=5)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path):
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    schema = SCHEMA_PATH.read_text(encoding="utf-8-sig")
    with closing(_connect(db_path)) as conn:
        conn.executescript(schema)
        conn.commit()


def save_analysis(db_path, pipeline_result):
    """Store one finished analysis. Returns the new analysis_id."""
    data = pipeline_result["input"]
    assessment = pipeline_result["assessment"]
    ml_score = pipeline_result.get("ml", {}).get("score")
    signals = [f["id"] for f in assessment["findings"] if f.get("points", 0) > 0]

    with closing(_connect(db_path)) as conn:
        cur = conn.execute(
            "INSERT INTO analysis_history "
            "(user_id, company_name, job_title, ml_prediction, risk_score, risk_level, "
            "detected_signals, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (
                None,
                data.get("company_name", "")[:200],
                data.get("job_title", "")[:200],
                ml_score,
                assessment["risk_score"],
                assessment["risk_level"],
                json.dumps(signals),
                datetime.now(timezone.utc).isoformat(timespec="seconds"),
            ),
        )
        conn.commit()
        return cur.lastrowid


def get_stats(db_path):
    with closing(_connect(db_path)) as conn:
        total = conn.execute("SELECT COUNT(*) FROM analysis_history").fetchone()[0]
        rows = conn.execute(
            "SELECT risk_level, COUNT(*) AS n FROM analysis_history GROUP BY risk_level"
        ).fetchall()
    counts = {level: 0 for level in LEVELS}
    counts.update({r["risk_level"]: r["n"] for r in rows})
    return {"total": total, "by_level": counts}


def get_recent(db_path, limit=20):
    limit = max(1, min(int(limit), 200))
    with closing(_connect(db_path)) as conn:
        rows = conn.execute(
            "SELECT analysis_id, company_name, job_title, ml_prediction, risk_score, "
            "risk_level, detected_signals, created_at "
            "FROM analysis_history ORDER BY analysis_id DESC LIMIT ?",
            (limit,),
        ).fetchall()
    result = []
    for r in rows:
        item = dict(r)
        item["detected_signals"] = json.loads(item["detected_signals"])
        result.append(item)
    return result
