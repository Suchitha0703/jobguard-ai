import sqlite3
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from database import db


@pytest.fixture
def path(tmp_path):
    p = str(tmp_path / "test.db")
    db.init_db(p)
    return p


def result(level="Low", score=5, company="Acme", title="Engineer", ml=0.1, findings=None):
    return {
        "input": {"company_name": company, "job_title": title},
        "ml": {"score": ml},
        "assessment": {
            "risk_score": score,
            "risk_level": level,
            "findings": findings if findings is not None else [],
        },
    }


def test_init_is_idempotent(path):
    db.init_db(path)
    db.init_db(path)
    assert db.get_stats(path)["total"] == 0


def test_save_and_read_back(path):
    findings = [{"id": "TXT_UPFRONT_FEE", "points": 15}, {"id": "CO_WEBSITE_UNVERIFIED", "points": 0}]
    new_id = db.save_analysis(path, result("High", 70, "Acme", "Dev", 0.9, findings))
    row = db.get_recent(path)[0]
    assert row["analysis_id"] == new_id
    assert row["risk_level"] == "High" and row["risk_score"] == 70
    assert row["ml_prediction"] == 0.9
    assert row["detected_signals"] == ["TXT_UPFRONT_FEE"]


def test_missing_ml_score_is_stored_as_null(path):
    db.save_analysis(path, result(ml=None))
    assert db.get_recent(path)[0]["ml_prediction"] is None


def test_sql_injection_text_is_stored_literally(path):
    evil = "x'); DROP TABLE analysis_history;--"
    db.save_analysis(path, result(company=evil, title=evil))
    row = db.get_recent(path)[0]
    assert row["company_name"] == evil
    assert db.get_stats(path)["total"] == 1


def test_stats_counts_levels(path):
    for level in ["Low", "Low", "Medium", "High"]:
        db.save_analysis(path, result(level=level))
    stats = db.get_stats(path)
    assert stats["total"] == 4
    assert stats["by_level"] == {"Low": 2, "Medium": 1, "High": 1}


def test_recent_is_newest_first_and_limited(path):
    for i in range(5):
        db.save_analysis(path, result(title=f"job{i}"))
    rows = db.get_recent(path, limit=3)
    assert [r["job_title"] for r in rows] == ["job4", "job3", "job2"]


def test_database_rejects_invalid_level_and_score(path):
    with pytest.raises(sqlite3.IntegrityError):
        db.save_analysis(path, result(level="Banana"))
    with pytest.raises(sqlite3.IntegrityError):
        db.save_analysis(path, result(score=500))
