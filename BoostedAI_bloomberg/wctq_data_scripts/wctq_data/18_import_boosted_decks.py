"""
18: convert Stuart's Boosted.ai company presentation decks to text and
write a pipeline manifest so they can be used as a separate, non-EDGAR
deck source.

Reads PDFs from  raw/restricted/boosted/original/decks/
(the same files 17_log_boosted_decks.py hashed) and writes:

  raw/restricted/boosted/decks_text/<TICKER>/<doc_id>.txt   (not in git)
  inventory/boosted_decks_manifest.csv   (paths, hashes, page and character
                                          counts; never the text itself)
  inventory/boosted_decks_coverage.csv   (one row per bank-quarter in the
                                          document window)
  docs/boosted_decks_coverage.md         (same facts, if --write-docs is set)

pdftotext -layout is used for the conversion. Sealed files (test banks'
Q3 2026 or later, and test-bank files with no quarter in the name) are
converted by the same script; their text is never printed, only the path,
byte size, page count and character length.

kind=report files are converted and logged but are not used as the
quarterly earnings deck (find_documents only reads kind=deck).

Usage (from this folder, or any cwd with WCTQ_DATA_ROOT set):

    WCTQ_DATA_ROOT=/path/to/wctq_banks  python -I 18_import_boosted_decks.py
    WCTQ_DATA_ROOT=/path/to/wctq_banks  python -I 18_import_boosted_decks.py --report-only
"""
from __future__ import annotations

import argparse
import csv
import os
import shutil
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

BANKS_DEFAULT = Path(__file__).resolve().parents[2] / "wctq_banks"

DEV = ["JPM", "BAC", "GS", "BNY", "USB", "TFC", "MTB", "HBAN", "KEY", "COF"]
TEST = ["C", "WFC", "MS", "STT", "NTRS", "PNC", "FITB", "RF", "CFG", "SCHW"]
ALL_BANKS = DEV + TEST
WINDOW_START, WINDOW_END = "2023Q1", "2026Q3"
OUTSTANDING = [
    ("COF", "2026Q1"), ("COF", "2026Q2"),
    ("SCHW", "2023Q4"), ("SCHW", "2024Q1"),
    ("HBAN", "2026Q1"),
    ("MS", "2026Q1"), ("MS", "2026Q2"), ("MS", "2026Q3"),
]
HELD_OUT_QUARTERS = ["2025Q3", "2026Q2", "2026Q3"]
MANIFEST_FIELDS = [
    "file", "doc_id", "ticker", "quarter", "fiscal_year", "kind", "set",
    "sealed", "sha256", "bytes", "text_path", "text_chars", "pages",
    "action", "note",
]
COVERAGE_FIELDS = [
    "ticker", "quarter", "set", "edgar_sameday_deck", "boosted_deck",
    "boosted_report", "pipeline_deck_source", "missing_deck", "outstanding",
    "sealed",
]


def data_root(cli: str | None = None) -> Path:
    if cli:
        return Path(cli)
    env = os.environ.get("WCTQ_DATA_ROOT")
    if env:
        return Path(env)
    return BANKS_DEFAULT


def window_quarters() -> list[str]:
    out = []
    y, q = int(WINDOW_START[:4]), int(WINDOW_START[-1])
    end_y, end_q = int(WINDOW_END[:4]), int(WINDOW_END[-1])
    while (y, q) <= (end_y, end_q):
        out.append(f"{y}Q{q}")
        q += 1
        if q == 5:
            y, q = y + 1, 1
    return out


def read_csv(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write_csv(path: Path, fields: list[str], rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def rel_to_banks(path: Path, root: Path) -> str:
    try:
        return str(path.resolve().relative_to(root.resolve()))
    except ValueError:
        marker = "/wctq_banks/"
        s = str(path)
        i = s.find(marker)
        return s[i + len(marker):] if i >= 0 else s


def edgar_sameday_decks(exhibit_map: Path) -> set[tuple[str, str]]:
    rows = read_csv(exhibit_map)
    release = {}
    for r in rows:
        if "2.02" in (r.get("items") or "") and r.get("role") == "release":
            release[(r["ticker"], r["quarter"])] = r["filing_date"]
    found = set()
    for r in rows:
        if r.get("role") != "deck":
            continue
        key = (r["ticker"], r["quarter"])
        if key in release and r.get("filing_date") == release[key]:
            found.add(key)
    return found


def boosted_by_kind(log_rows: list[dict]) -> dict[str, dict[tuple[str, str], list[dict]]]:
    out = {"deck": defaultdict(list), "report": defaultdict(list)}
    for r in log_rows:
        kind = r.get("kind") or ""
        if kind not in out:
            continue
        q = r.get("quarter") or ""
        t = r.get("ticker") or ""
        if t and q:
            out[kind][(t, q)].append(r)
    return out


def convert_one(pdf: Path, dest: Path) -> tuple[int, int]:
    """Run pdftotext -layout. Return (text_chars, pages). Never prints text."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists():
        dest.unlink()
    exe = shutil.which("pdftotext")
    if not exe:
        raise RuntimeError("pdftotext not found on PATH (poppler-utils). Nothing was converted.")
    proc = subprocess.run(
        [exe, "-layout", str(pdf), str(dest)],
        capture_output=True, text=True,
    )
    if proc.returncode != 0 or not dest.exists():
        err = (proc.stderr or proc.stdout or "pdftotext failed").strip().splitlines()
        # Do not include any extracted text; stderr is converter diagnostics only.
        raise RuntimeError("pdftotext failed for " + pdf.name + ": " + (err[-1] if err else "unknown error"))
    data = dest.read_bytes()
    # counts only; do not decode for printing
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        text = data.decode("utf-8", errors="replace")
        dest.write_text(text, encoding="utf-8")
    pages = text.count("\f") + (1 if text.strip() else 0)
    if text.endswith("\f") and pages > 0:
        pages -= 1
    if pages == 0 and text:
        pages = 1
    return len(text), pages


def import_pdfs(root: Path, log_rows: list[dict], report_only: bool) -> list[dict]:
    original = root / "raw" / "restricted" / "boosted" / "original" / "decks"
    text_root = root / "raw" / "restricted" / "boosted" / "decks_text"
    by_name = {r["file"]: r for r in log_rows}
    rows = []
    if not original.is_dir():
        print("original decks directory is missing:", original)
        print("expected PDFs as logged in inventory/boosted_decks_log.csv")
        print("nothing to convert; coverage will still be written from the log.")
        return []
    pdfs = sorted(original.glob("*.pdf"))
    print("pdfs found:", len(pdfs), "in", original)
    if report_only:
        print("--report-only: not converting")
        return []
    n_ok = n_fail = n_sealed = 0
    for pdf in pdfs:
        src = by_name.get(pdf.name, {})
        row = dict.fromkeys(MANIFEST_FIELDS, "")
        row.update({k: src.get(k, "") for k in src if k in MANIFEST_FIELDS})
        row["file"] = pdf.name
        ticker = row.get("ticker") or "_unknown"
        doc_id = row.get("doc_id") or pdf.stem
        dest = text_root / ticker / (doc_id + ".txt")
        try:
            chars, pages = convert_one(pdf, dest)
            row["text_path"] = rel_to_banks(dest, root)
            row["text_chars"] = str(chars)
            row["pages"] = str(pages)
            row["action"] = "converted"
            n_ok += 1
            if (row.get("sealed") or "").lower() == "true":
                n_sealed += 1
            # print counts and paths only, never text
            print("converted", ticker, row.get("quarter") or "(no quarter)",
                  "kind=" + (row.get("kind") or "?"),
                  "sealed=" + (row.get("sealed") or "false"),
                  "pages=" + str(pages), "chars=" + str(chars),
                  "path=" + row["text_path"])
        except Exception as exc:
            row["action"] = "failed"
            row["note"] = (row.get("note") + "; " if row.get("note") else "") + str(exc)
            n_fail += 1
            print("FAILED", pdf.name, ":", exc, file=sys.stderr)
        rows.append(row)
    print("converted:", n_ok, "failed:", n_fail, "sealed converted:", n_sealed)
    return rows


def coverage_rows(edgar: set[tuple[str, str]], boosted: dict) -> list[dict]:
    outstanding = set(OUTSTANDING)
    rows = []
    for t in ALL_BANKS:
        for q in window_quarters():
            key = (t, q)
            has_e = key in edgar
            has_b = key in boosted["deck"]
            has_r = key in boosted["report"]
            if has_e:
                source = "edgar"
            elif has_b:
                source = "boosted"
            else:
                source = ""
            missing = not (has_e or has_b)
            rows.append({
                "ticker": t, "quarter": q,
                "set": "test" if t in TEST else "dev",
                "edgar_sameday_deck": "true" if has_e else "false",
                "boosted_deck": "true" if has_b else "false",
                "boosted_report": "true" if has_r else "false",
                "pipeline_deck_source": source,
                "missing_deck": "true" if missing else "false",
                "outstanding": "true" if key in outstanding else "false",
                "sealed": "true" if (t in TEST and q >= "2026Q3") else "false",
            })
    return rows


def coverage_markdown(rows: list[dict], log_rows: list[dict], imported: list[dict],
                      original_missing: bool) -> str:
    qs = window_quarters()
    n = len(rows)
    both = sum(1 for r in rows if r["edgar_sameday_deck"] == "true" and r["boosted_deck"] == "true")
    only_e = sum(1 for r in rows if r["edgar_sameday_deck"] == "true" and r["boosted_deck"] == "false")
    only_b = sum(1 for r in rows if r["edgar_sameday_deck"] == "false" and r["boosted_deck"] == "true")
    neither = [r for r in rows if r["missing_deck"] == "true"]
    log_deck_files = sum(1 for r in log_rows if r.get("kind") == "deck")
    log_decks = sum(1 for r in log_rows if r.get("kind") == "deck" and r.get("quarter"))
    log_deck_pairs = len({(r.get("ticker"), r.get("quarter"))
                          for r in log_rows if r.get("kind") == "deck" and r.get("ticker") and r.get("quarter")})
    log_reports = sum(1 for r in log_rows if r.get("kind") == "report")
    log_all = len(log_rows)
    converted = sum(1 for r in imported if r.get("action") == "converted")
    sealed_conv = sum(1 for r in imported if r.get("action") == "converted"
                      and (r.get("sealed") or "").lower() == "true")
    tickers_boosted = sorted({r["ticker"] for r in log_rows if r.get("kind") == "deck" and r.get("ticker")})
    no_boosted = [t for t in ALL_BANKS if t not in tickers_boosted]

    lines = []
    a = lines.append
    a("# Boosted / Stuart deck coverage")
    a("")
    a("Prepared from `inventory/boosted_decks_log.csv` (Stuart's PDFs, hashed only) and")
    a("the same-day EDGAR deck rule in `reference/exhibit_map.csv` (a deck counts only")
    a("when it is filed on the same day as the Item 2.02 earnings release). Window:")
    a(f"{WINDOW_START}–{WINDOW_END}, all 20 banks ({n} bank-quarters).")
    a("")
    a("Boosted files are a **separate source** (`source=boosted`). The pipeline uses a")
    a("Boosted presentation as the `deck` input only when no same-day EDGAR deck is")
    a("present. Annual or unquartered `kind=report` files are logged and may be")
    a("converted, but they are not used as the quarterly earnings deck.")
    a("")
    a("Converted text stays under `raw/restricted/boosted/decks_text/` and is not")
    a("committed. Test-bank Q3 2026 decks are converted by script only; this note")
    a("prints counts, paths and character lengths, never the text.")
    a("")
    a("## Conversion status")
    a("")
    if original_missing:
        a("- PDF directory `raw/restricted/boosted/original/decks/` is **not on this machine**.")
        a(f"  The log lists {log_all} received files ({log_deck_files} presentations, "
          f"{log_reports} reports). They were")
        a("  hashed on the machine that ran script 17 and have not been copied here.")
        a("- Nothing has been converted yet. Place the PDFs in that directory and rerun")
        a("  `18_import_boosted_decks.py`.")
    else:
        a(f"- Converted this run: {converted} files ({sealed_conv} sealed).")
    a(f"- Logged presentations: {log_deck_files} files covering {log_deck_pairs} bank-quarters. "
      f"Logged reports: {log_reports}.")
    a(f"- Banks in the Boosted presentation set: {', '.join(tickers_boosted) or '(none)'}.")
    a(f"- Banks with no Boosted presentation: {', '.join(no_boosted)}.")
    a("")
    a("## Bank-quarters in the window")
    a("")
    a("| Source of the earnings deck | Count |")
    a("|---|---|")
    a(f"| Both EDGAR same-day and Boosted presentation | {both} |")
    a(f"| EDGAR same-day only | {only_e} |")
    a(f"| Boosted presentation only (fills an EDGAR gap) | {only_b} |")
    a(f"| Neither (no pipeline deck) | {len(neither)} |")
    a(f"| Total | {n} |")
    a("")
    a("## Bank-quarters with no earnings deck")
    a("")
    a("No same-day EDGAR deck and no Boosted presentation. A Boosted *report* for the")
    a("same quarter, if any, is noted but is not used as the deck.")
    a("")
    a("| Bank | Quarter | Set | Boosted report only? |")
    a("|---|---|---|---|")
    for r in neither:
        a(f"| {r['ticker']} | {r['quarter']} | {r['set']} | "
          f"{'yes' if r['boosted_report']=='true' else ''} |")
    a("")
    a("## Held-out-relevant quarters (2025Q3, 2026Q2, 2026Q3)")
    a("")
    a("| Bank | Quarter | Set | Pipeline deck source |")
    a("|---|---|---|---|")
    for t in ALL_BANKS:
        for q in HELD_OUT_QUARTERS:
            r = next(x for x in rows if x["ticker"] == t and x["quarter"] == q)
            src = r["pipeline_deck_source"] or "MISSING"
            a(f"| {t} | {q} | {r['set']} | {src} |")
    a("")
    a("## Outstanding files still expected from Stuart")
    a("")
    a("From the 14 November task split (and the 13 November minutes). None of these")
    a("have a Boosted presentation in the log. MS 2026Q3 is the held-out test quarter.")
    a("")
    a("| Bank | Quarter | EDGAR same-day deck? | Pipeline deck source |")
    a("|---|---|---|---|")
    for t, q in OUTSTANDING:
        r = next((x for x in rows if x["ticker"] == t and x["quarter"] == q), None)
        if r is None:
            a(f"| {t} | {q} | (outside window) | |")
            continue
        a(f"| {t} | {q} | {r['edgar_sameday_deck']} | "
          f"{r['pipeline_deck_source'] or 'MISSING'} |")
    a("")
    a("## Late-deck rule")
    a("")
    a("Files arriving after this inventory are included only if they can be added to")
    a("the manifest before the system freeze (proposed Saturday 21 November). The same")
    a("rule applies to every bank. Otherwise they are recorded as missing and reported")
    a("as a limitation.")
    a("")
    return "\n".join(lines) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Convert Boosted decks to text and write coverage.")
    ap.add_argument("--data-root", default=None, help="wctq_banks root (else WCTQ_DATA_ROOT)")
    ap.add_argument("--exhibit-map", default=None, help="override path to exhibit_map.csv")
    ap.add_argument("--report-only", action="store_true", help="write coverage; do not convert PDFs")
    ap.add_argument("--write-docs", default=None,
                    help="write coverage markdown to this path (repo docs/...)")
    args = ap.parse_args(argv)

    root = data_root(args.data_root)
    inventory = root / "inventory"
    exhibit = Path(args.exhibit_map) if args.exhibit_map else root / "reference" / "exhibit_map.csv"
    log_path = inventory / "boosted_decks_log.csv"
    original = root / "raw" / "restricted" / "boosted" / "original" / "decks"

    if not log_path.exists():
        print("missing boosted decks log:", log_path, file=sys.stderr)
        return 1
    if not exhibit.exists():
        print("missing exhibit map:", exhibit, file=sys.stderr)
        return 1

    log_rows = read_csv(log_path)
    edgar = edgar_sameday_decks(exhibit)
    boosted = boosted_by_kind(log_rows)
    original_missing = not original.is_dir()
    imported = import_pdfs(root, log_rows, report_only=args.report_only)
    if imported:
        write_csv(inventory / "boosted_decks_manifest.csv", MANIFEST_FIELDS, imported)

    cov = coverage_rows(edgar, boosted)
    write_csv(inventory / "boosted_decks_coverage.csv", COVERAGE_FIELDS, cov)
    md = coverage_markdown(cov, log_rows, imported, original_missing)
    if args.write_docs:
        out = Path(args.write_docs)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(md, encoding="utf-8")
        print("wrote", out)
    # Always print the markdown to stdout so a missing --write-docs still
    # leaves a complete report in the run log. It contains counts only.
    sys.stdout.write(md)
    print("coverage csv:", inventory / "boosted_decks_coverage.csv")
    print("edgar same-day decks in map:", len(edgar))
    print("boosted presentation bank-quarters:", len(boosted["deck"]),
          "files:", sum(1 for r in log_rows if r.get("kind") == "deck"))
    print("missing bank-quarters:", sum(1 for r in cov if r["missing_deck"] == "true"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
