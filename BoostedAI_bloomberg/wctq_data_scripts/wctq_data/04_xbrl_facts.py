"""
Step 4: XBRL company facts = the numeric answer key for BOTH teams.

Why: every number the LLM extracts (WCTQ) or answers (CYTA) can be checked
against the figure the company itself tagged in its filing. Each fact carries
the filing it came from and the date filed, so we can keep the value AS FIRST
REPORTED, which fixes the restatement problem flagged in the data description.

Run:   python 04_xbrl_facts.py
Output: raw/public/xbrl/facts_long.parquet          every fact, every filing
        raw/public/xbrl/facts_first_reported.parquet one value per
            (company, concept, unit, period): the earliest filing's value
Check: pick one company; its quarterly Revenues in facts_first_reported
       should match the figure in that quarter's press release.

Limits: company facts have no segment breakdowns (XBRL "dimensions") and
Q4 is usually only reported as the full year (derive Q4 = FY minus 9 months).
For segments, see the SEC Financial Statement and Notes data sets (playbook).
"""
import csv
from datetime import date
import pandas as pd
from sec import get
from config import PUBLIC, REFERENCE, STRUCTURED_START

OUT = PUBLIC / "xbrl"
OUT.mkdir(parents=True, exist_ok=True)


def flatten(ticker, cik, facts):
    rows = []
    for taxonomy in facts.get("facts", {}):
        concepts = facts["facts"][taxonomy]
        for concept in concepts:
            units = concepts[concept]["units"]
            for unit in units:
                for fact in units[unit]:
                    if fact["end"] < STRUCTURED_START:
                        continue
                    start = fact.get("start")
                    days = None
                    if start:
                        days = (date.fromisoformat(fact["end"]) - date.fromisoformat(start)).days
                    rows.append({
                        "ticker": ticker, "cik": cik, "taxonomy": taxonomy,
                        "concept": concept, "unit": unit, "start": start,
                        "end": fact["end"], "days": days, "value": fact["val"],
                        "fy": fact.get("fy"), "fp": fact.get("fp"),
                        "form": fact.get("form"), "filed": fact.get("filed"),
                        "accession": fact.get("accn"), "frame": fact.get("frame"),
                    })
    return rows


def main():
    with open(REFERENCE / "watchlist_ids.csv") as f:
        companies = list(csv.DictReader(f))
    all_rows = []
    for row in companies:
        facts = get(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{row['cik']}.json")
        if facts is None:
            print(f"!! no company facts for {row['ticker']}")
            continue
        rows = flatten(row["ticker"], row["cik"], facts)
        print(f"{row['ticker']:6s} {len(rows):7d} facts")
        all_rows = all_rows + rows

    long = pd.DataFrame(all_rows)
    long["period_type"] = "instant"
    long.loc[long["days"].between(80, 100), "period_type"] = "quarter"
    long.loc[long["days"].between(170, 190), "period_type"] = "half"
    long.loc[long["days"].between(260, 285), "period_type"] = "nine_months"
    long.loc[long["days"].between(350, 380), "period_type"] = "year"
    long.to_parquet(OUT / "facts_long.parquet", index=False)

    # As first reported: for each period, the value from the EARLIEST filing.
    keys = ["ticker", "concept", "unit", "start", "end"]
    first = (long.sort_values("filed")
                 .drop_duplicates(subset=keys, keep="first"))
    first.to_parquet(OUT / "facts_first_reported.parquet", index=False)

    # How often did a later filing change a number? Useful for both reports.
    latest = (long.sort_values("filed")
                  .drop_duplicates(subset=keys, keep="last"))
    merged = first.merge(latest, on=keys, suffixes=("_first", "_latest"))
    changed = merged[merged["value_first"] != merged["value_latest"]]
    changed.to_csv(OUT / "restated_values.csv", index=False)
    print(f"\n{len(long):,} facts; {len(first):,} first-reported values; "
          f"{len(changed):,} later revised (see restated_values.csv)")


if __name__ == "__main__":
    main()
