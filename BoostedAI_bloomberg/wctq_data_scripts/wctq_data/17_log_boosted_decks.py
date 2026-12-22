"""
17: log the investor decks and earnings reports Stuart sent from Boosted.ai (3 Nov 2026).

Reads the files as received from  raw/restricted/boosted/original/decks/
(named "<Company> - Earnings Presentation|Report - FY<yyyy>[Q<n>][ (k)].pdf")
and writes one row per file to  inventory/boosted_decks_log.csv
with a doc_id, ticker, quarter, set (dev/test), SHA-256 hash and size.

The files are NEVER opened as documents: the only read is the byte-level hash.
Sealed files (test banks' Q3 2026 or later, and test-bank files with no quarter
in the name) are hashed and logged like the rest, so we can later prove they
were not changed, and are marked sealed=true. Nothing is copied or converted.

Usage (from this folder):  python -I 17_log_boosted_decks.py
"""
import csv
import hashlib
import re
from pathlib import Path

BANKS = Path(__file__).resolve().parents[2] / "wctq_banks"
ORIGINAL = BANKS / "raw" / "restricted" / "boosted" / "original" / "decks"
LOG = BANKS / "inventory" / "boosted_decks_log.csv"

TICKERS = {
    "Capital One Financial": "COF", "Capital One Financial Corporation": "COF",
    "Charles Schwab": "SCHW", "The Charles Schwab Corporation": "SCHW",
    "Citigroup": "C", "Citigroup Inc.": "C",
    "Huntington Bancshares": "HBAN", "Huntington Bancshares Incorporated": "HBAN",
    "Morgan Stanley": "MS",
    "Bank of America": "BAC", "Bank of America Corporation": "BAC",
    "Citizens Financial Group": "CFG", "Citizens Financial Group, Inc.": "CFG",
    "Fifth Third Bancorp": "FITB", "JPMorgan Chase & Co.": "JPM", "JPMorganChase": "JPM",
    "KeyCorp": "KEY", "M&T Bank": "MTB", "M&T Bank Corporation": "MTB",
    "Northern Trust": "NTRS", "Northern Trust Corporation": "NTRS",
    "Regions Financial": "RF", "Regions Financial Corporation": "RF",
    "State Street": "STT", "State Street Corporation": "STT",
    "The Bank of New York Mellon": "BNY", "The Bank of New York Mellon Corporation": "BNY",
    "The Goldman Sachs Group": "GS", "The Goldman Sachs Group, Inc.": "GS",
    "The PNC Financial Services Group": "PNC", "The PNC Financial Services Group, Inc.": "PNC",
    "Truist Financial": "TFC", "Truist Financial Corporation": "TFC",
    "U.S. Bancorp": "USB", "Wells Fargo": "WFC", "Wells Fargo & Company": "WFC",
}
TEST = {"C", "WFC", "MS", "STT", "NTRS", "PNC", "FITB", "RF", "CFG", "SCHW"}
NAME = re.compile(r"^(?P<company>.+) - Earnings (?P<kind>Presentation|Report) - "
                  r"FY(?P<year>\d{4})(?:Q(?P<q>[1-4]))?(?P<copy> \((?P<k>\d+)\))?\.pdf$")
FIELDS = ["file", "doc_id", "ticker", "quarter", "fiscal_year", "kind", "set", "sealed",
          "sha256", "bytes", "action", "note"]


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def main():
    rows, seen = [], {}
    # Plain names before " (1)" copies, so the copy gets the "_2" doc_id.
    for path in sorted(ORIGINAL.glob("*.pdf"), key=lambda p: (re.sub(r" \(\d+\)", "", p.name), " (" in p.name)):
        row = dict.fromkeys(FIELDS, "")
        row.update(file=path.name, sha256=sha256(path), bytes=path.stat().st_size)
        rows.append(row)
        m = NAME.match(path.name)
        if m is None:
            row["action"], row["note"] = "skipped", "file name not in the expected pattern"
            continue
        ticker = TICKERS.get(m["company"])
        if ticker is None:
            row["action"], row["note"] = "skipped", "company not in the 20-bank list"
            continue
        kind = "deck" if m["kind"] == "Presentation" else "report"
        quarter = m["year"] + "Q" + m["q"] if m["q"] else ""
        row.update(ticker=ticker, quarter=quarter, fiscal_year=m["year"], kind=kind,
                   set="test" if ticker in TEST else "dev")
        sealed = ticker in TEST and (quarter == "" or quarter >= "2026Q3")
        row["sealed"] = "true" if sealed else "false"
        base = ticker + "_" + (quarter or "FY" + m["year"]) + "_" + kind + "_boosted"
        seen[base] = seen.get(base, 0) + 1
        row["doc_id"] = base if seen[base] == 1 else base + "_" + str(seen[base])
        row["action"] = "logged"
        notes = []
        if not quarter:
            notes.append("no quarter in the file name")
        if seen[base] > 1:
            notes.append("second file for the same bank, quarter and kind")
        if sealed:
            notes.append("sealed: do not open")
        row["note"] = "; ".join(notes)

    LOG.parent.mkdir(parents=True, exist_ok=True)
    with open(LOG, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)
    counts = {}
    for r in rows:
        key = r["action"] + ("/sealed" if r["sealed"] == "true" else "")
        counts[key] = counts.get(key, 0) + 1
    print("files:", len(rows), counts)
    print("log:", LOG)


if __name__ == "__main__":
    main()
