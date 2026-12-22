"""
Step 13 (banks): the held-out Q3 2026 archive log (handoff Section 6).

One row per bank: expected report date and which Q3 2026 documents are saved.
Re-run every few days during earnings season, after 02, 03, 07 and 12.
The columns consensus_captured and notes are filled by hand; their values are
kept from the previous log when the script is re-run.

Sources (nothing is typed in):
  report_date       raw/public/yahoo/earnings_dates.csv (Oct-Nov 2026 entry)
  release / supplement / deck   reference/exhibit_map.csv, earnings 8-Ks filed
                    from 1 Oct 2026 (a deck in a same-day Item 7.01 8-K counts)
  transcript_saved  raw/restricted/transcripts/manual/ files named <T>_2026Q3_*
  10q_saved         inventory/doc_manifest.csv, 10-Q with period 2026-09-30

Run:   python 13_q3_archive_log.py
Output: inventory/q3_2026_archive_log.csv
"""
import csv
from config import INVENTORY, PUBLIC, RESTRICTED, REFERENCE, WATCHLIST, DEV, TEST

SEASON_START = "2026-10-01"
LOG_PATH = INVENTORY / "q3_2026_archive_log.csv"
FIELDS = ["ticker", "side", "report_date", "release_saved", "supplement_saved",
          "deck_saved", "transcript_saved", "10q_saved", "consensus_captured", "notes"]


def main():
    # Keep hand-entered columns from the previous log
    previous = {}
    if LOG_PATH.exists():
        with open(LOG_PATH) as f:
            for row in csv.DictReader(f):
                previous[row["ticker"]] = row

    # Expected report dates (Yahoo)
    report_date = {}
    dates_path = PUBLIC / "yahoo" / "earnings_dates.csv"
    if dates_path.exists():
        with open(dates_path) as f:
            for row in csv.DictReader(f):
                d = row["Earnings Date"][:10]
                if "2026-10-01" <= d <= "2026-11-30":
                    report_date[row["ticker"]] = d

    # Earnings-8-K days in the season, and roles of each exhibit
    earnings_days = set()
    with open(INVENTORY / "doc_manifest.csv") as f:
        for row in csv.DictReader(f):
            if row["form"].startswith("8-K") and "2.02" in row["items"] and row["filing_date"] >= SEASON_START:
                earnings_days.add((row["ticker"], row["filing_date"]))
    saved = {}   # (ticker, role) -> filing date
    with open(REFERENCE / "exhibit_map.csv") as f:
        for row in csv.DictReader(f):
            if row["filing_date"] < SEASON_START:
                continue
            if (row["ticker"], row["filing_date"]) not in earnings_days:
                continue
            if row["role"] in ("release", "supplement", "deck"):
                saved[(row["ticker"], row["role"])] = row["filing_date"]

    tenq = set()
    with open(INVENTORY / "doc_manifest.csv") as f:
        for row in csv.DictReader(f):
            if row["form"] == "10-Q" and row["report_date"] == "2026-09-30":
                tenq.add(row["ticker"])

    transcripts = set()
    for path in (RESTRICTED / "transcripts").glob("manual/*.*"):
        if "_2026Q3_" in path.name:
            transcripts.add(path.name.split("_")[0])
    for path in (RESTRICTED / "transcripts").glob("manual/*/*.*"):
        if "_2026Q3_" in path.name:
            transcripts.add(path.name.split("_")[0])

    rows = []
    for t in WATCHLIST:
        side = "DEV" if t in DEV else ("TEST" if t in TEST else "")
        old = previous.get(t, {})
        row = {
            "ticker": t, "side": side,
            "report_date": report_date.get(t, ""),
            "release_saved": saved.get((t, "release"), ""),
            "supplement_saved": saved.get((t, "supplement"), ""),
            "deck_saved": saved.get((t, "deck"), ""),
            "transcript_saved": "yes" if t in transcripts else "",
            "10q_saved": "yes" if t in tenq else "",
            "consensus_captured": old.get("consensus_captured", ""),
            "notes": old.get("notes", ""),
        }
        rows.append(row)

    with open(LOG_PATH, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)

    print(f"{'ticker':6s} {'side':5s} {'report':11s} {'release':11s} {'suppl.':11s} {'deck':11s} transcript 10-Q")
    for r in rows:
        print(f"{r['ticker']:6s} {r['side']:5s} {r['report_date']:11s} {r['release_saved'] or '-':11s} "
              f"{r['supplement_saved'] or '-':11s} {r['deck_saved'] or '-':11s} "
              f"{r['transcript_saved'] or '-':10s} {r['10q_saved'] or '-'}")
    print(f"\nSaved {LOG_PATH}")


if __name__ == "__main__":
    main()
