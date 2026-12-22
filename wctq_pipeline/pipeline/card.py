"""
Pre-earnings card (proposal v2 Section 6.1): what was known before the bank
reported. Every comparison in stage 4 is measured against this card.

The card refuses to use anything dated on or after the release date, so
comparisons never use information that arrived afterwards.
"""
import json
from datetime import datetime, timezone

from wctq_pipeline.pipeline.consensus import consensus_labels
from wctq_pipeline.pipeline.extract import load_extraction
from wctq_pipeline.pipeline.periods import prev_quarter, year_ago
from wctq_pipeline.pipeline.structured import concept_for, consensus_before, load_concept_map, xbrl_value

CONSENSUS_MEASURES = ["EPS", "SAL", "NET", "PRE"]


def build_card(ticker: str, quarter: str, docs: dict, out_dir) -> dict:
    if "release" not in docs:
        raise RuntimeError(ticker + " " + quarter + ": no earnings release found; cannot set the card cutoff")
    cutoff_time = docs["release"]["acceptance_time"]
    cutoff_date = docs["release"]["filing_date"]
    q_prev = prev_quarter(quarter)
    q_yago = year_ago(quarter)

    concept_rows, concept_file = load_concept_map()
    prior = {}
    excluded = []
    for row in concept_rows:
        kpi = row["kpi"]
        concept = concept_for(row, ticker)
        if concept == "":
            prior[kpi] = {"status": "no XBRL concept: " + row.get("notes", "")}
            continue
        entry = {"concept": concept, "period_type": row["period_type"]}
        for label, q in [("prev", q_prev), ("year_ago", q_yago)]:
            v = xbrl_value(ticker, concept, q, row["period_type"])
            if v is not None and v["filed"] >= cutoff_date:
                excluded.append(kpi + " " + q + ": filed " + v["filed"] + ", not before the release")
                v = None
            entry[label] = v
        prior[kpi] = entry

    consensus = {}
    for m in CONSENSUS_MEASURES:
        cons = consensus_before(ticker, quarter, m, cutoff_date)
        if cons is not None:
            # Preserve raw source for provenance; use these fields for display.
            cons = dict(cons)
            cons["source_label"], cons["citation_doc_id"] = consensus_labels(cons, ticker)
        consensus[m] = cons

    # Prior guidance and narrative come from last quarter's extraction, if it has been run.
    prev_ex = load_extraction(out_dir, q_prev)
    if prev_ex is None:
        prior_guidance = "not extracted (run the pipeline with the LLM stages on " + q_prev + ")"
        prior_narrative = prior_guidance
        bank_specific = []
    else:
        prior_guidance = []
        for g in prev_ex.guidance:
            prior_guidance.append(g.model_dump(mode="json"))
        if "transcript" in docs and prev_ex.statements:
            prior_narrative = {"statements": [s.model_dump(mode="json") for s in prev_ex.statements],
                               "questions": [q.model_dump(mode="json") for q in prev_ex.questions]}
        else:
            prior_narrative = "prior narrative unavailable"
        bank_specific = []
        for mt in prev_ex.metrics:
            if mt.kpi == "other" and mt.label_as_written not in bank_specific:
                bank_specific.append(mt.label_as_written)

    card = {
        "ticker": ticker,
        "quarter": quarter,
        "compared_with": {"prev": q_prev, "year_ago": q_yago},
        "release_doc_id": docs["release"]["doc_id"],
        "information_cutoff": cutoff_time,
        "created_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "concept_map_file": concept_file,
        "prior_figures": prior,
        "excluded_after_cutoff": excluded,
        "consensus": consensus,
        "consensus_note": "Bloomberg BEst as-of before the release when available; else last monthly I/B/E/S statistic (may be stale). No NII, NIM, provision or CET1 consensus exists.",
        "prior_guidance": prior_guidance,
        "prior_narrative": prior_narrative,
        "kpi_list": [r["kpi"] for r in concept_rows] + bank_specific,
    }
    out_dir.mkdir(parents=True, exist_ok=True)
    with open(out_dir / "card.json", "w", encoding="utf-8") as f:
        json.dump(card, f, indent=1)
    return card
