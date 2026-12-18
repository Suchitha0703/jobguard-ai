from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_CSV = BASE_DIR / "dataset" / "raw" / "fake_job_postings.csv"
def load_data():
    if not RAW_CSV.exists():
        raise FileNotFoundError(
            f"Dataset not found at {RAW_CSV}. "
            "Download fake_job_postings.csv from Kaggle and place it there."
        )
    return pd.read_csv(RAW_CSV)
def main():
    df = load_data()

    print("=== 1. SHAPE ===")
    print(f"Rows: {df.shape[0]}, Columns: {df.shape[1]}")

    print("\n=== 2. COLUMNS AND TYPES ===")
    print(df.dtypes)

    print("\n=== 3. CLASS BALANCE (fraudulent) ===")
    counts = df["fraudulent"].value_counts()
    percents = (df["fraudulent"].value_counts(normalize=True) * 100).round(2)
    print(pd.DataFrame({"count": counts, "percent": percents}))

    print("\n=== 4. MISSING VALUES (% per column) ===")
    missing_pct = (df.isna().mean() * 100).round(1).sort_values(ascending=False)
    print(missing_pct)

    print("\n=== 5. MISSING company_profile BY CLASS ===")
    df["no_company_profile"] = df["company_profile"].isna()
    print((df.groupby("fraudulent")["no_company_profile"].mean() * 100).round(1))

    print("\n=== 6. FRAUD RATE BY has_company_logo ===")
    print((df.groupby("has_company_logo")["fraudulent"].mean() * 100).round(1))

    print("\n=== 7. DUPLICATES ===")
    print(f"Duplicate descriptions: {df['description'].duplicated().sum()}")
    dup_mask = df["description"].notna() & df["description"].duplicated(keep=False)
    conflicting = (
        df[dup_mask].groupby("description")["fraudulent"].nunique().gt(1).sum()
    )
    print(f"Descriptions appearing with BOTH labels: {conflicting}")

    print("\n=== 8. DESCRIPTION LENGTH (characters) ===")
    df["desc_len"] = df["description"].fillna("").str.len()
    print(df.groupby("fraudulent")["desc_len"].describe().round(0))


if __name__ == "__main__":
    main()