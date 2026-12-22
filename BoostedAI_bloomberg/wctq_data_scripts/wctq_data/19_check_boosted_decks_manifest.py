"""
19: compare a Boosted deck conversion (script 18's manifest, and optionally
text-file hashes) against a committed reference fingerprint.

The fingerprint holds only hashes and counts — no document text. pages is
the PDF page count from pdftotext; text_chars is the character length of
the converted file. These are sizes, not licensed document or consensus
values. sha256_pdf is of the original PDF; sha256_text is of the UTF-8
.txt. source is the pipeline source type (boosted).

James (after running 18_import_boosted_decks.py on his data folder):

    export WCTQ_DATA_ROOT=/path/to/wctq_banks
    python -I 19_check_boosted_decks_manifest.py

Or from the repo root:

    python -I BoostedAI_bloomberg/wctq_data_scripts/wctq_data/19_check_boosted_decks_manifest.py \\
        --manifest \"$WCTQ_DATA_ROOT/inventory/boosted_decks_manifest.csv\" \\
        --text-dir \"$WCTQ_DATA_ROOT/raw/restricted/boosted/decks_text\" \\
        --reference docs/boosted_decks_fingerprint.csv

Prints a match/mismatch summary only (filenames and which fields differ,
including expected vs got hashes and counts). Never prints document text.
Exit status is 0 when every row matches, 1 otherwise.

To rebuild the reference from a local conversion (Aryan):

    python -I 19_check_boosted_decks_manifest.py --write-reference docs/boosted_decks_fingerprint.csv
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import os
import sys
from pathlib import Path

BANKS_DEFAULT = Path(__file__).resolve().parents[2] / "wctq_banks"
REPO_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_REFERENCE = REPO_ROOT / "docs" / "boosted_decks_fingerprint.csv"

FINGERPRINT_FIELDS = [
    "filename", "bank", "quarter", "source", "kind",
    "pages", "text_chars", "sha256_pdf", "sha256_text",
]
COMPARE_FIELDS = ["filename", "bank", "quarter", "source", "kind",
                  "pages", "text_chars", "sha256_pdf", "sha256_text"]
HEADER_COMMENTS = """\
# Boosted deck conversion fingerprint (hashes and counts only; no document text).
# pages = PDF page count after pdftotext -layout; text_chars = character length
# of the converted file. These are sizes, not licensed document or consensus
# values. sha256_pdf is of the original PDF; sha256_text is of the UTF-8 .txt.
# source is the pipeline source type (always boosted). Generated from Aryan's
# local conversion so a later conversion (e.g. James running script 18) can be
# checked with 19_check_boosted_decks_manifest.py.
"""


def data_root(cli: str | None = None) -> Path:
    if cli:
        return Path(cli)
    env = os.environ.get("WCTQ_DATA_ROOT")
    if env:
        return Path(env)
    return BANKS_DEFAULT


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def read_csv_rows(path: Path) -> list[dict]:
    with path.open(newline="", encoding="utf-8") as f:
        lines = [ln for ln in f if not ln.startswith("#")]
    return list(csv.DictReader(lines))


def manifest_to_fingerprint(row: dict, source: str = "boosted") -> dict:
    return {
        "filename": Path(row.get("file") or row.get("filename") or "").name,
        "bank": (row.get("ticker") or row.get("bank") or "").strip(),
        "quarter": (row.get("quarter") or "").strip(),
        "source": (row.get("source") or source).strip() or source,
        "kind": (row.get("kind") or "").strip(),
        "pages": str(row.get("pages") or "").strip(),
        "text_chars": str(row.get("text_chars") or row.get("char_length") or "").strip(),
        "sha256_pdf": (row.get("sha256") or row.get("sha256_pdf") or "").strip().lower(),
        "sha256_text": (row.get("sha256_text") or "").strip().lower(),
    }


def resolve_text_path(row: dict, data: Path, text_dir: Path | None) -> Path | None:
    rel = (row.get("text_path") or "").strip()
    candidates = []
    if rel:
        rp = Path(rel)
        candidates.append(rp if rp.is_absolute() else data / rp)
        if text_dir is not None:
            candidates.append(text_dir / rp.name)
    doc_id = (row.get("doc_id") or "").strip()
    ticker = (row.get("ticker") or row.get("bank") or "").strip()
    if text_dir is not None and doc_id:
        candidates.append(text_dir / ticker / (doc_id + ".txt") if ticker else text_dir / (doc_id + ".txt"))
        candidates.append(text_dir / (doc_id + ".txt"))
    for c in candidates:
        if c.is_file():
            return c
    return None


def rows_from_manifest(manifest: Path, data: Path, text_dir: Path | None,
                       hash_text: bool) -> list[dict]:
    out = []
    for raw in read_csv_rows(manifest):
        row = manifest_to_fingerprint(raw)
        if hash_text:
            text_path = resolve_text_path(raw, data, text_dir)
            row["sha256_text"] = sha256_file(text_path) if text_path is not None else ""
        out.append(row)
    return out


def write_reference(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        f.write(HEADER_COMMENTS)
        w = csv.DictWriter(f, fieldnames=FINGERPRINT_FIELDS, extrasaction="ignore")
        w.writeheader()
        for row in rows:
            w.writerow({k: row.get(k, "") for k in FINGERPRINT_FIELDS})


def compare_rows(reference: list[dict], actual: list[dict],
                 skip_text_hash: bool) -> dict:
    fields = [f for f in COMPARE_FIELDS if not (skip_text_hash and f == "sha256_text")]
    ref_by = {r["filename"]: r for r in reference}
    act_by = {r["filename"]: r for r in actual}
    missing_in_actual = sorted(set(ref_by) - set(act_by))
    extra_in_actual = sorted(set(act_by) - set(ref_by))
    mismatches = []
    matches = 0
    for name in sorted(set(ref_by) & set(act_by)):
        ref, act = ref_by[name], act_by[name]
        diffs = []
        for f in fields:
            if f == "filename":
                continue
            ev, gv = str(ref.get(f) or ""), str(act.get(f) or "")
            if ev != gv:
                diffs.append((f, ev, gv))
        if diffs:
            mismatches.append((name, diffs))
        else:
            matches += 1
    return {
        "reference_rows": len(reference),
        "actual_rows": len(actual),
        "matches": matches,
        "mismatches": mismatches,
        "missing_in_actual": missing_in_actual,
        "extra_in_actual": extra_in_actual,
        "skip_text_hash": skip_text_hash,
        "fields": fields,
    }


def format_summary(result: dict) -> str:
    n_mis = len(result["mismatches"])
    n_miss = len(result["missing_in_actual"])
    n_extra = len(result["extra_in_actual"])
    lines = [
        "Boosted deck manifest check",
        "reference rows: " + str(result["reference_rows"]),
        "manifest rows: " + str(result["actual_rows"]),
        "match: " + str(result["matches"]),
        "mismatch: " + str(n_mis),
        "missing from manifest: " + str(n_miss),
        "extra in manifest: " + str(n_extra),
    ]
    if result["skip_text_hash"]:
        lines.append("text hashes: skipped")
    if n_miss:
        lines.append("missing filenames:")
        for name in result["missing_in_actual"]:
            lines.append("  " + name)
    if n_extra:
        lines.append("extra filenames:")
        for name in result["extra_in_actual"]:
            lines.append("  " + name)
    if n_mis:
        lines.append("mismatches:")
        for name, diffs in result["mismatches"]:
            bits = [f + " expected=" + ev + " got=" + gv for f, ev, gv in diffs]
            lines.append("  " + name + ": " + "; ".join(bits))
    ok = n_mis == 0 and n_miss == 0 and n_extra == 0
    lines.append("result: " + ("OK" if ok else "FAIL"))
    return "\n".join(lines) + "\n"


def ok(result: dict) -> bool:
    return (not result["mismatches"]
            and not result["missing_in_actual"]
            and not result["extra_in_actual"])


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(
        description="Compare a Boosted deck manifest to the committed fingerprint.")
    ap.add_argument("--data-root", default=None, help="wctq_banks folder (default: $WCTQ_DATA_ROOT)")
    ap.add_argument("--manifest", default=None, help="boosted_decks_manifest.csv from script 18")
    ap.add_argument("--text-dir", default=None,
                    help="converted text folder; omit to skip text hashes if it is missing")
    ap.add_argument("--reference", default=str(DEFAULT_REFERENCE),
                    help="fingerprint CSV (default: docs/boosted_decks_fingerprint.csv)")
    ap.add_argument("--write-reference", nargs="?", const="__default__",
                    help="write a new fingerprint from the local conversion and exit")
    ap.add_argument("--skip-text-hash", action="store_true",
                    help="compare manifest metadata only, do not hash decks_text")
    args = ap.parse_args(argv)

    data = data_root(args.data_root)
    manifest = Path(args.manifest) if args.manifest else data / "inventory" / "boosted_decks_manifest.csv"
    if args.text_dir:
        text_dir = Path(args.text_dir)
    else:
        text_dir = data / "raw" / "restricted" / "boosted" / "decks_text"
    hash_text = (not args.skip_text_hash) and text_dir.is_dir()
    skip = args.skip_text_hash or not text_dir.is_dir()

    if args.write_reference is not None:
        dest = DEFAULT_REFERENCE if args.write_reference == "__default__" else Path(args.write_reference)
        if not manifest.is_file():
            print("manifest not found: " + str(manifest), file=sys.stderr)
            return 2
        rows = rows_from_manifest(manifest, data, text_dir if hash_text else None, hash_text)
        n_text = sum(1 for r in rows if r["sha256_text"])
        write_reference(dest, rows)
        print("wrote", len(rows), "rows to", dest,
              "(" + str(n_text) + " with text hashes)",
              flush=True)
        if hash_text and n_text != len(rows):
            print("warning:", len(rows) - n_text, "rows missing a text file", file=sys.stderr)
        return 0 if n_text == len(rows) or not hash_text else 1

    if not manifest.is_file():
        print("manifest not found: " + str(manifest), file=sys.stderr)
        return 2
    reference_path = Path(args.reference)
    if not reference_path.is_file():
        print("reference not found: " + str(reference_path), file=sys.stderr)
        return 2
    reference = [manifest_to_fingerprint(r) for r in read_csv_rows(reference_path)]
    actual = rows_from_manifest(manifest, data, text_dir if hash_text else None, hash_text)
    # If the reference has no text hashes, do not fail on empty vs computed.
    if skip or all(not r.get("sha256_text") for r in reference):
        skip = True
        actual = rows_from_manifest(manifest, data, None, False)
        # keep reference text hashes out of the comparison
    result = compare_rows(reference, actual, skip_text_hash=skip)
    sys.stdout.write(format_summary(result))
    return 0 if ok(result) else 1


if __name__ == "__main__":
    sys.exit(main())
