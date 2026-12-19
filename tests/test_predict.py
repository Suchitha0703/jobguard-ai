import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from ml_model import predict

needs_model = pytest.mark.skipif(not predict.MODEL_PATH.exists(), reason="trained model not present")


def test_empty_text_is_skipped():
    r = predict.predict_text("", "")
    assert r["status"] == "skipped" and r["score"] is None


def test_non_string_inputs_are_skipped():
    r = predict.predict_text(None, float("nan"))
    assert r["status"] == "skipped"


def test_missing_model_is_unavailable(monkeypatch):
    monkeypatch.setattr(predict, "MODEL_PATH", Path("does_not_exist.joblib"))
    monkeypatch.setattr(predict, "_model", None)
    r = predict.predict_text("Data entry", "Work from home and earn weekly.")
    assert r["status"] == "unavailable" and r["score"] is None


@needs_model
def test_score_is_in_range():
    r = predict.predict_text("Python Developer", "We are hiring a developer to build web services.")
    assert r["status"] == "ok"
    assert 0.0 <= r["score"] <= 1.0


@needs_model
def test_top_terms_are_positive_and_limited():
    r = predict.predict_text("Data Entry Assistant", "Earn weekly. Apply using the link below. Entry level clerk role.")
    assert len(r["top_terms"]) <= predict.TOP_N
    assert all(t["weight"] > 0 for t in r["top_terms"])
