import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from detection import pipeline

REPORT_DIR = Path(__file__).resolve().parent.parent / "reports"

# Never touch the network during evaluation.
pipeline.check_url_reputation = lambda url: {
    "module": "reputation_checker", "status": "unavailable", "findings": [], "note": "disabled for evaluation"}


def load_cases():
    if "fresh" in sys.argv[1:]:
        from evaluation.fresh_cases import CASES
        return CASES, "fresh"
    from evaluation.eval_cases import CASES
    return CASES, "development"


def confusion(rows, flagged):
    scam = [r for r in rows if r["label"] == "scam"]
    genuine = [r for r in rows if r["label"] == "genuine"]
    tp = sum(1 for r in scam if flagged(r))
    fp = sum(1 for r in genuine if flagged(r))
    return {"TP": tp, "FN": len(scam) - tp, "FP": fp, "TN": len(genuine) - fp,
            "scam_total": len(scam), "genuine_total": len(genuine)}


def main():
    cases, set_name = load_cases()
    if not cases:
        print("No cases found. Add some to evaluation/fresh_cases.py first.")
        return

    rows = []
    for c in cases:
        res = pipeline.analyze_posting(c["form"])
        a = res["assessment"]
        rows.append({
            "label": c["label"], "name": c["name"], "score": a["risk_score"], "level": a["risk_level"],
            "ml": res["ml"].get("score"),
            "signals": [f["id"] for f in a["findings"] if f["points"] > 0],
        })

    print(f"Set: {set_name} ({len(rows)} cases). Reputation check disabled. Real ML model.\n")
    print(f"{'label':10s} {'score':>5s} {'level':7s} {'ml':>5s}  case / signals")
    for r in rows:
        ml = "-" if r["ml"] is None else f"{r['ml']:.2f}"
        print(f"{r['label']:10s} {r['score']:>5d} {r['level']:7s} {ml:>5s}  {r['name']}  {r['signals']}")

    medium_up = confusion(rows, lambda r: r["level"] != "Low")
    high_only = confusion(rows, lambda r: r["level"] == "High")
    for title, m in (("Flag at Medium or High", medium_up), ("Flag at High only", high_only)):
        print(f"\n{title}: caught {m['TP']}/{m['scam_total']} scam-style (missed {m['FN']}), "
              f"flagged {m['FP']}/{m['genuine_total']} genuine-style (false alarms)")

    print("\nMissed scam-style at Medium or High:", [r["name"] for r in rows if r["label"] == "scam" and r["level"] == "Low"])
    print("False alarms at Medium or High:", [r["name"] for r in rows if r["label"] == "genuine" and r["level"] != "Low"])

    REPORT_DIR.mkdir(exist_ok=True)
    out = REPORT_DIR / f"pipeline_eval_{set_name}.json"
    out.write_text(json.dumps({"set": set_name, "medium_or_high": medium_up, "high_only": high_only,
                               "cases": rows}, indent=2), encoding="utf-8")
    print(f"\nSaved to {out}")


if __name__ == "__main__":
    main()
