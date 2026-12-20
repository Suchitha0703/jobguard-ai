import json
from pathlib import Path

import joblib
import pandas as pd
from sklearn.metrics import (
    average_precision_score, confusion_matrix, precision_score, recall_score,
)

from train import build_pipeline

BASE_DIR = Path(__file__).resolve().parent.parent
PROCESSED_DIR = BASE_DIR / "dataset" / "processed"
MODEL_DIR = BASE_DIR / "ml_model" / "saved_model"
REPORT_DIR = BASE_DIR / "reports"

# Confirmed using out-of-fold training results; a threshold table was viewed on the test set earlier during model comparison
MEDIUM_THRESHOLD = 0.3
HIGH_THRESHOLD = 0.6


def main():
    train = pd.read_csv(PROCESSED_DIR / "train.csv")
    test = pd.read_csv(PROCESSED_DIR / "test.csv")
    X_train, y_train = train["text"].fillna(""), train["fraudulent"]
    X_test, y_test = test["text"].fillna(""), test["fraudulent"]

    model = build_pipeline()
    model.fit(X_train, y_train)
    joblib.dump(model, MODEL_DIR / "logreg_pipeline.joblib")

    scores = model.predict_proba(X_test)[:, 1]
    report = {"pr_auc": round(float(average_precision_score(y_test, scores)), 3),
              "baseline_pr_auc": round(float(y_test.mean()), 3),
              "thresholds": {}}

    for name, t in [("medium_or_above", MEDIUM_THRESHOLD), ("high", HIGH_THRESHOLD)]:
        preds = (scores >= t).astype(int)
        tn, fp, fn, tp = confusion_matrix(y_test, preds).ravel()
        report["thresholds"][name] = {
            "threshold": t,
            "precision": round(float(precision_score(y_test, preds, zero_division=0)), 3),
            "recall": round(float(recall_score(y_test, preds)), 3),
            "TN": int(tn), "FP": int(fp), "FN": int(fn), "TP": int(tp),
        }

    REPORT_DIR.mkdir(exist_ok=True)
    out = REPORT_DIR / "model_evaluation.json"
    out.write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))
    print(f"\nSaved to {out}")


if __name__ == "__main__":
    main()
