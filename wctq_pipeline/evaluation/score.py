"""
Evaluation (task 5.4): compare any list of changes (system, B1, B2) with the
gold list and report the two measures behind the proposed 9 November gate:

  recall            share of gold material changes found
  numeric accuracy  share of matched changes whose numbers agree with gold

plus precision, citation completeness and recall by category.

    python -m wctq_pipeline.evaluation.score --pair JPM_2024Q3 \
        --gold labels/JPM_2024Q3/gold.csv \
        --system outputs/JPM_2024Q3/system_changes.csv \
        --system outputs/JPM_2024Q3/b1_changes.csv \
        --system outputs/JPM_2024Q3/b2_changes.csv

Agreement check between two labelers (proposal 8.1: F1 >= 0.7, kappa >= 0.6):

    python -m wctq_pipeline.evaluation.score --agreement \
        labels/JPM_2024Q3/james.csv labels/JPM_2024Q3/an.csv

Matching rule (proposal 8.1): same metric or topic, same reference basis and
same direction. The script does the first pass; a match made on topic words
rather than an exact KPI key is marked needs_review for a human to confirm.

Reviewed matches (2 Nov minutes): pairs checked by hand, mostly call items the
word-overlap match misses, are kept in labels/<PAIR>/reviewed_matches.csv and
read with --reviewed. A reviewed row overrides the automatic match for its gold
row. Recall is then reported as a range: the lower figure counts only pairs
decided "clear"; the upper also counts "plausible" and pairs still waiting for
a decision. A "rejected" pair never counts.

    python -m wctq_pipeline.evaluation.score --pair JPM_2024Q3 \
        --gold labels/JPM_2024Q3/gold.csv --reviewed labels/JPM_2024Q3/reviewed_matches.csv \
        --system outputs/JPM_2024Q3/system_changes.csv --system outputs/JPM_2024Q3/b2_changes.csv
"""
import argparse
import csv
import re
from pathlib import Path

from wctq_pipeline.pipeline.segments import same_segment as segments_match, segment_of_topic
from wctq_pipeline.schemas.change_record import Basis, ChangeRecord, Direction, read_changes

# Directions that count as the same claim
SAME_DIRECTION = {
    "up": ["up", "beat", "raised"],
    "down": ["down", "miss", "lowered"],
    "beat": ["beat", "up"],
    "miss": ["miss", "down"],
    "raised": ["raised", "up"],
    "lowered": ["lowered", "down"],
    "emerged": ["emerged", "added"],
    "added": ["added", "emerged", "initiated"],
    "initiated": ["initiated", "added"],
    "disappeared": ["disappeared", "dropped", "withdrawn"],
    "dropped": ["dropped", "disappeared"],
    "withdrawn": ["withdrawn", "disappeared"],
}
STOP_WORDS = ["the", "and", "of", "in", "for", "vs", "to", "a", "on", "ratio", "total"]
TOPIC_MATCH = 0.5        # word-overlap (Jaccard) needed for a topic match
REL_TOL = 0.005          # numbers agree within 0.5% relative ...
ABS_TOL = {"bp": 1.0, "pct": 0.1, "usd_per_share": 0.005}   # ... or within these absolute gaps


def _words(text: str) -> set:
    out = set()
    for w in re.findall(r"[a-z0-9]+", text.lower()):
        if w not in STOP_WORDS:
            out.add(w)
    return out


def topic_similarity(a: str, b: str) -> float:
    wa = _words(a)
    wb = _words(b)
    if len(wa) == 0 or len(wb) == 0:
        return 0.0
    return len(wa & wb) / len(wa | wb)


def directions_agree(a: Direction, b: Direction) -> bool:
    if a == b:
        return True
    return b.value in SAME_DIRECTION.get(a.value, [])


def match_score(gold: ChangeRecord, pred: ChangeRecord):
    """Returns (score, needs_review) or None if the two cannot be the same change."""
    if gold.basis != pred.basis:
        return None
    if not directions_agree(gold.direction, pred.direction):
        return None
    if gold.kpi != "" and gold.kpi != "other" and gold.kpi == pred.kpi:
        # Same KPI for two different named segments is not the same change
        # (added 5 Nov: 'Net income - CIB' had been paired with Corporate's).
        # Only segment rows (category 3) are checked: elsewhere a final bracket
        # is often a basis ('(FTE)'), not a segment (12 Nov, USB labels).
        gs = segment_of_topic(gold.metric_or_topic)
        ps = segment_of_topic(pred.metric_or_topic)
        if gold.category == 3 and pred.category == 3 and gs and ps and not segments_match(gs, ps):
            return None
        same_segment = 1.0 if bool(gs) == bool(ps) else 0.5
        return 1.0 + same_segment + 0.01 * topic_similarity(gold.metric_or_topic, pred.metric_or_topic), False
    sim = topic_similarity(gold.metric_or_topic, pred.metric_or_topic)
    if sim >= TOPIC_MATCH:
        return sim, True
    return None


def match(gold: list[ChangeRecord], pred: list[ChangeRecord]) -> list[tuple]:
    """Greedy one-to-one matching, best pairs first. Returns
    [(gold_record, pred_record, needs_review)]."""
    candidates = []
    for i in range(len(gold)):
        for j in range(len(pred)):
            s = match_score(gold[i], pred[j])
            if s is not None:
                candidates.append((s[0], i, j, s[1]))
    candidates.sort(key=lambda t: (-t[0], t[1], t[2]))
    used_g = []
    used_p = []
    pairs = []
    for score, i, j, review in candidates:
        if i in used_g or j in used_p:
            continue
        used_g.append(i)
        used_p.append(j)
        pairs.append((gold[i], pred[j], review))
    return pairs


LABEL_SCALES = {"usd_th": 1e3, "usd_mn": 1e6, "usd_bn": 1e9, "usd_tn": 1e12,
                # spelled out by the guidance extraction (e.g. "usd billions")
                "usd thousands": 1e3, "usd millions": 1e6, "usd billions": 1e9, "usd trillions": 1e12}


def to_base(value: float, unit: str) -> tuple[float, str]:
    """Labelers may write dollar amounts as printed (12.9 with unit usd_bn);
    the system stores dollars. Bring both to dollars."""
    u = unit.strip().lower()
    if u in LABEL_SCALES:
        return value * LABEL_SCALES[u], "usd"
    return value, u.split(" ")[0]


def numbers_agree(gold: ChangeRecord, pred: ChangeRecord):
    """True/False when gold states a number to compare, None otherwise.
    Compares the current value if both have it, else the size."""
    pairs = []
    if gold.current_value is not None and pred.current_value is not None:
        g, gu = to_base(gold.current_value, gold.value_unit)
        p, pu = to_base(pred.current_value, pred.value_unit)
        if gu != pu:
            return False
        # Gold written as printed (e.g. 12.9 bn) is only precise to half the last
        # digit; allow that rounding (assumes one printed decimal).
        scale = LABEL_SCALES.get(gold.value_unit.strip().lower())
        if scale is not None and abs(g - p) <= 0.05 * scale:
            return True
        pairs.append((g, p, gu))
    elif gold.size_value is not None and pred.size_value is not None and gold.size_unit == pred.size_unit:
        pairs.append((gold.size_value, pred.size_value, gold.size_unit))
    if len(pairs) == 0:
        return None
    g, p, unit = pairs[0]
    if abs(g - p) <= ABS_TOL.get(unit, 0.0):
        return True
    return abs(g - p) <= REL_TOL * max(abs(g), 1e-12)


def _usable(records: list[ChangeRecord]) -> list[ChangeRecord]:
    out = []
    for r in records:
        if r.material and not r.abstained:
            out.append(r)
    return out


REVIEW_DECISIONS = ["clear", "plausible", "rejected"]


def read_reviewed(path: Path) -> list[dict]:
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def apply_reviewed(pairs: list, gold: list[ChangeRecord], pred: list[ChangeRecord], reviewed: list[dict]):
    """Returns (lower_pairs, upper_pairs, applied) after the reviewed rows for
    this output. The output row is found by its topic; the id is used only when
    no topic is given, because ids are renumbered between runs and the same id
    can be a different change. A pair whose topic is not in this output is
    'not found' and changes nothing.
    applied: [(gold_id, pred_id, decision)], decision 'pending' if no final."""
    gold_by_id = {g.change_id: g for g in gold}
    lower = list(pairs)
    upper = list(pairs)
    applied = []
    for row in reviewed:
        g = gold_by_id.get(row["gold_id"])
        if g is None:
            continue
        p = None
        for cand in pred:
            if row.get("output_topic"):
                if cand.metric_or_topic == row["output_topic"]:
                    p = cand
                    break
            elif cand.change_id == row["output_change_id"]:
                p = cand
                break
        if p is None:
            applied.append((g.change_id, "", "not found"))
            continue
        decision = row.get("final", "").strip().lower()
        if decision not in REVIEW_DECISIONS:
            decision = "pending"
        applied.append((g.change_id, p.change_id, decision))
        for bound, accept in [(lower, ["clear"]), (upper, ["clear", "plausible", "pending"])]:
            keep = [t for t in bound if t[0].change_id != g.change_id and t[1].change_id != p.change_id]
            if decision in accept:
                keep.append((g, p, False))
            bound[:] = keep
    return lower, upper, applied


def score_one(gold_all: list[ChangeRecord], pred_all: list[ChangeRecord],
              reviewed: list[dict] | None = None) -> tuple[dict, list]:
    gold = _usable(gold_all)
    pred = _usable(pred_all)
    pairs = match(gold, pred)
    n_num = 0
    n_num_ok = 0
    rows = []
    for g, p, review in pairs:
        ok = numbers_agree(g, p)
        if ok is not None:
            n_num = n_num + 1
            if ok:
                n_num_ok = n_num_ok + 1
        rows.append({"gold_id": g.change_id, "pred_id": p.change_id, "category": g.category,
                     "gold_topic": g.metric_or_topic, "pred_topic": p.metric_or_topic,
                     "basis": g.basis.value, "numbers_agree": "" if ok is None else str(ok),
                     "needs_review": str(review)})
    matched_g = [row["gold_id"] for row in rows]
    matched_p = [row["pred_id"] for row in rows]
    for g in gold:
        if g.change_id not in matched_g:
            rows.append({"gold_id": g.change_id, "pred_id": "", "category": g.category,
                         "gold_topic": g.metric_or_topic, "pred_topic": "", "basis": g.basis.value,
                         "numbers_agree": "", "needs_review": "missed"})
    for p in pred:
        if p.change_id not in matched_p:
            rows.append({"gold_id": "", "pred_id": p.change_id, "category": p.category,
                         "gold_topic": "", "pred_topic": p.metric_or_topic, "basis": p.basis.value,
                         "numbers_agree": "", "needs_review": "not in gold: review if material"})

    cited = 0
    for p in pred:
        if len(p.citations) > 0:
            cited = cited + 1
    by_cat = {}
    for g in gold:
        if g.category not in by_cat:
            by_cat[g.category] = [0, 0]
        by_cat[g.category][0] = by_cat[g.category][0] + 1
        if g.change_id in matched_g:
            by_cat[g.category][1] = by_cat[g.category][1] + 1
    # Recall on the gold rows labelers marked high priority (guide v2.1, 4.7)
    high = [g for g in gold if g.priority == "high"]
    high_found = sum(1 for g in high if g.change_id in matched_g)
    summary = {
        "n_gold": len(gold),
        "n_pred": len(pred),
        "n_matched": len(pairs),
        "recall": len(pairs) / len(gold) if gold else None,
        "n_gold_high": len(high),
        "recall_high_priority": high_found / len(high) if high else None,
        "precision_first_pass": len(pairs) / len(pred) if pred else None,
        "numeric_checked": n_num,
        "numeric_correct": n_num_ok,
        "numeric_accuracy": n_num_ok / n_num if n_num else None,
        "citation_completeness": cited / len(pred) if pred else None,
        "matches_needing_review": sum(1 for g, p, r in pairs if r),
        "recall_by_category": "; ".join(str(c) + ":" + str(by_cat[c][1]) + "/" + str(by_cat[c][0])
                                        for c in sorted(by_cat)),
    }
    if reviewed:
        lower, upper, applied = apply_reviewed(pairs, gold, pred, reviewed)
        for name, bound in [("reviewed", lower), ("reviewed_upper", upper)]:
            found = [g.change_id for g, p, r in bound]
            summary["recall_" + name] = len(bound) / len(gold) if gold else None
            summary["recall_high_priority_" + name] = (sum(1 for g in high if g.change_id in found) / len(high)
                                                       if high else None)
        checked = [numbers_agree(g, p) for g, p, r in lower]
        checked = [ok for ok in checked if ok is not None]
        summary["numeric_accuracy_reviewed"] = sum(checked) / len(checked) if checked else None
        summary["reviewed_applied"] = "; ".join(gid[-3:] + "=" + d for gid, pid, d in applied)
        for gid, pid, d in applied:
            rows.append({"gold_id": gid, "pred_id": pid, "category": "", "gold_topic": "", "pred_topic": "",
                         "basis": "", "numbers_agree": "", "needs_review": "reviewed: " + d})
    return summary, rows


def agreement(a: list[ChangeRecord], b: list[ChangeRecord]) -> dict:
    """F1 between two labelers' lists, and Cohen's kappa on category for the
    matched pairs (proposal 8.1)."""
    la = _usable(a)
    lb = _usable(b)
    pairs = match(la, lb)
    precision = len(pairs) / len(lb) if lb else 0.0
    recall = len(pairs) / len(la) if la else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall > 0 else 0.0
    n = len(pairs)
    kappa = None
    if n > 0:
        agree = 0
        count_a = {}
        count_b = {}
        for x, y, _ in pairs:
            if x.category == y.category:
                agree = agree + 1
            count_a[x.category] = count_a.get(x.category, 0) + 1
            count_b[y.category] = count_b.get(y.category, 0) + 1
        po = agree / n
        pe = 0.0
        for c in count_a:
            pe = pe + (count_a[c] / n) * (count_b.get(c, 0) / n)
        kappa = (po - pe) / (1 - pe) if pe < 1 else 1.0
    return {"n_a": len(la), "n_b": len(lb), "n_matched": n, "f1": f1, "kappa_category": kappa,
            "passes_f1_0.7": f1 >= 0.7, "passes_kappa_0.6": kappa is not None and kappa >= 0.6}


def _fmt(x):
    if x is None:
        return ""
    if isinstance(x, float):
        return str(round(x, 4))
    return str(x)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pair", help="bank-quarter, e.g. JPM_2024Q3")
    ap.add_argument("--gold")
    ap.add_argument("--system", action="append", default=[], help="change-record CSV; repeat for several")
    ap.add_argument("--out", help="scores CSV (default outputs/<pair>/scores.csv)")
    ap.add_argument("--agreement", nargs=2, metavar=("LABELS_A", "LABELS_B"))
    ap.add_argument("--reviewed", help="reviewed_matches.csv (pairs checked by hand)")
    args = ap.parse_args()

    if args.agreement:
        res = agreement(read_changes(Path(args.agreement[0])), read_changes(Path(args.agreement[1])))
        for k in res:
            print(k + ":", _fmt(res[k]))
        return

    gold = read_changes(Path(args.gold))
    out = Path(args.out) if args.out else Path("outputs") / args.pair / "scores.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    all_rows = []
    summaries = []
    reviewed_all = read_reviewed(Path(args.reviewed)) if args.reviewed else []
    for path in args.system:
        pred = read_changes(Path(path))
        reviewed = [r for r in reviewed_all if Path(r["output_file"]).name == Path(path).name]
        summary, rows = score_one(gold, pred, reviewed)
        name = Path(path).stem.replace("_changes", "")
        summary = {"source": name, **summary}
        summaries.append(summary)
        for r in rows:
            all_rows.append({"source": name, **r})
        print(name + ": recall " + _fmt(summary["recall"]) + ", numeric accuracy "
              + _fmt(summary["numeric_accuracy"]) + ", matched " + str(summary["n_matched"]) + "/"
              + str(summary["n_gold"]) + " (" + str(summary["matches_needing_review"]) + " need review)"
              + (", with reviewed matches " + _fmt(summary["recall_reviewed"]) + " to "
                 + _fmt(summary["recall_reviewed_upper"]) if "recall_reviewed" in summary else ""))
    fields = []
    for s in summaries:
        for k in s:
            if k not in fields:
                fields.append(k)
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for s in summaries:
            w.writerow({k: _fmt(s[k]) for k in s})
    matches_path = out.with_name(out.stem + "_matches.csv")
    with open(matches_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(all_rows[0].keys()))
        w.writeheader()
        for r in all_rows:
            w.writerow(r)
    print("wrote", out, "and", matches_path)


if __name__ == "__main__":
    main()
