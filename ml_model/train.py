from pathlib import Path

import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

BASE_DIR = Path(__file__).resolve().parent.parent
PROCESSED_DIR = BASE_DIR / "dataset" / "processed"
MODEL_DIR = BASE_DIR / "ml_model" / "saved_model"
def build_pipeline():
    return Pipeline([
        ("tfidf", TfidfVectorizer(
            ngram_range=(1, 2),
            min_df=3,
            max_df=0.9,
            max_features=50000,
            sublinear_tf=True,
        )),
        ("clf", LogisticRegression(
            class_weight="balanced",
            max_iter=1000,
            random_state=42,
        )),
    ])
def main():
    train_df = pd.read_csv(PROCESSED_DIR / "train.csv")
    train_df["text"] = train_df["text"].fillna("")

    X_train = train_df["text"]
    y_train = train_df["fraudulent"]

    model = build_pipeline()
    model.fit(X_train, y_train)

    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    out_path = MODEL_DIR / "logreg_pipeline.joblib"
    joblib.dump(model, out_path)

    vocab_size = len(model.named_steps["tfidf"].vocabulary_)
    print(f"Trained on {len(train_df)} rows. Vocabulary size: {vocab_size}")
    print(f"Saved model to {out_path}")

    # Peek at what the model learned
    names = model.named_steps["tfidf"].get_feature_names_out()
    weights = model.named_steps["clf"].coef_[0]
    top = weights.argsort()[::-1][:15]
    print("\nTop 15 terms pushing toward FRAUD:")
    for i in top:
        print(f"  {names[i]:30s} {weights[i]:.3f}")


if __name__ == "__main__":
    main()