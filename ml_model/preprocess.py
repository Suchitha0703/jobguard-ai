import re
from pathlib import Path

import pandas as pd
from sklearn.model_selection import StratifiedGroupKFold

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_CSV = BASE_DIR / "dataset" / "raw" / "fake_job_postings.csv"
PROCESSED_DIR = BASE_DIR / "dataset" / "processed"

TEXT_COLUMNS = ["title", "company_profile", "description", "requirements", "benefits"]
def clean_text(text):
    if not isinstance(text, str):
        return ""
    text = text.lower()
    text = re.sub(r"<[^>]+>", " ", text)                 # remove HTML tags
    text = re.sub(r"https?://\S+|www\.\S+", " urltoken ", text)
    text = re.sub(r"\S+@\S+\.\S+", " emailtoken ", text)
    text = re.sub(r"[^a-z0-9\s]", " ", text)             # drop punctuation
    text = re.sub(r"\s+", " ", text).strip()             # collapse spaces
    return text
def build_text(df):
    combined = df[TEXT_COLUMNS].fillna("").apply(" ".join, axis=1)
    return combined.map(clean_text)
def make_groups(df):
    desc = df["description"].fillna("").str.strip().str.lower()
    unique_for_empty = "missing_" + df["job_id"].astype(str)
    desc = desc.where(desc != "", unique_for_empty)
    return desc.factorize()[0]
def grouped_split(df, groups, random_state=42):
    splitter = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=random_state)
    train_idx, test_idx = next(splitter.split(df, df["fraudulent"], groups))
    return df.iloc[train_idx], df.iloc[test_idx]
def main():
    df = pd.read_csv(RAW_CSV)
    df["text"] = build_text(df)
    groups = make_groups(df)
    df["group"] = groups

    train_df, test_df = grouped_split(df, groups)

    # Leakage check: no description may appear on both sides
    train_desc = set(train_df["description"].fillna("").str.strip().str.lower())
    test_desc = set(test_df["description"].fillna("").str.strip().str.lower())
    overlap = (train_desc & test_desc) - {""}

    print(f"Train rows: {len(train_df)}  | fraud: {train_df['fraudulent'].sum()} "
          f"({train_df['fraudulent'].mean()*100:.2f}%)")
    print(f"Test rows:  {len(test_df)}  | fraud: {test_df['fraudulent'].sum()} "
          f"({test_df['fraudulent'].mean()*100:.2f}%)")
    print(f"Descriptions shared between train and test: {len(overlap)}")

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    cols = ["job_id", "text", "fraudulent", "group"]
    train_df[cols].to_csv(PROCESSED_DIR / "train.csv", index=False)
    test_df[cols].to_csv(PROCESSED_DIR / "test.csv", index=False)
    print("Saved train.csv and test.csv to dataset/processed/")

    print("\nSample cleaned text:")
    print(train_df["text"].iloc[0][:300])


if __name__ == "__main__":
    main()