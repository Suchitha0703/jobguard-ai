import json
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
REPORTS = BASE / "reports"


def load(name):
    path = REPORTS / name
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8-sig"))


def model_section(m):
    if not m:
        return ["Not yet run. Run python ml_model\\final_report.py.", ""]
    out = [f"PR-AUC on the test set: **{m['pr_auc']}** (random-guess baseline {m['baseline_pr_auc']}).", "",
           "| Level | Threshold | Precision | Recall | Missed scams (FN) | False alarms (FP) |", "|---|---|---|---|---|---|"]
    for key, label in (("medium_or_above", "Medium or above"), ("high", "High")):
        t = m["thresholds"][key]
        out.append(f"| {label} | {t['threshold']} | {t['precision']} | {t['recall']} | {t['FN']} | {t['FP']} |")
    out.append("")
    return out


def pipeline_section(title, data):
    if not data:
        return [f"### {title}", "", "Not yet run.", ""]
    out = [f"### {title}", "", "| Operating point | Scam-style caught | Scam-style missed | Genuine-style flagged | Genuine-style clear |",
           "|---|---|---|---|---|"]
    for key, label in (("medium_or_high", "Flag at Medium or High"), ("high_only", "Flag at High only")):
        m = data[key]
        out.append(f"| {label} | {m['TP']}/{m['scam_total']} | {m['FN']} | {m['FP']}/{m['genuine_total']} | {m['TN']} |")
    out += ["", "| Label | Score | Level | ML score | Case | Signals with points |", "|---|---|---|---|---|---|"]
    for c in data["cases"]:
        ml = "-" if c["ml"] is None else f"{c['ml']:.2f}"
        out.append(f"| {c['label']} | {c['score']} | {c['level']} | {ml} | {c['name']} | {', '.join(c['signals']) or 'none'} |")
    out.append("")
    return out


def main():
    lines = ["# JobGuard AI evaluation report", "",
             "Generated from the saved result files in reports/. No figure here is typed by hand.", "",
             "## 1. ML model (EMSCAD, held-out test set)", ""]
    lines += model_section(load("model_evaluation.json"))
    lines += ["## 2. Full pipeline on labelled postings", "",
              "Reputation checks are disabled in these runs. Scam-style and genuine-style labels are the author's own judgement, "
              "and ambiguous cases are listed but never counted as errors.", ""]
    lines += pipeline_section("Development set (written by the author while building the rules, so optimistic)",
                              load("pipeline_eval_development.json"))
    lines += pipeline_section("Second set (written by the AI assistant, synthetic, run once, not independent of the rules)", load("pipeline_eval_fresh.json"))
    lines += ["## 3. How to read these numbers", "",
              "- Small samples: a handful of cases cannot support accuracy claims.",
              "- The development set was used while tuning rules, so treat it as a behaviour check.",
              "- Low risk means few warning signs were found by the checks that ran. It never means genuine.", ""]
    out = REPORTS / "evaluation_report.md"
    out.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()

