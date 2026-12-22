"""
Why does the system miss a gold change? For each gold change, one of:

  in_brief          matched by a material record that made the brief's top 12
  ranked_out        matched by a material record ranked below the top 12      -> ranking
  not_material      matched only by a candidate marked not material           -> thresholds / rules
  not_found         no candidate at all                                       -> extraction or comparison

Also splits numeric accuracy into XBRL-verified numbers and source-only
numbers, which Stuart asked to see reported separately (19 Oct). A system
record's confidence is "high" only when its current value was verified
against XBRL (compare.numeric_candidates), so confidence is the split.

Run after gold.csv exists (it reads no labels before then):
    python -m wctq_pipeline.evaluation.diagnose --gold labels/JPM_2024Q3/gold.csv \
        --system outputs/JPM_2024Q3/system_changes.csv
"""
import argparse
import csv
from pathlib import Path

from wctq_pipeline.evaluation.score import _usable, match, numbers_agree
from wctq_pipeline.pipeline.brief import rank
from wctq_pipeline.schemas.change_record import Confidence, read_changes

CREDIT_KPIS = ["provision", "nco", "nco_ratio", "acl", "acl_ratio", "card_nco_rate", "npl", "npa"]
GROUPS = [("credit", lambda g: g.kpi in CREDIT_KPIS),
          ("call commentary (6-9)", lambda g: g.category in (6, 7, 8, 9)),
          ("other", lambda g: True)]
STATUSES = ["in_brief", "ranked_out", "not_material", "not_found"]


def group_of(g) -> str:
    for name, test in GROUPS:
        if test(g):
            return name
    return "other"


def diagnose(gold_all, system_all) -> tuple[list[dict], dict]:
    gold = _usable(gold_all)
    top, _, _ = rank(system_all)
    top_ids = {r.change_id for r in top}
    candidates = [r for r in system_all if not r.abstained]
    material = [r for r in candidates if r.material]
    # Match against material records first, so a gold change found both ways counts as material.
    found_material = {g.change_id: (p, review) for g, p, review in match(gold, material)}
    rest = [g for g in gold if g.change_id not in found_material]
    nonmat = [r for r in candidates if not r.material]
    found_nonmat = {g.change_id: (p, review) for g, p, review in match(rest, nonmat)}

    rows = []
    for g in gold:
        if g.change_id in found_material:
            p, review = found_material[g.change_id]
            status = "in_brief" if p.change_id in top_ids else "ranked_out"
        elif g.change_id in found_nonmat:
            p, review = found_nonmat[g.change_id]
            status = "not_material"
        else:
            p, review, status = None, False, "not_found"
        rows.append({"gold_id": g.change_id, "group": group_of(g), "category": g.category,
                     "gold_topic": g.metric_or_topic, "basis": g.basis.value, "status": status,
                     "system_id": p.change_id if p else "", "system_topic": p.metric_or_topic if p else "",
                     "match_needs_review": str(review)})

    summary = {}
    for name, _ in GROUPS:
        sub = [r for r in rows if r["group"] == name]
        summary[name] = {s: sum(1 for r in sub if r["status"] == s) for s in STATUSES}
        summary[name]["n_gold"] = len(sub)

    # Numeric accuracy, XBRL-verified vs source-only, over matched material records.
    split = {"xbrl_verified": [0, 0], "source_only": [0, 0]}
    for g in gold:
        if g.change_id not in found_material:
            continue
        p, _ = found_material[g.change_id]
        ok = numbers_agree(g, p)
        if ok is None:
            continue
        key = "xbrl_verified" if p.confidence == Confidence.HIGH else "source_only"
        split[key][0] += 1
        split[key][1] += 1 if ok else 0
    summary["numeric"] = {k: {"checked": v[0], "correct": v[1], "accuracy": (v[1] / v[0]) if v[0] else None}
                          for k, v in split.items()}
    return rows, summary


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gold", required=True)
    ap.add_argument("--system", required=True)
    ap.add_argument("--out", help="CSV (default: next to the system file, diagnose_<name>.csv)")
    args = ap.parse_args()
    rows, summary = diagnose(read_changes(Path(args.gold)), read_changes(Path(args.system)))
    out = Path(args.out) if args.out else Path(args.system).with_name("diagnose_" + Path(args.system).stem + ".csv")
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()) if rows else ["gold_id"])
        w.writeheader()
        w.writerows(rows)
    for name, s in summary.items():
        print(name, s)
    print("rows ->", out)


if __name__ == "__main__":
    main()
