"""
16: import the earnings-call transcripts Stuart sent from Boosted.ai (October 2026).

Reads the files as received from  raw/restricted/boosted/original/transcripts/
(named "<Company> - Earnings Transcript - FY<yyyy>Q<n>.txt"; either plain
"Speaker: text" lines or Boosted.ai JSON with speaker_mapping and paragraphs)
and writes one plain transcript per bank-quarter to
    raw/restricted/transcripts/boosted/<TICKER>/<TICKER>_<QUARTER>_<call date>.txt
in the same "Speaker: text" layout as the hf_kurry files, so the pipeline's
transcript chunker reads both the same way. The originals are never changed.

Log: inventory/boosted_transcripts_log.csv (one row per received file: what was
done with it and why). Nothing from the transcript text is printed.

Call date: the bank's earnings release (8-K EX-99.1) filing date from
inventory/doc_manifest.csv, the first one filed within 60 days after quarter end;
"undated" if the manifest has none yet.

Usage:  /Users/a65911/miniconda3/envs/wctq/bin/python -I 16_import_boosted_transcripts.py
"""
import csv
import hashlib
import json
import re
import unicodedata
from datetime import date, timedelta
from pathlib import Path

BANKS = Path(__file__).resolve().parents[2] / "wctq_banks"
ORIGINAL = BANKS / "raw" / "restricted" / "boosted" / "original" / "transcripts"
OUT = BANKS / "raw" / "restricted" / "transcripts" / "boosted"
MANIFEST = BANKS / "inventory" / "doc_manifest.csv"
LOG = BANKS / "inventory" / "boosted_transcripts_log.csv"

# Company names as Boosted.ai writes them -> our tickers (20 banks).
TICKERS = {
    "Bank of America": "BAC", "Bank of America Corporation": "BAC",
    "Capital One Financial": "COF", "Capital One Financial Corporation": "COF",
    "Charles Schwab": "SCHW", "The Charles Schwab Corporation": "SCHW",
    "Citigroup": "C", "Citigroup Inc.": "C",
    "Citizens Financial Group": "CFG", "Citizens Financial Group, Inc.": "CFG",
    "Fifth Third Bancorp": "FITB",
    "Huntington Bancshares": "HBAN", "Huntington Bancshares Incorporated": "HBAN",
    "JPMorgan Chase & Co.": "JPM", "JPMorganChase": "JPM",
    "KeyCorp": "KEY",
    "M&T Bank": "MTB", "M&T Bank Corporation": "MTB",
    "Morgan Stanley": "MS",
    "Northern Trust": "NTRS", "Northern Trust Corporation": "NTRS",
    "Regions Financial": "RF", "Regions Financial Corporation": "RF",
    "State Street": "STT", "State Street Corporation": "STT",
    "The Bank of New York Mellon": "BNY", "The Bank of New York Mellon Corporation": "BNY",
    "The Goldman Sachs Group": "GS", "The Goldman Sachs Group, Inc.": "GS",
    "The PNC Financial Services Group": "PNC", "The PNC Financial Services Group, Inc.": "PNC",
    "Truist Financial": "TFC", "Truist Financial Corporation": "TFC",
    "U.S. Bancorp": "USB",
    "Wells Fargo": "WFC", "Wells Fargo & Company": "WFC",
}
NAME = re.compile(r"^(?P<company>.+) - Earnings Transcript - FY(?P<year>\d{4})Q(?P<q>[1-4])(?P<copy> \(\d+\))?\.txt$")
# Same pattern the pipeline's chunker uses to recognise a speaker line.
SPEAKER_LINE = re.compile(r"^([A-Z][A-Za-z.\-' ]{1,60}):\s+(.*)$")
QUARTER_WORDS = {"first": 1, "second": 2, "third": 3, "fourth": 4, "1st": 1, "2nd": 2, "3rd": 3, "4th": 4}
# The call's own quarter, as in "Third Quarter 2024 Earnings Call"; a bare
# "second quarter 2023" is often a year-ago comparison, so it is not used.
QUARTER_PHRASE = re.compile(r"\b(first|second|third|fourth|1st|2nd|3rd|4th) quarter (?:of )?(?:fiscal )?(?:year )?(20\d\d)"
                            r"[ ,]+(?:earnings|financial results|results|conference call|call)", re.I)
ANON_SPEAKER = re.compile(r"^Speaker (\d+):\s*(.*)$")
OPERATOR_WORDS = ["operator", "facilitator", "conference call", "please stand by", "welcome to", "[operator instructions]"]
QUARTER_ENDS = {1: (3, 31), 2: (6, 30), 3: (9, 30), 4: (12, 31)}


def speaker_name(raw: str, n: int) -> str:
    """ASCII name the chunker's speaker pattern accepts; 'Operator' kept exact."""
    if "operator" in raw.lower():
        return "Operator"
    s = unicodedata.normalize("NFKD", raw).encode("ascii", "ignore").decode()
    s = re.sub(r"[^A-Za-z.\-' ]", " ", s)
    s = re.sub(r"\s+", " ", s).strip()[:60]
    if not s or not s[0].isupper():
        return anon(n)
    return s


def anon(n: int) -> str:
    """'Speaker A', 'Speaker B', ...: the chunker's speaker pattern does not accept digits."""
    letters = ""
    n = int(n)
    while True:
        letters = chr(ord("A") + n % 26) + letters
        n = n // 26 - 1
        if n < 0:
            return "Speaker " + letters


def name_operator(turns: list) -> list:
    """With no speaker called 'Operator', the chunker cannot find where Q&A
    starts. If the first anonymous speaker opens the call like an operator,
    call them 'Operator' throughout."""
    if not turns or any(n == "Operator" for n, _ in turns) or not turns[0][0].startswith("Speaker "):
        return turns
    first = turns[0][0]
    if any(w in turns[0][1].lower() for w in OPERATOR_WORDS):
        return [["Operator" if n == first else n, t] for n, t in turns]
    return turns


def from_json(d: dict) -> list[str]:
    names = {}
    for m in d.get("speaker_mapping", []):
        names[m["speaker"]] = (m.get("speaker_data") or {}).get("name") or ""
    turns = []
    for p in d["transcript"]["paragraphs"]:
        name = speaker_name(names.get(p["speaker"], ""), p["speaker"])
        text = re.sub(r"\s+", " ", p["text"]).strip()
        if not text:
            continue
        if turns and turns[-1][0] == name:
            turns[-1][1] = turns[-1][1] + " " + text
        else:
            turns.append([name, text])
    return [n + ": " + t for n, t in name_operator(turns)]


def from_text(raw: str) -> list[str]:
    turns = []
    for line in raw.splitlines():
        line = line.strip()
        if not line:
            continue
        m = ANON_SPEAKER.match(line)
        if m:
            name, text = anon(m.group(1)), m.group(2)
            if turns and turns[-1][0] == name:
                turns[-1][1] = turns[-1][1] + " " + text
            else:
                turns.append([name, text])
        else:
            turns.append([None, line])
    if all(n is None for n, _ in turns):
        return [t for _, t in turns]                     # already "Name: text" lines
    return [(n + ": " + t) if n else t for n, t in name_operator([[n or "", t] for n, t in turns])]


def convert(path: Path) -> tuple[list[str], str]:
    raw = path.read_text(encoding="utf-8")
    if raw.lstrip().startswith("{"):
        return from_json(json.loads(raw)), "json"
    return from_text(raw), "text"


def quarter_in_text(lines: list[str]):
    """The first 'third quarter 2024'-style phrase in the opening lines, or None."""
    m = QUARTER_PHRASE.search(" ".join(lines[:8])[:6000])
    if m is None:
        return None
    return m.group(2) + "Q" + str(QUARTER_WORDS[m.group(1).lower()])


def _named_pct(lines: list[str]) -> int:
    named = sum(1 for l in lines if SPEAKER_LINE.match(l) and not l.startswith("Speaker "))
    return round(100 * named / max(1, len(lines)))


def release_dates() -> dict:
    """(ticker, quarter) -> first EX-99.1 filing date within 60 days after quarter end."""
    filings = {}
    with open(MANIFEST, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["doc_type"] == "EX-99.1" and r["filing_date"]:
                filings.setdefault(r["ticker"], []).append(date.fromisoformat(r["filing_date"]))
    out = {}
    for ticker, dates in filings.items():
        for year in range(2020, 2027):
            for q, (m, d) in QUARTER_ENDS.items():
                end = date(year, m, d)
                after = sorted(x for x in dates if end < x <= end + timedelta(days=60))
                if after:
                    out[(ticker, str(year) + "Q" + str(q))] = after[0].isoformat()
    return out


def main():
    dates = release_dates()
    rows = []
    groups = {}
    for path in sorted(ORIGINAL.glob("*.txt")):
        row = {"file": path.name, "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "bytes": path.stat().st_size,
               "format": "", "ticker": "", "quarter": "", "turns": "", "speaker_lines_pct": "",
               "quarter_in_text": "", "action": "", "output": "", "note": ""}
        rows.append(row)
        m = NAME.match(path.name)
        if m is None:
            row["action"], row["note"] = "skipped", "file name not in the expected pattern"
            continue
        ticker = TICKERS.get(m["company"])
        if ticker is None:
            row["action"], row["note"] = "skipped", "company not in the 20-bank list"
            continue
        row["ticker"] = ticker
        if m["year"] == "0000" or int(m["year"]) < 2000:
            row["action"], row["note"] = "skipped", "no fiscal quarter in the file name"
            continue
        quarter = m["year"] + "Q" + m["q"]
        row["quarter"] = quarter
        lines, fmt = convert(path)
        row["format"], row["turns"] = fmt, len(lines)
        row["speaker_lines_pct"] = round(100 * sum(1 for l in lines if SPEAKER_LINE.match(l)) / max(1, len(lines)))
        row["quarter_in_text"] = quarter_in_text(lines) or ""
        groups.setdefault((ticker, quarter), []).append((row, lines, m["copy"] is not None))

    for (ticker, quarter), items in sorted(groups.items()):
        # Prefer the version with named speakers, then one without a " (1)"
        # copy suffix, then the longest.
        items.sort(key=lambda t: (-_named_pct(t[1]), t[2], -sum(len(l) for l in t[1])))
        keep_row, keep_lines, _ = items[0]
        call_date = dates.get((ticker, quarter), "undated")
        out = OUT / ticker / (ticker + "_" + quarter + "_" + call_date + ".txt")
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text("\n".join(keep_lines) + "\n", encoding="utf-8")
        keep_row["action"], keep_row["output"] = "imported", str(out.relative_to(BANKS))
        notes = []
        if keep_row["quarter_in_text"] and keep_row["quarter_in_text"] != quarter:
            notes.append("text names " + keep_row["quarter_in_text"] + "; check the fiscal quarter")
        if keep_row["speaker_lines_pct"] < 90:
            notes.append("fewer than 90% of lines start with a speaker")
        if call_date == "undated":
            notes.append("no release date in the manifest")
        keep_row["note"] = "; ".join(notes)
        for row, lines, _ in items[1:]:
            same = lines == keep_lines
            row["action"] = "duplicate"
            row["note"] = ("identical to " if same else "differs from ") + keep_row["file"] + "; not imported"

    LOG.parent.mkdir(parents=True, exist_ok=True)
    with open(LOG, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    counts = {}
    for r in rows:
        counts[r["action"]] = counts.get(r["action"], 0) + 1
    print("files:", len(rows), counts)
    print("bank-quarters written:", len(groups), "->", OUT)
    print("log:", LOG)


if __name__ == "__main__":
    main()
