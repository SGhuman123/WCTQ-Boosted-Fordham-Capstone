"""
Stage 4: comparison. Code computes every change: QoQ, YoY, versus consensus,
versus prior guidance, KPIs added or dropped. The model never calculates;
its only job here is to label paired narrative statements (categories 6-9).

Output: candidate ChangeRecords, each with a material flag set by the
proposed thresholds in settings.THRESHOLDS, and a metric table showing every
value used and where it came from.
"""
import csv
import difflib
import json
import re

from wctq_pipeline import settings
from wctq_pipeline.pipeline.consensus import consensus_labels
from wctq_pipeline.pipeline import llm
from wctq_pipeline.pipeline.periods import prev_quarter, quarter_end, year_ago
from wctq_pipeline.pipeline.segments import segment_key
from wctq_pipeline.pipeline.structured import concept_for, load_concept_map, xbrl_value
from wctq_pipeline.pipeline.validate import SCALE, USABLE, normalize, tolerance
from wctq_pipeline.schemas.change_record import (TRANSCRIPT_CATEGORIES, Basis, ChangeRecord, Citation,
                                                 Confidence, Direction)
from wctq_pipeline.schemas.extraction import NarrativeComparison

# Which KPIs have a materiality rule (proposal v2 Section 7.1), their category,
# and how the change is measured. KPIs without a rule are still computed and
# listed, but not marked material.
RULES = [
    {"kpi": "nii", "category": 4, "qoq": "nii_qoq_pct", "yoy": "nii_yoy_pct"},
    {"kpi": "nim", "category": 4, "qoq": "nim_qoq_bp", "yoy": "nim_yoy_bp"},
    {"kpi": "noninterest_income", "category": 4, "qoq": "nonint_income_qoq_pct", "yoy": ""},
    {"kpi": "ib_fees", "category": 4, "qoq": "", "yoy": "ib_fees_yoy_pct"},
    {"kpi": "markets_revenue", "category": 4, "qoq": "", "yoy": "trading_yoy_pct"},
    {"kpi": "noninterest_expense", "category": 4, "qoq": "expense_qoq_pct", "yoy": ""},
    {"kpi": "efficiency_ratio", "category": 4, "qoq": "efficiency_qoq_bp", "yoy": ""},
    {"kpi": "provision", "category": 4, "qoq": "provision_qoq_pct", "yoy": ""},
    {"kpi": "nco_ratio", "category": 4, "qoq": "nco_ratio_qoq_bp", "yoy": ""},
    {"kpi": "acl_ratio", "category": 4, "qoq": "acl_ratio_qoq_bp", "yoy": ""},
    {"kpi": "avg_loans", "category": 10, "qoq": "loans_deposits_qoq_pct", "yoy": ""},
    {"kpi": "avg_deposits", "category": 10, "qoq": "loans_deposits_qoq_pct", "yoy": ""},
    {"kpi": "period_end_loans", "category": 10, "qoq": "loans_deposits_qoq_pct", "yoy": ""},
    {"kpi": "period_end_deposits", "category": 10, "qoq": "loans_deposits_qoq_pct", "yoy": ""},
    {"kpi": "cet1_ratio", "category": 10, "qoq": "cet1_qoq_bp", "yoy": ""},
    {"kpi": "buybacks", "category": 10, "qoq": "default_qoq_pct", "yoy": ""},
    {"kpi": "dividend_per_share", "category": 10, "qoq": "any_change", "yoy": ""},
    {"kpi": "segment_revenue", "category": 3, "qoq": "segment_revenue_move_pct", "yoy": "segment_revenue_move_pct"},
    {"kpi": "segment_net_income", "category": 3, "qoq": "segment_revenue_move_pct", "yoy": "segment_revenue_move_pct"},
]
NO_RULE_CATEGORY = 4

# Segment rule (labeling guide 4.2, agreed 31 October). Only a segment's total
# revenue and net income are segment changes. A segment's own KPI counts only
# if it passes the firm-wide rule for that KPI. Any other line reported for a
# segment (segment NII, fees, expense, AUM, sub-segment revenue) is a line
# inside the segment: listed, never material on its own.
SEGMENT_TOTALS = ["segment_revenue", "segment_net_income"]
SEGMENT_OWN_KPIS = ["nim", "efficiency_ratio", "nco_ratio", "acl_ratio", "avg_loans", "avg_deposits",
                    "period_end_loans", "period_end_deposits"]
# Bank-specific names for a segment's own ratio, by suffix (e.g. card_nco_rate).
SEGMENT_KPI_SUFFIXES = {"_nco_rate": "nco_ratio", "_nco_ratio": "nco_ratio", "_acl_ratio": "acl_ratio"}

# Lines compared as each quarter's earnings release states them (concept map
# v1.1): buybacks are net of employee issuance at some banks and gross at
# others, and the release says which.
RELEASE_BASIS_KPIS = ["buybacks"]

CONSENSUS_PAIRS = [
    {"measure": "EPS", "kpi": "eps_diluted", "label": "Diluted EPS vs consensus"},
    {"measure": "SAL", "kpi": "total_net_revenue", "label": "Revenue vs consensus (SAL)"},
    {"measure": "PRE", "kpi": "pretax_income", "label": "Pre-tax income vs consensus (PRE)"},
    {"measure": "NET", "kpi": "net_income", "label": "Net income vs consensus (NET)"},
]

KPI_LABELS = {
    "total_net_revenue": "Total net revenue", "nii": "Net interest income", "nim": "Net interest margin",
    "noninterest_income": "Noninterest income", "noninterest_expense": "Noninterest expense",
    "provision": "Provision for credit losses", "net_income": "Net income", "eps_diluted": "Diluted EPS",
    "pretax_income": "Pre-tax income", "ib_fees": "Investment banking fees", "markets_revenue": "Markets revenue",
    "efficiency_ratio": "Efficiency ratio", "nco_ratio": "Net charge-off ratio", "acl_ratio": "Allowance ratio",
    "avg_loans": "Average loans", "avg_deposits": "Average deposits", "period_end_loans": "Period-end loans",
    "period_end_deposits": "Period-end deposits", "cet1_ratio": "CET1 ratio", "buybacks": "Share buybacks",
    "dividend_per_share": "Dividend per share", "acl": "Allowance for loan losses", "rotce": "ROTCE",
    "tbvps": "Tangible book value per share", "segment_revenue": "Segment revenue",
}


# ---------------------------------------------------------------- the value table
def _accession_doc_ids() -> dict:
    out = {}
    with open(settings.MANIFEST, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["doc_type"] in ("10-Q", "10-K"):
                out[row["accession"]] = row["doc_id"]
    return out


def _doc_of_chunk(chunk_id: str) -> str:
    return chunk_id.split("#", 1)[0]


def segment_names(names) -> dict:
    """{name as written: canonical name}. The canonical name is the longest
    name with the same key, so the bank's full segment name wins."""
    longest = {}
    for n in names:
        if n == "":
            continue
        k = segment_key(n)
        if k not in longest or len(n) > len(longest[k]):
            longest[k] = n
    out = {"": ""}
    for n in names:
        if n != "":
            out[n] = longest[segment_key(n)]
    return out


def drop_duplicate_segment_series(values: dict) -> dict:
    """The same KPI series printed under two segment names (card NCO rate on the
    CCB page and on the Card Services page) is one series. Keep the segment
    whose name shares a word with the KPI, else the longest name."""
    by_kpi = {}
    for kpi, segment in values:
        if segment != "":
            by_kpi.setdefault(kpi, []).append(segment)
    drop = []
    for kpi in by_kpi:
        segs = by_kpi[kpi]
        for i in range(len(segs)):
            for j in range(i + 1, len(segs)):
                a = values[(kpi, segs[i])]
                b = values[(kpi, segs[j])]
                common = [q for q in a if q in b]
                if len(common) < 2 or len(common) != len(a) or len(common) != len(b):
                    continue
                if any(abs(a[q]["value"] - b[q]["value"]) > 1e-9 for q in common):
                    continue
                kpi_words = set(kpi.lower().split("_"))

                def rank(s):
                    return (len(kpi_words & set(s.lower().split())) > 0, len(s))
                drop.append((kpi, segs[j] if rank(segs[i]) >= rank(segs[j]) else segs[i]))
    for key in set(drop):
        del values[key]
    return values


def _release_basis(kpi, quarter, validated, prior_ex, release_docs):
    """(current item, prior metric) for a RELEASE_BASIS_KPIS line, each as
    stated in its own quarter's earnings release; None if either release does
    not state it."""
    q_prev = prev_quarter(quarter)
    cur = [it for it in validated if it["kpi"] == kpi and it["segment"] == "" and it["status"] in USABLE
           and it["period_type"] == "quarter" and it["period_end"] == quarter_end(quarter)
           and _doc_of_chunk(it["chunk_id"]) == release_docs.get(quarter)]
    pri = [m for m in prior_ex.metrics if m.kpi == kpi and m.segment == "" and m.period_type == "quarter"
           and m.period_end == quarter_end(q_prev) and _doc_of_chunk(m.chunk_id) == release_docs.get(q_prev)]
    if not cur or not pri:
        return None
    return cur[0], pri[0]


def build_value_table(ticker: str, quarter: str, card: dict, validated, use_xbrl_current: bool,
                      prior_ex=None, release_docs=None) -> dict:
    """values[(kpi, segment)][quarter] = {"value", "unit", "citation", "source", "note"}.
    validated is the stage 3 output for the current documents (None in B1 mode).
    use_xbrl_current: take current-quarter figures from XBRL (B1 baseline; the
    10-Q arrives weeks after the release, so this is not a release-day view).
    prior_ex: the prior quarter's extraction, read for the segment totals a
    year before the prior quarter (the segment rule's growth test) and for the
    prior release's RELEASE_BASIS_KPIS figures.
    release_docs: {quarter: doc_id of that quarter's earnings release}."""
    q_prev = prev_quarter(quarter)
    q_yago = year_ago(quarter)
    acc_doc = _accession_doc_ids()
    values = {}
    locked = []
    names = [it["segment"] for it in (validated or [])]
    if prior_ex is not None:
        names = names + [m.segment for m in prior_ex.metrics]
    canon = segment_names(names)

    def put(kpi, segment, q, value, unit, citation, source, note=""):
        key = (kpi, segment)
        if key in locked:
            return
        if key not in values:
            values[key] = {}
        if q not in values[key]:
            values[key][q] = {"value": value, "unit": unit, "citation": citation, "source": source, "note": note}

    # Concept map v1.1 (An, draft 4 Nov): these lines are compared as each
    # quarter's release states them, so both sides are on the bank's own basis
    # (JPM: net of employee issuance). Other documents' figures for the line
    # are not mixed in; without both releases the general path below applies.
    if validated is not None and prior_ex is not None and release_docs:
        for kpi in RELEASE_BASIS_KPIS:
            pair = _release_basis(kpi, quarter, validated, prior_ex, release_docs)
            if pair is None:
                continue
            c, p = pair
            basis_flag = ""
            if ("net" in c["label_as_written"].lower()) != ("net" in p.label_as_written.lower()):
                basis_flag = "; basis difference: '" + c["label_as_written"] + "' vs '" + p.label_as_written + "'"
            put(kpi, "", quarter, c["value"] * SCALE[c["scale"]], c["unit"],
                Citation(doc_id=_doc_of_chunk(c["chunk_id"]), location=c["chunk_id"]), c["status"],
                "as stated in the release: " + c["label_as_written"] + basis_flag)
            put(kpi, "", q_prev, p.value * SCALE[p.scale], p.unit,
                Citation(doc_id=_doc_of_chunk(p.chunk_id), location=p.chunk_id), "prior_documents",
                "as stated in the " + q_prev + " release: " + p.label_as_written)
            locked.append((kpi, ""))

    concept_rows, _ = load_concept_map()
    unit_of = {}
    for r in concept_rows:
        unit_of[r["kpi"]] = r["unit"]

    # Prior quarter and year-ago from the card (XBRL first reported, before the release).
    for kpi in card["prior_figures"]:
        entry = card["prior_figures"][kpi]
        for label, q in [("prev", q_prev), ("year_ago", q_yago)]:
            v = entry.get(label)
            if v:
                doc_id = acc_doc.get(v["accession"], "XBRL:" + v["accession"])
                put(kpi, "", q, v["value"], unit_of.get(kpi, ""), Citation(doc_id=doc_id, location="XBRL " + v["concept"]),
                    "xbrl_first_reported", v.get("derived", ""))

    # Current quarter.
    if use_xbrl_current:
        for r in concept_rows:
            concept = concept_for(r, ticker)
            if concept == "":
                continue
            v = xbrl_value(ticker, concept, quarter, r["period_type"])
            if v:
                doc_id = acc_doc.get(v["accession"], "XBRL:" + v["accession"])
                put(r["kpi"], "", quarter, v["value"], r["unit"],
                    Citation(doc_id=doc_id, location="XBRL " + v["concept"]), "xbrl_first_reported")

    if validated is not None:
        # Group usable extracted values by (kpi, segment, period). If they agree
        # at printed precision, use the first (verified before source-only);
        # if they disagree, record a conflict and use none.
        has_concept = []
        for r in concept_rows:
            if concept_for(r, ticker) != "":
                has_concept.append(r["kpi"])
        groups = {}
        for it in validated:
            if it["status"] not in USABLE:
                continue
            if it["period_type"] == "ytd" or it["period_type"] == "year":
                continue
            # Prior figures for these KPIs are GAAP (XBRL), so a managed/adjusted
            # figure would be compared with a different basis. Skip it.
            if it["kpi"] in has_concept and it["check_note"].startswith("basis '"):
                continue
            key = (it["kpi"], canon[it["segment"]], it["period_end"])
            if key not in groups:
                groups[key] = []
            groups[key].append(it)
        for key in groups:
            items = groups[key]
            # Verified first, then the most precisely printed ($22,565mm before $22.6bn).
            items.sort(key=lambda x: (0 if x["status"] == "verified_xbrl" else 1, _printed_tol(x)))
            kpi, segment, end = key
            q = None
            for cand in [quarter, q_prev, q_yago]:
                if quarter_end(cand) == end:
                    q = cand
            if q is None:
                continue
            first = items[0]
            base = first["value"] * SCALE[first["scale"]] if first["unit"] in ("usd",) else first["value"]
            agree = True
            for other in items[1:]:
                ob = other["value"] * SCALE[other["scale"]] if other["unit"] in ("usd",) else other["value"]
                # The same figure printed at two precisions is not a conflict.
                tol = max(_printed_tol(first), _printed_tol(other))
                if abs(ob - base) > tol + 1e-6 * max(1.0, abs(base)) and other["basis_note"] == first["basis_note"]:
                    if other["unit"] == first["unit"]:
                        agree = False
            note = ""
            if q != quarter:
                note = "as presented in the " + quarter + " documents (may be recast)"
            if not agree:
                continue    # extracted values disagree: leave a gap rather than pick one
            if kpi == "other":
                kpi = "other:" + first["label_as_written"]
            put(kpi, segment, q, base, first["unit"],
                Citation(doc_id=_doc_of_chunk(first["chunk_id"]), location=first["chunk_id"]),
                first["status"], note)

    if prior_ex is not None:
        # The prior quarter's own YoY growth needs the segment total a year
        # before it, printed in the prior quarter's documents.
        q_pp = year_ago(q_prev)
        for m in prior_ex.metrics:
            if m.kpi not in SEGMENT_TOTALS or m.segment == "" or m.period_type != "quarter":
                continue
            if m.period_end != quarter_end(q_pp) or m.unit != "usd":
                continue
            put(m.kpi, canon[m.segment], q_pp, m.value * SCALE[m.scale], m.unit,
                Citation(doc_id=_doc_of_chunk(m.chunk_id), location=m.chunk_id), "prior_documents",
                "as presented in the " + q_prev + " documents (not validated)")
    return drop_duplicate_segment_series(values)


def _printed_tol(it: dict) -> float:
    """Half a unit in the last printed digit, in the value table's units."""
    return tolerance(it["value_text"], it["scale"] if it["unit"] == "usd" else "units")


def write_value_table(values: dict, path) -> None:
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["kpi", "segment", "quarter", "value", "unit", "source", "citation", "note"])
        for key in sorted(values):
            for q in sorted(values[key]):
                v = values[key][q]
                w.writerow([key[0], key[1], q, repr(v["value"]), v["unit"], v["source"],
                            v["citation"].to_cell(), v["note"]])


# ---------------------------------------------------------------- change arithmetic
def change_size(current: float, prior: float, unit: str):
    """Returns (size_value, size_unit). Ratios printed in percent move in basis
    points; dollar and per-share amounts move in percent."""
    if unit == "pct":
        return (current - prior) * 100.0, "bp"
    if prior == 0:
        return None, ""
    return (current - prior) / abs(prior) * 100.0, "pct"


def size_text(size_value: float, size_unit: str) -> str:
    sign = "+" if size_value >= 0 else ""
    if size_unit == "bp":
        return sign + str(round(size_value)) + " bp"
    return sign + str(round(size_value, 1)) + "%"


def is_material(size_value, threshold_key: str, current: float, prior: float) -> tuple[bool, float]:
    """Returns (material, score). score = |size| / threshold, used for ranking."""
    if threshold_key == "":
        return False, 0.0
    if threshold_key == "any_change":
        changed = abs(current - prior) > 1e-9
        return changed, 1.0 if changed else 0.0
    if size_value is None:
        return False, 0.0
    t = settings.THRESHOLDS[threshold_key]
    score = abs(size_value) / t
    return score >= 1.0, score


def surprise(actual: float, consensus_mean: float, measure: str):
    """Returns (pct_diff, abs_diff, material, direction). EPS rule: material if
    the gap is at least 3% or $0.05, whichever is larger (proposal 7.1)."""
    diff = actual - consensus_mean
    pct = diff / abs(consensus_mean) * 100.0 if consensus_mean != 0 else None
    if measure == "EPS":
        bar = max(settings.THRESHOLDS["eps_vs_consensus_pct"] / 100.0 * abs(consensus_mean),
                  settings.THRESHOLDS["eps_vs_consensus_abs"])
        material = abs(diff) >= bar
    else:
        key = {"SAL": "revenue_vs_consensus_pct", "PRE": "pretax_vs_consensus_pct",
               "NET": "net_income_vs_consensus_pct"}[measure]
        material = pct is not None and abs(pct) >= settings.THRESHOLDS[key]
    if not material:
        direction = Direction.IN_LINE
    elif diff > 0:
        direction = Direction.BEAT
    else:
        direction = Direction.MISS
    return pct, diff, material, direction


# ---------------------------------------------------------------- guidance
def parse_guided_number(text: str):
    """'~$92.5' -> 92.5; '' -> None. Never guesses: anything that is not a
    plain number after removing $ , ~ % and words returns None."""
    t = text.replace(",", "").replace("$", "").replace("~", "").replace("%", "").strip()
    t = re.sub(r"^(about|approximately|approx\.?|around|roughly)\s+", "", t, flags=re.I)
    try:
        return float(t)
    except ValueError:
        return None


def _guidance_range(g):
    low = parse_guided_number(g["low_text"])
    high = parse_guided_number(g["high_text"])
    point = parse_guided_number(g["point_text"])
    if point is not None:
        return point, point
    if low is not None and high is not None:
        return low, high
    return None, None


def _norm_period(p: str) -> str:
    return re.sub(r"[^a-z0-9]", "", p.lower()).replace("fullyear", "fy").replace("20", "", 1)


def compare_guidance(prior_guidance: list, current_guidance: list):
    """Pairs guidance by KPI and period covered. Returns a list of dicts with
    direction and the two items. Qualitative guidance (no numbers) is paired
    but flagged for human review."""
    results = []
    used_prior = []
    for cur in current_guidance:
        match = None
        for i in range(len(prior_guidance)):
            p = prior_guidance[i]
            if i in used_prior:
                continue
            if p["kpi"] == cur["kpi"] and _norm_period(p["period_covered"]) == _norm_period(cur["period_covered"]):
                match = i
                break
        if match is None:
            results.append({"direction": Direction.INITIATED, "current": cur, "prior": None, "qualitative": False})
            continue
        used_prior.append(match)
        p = prior_guidance[match]
        cl, ch = _guidance_range(cur)
        pl, ph = _guidance_range(p)
        if cl is None or pl is None or cur["scale"] != p["scale"] or cur["unit"] != p["unit"]:
            results.append({"direction": Direction.SHIFT, "current": cur, "prior": p, "qualitative": True})
            continue
        c_mid = (cl + ch) / 2.0
        p_mid = (pl + ph) / 2.0
        if c_mid > p_mid:
            d = Direction.RAISED
        elif c_mid < p_mid:
            d = Direction.LOWERED
        elif (ch - cl) < (ph - pl):
            d = Direction.NARROWED
        elif (ch - cl) > (ph - pl):
            d = Direction.WIDENED
        else:
            d = Direction.REAFFIRMED
        results.append({"direction": d, "current": cur, "prior": p, "qualitative": False,
                        "current_mid": c_mid, "prior_mid": p_mid})
    return merge_duplicate_guidance(results)


def merge_duplicate_guidance(results: list) -> list:
    """Banks give the same guidance in the deck and on the call, so one change
    can be paired twice. Results with the same KPI, period, direction and
    numbers become one; the others' items are kept under "also" so their
    citations survive. Qualitative results are never merged."""
    out = []
    seen = {}
    for res in results:
        cur = res["current"]
        p = res["prior"]
        cl, ch = _guidance_range(cur)
        if res["qualitative"] or cl is None:
            out.append(res)
            continue
        prior_range = (None, None) if p is None else _guidance_range(p)
        key = (cur["kpi"], _norm_period(cur["period_covered"]), res["direction"], cur["unit"], cur["scale"],
               cl, ch, prior_range)
        if key in seen:
            seen[key].setdefault("also", []).append(res)
            continue
        seen[key] = res
        out.append(res)
    return out


# ---------------------------------------------------------------- notable items
# Labeling guide Sections 5 and 8: a one-off item in either quarter of a
# comparison flags the line move, and materiality is judged ex the item
# (Section 4: "noninterest income ... ex notable items").
NOTABLE_SIGNALS = ["significant item", "notable", "gain", "loss", "donation", "assessment", "impairment",
                   "restructuring", "severance", "special", "one-time", "nonrecurring"]
EXPENSE_WORDS = ["donation", "contribution", "expense", "assessment", "charge", "severance", "restructuring",
                 "legal", "litigation"]
NOTABLE_SHARE_OF_NET_INCOME = 0.05     # guide Section 4: a one-time item at least 5% of net income
# Which KPIs each kind of item moves. Net income and EPS are after tax; the
# items are pretax, so those lines are flagged but not adjusted.
REVENUE_LINES = ["total_net_revenue", "noninterest_income"]
FLAG_ONLY = ["net_income", "eps_diluted", "segment_net_income"]


def _quarter_of(period_end: str) -> str:
    return period_end[:4] + "Q" + str((int(period_end[5:7]) - 1) // 3 + 1)


def collect_notable_items(extractions: list, values: dict) -> dict:
    """{quarter: [item]} from every extraction's notable_item metrics. The same
    item printed in several documents is kept once. An item counts if a source
    calls it one-off (NOTABLE_SIGNALS) or it is at least 5% of that quarter's
    net income; routine disclosures such as quarterly legal expense do not.
    item = {label, side (revenue/expense/tax), effect (signed USD on its
    line), segment, chunk_ids}."""
    groups = {}
    for ex in extractions:
        if ex is None:
            continue
        for m in ex.metrics:
            if m.kpi != "notable_item" or m.period_type != "quarter" or m.period_end == "":
                continue
            text = (m.label_as_written + " " + m.basis_note).lower()
            amount = abs(m.value) * SCALE.get(m.scale, 1.0)
            if "tax" in text.replace("pretax", "").replace("pre-tax", ""):
                side = "tax"
            elif any(w in text for w in EXPENSE_WORDS):
                side = "expense"
            else:
                side = "revenue"
            negative = m.value < 0 or m.value_text.strip().startswith("(") or "loss" in text
            effect = -amount if side == "revenue" and negative else amount
            q = _quarter_of(m.period_end)
            key = (q, side, round(amount / 1e8))
            tol = tolerance(m.value_text, m.scale)
            g = groups.setdefault(key, {"quarter": q, "label": m.label_as_written, "side": side, "effect": effect,
                                        "amount": amount, "tol": tol, "segment": "", "signal": False,
                                        "chunk_ids": []})
            if tol < g["tol"]:      # keep the most precisely printed amount
                g["amount"], g["effect"], g["tol"] = amount, effect, tol
            g["segment"] = g["segment"] or m.segment
            g["signal"] = g["signal"] or any(w in text for w in NOTABLE_SIGNALS)
            g["chunk_ids"].append(m.chunk_id)
    out = {}
    for g in groups.values():
        ni = values.get(("net_income", ""), {}).get(g["quarter"])
        big = ni is not None and abs(ni["value"]) > 0 and g["amount"] >= NOTABLE_SHARE_OF_NET_INCOME * abs(ni["value"])
        if g["signal"] or big:
            out.setdefault(g["quarter"], []).append(g)
    return out


def _money(usd: float) -> str:
    return "$" + (str(round(usd / 1e9, 1)) + "bn" if abs(usd) >= 1e9 else str(round(usd / 1e6)) + "mm")


def _items_for(kpi: str, segment: str, items: list) -> list:
    """The items that move this KPI (and segment)."""
    out = []
    for it in items:
        if segment != "":
            if it["segment"].lower() != segment.lower():
                continue
            if kpi == "segment_revenue" and it["side"] != "revenue":
                continue
            if kpi not in ("segment_revenue", "segment_net_income"):
                continue
        elif kpi in REVENUE_LINES and it["side"] != "revenue":
            continue
        elif kpi == "noninterest_expense" and it["side"] != "expense":
            continue
        elif kpi in ("pretax_income", "efficiency_ratio") and it["side"] == "tax":
            continue
        elif kpi not in REVENUE_LINES + FLAG_ONLY + ["noninterest_expense", "pretax_income", "efficiency_ratio"]:
            continue
        out.append(it)
    return out


def ex_notable(kpi: str, segment: str, q: str, value: float, items: list, values: dict):
    """The value with the quarter's one-off items taken out, or None when that
    cannot be done from pretax amounts (net income, EPS)."""
    mine = _items_for(kpi, segment, items)
    rev = sum(it["effect"] for it in mine if it["side"] == "revenue")
    exp = sum(it["effect"] for it in mine if it["side"] == "expense")
    if kpi in FLAG_ONLY:
        return None if mine else value
    if kpi in REVENUE_LINES or kpi == "segment_revenue":
        return value - rev
    if kpi == "noninterest_expense":
        return value - exp
    if kpi == "pretax_income":
        return value - rev + exp
    if kpi == "efficiency_ratio":
        # Recomputed from revenue and expense even with no items this quarter,
        # so both sides of a flagged comparison are on the same footing.
        r = values.get(("total_net_revenue", ""), {}).get(q)
        e = values.get(("noninterest_expense", ""), {}).get(q)
        if r is None or e is None or r["value"] - rev == 0:
            return None
        return 100.0 * (e["value"] - exp) / (r["value"] - rev)
    return value


# ---------------------------------------------------------------- segment rule
def rule_kpi(kpi: str, segment: str, rule_for: dict) -> tuple[str, str]:
    """(KPI whose rule applies, '' or why no rule applies). A KPI variant
    ('nii_ex_markets') takes its base KPI's rule, as the guide's own example
    does for net yield excluding Markets (Section 5, category 4 'Out')."""
    if segment == "":
        if kpi in rule_for:
            return kpi, ""
        if "_ex_" in kpi and kpi.split("_ex_", 1)[0] in rule_for:
            return kpi.split("_ex_", 1)[0], ""
        return "", ""
    if kpi in SEGMENT_TOTALS:
        if " - " in segment:
            return "", "sub-segment line, not a segment change (guide 4.2)"
        return kpi, ""
    for suffix in SEGMENT_KPI_SUFFIXES:
        if kpi.endswith(suffix):
            return SEGMENT_KPI_SUFFIXES[suffix], ""
    if kpi in SEGMENT_OWN_KPIS:
        return kpi, ""
    return "", "line inside a segment, not a segment change (guide 4.2)"


def segment_total_test(kpi, segment, basis, size_value, quarter, values) -> tuple[bool, float, str]:
    """Guide 4.2 for a segment's total revenue or net income. Material if the
    segment is at least 10% of firm revenue and moves 10% or more; or, year on
    year, if its YoY growth changes by 10 pp or more or flips sign."""
    if size_value is None:
        return False, 0.0, ""
    seg_rev = values.get(("segment_revenue", segment), {}).get(quarter)
    firm_rev = values.get(("total_net_revenue", ""), {}).get(quarter)
    share = None
    if seg_rev is not None and firm_rev is not None and firm_rev["value"] != 0:
        share = seg_rev["value"] / firm_rev["value"] * 100.0
    score = 0.0
    why = []
    if share is not None and share >= settings.THRESHOLDS["segment_share_of_revenue_pct"]:
        score = abs(size_value) / settings.THRESHOLDS["segment_revenue_move_pct"]
        why.append("segment " + str(round(share)) + "% of revenue")
    else:
        why.append("segment under 10% of revenue" if share is not None else "segment share of revenue unknown")
    if basis == Basis.YOY:
        series = values.get((kpi, segment), {})
        q_prev = prev_quarter(quarter)
        a = series.get(q_prev)
        b = series.get(year_ago(q_prev))
        if a is not None and b is not None and b["value"] != 0:
            prior_growth = (a["value"] - b["value"]) / abs(b["value"]) * 100.0
            change_pp = size_value - prior_growth
            score = max(score, abs(change_pp) / settings.THRESHOLDS["segment_growth_change_pp"])
            flip = (size_value > 0 > prior_growth) or (size_value < 0 < prior_growth)
            if flip:
                score = max(score, 1.0)
            why.append("YoY growth " + size_text(size_value, "pct") + " vs " + size_text(prior_growth, "pct")
                       + " in " + q_prev + (" (sign flip)" if flip else ""))
    return score >= 1.0, score, "; ".join(why)


# ---------------------------------------------------------------- candidates
class _Ids:
    def __init__(self, ticker, quarter, source):
        self.prefix = ticker + "_" + quarter + "_" + source + "_"
        self.n = 0

    def next(self):
        self.n = self.n + 1
        return self.prefix + str(self.n).zfill(3)


def numeric_candidates(ticker, quarter, values, card, source, ids, notable=None) -> list[ChangeRecord]:
    """notable: {quarter: [item]} from collect_notable_items (full mode only)."""
    if notable is None:
        notable = {}
    q_prev = prev_quarter(quarter)
    q_yago = year_ago(quarter)
    rule_for = {}
    for r in RULES:
        rule_for[r["kpi"]] = r
    out = []
    for key in sorted(values):
        kpi, segment = key
        series = values[key]
        if quarter not in series:
            continue
        cur = series[quarter]
        base_kpi = kpi.split(":", 1)[0]
        applies, no_rule_why = rule_kpi(base_kpi, segment, rule_for)
        rule = rule_for.get(applies, {"category": NO_RULE_CATEGORY, "qoq": "", "yoy": ""})
        segment_total = segment != "" and applies in SEGMENT_TOTALS
        for basis, q_cmp, tkey in [(Basis.QOQ, q_prev, rule["qoq"]), (Basis.YOY, q_yago, rule["yoy"])]:
            if q_cmp not in series:
                continue
            pri = series[q_cmp]
            if pri["unit"] != cur["unit"]:
                continue
            size_value, size_unit = change_size(cur["value"], pri["value"], cur["unit"])

            def judge(size, c, p):
                if segment_total:
                    return segment_total_test(base_kpi, segment, basis, size, quarter, values)
                m, s = is_material(size, tkey, c, p)
                return m, s, ""
            material, score, why = judge(size_value, cur["value"], pri["value"])
            if size_value is None:
                direction = Direction.NA
            elif size_value > 0:
                direction = Direction.UP
            elif size_value < 0:
                direction = Direction.DOWN
            else:
                direction = Direction.FLAT
            label = KPI_LABELS.get(base_kpi, kpi.replace("other:", ""))
            if segment != "":
                label = label + " - " + segment
            flag = ""
            adj_note = ""
            moving = []
            for q_side in (quarter, q_cmp):
                for it in _items_for(base_kpi, segment, notable.get(q_side, [])):
                    moving.append(it)
            if moving:
                flag = "notable item: " + "; ".join(it["label"] + ", " + _money(it["amount"]) + ", " + it["quarter"]
                                                   for it in moving)
                adj_cur = ex_notable(base_kpi, segment, quarter, cur["value"], notable.get(quarter, []), values)
                adj_pri = ex_notable(base_kpi, segment, q_cmp, pri["value"], notable.get(q_cmp, []), values)
                if adj_cur is None or adj_pri is None:
                    adj_note = "; not assessed ex notable items (items are pretax)"
                else:
                    adj_size, _ = change_size(adj_cur, adj_pri, cur["unit"])
                    material, score, why = judge(adj_size, adj_cur, adj_pri)
                    adj_note = ("; materiality judged ex notable items: "
                                + (size_text(adj_size, size_unit) if adj_size is not None else "n/a")
                                + " (reported " + (size_text(size_value, size_unit) if size_value is not None else "n/a")
                                + ")")
            notes = "score=" + str(round(score, 2)) + adj_note
            if why:
                notes = notes + "; " + why
            if no_rule_why:
                notes = notes + "; " + no_rule_why
            elif tkey == "":
                notes = notes + "; no materiality rule for this KPI and basis"
            for v in (cur, pri):
                if v["note"]:
                    notes = notes + "; " + v["note"]
            out.append(ChangeRecord(
                change_id=ids.next(), ticker=ticker, quarter=quarter, source=source,
                category=3 if segment != "" else rule["category"], metric_or_topic=label, kpi=base_kpi,
                basis=basis, direction=direction,
                size=size_text(size_value, size_unit) if size_value is not None else "",
                size_value=size_value, size_unit=size_unit, current_value=cur["value"],
                prior_value=pri["value"], value_unit=cur["unit"], citations=[cur["citation"], pri["citation"]],
                confidence=Confidence.HIGH if cur["source"] in ("verified_xbrl", "xbrl_first_reported") else Confidence.MEDIUM,
                material=material, comparability_flag=flag, notes=notes))
    return out


def notable_item_candidates(ticker, quarter, notable, values, source, ids) -> list[ChangeRecord]:
    """Guide Section 5 rule 4: a notable item in this quarter is its own
    category 4 row, material at 5% of net income or more."""
    out = []
    ni = values.get(("net_income", ""), {}).get(quarter)
    for it in notable.get(quarter, []):
        material = ni is None or it["amount"] >= NOTABLE_SHARE_OF_NET_INCOME * abs(ni["value"])
        out.append(ChangeRecord(
            change_id=ids.next(), ticker=ticker, quarter=quarter, source=source, category=4,
            metric_or_topic=it["label"], kpi="notable_item", basis=Basis.NONE, direction=Direction.NA,
            current_value=it["amount"], value_unit="usd",
            citations=[Citation(doc_id=_doc_of_chunk(c), location=c) for c in sorted(set(it["chunk_ids"]))[:3]],
            confidence=Confidence.MEDIUM, material=material,
            notes=it["side"] + " item" + (" in " + it["segment"] if it["segment"] else "")))
    return out


def consensus_candidates(ticker, quarter, values, card, source, ids) -> list[ChangeRecord]:
    out = []
    for pair in CONSENSUS_PAIRS:
        cons = card["consensus"].get(pair["measure"])
        key = (pair["kpi"], "")
        if cons is None or key not in values or quarter not in values[key]:
            continue
        actual = values[key][quarter]
        a = actual["value"]
        mean = cons["mean"]
        if pair["measure"] != "EPS":
            mean = mean * 1e6     # I/B/E/S SAL/NET/PRE are in millions
        pct, diff, material, direction = surprise(a, mean, pair["measure"])
        consensus_source, consensus_citation = consensus_labels(cons, ticker)
        flag = ""
        if pair["measure"] == "EPS":
            flag = consensus_source + " EPS basis may exclude notable items; GAAP diluted EPS compared"
        if pair["measure"] == "SAL":
            flag = consensus_source + " SAL definition not yet confirmed as net revenue"
        age = consensus_age_days(cons["statpers"], card["information_cutoff"])
        stale = age is not None and age > settings.STALE_CONSENSUS_DAYS
        if stale:
            flag = ("stale consensus (as of " + str(cons["statpers"])[:10] + ", " + str(age)
                    + " days before the release)" + ("; " + flag if flag else ""))
        out.append(ChangeRecord(
            change_id=ids.next(), ticker=ticker, quarter=quarter, source=source, category=1,
            metric_or_topic=pair["label"], kpi=pair["kpi"], basis=Basis.CONSENSUS, direction=direction,
            size=size_text(pct, "pct") if pct is not None else "", size_value=pct, size_unit="pct",
            current_value=a, prior_value=mean, value_unit=actual["unit"],
            citations=[actual["citation"], Citation(doc_id=consensus_citation,
                                                    location=pair["measure"] + " mean, statpers " + cons["statpers"])],
            confidence=Confidence.LOW if stale else Confidence.MEDIUM, material=material, comparability_flag=flag,
            notes="consensus n=" + str(cons["num_estimates"])))
    return out


def consensus_age_days(statpers, information_cutoff):
    """Days between the consensus snapshot and the release (the card's cutoff)."""
    from datetime import date
    try:
        return (date.fromisoformat(str(information_cutoff)[:10]) - date.fromisoformat(str(statpers)[:10])).days
    except ValueError:
        return None


def guidance_candidates(ticker, quarter, prior_ex, current_ex, eligible, source, ids) -> list[ChangeRecord]:
    if not eligible:
        return [ChangeRecord(change_id=ids.next(), ticker=ticker, quarter=quarter, source=source, category=2,
                             metric_or_topic="Guidance", basis=Basis.GUIDANCE, direction=Direction.NA,
                             abstained=True, material=False,
                             abstain_reason="not assessed: transcript or deck missing on one side")]
    if prior_ex is None or current_ex is None:
        return []
    prior = [g.model_dump(mode="json") for g in prior_ex.guidance]
    current = [g.model_dump(mode="json") for g in current_ex.guidance]
    out = []
    for res in compare_guidance(prior, current):
        cur = res["current"]
        p = res["prior"]
        cites = [Citation(doc_id=_doc_of_chunk(cur["chunk_id"]), location=cur["chunk_id"])]
        if p is not None:
            cites.append(Citation(doc_id=_doc_of_chunk(p["chunk_id"]), location=p["chunk_id"]))
        for dup in res.get("also", []):
            for item in [dup["current"], dup["prior"]]:
                if item is not None:
                    cites.append(Citation(doc_id=_doc_of_chunk(item["chunk_id"]), location=item["chunk_id"]))
        reaffirmed = res["direction"] == Direction.REAFFIRMED
        out.append(ChangeRecord(
            change_id=ids.next(), ticker=ticker, quarter=quarter, source=source, category=2,
            metric_or_topic=cur["label_as_written"] + " (" + cur["period_covered"] + ")", kpi=cur["kpi"],
            basis=Basis.GUIDANCE, direction=res["direction"],
            current_value=res.get("current_mid"), prior_value=res.get("prior_mid"),
            value_unit=cur["unit"] + (" " + cur["scale"] if cur["unit"] == "usd" else ""),
            citations=cites, confidence=Confidence.LOW if res["qualitative"] else Confidence.MEDIUM,
            material=not reaffirmed,
            notes=("qualitative guidance; human review. " if res["qualitative"] else "")
                  + "now: " + cur["statement"] + (" | before: " + p["statement"] if p else "")))
    return out


def kpi_disclosure_candidates(ticker, quarter, prior_ex, current_ex, source, ids) -> list[ChangeRecord]:
    """Category 5: bank-specific KPIs (kpi 'other') present in one quarter's
    documents and not the other's. Low confidence: extraction coverage varies."""
    if prior_ex is None or current_ex is None:
        return []
    prior_labels = {}
    for m in prior_ex.metrics:
        if m.kpi == "other":
            prior_labels[normalize(m.label_as_written).lower()] = m
    current_labels = {}
    for m in current_ex.metrics:
        if m.kpi == "other":
            current_labels[normalize(m.label_as_written).lower()] = m
    out = []
    for lab in current_labels:
        if lab not in prior_labels:
            m = current_labels[lab]
            out.append(ChangeRecord(change_id=ids.next(), ticker=ticker, quarter=quarter, source=source, category=5,
                                    metric_or_topic=m.label_as_written, kpi="other", basis=Basis.NONE,
                                    direction=Direction.ADDED, confidence=Confidence.LOW, material=False,
                                    citations=[Citation(doc_id=_doc_of_chunk(m.chunk_id), location=m.chunk_id)],
                                    notes="candidate only: check the prior documents by hand"))
    for lab in prior_labels:
        if lab not in current_labels:
            m = prior_labels[lab]
            out.append(ChangeRecord(change_id=ids.next(), ticker=ticker, quarter=quarter, source=source, category=5,
                                    metric_or_topic=m.label_as_written, kpi="other", basis=Basis.NONE,
                                    direction=Direction.DROPPED, confidence=Confidence.LOW, material=False,
                                    citations=[Citation(doc_id=_doc_of_chunk(m.chunk_id), location=m.chunk_id)],
                                    notes="candidate only: check the current documents by hand"))
    return out



def _best_item(topic: str, items: list, used: set) -> object | None:
    """Pick the unused extracted statement/question whose topic is closest to
    the narrative change topic (difflib). Retrieval often leaves chunk_ids and
    quotes blank in the model output; we fill them from the items it compared."""
    best, best_r = None, 0.0
    for it in items:
        if it.chunk_id in used:
            continue
        r = difflib.SequenceMatcher(None, topic.lower(), (it.topic or "").lower()).ratio()
        if r > best_r:
            best, best_r = it, r
    if best is None or best_r < 0.45:
        return None
    return best


def _cite_from_chunk(cid: str, quote: str, chunks_by_id: dict) -> Citation | None:
    """Only cite a loaded source chunk containing the quote; no trust bypass."""
    if not cid or not quote or not normalize(quote):
        return None
    chunk = chunks_by_id.get(cid)
    if chunk is not None and normalize(quote) in normalize(chunk.text):
        return Citation(doc_id=_doc_of_chunk(cid), location=cid)
    return None


def _recover_blank_citation(topic, quote, cid, pool, chunks_by_id):
    """Fill only blank fields. Never repair/replace an invalid supplied field."""
    if quote and cid:
        return (quote, cid) if _cite_from_chunk(cid, quote, chunks_by_id) else None
    # Any supplied id or quote constrains the candidates. An invented quote or
    # unknown id must fail rather than being replaced by a convenient source.
    candidates = []
    for item in pool:
        if cid and item.chunk_id != cid:
            continue
        recovered_quote = quote or item.quote
        recovered_cid = cid or item.chunk_id
        if _cite_from_chunk(recovered_cid, recovered_quote, chunks_by_id):
            candidates.append(item)
    item = _best_item(topic, candidates, set())
    if item is None:
        return None
    return quote or item.quote, cid or item.chunk_id


def recover_narrative_citations(ch, prior_ex, current_ex, chunks_by_id: dict):
    """Recover blank citation fields from extraction, validating every quote.

    Nonblank model fields are immutable. Required sides must both be backed
    by actual loaded chunks; an invalid quote drops the change.
    """
    cur_q, cur_cid = ch.current_quote, ch.current_chunk_id
    pri_q, pri_cid = ch.prior_quote, ch.prior_chunk_id
    want_current = ch.direction != "disappeared"
    want_prior = ch.direction != "emerged" and ch.category != 8

    # Even on an optional side, never silently discard an invalid nonblank
    # model citation. Validate it with the same strict chunk check.
    for current, wanted, quote, cid, ex in (
        (True, want_current, cur_q, cur_cid, current_ex),
        (False, want_prior, pri_q, pri_cid, prior_ex),
    ):
        if not wanted and not quote and not cid:
            continue
        pool = list(ex.questions) if ch.category == 8 else list(ex.statements)
        if ch.category == 9:
            pool = list(ex.statements) + list(ex.questions)
        recovered = _recover_blank_citation(ch.topic, quote, cid, pool, chunks_by_id)
        if recovered is None:
            return None
        if current:
            cur_q, cur_cid = recovered
        else:
            pri_q, pri_cid = recovered

    cites = []
    for quote, cid in ((cur_q, cur_cid), (pri_q, pri_cid)):
        if not quote and not cid:
            continue
        cite = _cite_from_chunk(cid, quote, chunks_by_id)
        if cite is None:
            return None
        cites.append(cite)
    return (cur_q, cur_cid, pri_q, pri_cid, cites) if cites else None


def narrative_candidates(ticker, quarter, prior_ex, current_ex, eligible, chunks_by_id, source, ids):
    if not eligible:
        out = []
        for cat in TRANSCRIPT_CATEGORIES:
            out.append(ChangeRecord(change_id=ids.next(), ticker=ticker, quarter=quarter, source=source,
                                    category=cat, metric_or_topic="Call narrative", basis=Basis.NONE,
                                    direction=Direction.NA, abstained=True, material=False,
                                    abstain_reason="not assessed: transcript missing on one side"))
        return out
    if prior_ex is None or current_ex is None:
        return []
    payload = {
        "last_quarter": {"statements": [s.model_dump(mode="json") for s in prior_ex.statements],
                         "questions": [q.model_dump(mode="json") for q in prior_ex.questions]},
        "this_quarter": {"statements": [s.model_dump(mode="json") for s in current_ex.statements],
                         "questions": [q.model_dump(mode="json") for q in current_ex.questions]},
    }
    try:
        result = llm.parse("compare narrative " + ticker + " " + quarter, settings.MODEL_COMPARE,
                           "compare_narrative_v1.md", json.dumps(payload, indent=1), NarrativeComparison)
    except llm.OutputTooLong:
        print("  narrative comparison cut off; categories 6-9 left empty for this run")
        return []
    if result is None:
        return []
    out = []
    for ch in result.changes:
        recovered = recover_narrative_citations(ch, prior_ex, current_ex, chunks_by_id)
        if recovered is None:
            continue    # nothing we can cite from the source never reaches the brief
        cur_q, cur_cid, pri_q, pri_cid, cites = recovered
        # Any number in the model's explanation must appear in one of its quotes.
        explanation = ch.explanation
        quotes = normalize(cur_q + " " + pri_q)
        for n in re.findall(r"\d[\d,]*\.?\d*", explanation):
            if n.rstrip(".,") not in quotes:
                explanation = "explanation withheld (number not in the quoted text); see sources."
                break
        out.append(ChangeRecord(change_id=ids.next(), ticker=ticker, quarter=quarter, source=source,
                                category=ch.category, metric_or_topic=ch.topic, basis=Basis.NONE,
                                direction=Direction(ch.direction), citations=cites,
                                confidence=Confidence(ch.confidence), material=True,
                                notes=explanation + (" [human review]" if ch.category == 9 else "")))
    return out
