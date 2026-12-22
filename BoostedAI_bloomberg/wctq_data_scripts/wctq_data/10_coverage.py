"""
Step 10: coverage check - which documents we have for each company and quarter.

This is the "data inventory" deliverable (proposal Section 5 and 14) and the
source of the gap list for Stuart. Re-run it after every collection step.

Quarter labels are CALENDAR quarters, so off-calendar companies (Walmart,
Home Depot, Cisco, Nike, Salesforce, NVIDIA) line up with everyone else:
  10-Q / 10-K: calendar quarter containing the middle of the fiscal quarter
               (period end minus 45 days)
  8-K release, transcript, I/B/E/S: calendar quarter of (release date minus 75 days)
    (75 = typical ~4-week reporting lag + half a quarter; 90 misplaced Nike)
Transcripts from the public dataset carry FISCAL labels; they are reported
as-is in their own column.

Run:   python 10_coverage.py
Output: inventory/coverage_long.csv      one row per company, quarter, doc type
        inventory/coverage_matrix.csv    company x quarter, letters for what exists
        inventory/gaps.csv               what is missing in the document window
"""
import csv
from datetime import date, timedelta
import pandas as pd
from config import WATCHLIST, INVENTORY, PUBLIC, RESTRICTED, REFERENCE

QUARTERS = []
for year in [2023, 2024, 2025, 2026]:
    for q in [1, 2, 3, 4]:
        QUARTERS.append(f"{year}Q{q}")
QUARTERS = [q for q in QUARTERS if q <= "2026Q3"]
DOC_WINDOW = [q for q in QUARTERS if q <= "2026Q2"]   # Q3 2026 = held-out archive

# Letters used in the matrix
# S = financial supplement (or, without an exhibit map, any EX-99.2)
LETTERS = {"filing": "F", "release": "R", "supplement": "S", "deck": "D",
           "transcript": "T", "xbrl": "X", "compustat": "C", "ibes": "I"}


def cal_quarter(day):
    return f"{day.year}Q{(day.month - 1) // 3 + 1}"


def shift(text, days):
    return cal_quarter(date.fromisoformat(str(text)[:10]) - timedelta(days=days))


def main():
    have = []   # (ticker, quarter, doc_type)

    manifest = INVENTORY / "doc_manifest.csv"
    # Banks: role of each EX-99 file (release / supplement / deck) from 12_exhibit_map.py
    exhibit_map_path = REFERENCE / "exhibit_map.csv"
    role_by_doc = {}
    if exhibit_map_path.exists():
        with open(exhibit_map_path) as f:
            for row in csv.DictReader(f):
                role_by_doc[row["doc_id"]] = row["role"]
        print(f"Using exhibit roles from {exhibit_map_path.name} ({len(role_by_doc)} files)")
    # Days on which each company filed an earnings release. A supplement or deck
    # counts only when filed the same day (JPM files its deck in a separate
    # Item 7.01 8-K that day); conference decks in off-cycle 8-Ks do not count.
    release_days = set()
    release_count = {}   # (ticker, quarter) -> number of release files
    if manifest.exists() and role_by_doc:
        with open(manifest) as f:
            for row in csv.DictReader(f):
                if (row["form"].startswith("8-K") and "2.02" in row["items"]
                        and role_by_doc.get(row["doc_id"], "") == "release"):
                    release_days.add((row["ticker"], row["filing_date"]))
        with open(manifest) as f:
            for row in csv.DictReader(f):
                if row["form"].startswith("10-"):
                    have.append((row["ticker"], shift(row["report_date"] or row["filing_date"], 45), "filing"))
                    continue
                if not row["form"].startswith("8-K"):
                    continue
                q = shift(row["filing_date"], 75)
                if role_by_doc:
                    role = role_by_doc.get(row["doc_id"], "")
                    is_earnings = "2.02" in row["items"]
                    same_day = (row["ticker"], row["filing_date"]) in release_days
                    if role == "release" and is_earnings:
                        have.append((row["ticker"], q, "release"))
                        key = (row["ticker"], q)
                        release_count[key] = release_count.get(key, 0) + 1
                    elif role == "supplement" and same_day:
                        have.append((row["ticker"], q, "supplement"))
                    elif role == "deck" and same_day:
                        have.append((row["ticker"], q, "deck"))
                elif "2.02" in row["items"]:
                    # some companies (e.g. NEE, HON) file the release as plain "EX-99"
                    if row["doc_type"].startswith("EX-99.1") or row["doc_type"] == "EX-99":
                        have.append((row["ticker"], q, "release"))
                    elif row["doc_type"].startswith("EX-99.2"):
                        have.append((row["ticker"], q, "supplement"))
    for key in sorted(release_count):
        if release_count[key] > 1:
            print(f"!! {key[0]} {key[1]}: {release_count[key]} release files "
                  "(off-cycle 8-K? check reference/exhibit_map.csv)")

    # Slide decks saved by hand from IR sites: raw/public/decks/<T>/<T>_<YYYY>Q<q>_deck.pdf
    for path in (PUBLIC / "decks").glob("*/*_deck.*"):
        parts = path.stem.split("_")
        have.append((parts[0], parts[1], "deck"))

    # Transcripts: Capital IQ (WRDS), Bloomberg/IR files saved by hand, public dataset
    ciq = RESTRICTED / "wrds" / "ciq_transcripts_list.parquet"
    cross_path = REFERENCE / "id_crosswalk.csv"
    if ciq.exists() and cross_path.exists():
        lst = pd.read_parquet(ciq)
        lst = lst[lst["keydeveventtypename"].str.contains("Earnings Call", na=False)]
        # companyid -> ticker via gvkey is in 05's output; keep it simple here
        print(f"Capital IQ transcript list found: {len(lst)} earnings calls "
              "(map to tickers in the notebook if needed)")
    # Files saved by hand, named <T>_<YYYY>Q<q>_<source>, either directly in
    # manual/ (as handoff Section 5.5 says) or in a manual/<T>/ subfolder.
    manual_files = list((RESTRICTED / "transcripts").glob("manual/*.*"))
    manual_files = manual_files + list((RESTRICTED / "transcripts").glob("manual/*/*.*"))
    for path in manual_files:
        parts = path.stem.split("_")
        if len(parts) < 2:
            print(f"!! manual transcript name not <T>_<YYYY>Q<q>_<source>: {path.name}")
            continue
        have.append((parts[0], parts[1], "transcript"))
    # Boosted.ai transcripts written by 16_import_boosted_transcripts.py, named
    # <T>_<YYYY>Q<q>_<call date or undated>.txt. Boosted's fiscal quarter equals the
    # calendar quarter for the 20 banks (all report on calendar quarters).
    for path in (RESTRICTED / "transcripts" / "boosted").glob("*/*.txt"):
        parts = path.stem.split("_")
        if len(parts) >= 2:
            have.append((parts[0], parts[1], "transcript"))
    # Boosted.ai decks and earnings reports, read from 17_log_boosted_decks.py's log
    # so sealed files are counted without being opened. SCHW sends an earnings
    # report instead of a slide deck; both count as "deck".
    deck_log = INVENTORY / "boosted_decks_log.csv"
    if deck_log.exists():
        with open(deck_log, newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                if row["action"] == "logged" and row["quarter"]:
                    have.append((row["ticker"], row["quarter"], "deck"))
    public_index = RESTRICTED / "transcripts" / "hf_kurry" / "index.csv"
    fiscal_labels = {}
    if public_index.exists():
        idx = pd.read_csv(public_index)
        for _, r in idx.iterrows():
            key = r["ticker"]
            fiscal_labels[key] = fiscal_labels.get(key, 0) + (1 if r["fiscal_year"] >= 2024 else 0)
            # With the call date saved (updated script 08) we can place each call
            # in its calendar quarter, the same way as press releases.
            if "call_date" in idx.columns and isinstance(r["call_date"], str):
                have.append((key, shift(r["call_date"], 75), "transcript"))

    # Structured data
    facts = PUBLIC / "xbrl" / "facts_first_reported.parquet"
    if facts.exists():
        fx = pd.read_parquet(facts, columns=["ticker", "end", "period_type"])
        fx = fx[fx["period_type"] == "quarter"].drop_duplicates(["ticker", "end"])
        for _, r in fx.iterrows():
            have.append((r["ticker"], shift(r["end"], 45), "xbrl"))
    fundq = RESTRICTED / "wrds" / "compustat_fundq.parquet"
    if fundq.exists() and cross_path.exists():
        fq = pd.read_parquet(fundq, columns=["gvkey", "datacqtr"])
        cross = pd.read_csv(cross_path, dtype={"gvkey": str})
        # Compustat stores GVKEY as 6 characters with leading zeros ("001690");
        # the crosswalk CSV loses them ("1690"), so pad both before joining.
        fq["gvkey"] = fq["gvkey"].astype(str).str.zfill(6)
        cross["gvkey"] = cross["gvkey"].astype(str).str.zfill(6)
        fq = fq.merge(cross[["gvkey", "ticker"]], on="gvkey", how="left")
        for _, r in fq.dropna(subset=["datacqtr"]).iterrows():
            have.append((r["ticker"], r["datacqtr"], "compustat"))
    actuals = RESTRICTED / "wrds" / "ibes_actuals.parquet"
    if actuals.exists() and cross_path.exists():
        ia = pd.read_parquet(actuals)
        cross = pd.read_csv(cross_path)
        if "ibes_ticker" in cross.columns and "pdicity" in ia.columns:
            ia = ia[ia["pdicity"] == "QTR"].merge(
                cross[["ibes_ticker", "ticker"]].rename(columns={"ticker": "wl_ticker"}),
                left_on="ticker", right_on="ibes_ticker", how="inner")
            for _, r in ia.iterrows():
                have.append((r["wl_ticker"], shift(r["anndats"], 75), "ibes"))

    long = pd.DataFrame(have, columns=["ticker", "quarter", "doc_type"]).drop_duplicates()
    long.to_csv(INVENTORY / "coverage_long.csv", index=False)

    matrix_rows = []
    gap_rows = []
    for ticker in WATCHLIST:
        mine = long[long["ticker"] == ticker]
        row = {"ticker": ticker}
        for q in QUARTERS:
            types = set(mine[mine["quarter"] == q]["doc_type"])
            letters = ""
            for doc_type, letter in LETTERS.items():
                letters = letters + (letter if doc_type in types else ".")
            row[q] = letters
            if q in DOC_WINDOW:
                for needed in ["filing", "release", "transcript"]:
                    if needed not in types:
                        gap_rows.append({"ticker": ticker, "quarter": q, "missing": needed})
                if role_by_doc:
                    for needed in ["supplement", "deck"]:
                        if needed not in types:
                            gap_rows.append({"ticker": ticker, "quarter": q, "missing": needed})
                elif "deck" not in types and "supplement" not in types:
                    gap_rows.append({"ticker": ticker, "quarter": q, "missing": "deck"})
        row["public_transcripts_fy2024plus"] = fiscal_labels.get(ticker, 0)
        matrix_rows.append(row)
    pd.DataFrame(matrix_rows).to_csv(INVENTORY / "coverage_matrix.csv", index=False)
    gaps = pd.DataFrame(gap_rows)
    gaps.to_csv(INVENTORY / "gaps.csv", index=False)

    print("Letters: " + "  ".join(f"{v}={k}" for k, v in LETTERS.items()))
    print(pd.DataFrame(matrix_rows).to_string(index=False))
    if len(gaps):
        print(f"\nMissing in the document window ({DOC_WINDOW[0]}-{DOC_WINDOW[-1]}):")
        print(gaps.groupby("missing").size().to_string())


if __name__ == "__main__":
    main()
