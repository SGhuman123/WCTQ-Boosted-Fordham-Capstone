"""
Step 2: build the watchlist ID table and the list of filings to download.

Both teams need this. It finds every 10-K, 10-Q and earnings 8-K (Item 2.02)
for each watchlist company since DOCS_START, plus 8-Ks under Item 7.01
(Reg FD), which is where many companies file their slide decks.

Run:   python 02_edgar_index.py         (all watchlist companies)
       python 02_edgar_index.py HBAN    (only HBAN; preserves other tickers)
Output: reference/watchlist_ids.csv   (ticker, CIK, company name)
        reference/filings_index.csv   (one row per filing)
Check: every ticker has a CIK; each company shows roughly 4 10-Q/10-K and
       4+ earnings 8-Ks per year.
"""
import csv
import sys
from sec import get, cik10
from config import WATCHLIST, DOCS_START, END_DATE, REFERENCE, EXTRA_ACCESSIONS

KEEP_FORMS = ["10-K", "10-Q", "10-K/A", "10-Q/A", "8-K", "8-K/A"]


def load_ticker_map():
    data = get("https://www.sec.gov/files/company_tickers.json")
    ticker_to_row = {}
    for key in data:
        row = data[key]
        ticker_to_row[row["ticker"].upper()] = row
    return ticker_to_row


def filings_from_block(block):
    """SEC stores filings as parallel lists; turn them into one dict per filing."""
    out = []
    count = len(block["accessionNumber"])
    for i in range(count):
        out.append({
            "accession": block["accessionNumber"][i],
            "filing_date": block["filingDate"][i],
            "report_date": block["reportDate"][i],
            "acceptance": block["acceptanceDateTime"][i],
            "form": block["form"][i],
            "items": block["items"][i],
            "primary_doc": block["primaryDocument"][i],
        })
    return out


def all_filings(cik):
    """'recent' holds about the last 1,000 filings. Banks file thousands of
    prospectuses, so older pages must be read too to reach DOCS_START."""
    sub = get(f"https://data.sec.gov/submissions/CIK{cik10(cik)}.json")
    filings = filings_from_block(sub["filings"]["recent"])
    for page in sub["filings"].get("files", []):
        if page["filingTo"] < DOCS_START:
            continue
        older = get(f"https://data.sec.gov/submissions/{page['name']}")
        filings = filings + filings_from_block(older)
    return sub["name"], filings


def wanted(filing):
    if filing["form"] not in KEEP_FORMS:
        return False
    if filing["filing_date"] < DOCS_START or filing["filing_date"] > END_DATE:
        return False
    if filing["form"].startswith("8-K"):
        items = filing["items"]
        return ("2.02" in items) or ("7.01" in items)
    return True


def main():
    only = {t.upper() for t in sys.argv[1:]}
    unknown = only - set(WATCHLIST)
    if unknown:
        raise SystemExit("Unknown tickers: " + ", ".join(sorted(unknown)))
    selected = [t for t in WATCHLIST if not only or t in only]
    ticker_map = load_ticker_map()
    id_rows = []
    filing_rows = []
    for ticker in selected:
        lookup = ticker.replace(".", "-")
        if lookup not in ticker_map:
            if only:
                raise SystemExit(ticker + ": not in SEC ticker map; existing indexes preserved")
            print(f"!! {ticker}: not in SEC ticker file - fix the ticker")
            continue
        cik = ticker_map[lookup]["cik_str"]
        name, filings = all_filings(cik)
        extra = EXTRA_ACCESSIONS.get(ticker, [])
        kept = []
        for f in filings:
            if wanted(f):
                kept.append(f)
            elif f["accession"] in extra:
                # Hand-checked earnings 8-K that SEC did not tag as 2.02 (see config.py)
                f["items"] = f["items"] + ";2.02 per 8-K text"
                kept.append(f)
                print(f"   {ticker}: kept {f['accession']} ({f['filing_date']}) from EXTRA_ACCESSIONS")
        n_q = len([f for f in kept if f["form"] in ("10-Q", "10-K")])
        n_8k = len([f for f in kept if f["form"].startswith("8-K") and "2.02" in f["items"]])
        print(f"{ticker:6s} CIK {cik:>8}  10-Q/10-K: {n_q:3d}  earnings 8-K: {n_8k:3d}  {name}")
        id_rows.append([ticker, cik10(cik), name])
        for f in kept:
            filing_rows.append([ticker, cik10(cik), f["form"], f["filing_date"],
                                f["report_date"], f["acceptance"], f["accession"],
                                f["items"], f["primary_doc"]])

    # A ticker-scoped refresh must not erase the other banks' shared indexes.
    if only:
        for filename, target in (("watchlist_ids.csv", id_rows), ("filings_index.csv", filing_rows)):
            path = REFERENCE / filename
            if path.exists():
                with path.open(newline="") as f:
                    reader = csv.reader(f)
                    next(reader, None)
                    target[:0] = [row for row in reader if row and row[0] not in only]

    with open(REFERENCE / "watchlist_ids.csv", "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["ticker", "cik", "sec_name"])
        writer.writerows(id_rows)
    with open(REFERENCE / "filings_index.csv", "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["ticker", "cik", "form", "filing_date", "report_date",
                         "acceptance_time", "accession", "items", "primary_doc"])
        writer.writerows(filing_rows)
    print(f"\n{len(filing_rows)} filings listed -> {REFERENCE / 'filings_index.csv'}")


if __name__ == "__main__":
    main()
