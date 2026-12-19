from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, precision_score, recall_score
from sklearn.model_selection import StratifiedGroupKFold

from train import build_pipeline   # reuse the exact same pipeline

BASE_DIR = Path(__file__).resolve().parent.parent
PROCESSED_DIR = BASE_DIR / "dataset" / "processed"


def main():
    train = pd.read_csv(PROCESSED_DIR / "train.csv")
    X = train["text"].fillna("")
    y = train["fraudulent"]
    groups = train["group"]

    cv = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=42)
    oof = np.zeros(len(train))          # out-of-fold scores
    pr_aucs = []

    for fold, (tr, va) in enumerate(cv.split(X, y, groups), start=1):
        model = build_pipeline()
        model.fit(X.iloc[tr], y.iloc[tr])
        scores = model.predict_proba(X.iloc[va])[:, 1]
        oof[va] = scores
        ap = average_precision_score(y.iloc[va], scores)
        pr_aucs.append(ap)
        print(f"Fold {fold}: PR-AUC = {ap:.3f}")

    print(f"\nPR-AUC mean = {np.mean(pr_aucs):.3f}, std = {np.std(pr_aucs):.3f}")

    print("\nthreshold  precision  recall")
    for t in [0.2, 0.3, 0.4, 0.5, 0.6, 0.7]:
        preds = (oof >= t).astype(int)
        p = precision_score(y, preds, zero_division=0)
        r = recall_score(y, preds)
        print(f"  {t:.1f}      {p:.3f}     {r:.3f}")


if __name__ == "__main__":
    main()