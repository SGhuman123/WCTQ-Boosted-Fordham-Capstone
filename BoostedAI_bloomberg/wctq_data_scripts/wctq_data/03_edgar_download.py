"""
Step 3: download the filings listed by step 2.

For 10-K / 10-Q: the main document (MD&A, statements, risk factors).
For earnings 8-Ks: the 8-K itself plus every EX-99.x exhibit
  (EX-99.1 is usually the press release, EX-99.2 often slides or CFO commentary).

Every file gets a stable doc_id and is listed in inventory/doc_manifest.csv
with its source URL and a SHA-256 hash, so citations can point at an exact
file and both teams use identical copies.

Safe to re-run: files already on disk are skipped. Takes roughly 10-20 minutes
for 40 companies. Run it again each week from mid-October to archive Q3 2026.

Run:   python 03_edgar_download.py            (all watchlist companies)
       python 03_edgar_download.py MSFT JPM   (only these tickers)
Check: open two or three EX-99.1 files in a browser and confirm they are
       earnings releases.
"""
import csv
import hashlib
import sys
from bs4 import BeautifulSoup
from sec import get
from config import PUBLIC, REFERENCE, INVENTORY

EDGAR_DIR = PUBLIC / "edgar"
ARCHIVE = "https://www.sec.gov/Archives/edgar/data"


def documents_in_filing(cik, accession):
    """Read the filing's index page and return (type, filename, url) per document."""
    folder = accession.replace("-", "")
    url = f"{ARCHIVE}/{int(cik)}/{folder}/{accession}-index.htm"
    html = get(url, as_json=False)
    if html is None:
        return []
    soup = BeautifulSoup(html, "html.parser")
    docs = []
    for table in soup.find_all("table", class_="tableFile"):
        for tr in table.find_all("tr"):
            cells = tr.find_all("td")
            if len(cells) < 4:
                continue
            link = cells[2].find("a")
            if link is None:
                continue
            href = link["href"].replace("/ix?doc=", "")
            filename = href.split("/")[-1]
            doc_type = cells[3].get_text(strip=True)
            docs.append((doc_type, filename, "https://www.sec.gov" + href))
    return docs


def keep(form, doc_type):
    form = form.replace("/A", "")
    if form in ("10-K", "10-Q"):
        return doc_type.replace("/A", "") == form
    if form == "8-K":
        return doc_type.startswith("8-K") or doc_type.startswith("EX-99")
    return False


def main():
    only = [t.upper() for t in sys.argv[1:]]
    with open(REFERENCE / "filings_index.csv") as f:
        filings = list(csv.DictReader(f))
    if only:
        filings = [row for row in filings if row["ticker"] in only]

    manifest_path = INVENTORY / "doc_manifest.csv"
    seen = set()
    if manifest_path.exists():
        with open(manifest_path) as f:
            for row in csv.DictReader(f):
                seen.add(row["doc_id"])
    new_file = not manifest_path.exists()
    manifest = open(manifest_path, "a", newline="")
    writer = csv.writer(manifest)
    if new_file:
        writer.writerow(["doc_id", "ticker", "cik", "form", "doc_type", "filing_date",
                         "report_date", "acceptance_time", "accession", "items",
                         "path", "url", "sha256", "bytes"])

    for n, row in enumerate(filings, start=1):
        form_tag = row["form"].replace("/", "")
        period = row["report_date"] or row["filing_date"]
        folder = EDGAR_DIR / row["ticker"] / f"{form_tag}_{period}_{row['accession']}"
        docs = documents_in_filing(row["cik"], row["accession"])
        for doc_type, filename, url in docs:
            if not keep(row["form"], doc_type):
                continue
            doc_id = f"{row['ticker']}_{form_tag}_{period}_{row['accession']}_{doc_type}"
            if doc_id in seen:
                continue
            content = get(url, as_json=False)
            if content is None:
                print(f"  missing: {url}")
                continue
            folder.mkdir(parents=True, exist_ok=True)
            path = folder / f"{doc_type.replace('/', '')}_{filename}"
            path.write_bytes(content)
            writer.writerow([doc_id, row["ticker"], row["cik"], row["form"], doc_type,
                             row["filing_date"], row["report_date"], row["acceptance_time"],
                             row["accession"], row["items"], str(path), url,
                             hashlib.sha256(content).hexdigest(), len(content)])
            seen.add(doc_id)
        manifest.flush()
        if n % 25 == 0:
            print(f"{n}/{len(filings)} filings done")
    manifest.close()
    print(f"Done. Manifest: {manifest_path}")


if __name__ == "__main__":
    main()
