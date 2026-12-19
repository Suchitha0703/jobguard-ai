from pathlib import Path

import joblib

from ml_model.preprocess import clean_text

MODEL_PATH = Path(__file__).resolve().parent / "saved_model" / "logreg_pipeline.joblib"
TOP_N = 5

_model = None


def _load_model():
    global _model
    if _model is None:
        _model = joblib.load(MODEL_PATH)
    return _model


def _result(status, score=None, top_terms=None, note=""):
    return {"module": "ml_model", "status": status, "score": score,
            "top_terms": top_terms or [], "note": note}


def predict_text(title="", description=""):
    parts = [p for p in (title, description) if isinstance(p, str)]
    text = clean_text(" ".join(parts))
    if not text:
        return _result("skipped", note="No text to analyze.")

    if not MODEL_PATH.exists():
        return _result("unavailable", note="The trained model file was not found.")
    try:
        model = _load_model()
        score = float(model.predict_proba([text])[0, 1])

        tfidf = model.named_steps["tfidf"]
        coef = model.named_steps["clf"].coef_[0]
        names = tfidf.get_feature_names_out()
        row = tfidf.transform([text]).tocoo()
        contributions = sorted(
            ((names[c], float(v * coef[c])) for c, v in zip(row.col, row.data)),
            key=lambda item: -item[1],
        )
    except Exception:
        return _result("unavailable", note="The model could not be loaded or run.")

    top_terms = [{"term": t, "weight": round(w, 3)} for t, w in contributions[:TOP_N] if w > 0]
    return _result("ok", score=round(score, 4), top_terms=top_terms)
