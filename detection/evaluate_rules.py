import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from detection.text_analyzer import analyze_text, RULES

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_CSV = BASE_DIR / "dataset" / "raw" / "fake_job_postings.csv"


def main():
    df = pd.read_csv(RAW_CSV)
    rule_ids = [r["id"] for r in RULES]
    hits = {rid: {0: 0, 1: 0} for rid in rule_ids}
    any_hit = {0: 0, 1: 0}
    high_hit = {0: 0, 1: 0}
    totals = df["fraudulent"].value_counts().to_dict()

    for _, row in df.iterrows():
        res = analyze_text(
            title=row["title"],
            description=" ".join(str(row[c]) for c in ["description", "requirements", "benefits"] if pd.notna(row[c])),
            salary=row["salary_range"],
        )
        label = int(row["fraudulent"])
        found = res["findings"]
        if found:
            any_hit[label] += 1
        if any(f["severity"] == "high" for f in found):
            high_hit[label] += 1
        for f in found:
            hits[f["id"]][label] += 1

    print(f"Real postings: {totals[0]} | Fraudulent: {totals[1]}\n")
    print(f"{'rule':26s} {'fired on real':>14s} {'fired on fraud':>15s}")
    for rid in rule_ids:
        print(f"{rid:26s} {hits[rid][0]:>14d} {hits[rid][1]:>15d}")
    print(f"\nAny rule:        real {any_hit[0]} ({any_hit[0]/totals[0]*100:.1f}%) | "
          f"fraud {any_hit[1]} ({any_hit[1]/totals[1]*100:.1f}%)")
    print(f"Any HIGH rule:   real {high_hit[0]} ({high_hit[0]/totals[0]*100:.1f}%) | "
          f"fraud {high_hit[1]} ({high_hit[1]/totals[1]*100:.1f}%)")


if __name__ == "__main__":
    main()