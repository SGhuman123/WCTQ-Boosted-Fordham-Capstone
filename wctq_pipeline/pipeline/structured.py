"""
Structured data used by the card (prior figures, consensus), by validation
(answer key for extracted numbers) and by the B1 rule-based baseline.

Every value returned carries where it came from (concept, accession, filed
date, or I/B/E/S statistics date) so it can be cited and dated.
"""
import csv

import pandas as pd

from wctq_pipeline import settings
from wctq_pipeline.pipeline.periods import quarter_end, split_quarter

_facts = None
_ibes_eps = None
_ibes_other = None


def load_concept_map() -> tuple[list[dict], str]:
    """An's bank_concept_map.csv (DATA_ROOT copy, else the repository copy),
    else the interim map. Returns (rows, which_file)."""
    path = settings.INTERIM_CONCEPT_MAP
    for candidate in [settings.CONCEPT_MAP, settings.REPO_CONCEPT_MAP]:
        if candidate.exists():
            path = candidate
            break
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    # An's map names the column xbrl_concept; the handoff draft named it concept.
    for r in rows:
        if "xbrl_concept" not in r and "concept" in r:
            r["xbrl_concept"] = r["concept"]
    return rows, str(path)


def concept_for(row: dict, ticker: str) -> str:
    """The XBRL concept for one bank. An's ticker_overrides column
    ('COF:ProvisionForLoanLossesExpensed;C:...') takes precedence over xbrl_concept."""
    overrides = row.get("ticker_overrides") or ""
    for pair in overrides.split(";"):
        if ":" not in pair:
            continue
        t, concept = pair.split(":", 1)
        if t.strip() == ticker:
            return concept.strip()
    return row.get("xbrl_concept") or ""


def _facts_df():
    global _facts
    if _facts is None:
        _facts = pd.read_parquet(settings.XBRL_FIRST)
    return _facts


def _pick_first_filed(rows):
    if len(rows) == 0:
        return None
    rows = rows.sort_values("filed")
    r = rows.iloc[0]
    return {"value": float(r["value"]), "unit": r["unit"], "concept": r["concept"],
            "accession": r["accession"], "filed": r["filed"], "form": r["form"],
            "end": r["end"], "derived": ""}


def xbrl_value(ticker: str, concept: str, quarter: str, period_type: str):
    """First-reported XBRL value for one quarter. period_type is 'quarter'
    (income-statement items) or 'instant' (balance-sheet items).
    Fiscal Q4 flows are derived as full year minus nine months (proposal 6.2).
    Returns a dict, or None if the fact is not tagged."""
    if concept == "":
        return None
    f = _facts_df()
    end = quarter_end(quarter)
    rows = f[(f["ticker"] == ticker) & (f["concept"] == concept) & (f["end"] == end)]
    if period_type == "instant":
        return _pick_first_filed(rows[rows["period_type"] == "instant"])

    q = _pick_first_filed(rows[rows["period_type"] == "quarter"])
    if q is not None:
        return q
    year, n = split_quarter(quarter)
    if n != 4:
        return None
    fy = _pick_first_filed(rows[rows["period_type"] == "year"])
    nine = f[(f["ticker"] == ticker) & (f["concept"] == concept) & (f["end"] == str(year) + "-09-30")
             & (f["period_type"] == "nine_months")]
    nine = _pick_first_filed(nine)
    if fy is None or nine is None:
        return None
    fy["value"] = fy["value"] - nine["value"]
    fy["derived"] = "FY minus 9M (" + nine["accession"] + ")"
    return fy


def ibes_ticker(ticker: str) -> str:
    with open(settings.CROSSWALK, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["ticker"] == ticker:
                return row["ibes_ticker"]
    raise KeyError(ticker + " not in id_crosswalk.csv")


def _ibes_consensus_before(ticker: str, quarter: str, measure: str, cutoff_date: str):
    """Last monthly I/B/E/S consensus for the quarter dated strictly before the
    release date. EPS comes from ibes_consensus, SAL/NET/PRE from
    ibes_consensus_other_adj. Returns a dict, or None if there is none."""
    global _ibes_eps, _ibes_other
    if measure == "EPS":
        if _ibes_eps is None:
            _ibes_eps = pd.read_parquet(settings.IBES_EPS)
        df = _ibes_eps
        source = settings.IBES_EPS.name
    else:
        if _ibes_other is None:
            _ibes_other = pd.read_parquet(settings.IBES_OTHER)
        df = _ibes_other
        source = settings.IBES_OTHER.name
    it = ibes_ticker(ticker)
    rows = df[(df["ticker"] == it) & (df["measure"] == measure) & (df["fiscalp"] == "QTR")
              & (df["fpedats"] == quarter_end(quarter)) & (df["statpers"] < cutoff_date)]
    if len(rows) == 0:
        return None
    r = rows.sort_values("statpers").iloc[-1]
    return {"measure": measure, "mean": float(r["meanest"]), "median": float(r["medest"]),
            "num_estimates": int(r["numest"]), "statpers": r["statpers"], "ibes_ticker": it,
            "source": source}


def consensus_before(ticker: str, quarter: str, measure: str, cutoff_date: str):
    """Consensus for the quarter dated strictly before the release.

    Order (docs/q3_2026_consensus_status.md): Bloomberg BEst first when the
    development pull is present, or (frozen held-out run only) the TEST
    pull for test banks; else the WRDS I/B/E/S snapshot (may be labelled
    stale when older than STALE_CONSENSUS_DAYS); else missing.
    """
    from wctq_pipeline.pipeline import bloomberg
    bbg = bloomberg.bloomberg_consensus(ticker, quarter, measure, cutoff_date)
    if bbg is not None:
        return bbg
    return _ibes_consensus_before(ticker, quarter, measure, cutoff_date)
