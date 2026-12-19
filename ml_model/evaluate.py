from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    average_precision_score, confusion_matrix, f1_score,
    precision_score, recall_score, accuracy_score,
)
from sklearn.pipeline import Pipeline
from sklearn.svm import LinearSVC

BASE_DIR = Path(__file__).resolve().parent.parent
PROCESSED_DIR = BASE_DIR / "dataset" / "processed"
MODEL_DIR = BASE_DIR / "ml_model" / "saved_model"


def load_split(name):
    df = pd.read_csv(PROCESSED_DIR / f"{name}.csv")
    df["text"] = df["text"].fillna("")
    return df["text"], df["fraudulent"]
def get_scores(model, X):
    """Return a continuous fraud score for each row (higher = more fraud-like)."""
    if hasattr(model, "predict_proba"):
        return model.predict_proba(X)[:, 1]
    return model.decision_function(X)


def evaluate(name, model, X_test, y_test, threshold=None):
    scores = get_scores(model, X_test)
    if threshold is None:
        threshold = 0.5 if hasattr(model, "predict_proba") else 0.0
    preds = (scores >= threshold).astype(int)

    tn, fp, fn, tp = confusion_matrix(y_test, preds).ravel()
    return {
        "model": name,
        "accuracy": accuracy_score(y_test, preds),
        "precision": precision_score(y_test, preds, zero_division=0),
        "recall": recall_score(y_test, preds),
        "f1": f1_score(y_test, preds),
        "pr_auc": average_precision_score(y_test, scores),
        "TN": tn, "FP": fp, "FN": fn, "TP": tp,
    }
def tfidf():
    return TfidfVectorizer(ngram_range=(1, 2), min_df=3, max_df=0.9,
                           max_features=50000, sublinear_tf=True)


def candidates():
    return {
        "LogisticRegression": Pipeline([
            ("tfidf", tfidf()),
            ("clf", LogisticRegression(class_weight="balanced", max_iter=1000, random_state=42)),
        ]),
        "LinearSVM": Pipeline([
            ("tfidf", tfidf()),
            ("clf", LinearSVC(class_weight="balanced", random_state=42)),
        ]),
        "RandomForest": Pipeline([
            ("tfidf", tfidf()),
            ("clf", RandomForestClassifier(n_estimators=200, class_weight="balanced",
                                           n_jobs=-1, random_state=42)),
        ]),
    }
def main():
    X_train, y_train = load_split("train")
    X_test, y_test = load_split("test")

    rows = []
    for name, model in candidates().items():
        print(f"Training {name}...")
        model.fit(X_train, y_train)
        rows.append(evaluate(name, model, X_test, y_test))

    results = pd.DataFrame(rows).set_index("model")
    pd.set_option("display.width", 200)
    print("\n=== TEST SET RESULTS (default thresholds) ===")
    print(results.round(3))

    # Threshold analysis for the saved Logistic Regression model
    saved = joblib.load(MODEL_DIR / "logreg_pipeline.joblib")
    scores = get_scores(saved, X_test)
    print("\n=== LOGISTIC REGRESSION: THRESHOLD TRADE-OFF ===")
    print("threshold  precision  recall   FP   FN")
    for t in [0.2, 0.3, 0.4, 0.5, 0.6, 0.7]:
        preds = (scores >= t).astype(int)
        p = precision_score(y_test, preds, zero_division=0)
        r = recall_score(y_test, preds)
        tn, fp, fn, tp = confusion_matrix(y_test, preds).ravel()
        print(f"  {t:.1f}      {p:.3f}     {r:.3f}   {fp:4d} {fn:4d}")

    print(f"\nBaseline PR-AUC (random guessing) = fraud rate = {y_test.mean():.3f}")


if __name__ == "__main__":
    main()