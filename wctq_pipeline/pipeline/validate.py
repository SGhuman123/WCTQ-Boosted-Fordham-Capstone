"""
Stage 3: validation. Code checks every extracted number before it can be
used in a comparison.

1. Quote check: the quote must appear word for word in the cited chunk,
   and the printed number must appear inside the quote.
2. Number check: where the concept map gives an XBRL concept, the value must
   match the first-reported XBRL fact at the precision the source itself
   prints (Stuart's guidance): "12.9 billion" passes if XBRL is within
   0.05 billion.

Statuses:
  verified_xbrl     quote found and number matches XBRL
  source_only       quote found; no XBRL reference for this KPI/basis (release-table KPI)
  mismatch_xbrl     quote found but number disagrees with XBRL  -> gap, never used
  definition_gap    disagrees with XBRL on a KPI whose XBRL concept is defined
                    differently from the figure banks headline   -> gap, never used
  quote_not_found   quote not in the chunk                       -> gap, never used
  value_not_in_quote printed number not inside the quote          -> gap, never used
"""
import json
import re

from wctq_pipeline.pipeline.periods import quarter_end
from wctq_pipeline.pipeline.structured import concept_for, load_concept_map, xbrl_value

SCALE = {"units": 1.0, "thousands": 1e3, "millions": 1e6, "billions": 1e9, "trillions": 1e12}
USABLE = ["verified_xbrl", "source_only"]

# KPIs whose XBRL concept is defined differently from the figure banks headline
# (An's concept-map notes; all 18 mismatches of the 16 Oct JPM 2024Q3 run were
# these). A disagreement here is a definition gap, not a wrong number.
DEFINITION_GAPS = {
    "markets_revenue": "release Markets revenue includes NII; TradingGainsLosses is trading gains only",
    "acl": "release allowance also covers lending-related commitments; XBRL concept is loans only",
    "period_end_loans": "release total loans include held-for-sale and fair-value loans; XBRL concept is loans held for investment",
    "total_net_revenue": "release headline is often managed (FTE) basis; XBRL is GAAP",
}
# Bases that differ from the GAAP concepts in XBRL: never compared with XBRL.
NON_GAAP_WORDS = ["managed", "fte", "adjusted", "excluding", "ex-", "ex ", "non-gaap", "core"]


def normalize(text: str) -> str:
    text = text.replace("\xa0", " ").replace("’", "'").replace("‘", "'")
    text = text.replace("“", '"').replace("”", '"').replace("–", "-").replace("—", "-")
    return re.sub(r"\s+", " ", text).strip()


def printed_decimals(value_text: str) -> int:
    t = value_text.replace(",", "").replace("$", "").replace("(", "").replace(")", "").strip()
    if "." not in t:
        return 0
    return len(t.split(".", 1)[1].rstrip("%").strip())


def tolerance(value_text: str, scale: str) -> float:
    """Half a unit in the last printed digit, in base units."""
    return 0.5 * (10.0 ** (-printed_decimals(value_text))) * SCALE[scale]


def numbers_match(extracted_base: float, reference: float, tol: float) -> bool:
    return abs(extracted_base - reference) <= tol + 1e-9 * max(1.0, abs(reference))


def _quarter_for_end(end: str, quarters: list[str]):
    for q in quarters:
        if quarter_end(q) == end:
            return q
    return None


def validate_metrics(ticker: str, extraction, chunks_by_id: dict, quarters: list[str]) -> list[dict]:
    concept_rows, _ = load_concept_map()
    row_for = {}
    for r in concept_rows:
        row_for[r["kpi"]] = r

    out = []
    for m in extraction.metrics:
        item = m.model_dump(mode="json")
        item["xbrl_value"] = None
        item["xbrl_source"] = ""
        item["check_note"] = ""

        chunk = chunks_by_id.get(m.chunk_id)
        if chunk is None or normalize(m.quote) not in normalize(chunk.text):
            item["status"] = "quote_not_found"
            out.append(item)
            continue
        number_core = m.value_text.replace("(", "").replace(")", "").replace("$", "").strip()
        if number_core == "" or number_core not in normalize(m.quote):
            item["status"] = "value_not_in_quote"
            out.append(item)
            continue

        item["status"] = "source_only"
        row = row_for.get(m.kpi)
        q = _quarter_for_end(m.period_end, quarters)
        basis = m.basis_note.lower()
        non_gaap = False
        for w in NON_GAAP_WORDS:
            if w in basis or w in m.label_as_written.lower():
                non_gaap = True
        concept = "" if row is None else concept_for(row, ticker)
        if concept == "":
            item["check_note"] = "no XBRL concept for this KPI"
        elif m.segment != "":
            item["check_note"] = "segment-level figure; XBRL concept is firmwide"
        elif non_gaap:
            item["check_note"] = "basis '" + m.basis_note + "' differs from GAAP XBRL"
        elif q is None:
            item["check_note"] = "period " + m.period_end + " is not one of " + ", ".join(quarters)
        elif (m.period_type == "instant") != (row["period_type"] == "instant"):
            item["check_note"] = "period type differs from the concept's"
        else:
            ref = xbrl_value(ticker, concept, q, row["period_type"])
            if ref is None:
                item["check_note"] = "concept not tagged for " + q
            else:
                base = m.value * SCALE[m.scale]
                item["xbrl_value"] = ref["value"]
                item["xbrl_source"] = ref["concept"] + " " + ref["accession"] + " filed " + ref["filed"]
                if numbers_match(base, ref["value"], tolerance(m.value_text, m.scale)):
                    item["status"] = "verified_xbrl"
                elif m.kpi in DEFINITION_GAPS:
                    item["status"] = "definition_gap"
                    item["check_note"] = DEFINITION_GAPS[m.kpi]
                else:
                    item["status"] = "mismatch_xbrl"
        out.append(item)
    return out


def save_validation(items: list[dict], path) -> dict:
    counts = {}
    for it in items:
        counts[it["status"]] = counts.get(it["status"], 0) + 1
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"counts": counts, "items": items}, f, indent=1)
    return counts
