"""
Step 12 (banks): which EX-99 exhibit is the press release, the financial
supplement and the presentation deck, for every earnings 8-K.

Why: banks number their exhibits differently. JPM files the release as
EX-99.1, the supplement as EX-99.2 and the deck as plain EX-99 in a second
8-K the same day; BAC uses EX-99.1 to EX-99.3. The coverage script needs to
know the role of each file, not its exhibit number.

Method: read each exhibit's file name and the start of its text and look for
key words (supplement first, then presentation, then press release). Nothing is
changed in raw/; the result is a reference table with a text snippet beside
every label so it can be checked by eye. Labels that no rule matches are
"unknown" and must be checked by hand. Hand corrections go in OVERRIDES.

Run:   python 12_exhibit_map.py      (after 03_edgar_download.py)
Output: reference/exhibit_map.csv    one row per EX-99 file
Check: the printed per-bank summary; read the "unknown" rows.
"""
import csv
import re
from datetime import date, timedelta
from pathlib import Path
from bs4 import BeautifulSoup
from config import INVENTORY, REFERENCE, WATCHLIST, DATA_ROOT

# Read at most this many bytes of each file: the title is near the top.
HEAD_BYTES = 300000

SUPPLEMENT_WORDS = ["financial supplement", "supplemental financial", "supplement",
                    "financial data supplement", "earnings supplement",
                    "supplementary financial", "financial highlights and supplemental"]
# Supplement titles that appear at the very start of the file (checked 13 Oct 2026):
# STT "Earnings Release Addendum", TFC "Quarterly Performance Summary",
# NTRS "Financial Trends", BAC "Supplemental Information", KEY tables
SUPPLEMENT_TITLE_WORDS = ["addendum", "quarterly performance summary", "financial trends",
                          "supplemental information", "financial supplement",
                          "financial data supplement", "consolidated balance sheets",
                          "supplement"]   # WFC "Quarterly Supplement"
DECK_WORDS = ["earnings presentation", "presentation", "earnings review",
              "investor presentation", "slides", "conference call"]
DECK_FILENAME_WORDS = ["presentat", "present", "deck", "slides"]
# Release wording at the very start of the file (GS "Earnings Results",
# HBAN "Analysts: ... Media:", SCHW / STT "... REPORTS ...")
# Release headings checked in two steps around the deck titles:
#   strong (only releases start like this) -> deck titles -> generic
# so GS "Earnings Results Presentation" and FITB "... Earnings Presentation.
# Refer to earnings release dated ..." are decks, while GS "... Earnings Results
# ... Media Relations:" and STT "STATE STREET REPORTS" are releases.
RELEASE_TITLE_STRONG = ["for immediate release", "press release", "news release",
                        "reports ", "analysts:", "investor relations:",
                        "media relations", "media contact"]
DECK_TITLE_WORDS = ["presentation", "conference call", "slides"]
RELEASE_TITLE_GENERIC = ["earnings release", "earnings results", "results"]
RELEASE_WORDS = ["press release", "for immediate release", "news release",
                 "reports first quarter", "reports second quarter",
                 "reports third quarter", "reports fourth quarter",
                 "net income", "earnings per share", "announces"]

# Exhibit numbers whose role no key word identifies, checked by hand:
#   RF EX-99.3 = earnings deck ("1st Quarter Earnings ... Highlights", slide format)
#   BAC EX-99.2 = deck ("Presentation Materials"; 4 titled only "... Financial Results")
#   GS EX-99.2 = deck ("...earningsresultspr" = results presentation; text starts with colour codes)
# Applied only when the rules say "release" or "unknown"; these banks file the
# release itself as EX-99.1.
EXHIBIT_DEFAULTS = {("RF", "EX-99.3"): "deck", ("BAC", "EX-99.2"): "deck",
                    ("GS", "EX-99.2"): "deck"}

# Hand corrections after checking a file: doc_id -> role
OVERRIDES = {
}


def cal_quarter_of_release(filing_date):
    """Same rule as 10_coverage.py: release date minus 75 days."""
    day = date.fromisoformat(filing_date[:10]) - timedelta(days=75)
    return f"{day.year}Q{(day.month - 1) // 3 + 1}"


def local_path(path):
    """Manifest paths are absolute on whoever downloaded the file; map them to this machine's DATA_ROOT."""
    p = Path(path)
    if not p.exists() and "wctq_banks/" in str(path):
        p = Path(DATA_ROOT) / str(path).split("wctq_banks/", 1)[1]
    return p


def head_text(path):
    raw = local_path(path).read_bytes()[:HEAD_BYTES]
    if str(path).lower().endswith(".pdf"):
        return ""
    soup = BeautifulSoup(raw, "html.parser")
    text = soup.get_text(" ", strip=True)
    text = re.sub(r"\s+", " ", text)
    return text


def first_match(words, text):
    for w in words:
        if w in text:
            return w
    return None


def is_historical(start, word):
    """Citigroup's recast supplements: "Historical ... SUPPLEMENT" or
    "SUPPLEMENT 4Q25 Historical". Only counts when "historical" sits within
    60 characters of the supplement word (NTRS writes "historical financial
    results" in an ordinary trend report)."""
    k = start.find(word)
    if k < 0:
        return False
    near = start[max(0, k - 60): k + len(word) + 60]
    return "historical" in near


def classify(filename, text):
    """Return (role, rule). Order: file name, then the title at the very start
    of the text, then weaker words further down."""
    name = filename.lower()
    title = text[:300].lower()
    start = text[:1500].lower()
    # Lists of registered securities (e.g. Citigroup EX-99.2/99.3): not earnings documents
    if "securities registered pursuant to section 12(b)" in start:
        return "other", "text:securities registered pursuant to section 12(b)"
    w = first_match(SUPPLEMENT_WORDS, name)
    if w:
        return "supplement", "filename:" + w
    # File names are the strongest evidence (e.g. STT "...earningspresentat.htm")
    w = first_match(DECK_FILENAME_WORDS, name)
    if w:
        return "deck", "filename:" + w
    # e.g. WFC "ex993-wellsfargo2q24pres.htm"; "press" (press release) is excluded
    if "pres" in name and "press" not in name:
        return "deck", "filename:pres"
    w = first_match(SUPPLEMENT_TITLE_WORDS, title)
    if w:
        # A supplement that restates past quarters (e.g. after a segment change)
        if is_historical(start, "supplement"):
            return "historical_supplement", "title:historical + " + w
        return "supplement", "title:" + w
    w = first_match(RELEASE_TITLE_STRONG, title)
    if w:
        return "release", "title:" + w
    w = first_match(DECK_TITLE_WORDS, title)
    if w:
        return "deck", "title:" + w
    w = first_match(RELEASE_TITLE_GENERIC, title)
    if w:
        return "release", "title:" + w
    w = first_match(SUPPLEMENT_WORDS, start)
    if w:
        if is_historical(start, w):
            return "historical_supplement", "text:historical + " + w
        return "supplement", "text:" + w
    w = first_match(DECK_WORDS, start)
    if w:
        return "deck", "text:" + w
    w = first_match(RELEASE_WORDS, start)
    if w:
        return "release", "text:" + w
    return "unknown", ""


def main():
    rows = []
    with open(INVENTORY / "doc_manifest.csv") as f:
        for r in csv.DictReader(f):
            if not r["form"].startswith("8-K"):
                continue
            if not r["doc_type"].startswith("EX-99"):
                continue
            rows.append(r)

    out = []
    for r in rows:
        filename = Path(r["path"]).name
        text = head_text(r["path"])
        role, rule = classify(filename, text)
        default_key = (r["ticker"], r["doc_type"])
        if default_key in EXHIBIT_DEFAULTS and role in ("release", "unknown"):
            role = EXHIBIT_DEFAULTS[default_key]
            rule = "exhibit default (hand-checked)"
        if r["doc_id"] in OVERRIDES:
            role = OVERRIDES[r["doc_id"]]
            rule = "override"
        out.append({
            "doc_id": r["doc_id"], "ticker": r["ticker"], "filing_date": r["filing_date"],
            "quarter": cal_quarter_of_release(r["filing_date"]),
            "accession": r["accession"], "items": r["items"], "doc_type": r["doc_type"],
            "filename": filename, "role": role, "rule": rule,
            "snippet": text[:200],
        })

    fields = ["doc_id", "ticker", "filing_date", "quarter", "accession", "items",
              "doc_type", "filename", "role", "rule", "snippet"]
    with open(REFERENCE / "exhibit_map.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for row in out:
            writer.writerow(row)
    print(f"{len(out)} EX-99 files -> {REFERENCE / 'exhibit_map.csv'}\n")

    # Per-bank summary: which exhibit number carries which role (earnings 8-Ks only)
    print("Earnings 8-Ks (Item 2.02): role of each exhibit number, with counts")
    for ticker in WATCHLIST:
        combos = {}
        for row in out:
            if row["ticker"] != ticker or "2.02" not in row["items"]:
                continue
            key = row["doc_type"] + "=" + row["role"]
            combos[key] = combos.get(key, 0) + 1
        parts = []
        for key in sorted(combos):
            parts.append(f"{key} x{combos[key]}")
        print(f"  {ticker:5s} " + "; ".join(parts))

    unknown = 0
    for row in out:
        if row["role"] == "unknown":
            unknown = unknown + 1
    print(f"\nUnknown roles: {unknown} (check these by hand)")


if __name__ == "__main__":
    main()
