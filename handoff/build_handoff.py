#!/usr/bin/env python3
"""Build the WCTQ handoff dataset (labels, document lists).

Reads official answer keys and inventory files from the repo and writes
redacted copies plus coverage lists under handoff/. Never writes back to
labels/, including labels/*/gold.csv. Does not print field values from
label rows (they may contain licensed consensus figures or quotes).
"""
from __future__ import annotations

import csv
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = Path(__file__).resolve().parent

OFFICIAL = [
    # pair, original filename, labeler, reconciled?, rubric
    ("JPM_2024Q3", "gold.csv", "gold", True, "v2.1 (reconciled)"),
    ("USB_2024Q3", "an.csv", "an", False, "v2.x (no reconciled gold)"),
    ("USB_2024Q3", "aryan.csv", "aryan", False, "v2.x (no reconciled gold)"),
    ("C_2026Q3", "james.csv", "james", False, "v2.2"),
    ("WFC_2026Q3", "james.csv", "james", False, "v2.2"),
    ("PNC_2026Q3", "james.csv", "james", False, "v2.2"),
    ("FITB_2026Q3", "james.csv", "james", False, "v2.2"),
    ("MS_2026Q3", "aryan.csv", "aryan", False, "v2.2"),
    ("STT_2026Q3", "aryan.csv", "aryan", False, "v2.2"),
    ("NTRS_2026Q3", "aryan.csv", "aryan", False, "v2.2"),
    ("SCHW_2026Q3", "aryan.csv", "aryan", False, "v2.2"),
    ("RF_2026Q3", "an.csv", "an", False, "v2.2"),
    ("CFG_2026Q3", "an.csv", "an", False, "v2.2"),
]

CHANGE_COLUMNS = [
    "change_id", "ticker", "quarter", "source", "category", "metric_or_topic",
    "kpi", "basis", "direction", "size", "size_value", "size_unit",
    "current_value", "prior_value", "value_unit", "citations", "confidence",
    "material", "abstained", "abstain_reason", "comparability_flag", "notes",
    "priority", "driver", "redacted_fields",
]

TICKERS = [
    "JPM", "BAC", "GS", "BNY", "USB", "TFC", "MTB", "HBAN", "KEY", "COF",
    "C", "WFC", "MS", "STT", "NTRS", "PNC", "FITB", "RF", "CFG", "SCHW",
]
QUARTERS = [
    f"{y}Q{q}" for y in range(2023, 2027) for q in (1, 2, 3, 4)
    if f"{y}Q{q}" <= "2026Q3"
]

QUOTE_SPAN = re.compile(r"[“”\"][^“”\"]{8,}[“”\"]")
# Numbers, including $1,234.5, 12.9%, (0.05), 3bn-style integers
NUM = re.compile(r"(?<![A-Za-z])\$?\(?[-+]?\d[\d,]*\.?\d*%?\)?(?:bn|mm|mn|bp)?")
CONSENSUS_KW = re.compile(
    r"\b(consensus|i/?b/?e/?s|ibes|street|bloomberg)\b", re.I
)
# leftover consensus-number pattern used by the verifier
CONSENSUS_NUM_NEAR = re.compile(
    r"(consensus|i/?b/?e/?s|ibes|street|bloomberg)[^.]{0,80}"
    r"(\$?\d[\d,]*\.?\d*|\d[\d,]*\.?\d*%?)",
    re.I,
)

ANY_NUM = re.compile(r"\d[\d,]*\.?\d*%?")

REDACT_QUOTE = "[redacted verbatim source quote]"
REDACT_NUM = "<REDACTED>"

FREE_TEXT_FIELDS = (
    "notes",
    "metric_or_topic",
    "comparability_flag",
    "abstain_reason",
    "size",
)

# Tokens that must not be treated as a reconstructable gap (dates, forms, quarters).
_PROTECT = [
    re.compile(r"\b\d{4}-\d{2}-\d{2}\b"),
    re.compile(r"\b\d{4}Q[1-4]\b"),
    re.compile(r"\b10-[QK](?:/A)?\b", re.I),
    re.compile(r"\bEX-99(?:\.\d+[A-Z]?)?\b", re.I),
    re.compile(r"\b\d{10}-\d{2}-\d{6}\b"),
    re.compile(re.escape(REDACT_NUM)),
    re.compile(re.escape(REDACT_QUOTE)),
]

# Percentage, dollar, or numeric gap / difference / beat / miss, plus NUMEST counts.
# Applied after protected tokens are pulled out.
_GAP_RES = [
    re.compile(r"\(\s*[-+]?\s*\$?\s*\d[\d,]*\.?\d*\s*%\s*\)"),
    re.compile(r"[-+]?\s*\d[\d,]*\.?\d*\s*%"),
    re.compile(r"[-+]?\s*\d[\d,]*\.?\d*\s*(?:bp|bps|basis points?)\b", re.I),
    re.compile(r"[-+]\s*\$\s*\d[\d,]*\.?\d*"),
    re.compile(r"\$\s*[-+]\s*\d[\d,]*\.?\d*"),
    re.compile(
        r"\b(?:beat|miss(?:ed)?)\s+by\s+\$?\s*[-+]?\d[\d,]*\.?\d*%?",
        re.I,
    ),
    re.compile(
        r"\b(?:above|below|ahead of|short of)\s+(?:consensus\s+)?(?:by\s+)?"
        r"\$?\s*[-+]?\d[\d,]*\.?\d*%?",
        re.I,
    ),
    re.compile(r"\bis\s+[-+]\s*\$?\s*\d[\d,]*\.?\d*%?", re.I),
    # Signed numbers such as +0.049 or -1.7, not a leading hyphen in 10-Q (protected)
    re.compile(r"(?<![A-Za-z0-9])[-+]\s*\d[\d,]*\.?\d*"),
]

_NUMEST_RES = [
    # EPS_NUMEST 12  or  NUMEST=12 (underscore is a word char, so no leading \b)
    re.compile(r"(?:EPS_)?NUMEST\b\s*[=:]?\s*\d+", re.I),
    re.compile(r"\bn_est\b\s*[=:]?\s*\d+", re.I),
    re.compile(r"\bestimate counts?\b\s*[=:]?\s*\d+", re.I),
    re.compile(r"\bnumber of estimates\b\s*[=:]?\s*\d+", re.I),
    re.compile(r"#\s*estimates?\b\s*[=:]?\s*\d+", re.I),
    # "12 estimates (EPS_NUMEST)" — count comes first
    re.compile(r"\d[\d,]*\s+estimates\b(?:\s*\(\s*(?:EPS_)?NUMEST\s*\))?", re.I),
]


def is_true(val: str) -> bool:
    return (val or "").strip().lower() in {"true", "1", "yes"}


def split_sentences(text: str) -> list[str]:
    return re.split(r"(?<=[.!?])\s+", text) if text else []


def row_mentions_licensed_source(row: dict) -> bool:
    for col in FREE_TEXT_FIELDS:
        if CONSENSUS_KW.search(row.get(col) or ""):
            return True
    return False


def _marker(i: int) -> str:
    # Letter-only index so a later number wipe cannot break the placeholder.
    s = ""
    n = i + 1
    while n:
        n, r = divmod(n - 1, 26)
        s = chr(65 + r) + s
    return f"\x00P{s}\x00"


def _marker_index(s: str) -> int:
    n = 0
    for ch in s:
        n = n * 26 + (ord(ch) - 64)
    return n - 1


def _protect(text: str) -> tuple[str, list[str]]:
    held: list[str] = []

    def _hold(m: re.Match) -> str:
        held.append(m.group(0))
        return _marker(len(held) - 1)

    out = text
    for pat in _PROTECT:
        out = pat.sub(_hold, out)
    return out, held


def _unprotect(text: str, held: list[str]) -> str:
    return re.sub(r"\x00P([A-Z]+)\x00", lambda m: held[_marker_index(m.group(1))], text)


def redact_quotes(text: str) -> tuple[str, bool]:
    if not text or not QUOTE_SPAN.search(text):
        return text, False
    return QUOTE_SPAN.sub(REDACT_QUOTE, text), True


def redact_consensus_numbers(text: str) -> tuple[str, bool]:
    """If licensed-source keywords appear, drop every number in the field.

    Review logs often mention consensus or Bloomberg in the same long note as
    dates and row counts. Redacting only a short window left later figures
    too close to the keyword, so the whole field's numbers are cleared.
    """
    if not text or not CONSENSUS_KW.search(text):
        return text, False
    protected, held = _protect(text)
    if not ANY_NUM.search(protected):
        return text, False
    return _unprotect(ANY_NUM.sub(REDACT_NUM, protected), held), True


def redact_numest(text: str) -> tuple[str, bool]:
    if not text:
        return text, False
    changed = False
    out = text
    for pat in _NUMEST_RES:
        out, n = pat.subn(REDACT_NUM, out)
        if n:
            changed = True
    return out, changed


def redact_gaps(text: str) -> tuple[str, bool]:
    """Redact reconstructable gaps (%, $, bps, signed diffs, beat/miss by)."""
    if not text:
        return text, False
    protected, held = _protect(text)
    changed = False
    out = protected
    for pat in _GAP_RES:
        out, n = pat.subn(REDACT_NUM, out)
        if n:
            changed = True
    return _unprotect(out, held), changed


# Patterns the verifier uses to confirm a consensus figure cannot be rebuilt
# from current_value plus a stated gap. Applied to unprotected leftover text
# after placeholders and protected tokens are removed from consideration.
# Unsigned dollar amounts in notes are often the reported (public) figure or a
# materiality-rule threshold. Only signed amounts, percentages, bps, and
# beat/miss/above-by constructions can be combined with current_value to
# recover a consensus level.
_VERIFY_GAP = re.compile(
    r"(?:"
    r"\d[\d,]*\.?\d*\s*%"
    r"|[-+]\s*\$\s*\d"
    r"|\$\s*[-+]\s*\d"
    r"|(?<![A-Za-z0-9])[-+]\s*\d[\d,]*\.?\d*"
    r"|\d[\d,]*\.?\d*\s*(?:bp|bps|basis points?)\b"
    r"|\b(?:beat|miss(?:ed)?)\s+by\s+\$?\s*[-+]?\d"
    r"|\b(?:above|below|ahead of|short of)\s+(?:consensus\s+)(?:by\s+)?\$?\s*[-+]?\d"
    r"|\b(?:above|below|ahead of|short of)\s+by\s+\$?\s*[-+]?\d"
    r"|\bis\s+[-+]\s*\$?\s*\d"
    r")",
    re.I,
)
_VERIFY_NUMEST = re.compile(
    r"(?:(?:EPS_)?NUMEST\b\s*[=:]?\s*\d+"
    r"|\bn_est\b\s*[=:]?\s*\d+"
    r"|\bestimate counts?\b\s*[=:]?\s*\d+"
    r"|\bnumber of estimates\b\s*[=:]?\s*\d+"
    r"|#\s*estimates?\b\s*[=:]?\s*\d+"
    r"|\d[\d,]*\s+estimates\b(?:\s*\(\s*(?:EPS_)?NUMEST\s*\))?)",
    re.I,
)


def leftover_reconstructable(text: str) -> bool:
    if not text:
        return False
    protected, _held = _protect(text)
    return bool(_VERIFY_GAP.search(protected))


def leftover_numest(text: str) -> bool:
    return bool(text and _VERIFY_NUMEST.search(text))


def redact_row(row: dict) -> tuple[dict, list[str], list[str]]:
    """Return (new_row, redacted_field_labels, log_reasons). No original values."""
    new = {c: row.get(c, "") if c != "redacted_fields" else "" for c in CHANGE_COLUMNS}
    for c in CHANGE_COLUMNS:
        if c != "redacted_fields":
            new[c] = row.get(c, "") or ""
    labels: list[str] = []
    reasons: list[str] = []
    basis = (new.get("basis") or "").strip().lower()
    sweep_row = basis == "consensus" or row_mentions_licensed_source(new)

    if basis == "consensus" and (new.get("prior_value") or "").strip():
        new["prior_value"] = ""
        labels.append("prior_value")
        reasons.append("prior_value:consensus_estimate")

    # size / size_value on non-consensus rows are usually qoq, yoy or guidance
    # moves (public). Only clear them when the row itself is versus consensus.
    if basis == "consensus" and (new.get("size_value") or "").strip():
        new["size_value"] = ""
        labels.append("size_value")
        reasons.append("size_value:consensus_gap")

    for col in FREE_TEXT_FIELDS:
        val = new.get(col) or ""
        if not val:
            continue
        tags: list[str] = []
        val, q = redact_quotes(val)
        if q:
            tags.append("verbatim_quote")
            reasons.append(f"{col}:verbatim_quote")
        val, nest = redact_numest(val)
        if nest:
            tags.append("numest")
            reasons.append(f"{col}:numest")
        val, n = redact_consensus_numbers(val)
        if n:
            tags.append("consensus_figures")
            reasons.append(f"{col}:consensus_figures")
        apply_gaps = sweep_row if col != "size" else basis == "consensus"
        if apply_gaps:
            val, g = redact_gaps(val)
            if g:
                tags.append("consensus_gap")
                reasons.append(f"{col}:consensus_gap")
        if tags:
            new[col] = val
            labels.append(f"{col} ({', '.join(tags)})")

    new["redacted_fields"] = "; ".join(labels)
    return new, labels, reasons


def write_csv(path: Path, rows: list[dict], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in fieldnames})


def build_labels() -> tuple[list[dict], list[dict], list[dict]]:
    index_rows = []
    all_rows = []
    log_rows = []
    for pair, fn, labeler, reconciled, rubric in OFFICIAL:
        src = ROOT / "labels" / pair / fn
        if not src.exists():
            raise SystemExit(f"missing official label file: {src}")
        with src.open(newline="", encoding="utf-8") as f:
            raw = list(csv.DictReader(f))
        out_name = f"{pair}_{fn}" if fn != "gold.csv" else f"{pair}_gold.csv"
        # USB/held-out already named an.csv etc. -> PAIR_an.csv
        out_name = f"{pair}_{Path(fn).stem}.csv"
        redacted = []
        n_material = n_high = 0
        for row in raw:
            new, _labels, reasons = redact_row(row)
            redacted.append(new)
            if is_true(new.get("material", "")):
                n_material += 1
            if (new.get("priority") or "").strip().lower() == "high":
                n_high += 1
            for reason in reasons:
                field, why = reason.split(":", 1)
                log_rows.append({
                    "pair": pair,
                    "source_file": f"labels/{pair}/{fn}",
                    "handoff_file": f"handoff/labels/{out_name}",
                    "change_id": new.get("change_id", ""),
                    "field": field,
                    "reason": why,
                })
        dest = OUT / "labels" / out_name
        write_csv(dest, redacted, CHANGE_COLUMNS)
        for r in redacted:
            rec = dict(r)
            rec["label_file"] = out_name
            rec["pair"] = pair
            all_rows.append(rec)
        ticker, quarter = pair.split("_", 1)
        index_rows.append({
            "pair": pair,
            "ticker": ticker,
            "quarter": quarter,
            "labeler": labeler,
            "reconciled_gold": "true" if reconciled else "false",
            "rubric": rubric,
            "original_path": f"labels/{pair}/{fn}",
            "handoff_path": f"handoff/labels/{out_name}",
            "n_rows": str(len(redacted)),
            "n_material": str(n_material),
            "n_high_priority": str(n_high),
        })
    return index_rows, all_rows, log_rows


def report_date_to_quarter(rd: str) -> str | None:
    if not rd or len(rd) < 7:
        return None
    try:
        y, m, _d = rd.split("-")
        q = (int(m) - 1) // 3 + 1
        return f"{int(y)}Q{q}"
    except ValueError:
        return None


def in_window(ticker: str, quarter: str) -> bool:
    return ticker in TICKERS and quarter in QUARTERS


def build_documents() -> tuple[list[dict], list[dict]]:
    banks_inv = ROOT / "BoostedAI_bloomberg" / "wctq_banks"
    exhibit_path = banks_inv / "reference" / "exhibit_map.csv"
    manifest_path = banks_inv / "inventory" / "doc_manifest.csv"
    decks_cov_path = ROOT / "docs" / "boosted_decks_coverage.csv"
    boosted_decks_log = banks_inv / "inventory" / "boosted_decks_log.csv"
    coverage_long = banks_inv / "inventory" / "coverage_long.csv"
    transcripts_root = banks_inv / "raw" / "restricted" / "transcripts"

    with exhibit_path.open(newline="", encoding="utf-8") as f:
        exhibits = list(csv.DictReader(f))
    with manifest_path.open(newline="", encoding="utf-8") as f:
        manifest = list(csv.DictReader(f))
    with decks_cov_path.open(newline="", encoding="utf-8") as f:
        decks_cov = { (r["ticker"], r["quarter"]): r for r in csv.DictReader(f) }
    with boosted_decks_log.open(newline="", encoding="utf-8") as f:
        deck_log = list(csv.DictReader(f))
    with coverage_long.open(newline="", encoding="utf-8") as f:
        cov_long = list(csv.DictReader(f))

    files: list[dict] = []

    # EDGAR release / supplement / deck from exhibit_map (no snippet column)
    for r in exhibits:
        ticker, quarter, role = r.get("ticker", ""), r.get("quarter", ""), r.get("role", "")
        if not in_window(ticker, quarter):
            continue
        if role not in {"release", "supplement", "deck"}:
            continue
        files.append({
            "ticker": ticker,
            "quarter": quarter,
            "doc_kind": role,
            "source": "edgar",
            "doc_id": r.get("doc_id", ""),
            "filename": r.get("filename", ""),
        })

    # 10-Q / 10-K from doc_manifest (filename only, no machine path)
    for r in manifest:
        form = r.get("form", "")
        if form not in {"10-Q", "10-Q/A", "10-K", "10-K/A"}:
            continue
        ticker = r.get("ticker", "")
        quarter = report_date_to_quarter(r.get("report_date", ""))
        if not in_window(ticker, quarter):
            continue
        path = r.get("path") or ""
        filename = Path(path).name if path else ""
        kind = form.lower().replace("/", "-")
        files.append({
            "ticker": ticker,
            "quarter": quarter,
            "doc_kind": kind,
            "source": "edgar",
            "doc_id": r.get("doc_id", ""),
            "filename": filename,
        })

    # Boosted presentations (and reports, flagged separately)
    for r in deck_log:
        ticker, quarter = r.get("ticker", ""), r.get("quarter", "")
        if not in_window(ticker, quarter):
            continue
        kind = (r.get("kind") or "").strip().lower()
        if kind == "deck":
            doc_kind = "deck"
        elif kind == "report":
            doc_kind = "boosted_report"
        else:
            continue
        filename = Path(r.get("file") or "").name
        files.append({
            "ticker": ticker,
            "quarter": quarter,
            "doc_kind": doc_kind,
            "source": "boosted",
            "doc_id": r.get("doc_id", "") or Path(filename).stem,
            "filename": filename,
        })

    # Transcripts: filenames only; do not read file contents or index.csv
    transcript_keys = set()
    for source in ("hf_kurry", "boosted"):
        base = transcripts_root / source
        if not base.exists():
            continue
        for p in sorted(base.glob("*/*.txt")):
            ticker = p.parent.name
            parts = p.stem.split("_")
            quarter = parts[1] if len(parts) >= 2 and re.fullmatch(r"\d{4}Q[1-4]", parts[1] or "") else ""
            if not in_window(ticker, quarter):
                continue
            stem = p.stem
            suffix = f"_{source}"
            doc_id = stem if stem.endswith(suffix) else stem + suffix
            files.append({
                "ticker": ticker,
                "quarter": quarter,
                "doc_kind": "transcript",
                "source": source,
                "doc_id": doc_id,
                "filename": p.name,
            })
            transcript_keys.add((ticker, quarter, source, p.name))

    # Inventory log may list an imported file that is not present on this machine
    # (raw/restricted is gitignored). Record the filename only.
    tlog_path = banks_inv / "inventory" / "boosted_transcripts_log.csv"
    with tlog_path.open(newline="", encoding="utf-8") as f:
        tlog = list(csv.DictReader(f))
    for r in tlog:
        if (r.get("action") or "").strip().lower() != "imported":
            continue
        ticker, quarter = r.get("ticker", ""), r.get("quarter", "")
        if not in_window(ticker, quarter):
            continue
        out = r.get("output") or r.get("file") or ""
        filename = Path(out).name
        if not filename:
            continue
        source = "boosted"
        if "hf_kurry" in out.replace("\\", "/"):
            source = "hf_kurry"
        if (ticker, quarter, source, filename) in transcript_keys:
            continue
        stem = Path(filename).stem
        suffix = f"_{source}"
        doc_id = stem if stem.endswith(suffix) else stem + suffix
        files.append({
            "ticker": ticker,
            "quarter": quarter,
            "doc_kind": "transcript",
            "source": source,
            "doc_id": doc_id,
            "filename": filename,
        })
        transcript_keys.add((ticker, quarter, source, filename))

    # XBRL availability (no facts): one pointer per covered bank-quarter
    xbrl_pairs = {
        (r["ticker"], r["quarter"])
        for r in cov_long
        if r.get("doc_type") == "xbrl" and in_window(r.get("ticker", ""), r.get("quarter", ""))
    }
    for ticker, quarter in sorted(xbrl_pairs):
        files.append({
            "ticker": ticker,
            "quarter": quarter,
            "doc_kind": "xbrl",
            "source": "sec_company_facts",
            "doc_id": "xbrl_facts_first_reported",
            "filename": "xbrl_facts_first_reported.parquet",
        })

    # Dedup exact rows
    seen = set()
    uniq = []
    for r in files:
        key = (r["ticker"], r["quarter"], r["doc_kind"], r["source"], r["doc_id"], r["filename"])
        if key in seen:
            continue
        seen.add(key)
        uniq.append(r)
    files = uniq

    by = defaultdict(list)
    for r in files:
        by[(r["ticker"], r["quarter"])].append(r)

    labeled_pairs = {pair for pair, *_ in OFFICIAL}

    list_rows = []
    for ticker in TICKERS:
        for quarter in QUARTERS:
            recs = by[(ticker, quarter)]
            cov = decks_cov.get((ticker, quarter), {})
            kinds_sources = {(r["doc_kind"], r["source"]) for r in recs}
            has_release = any(r["doc_kind"] == "release" for r in recs)
            has_supplement = any(r["doc_kind"] == "supplement" for r in recs)
            has_10q = any(r["doc_kind"] in {"10-q", "10-q-a"} for r in recs)
            has_10k = any(r["doc_kind"] in {"10-k", "10-k-a"} for r in recs)
            sec_forms = sorted({
                r["doc_kind"].upper().replace("10-Q-A", "10-Q/A").replace("10-K-A", "10-K/A")
                for r in recs if r["doc_kind"] in {"10-q", "10-q-a", "10-k", "10-k-a"}
            })
            edgar_deck = any(r["doc_kind"] == "deck" and r["source"] == "edgar" for r in recs)
            boosted_deck = any(r["doc_kind"] == "deck" and r["source"] == "boosted" for r in recs)
            boosted_report = any(r["doc_kind"] == "boosted_report" for r in recs)
            pipeline_src = (cov.get("pipeline_deck_source") or "").strip()
            missing_deck = (cov.get("missing_deck") or "").strip().lower() == "true"
            has_pipeline_deck = pipeline_src in {"edgar", "boosted"} and not missing_deck
            tr_sources = sorted({r["source"] for r in recs if r["doc_kind"] == "transcript"})
            has_transcript = bool(tr_sources)
            has_xbrl = any(r["doc_kind"] == "xbrl" for r in recs)
            pair = f"{ticker}_{quarter}"
            notes = []
            if missing_deck:
                notes.append("no pipeline earnings deck (no same-day EDGAR deck and no Boosted presentation)")
                if boosted_report:
                    notes.append("a Boosted report file exists but is not used as the quarterly earnings deck")
            if quarter == "2026Q3" and not has_xbrl:
                notes.append("no XBRL extract for 2026Q3 (frozen company-facts file predates these 10-Qs)")
            if not has_supplement:
                notes.append("no EDGAR supplement (EX-99.2 / role=supplement)")
            list_rows.append({
                "ticker": ticker,
                "quarter": quarter,
                "bank_set": cov.get("set", ""),
                "labeled": "true" if pair in labeled_pairs else "false",
                "has_release": "true" if has_release else "false",
                "n_release_files": str(sum(1 for r in recs if r["doc_kind"] == "release")),
                "has_supplement": "true" if has_supplement else "false",
                "n_supplement_files": str(sum(1 for r in recs if r["doc_kind"] == "supplement")),
                "has_sec_report": "true" if (has_10q or has_10k) else "false",
                "sec_report_forms": ";".join(sec_forms),
                "n_sec_report_files": str(sum(1 for r in recs if r["doc_kind"] in {"10-q", "10-q-a", "10-k", "10-k-a"})),
                "has_pipeline_deck": "true" if has_pipeline_deck else "false",
                "pipeline_deck_source": pipeline_src,
                "has_edgar_deck": "true" if edgar_deck else "false",
                "has_boosted_deck": "true" if boosted_deck else "false",
                "has_boosted_report": "true" if boosted_report else "false",
                "n_deck_files": str(sum(1 for r in recs if r["doc_kind"] == "deck")),
                "has_transcript": "true" if has_transcript else "false",
                "transcript_sources": ";".join(tr_sources),
                "n_transcript_files": str(sum(1 for r in recs if r["doc_kind"] == "transcript")),
                "has_xbrl": "true" if has_xbrl else "false",
                "notes": "; ".join(notes),
            })
    return list_rows, files


def verify_labels(all_rows: list[dict]) -> list[str]:
    problems = []
    for r in all_rows:
        loc = f"{r.get('label_file')} {r.get('change_id')}"
        basis = (r.get("basis") or "").strip().lower()
        if basis == "consensus" and (r.get("prior_value") or "").strip():
            problems.append(f"{loc}: prior_value still present on a consensus-basis row")
        if basis == "consensus" and (r.get("size_value") or "").strip():
            problems.append(f"{loc}: size_value still present on a consensus-basis row")
        sweep_row = basis == "consensus" or row_mentions_licensed_source(r)
        for col in FREE_TEXT_FIELDS:
            val = r.get(col) or ""
            if QUOTE_SPAN.search(val):
                problems.append(f"{loc}: verbatim quote span still in {col}")
            protected_val, _held = _protect(val)
            if CONSENSUS_NUM_NEAR.search(protected_val):
                problems.append(f"{loc}: consensus-adjacent number still in {col}")
            if leftover_numest(val):
                problems.append(f"{loc}: NUMEST or estimate-count value still in {col}")
            check_gap = sweep_row if col != "size" else basis == "consensus"
            if check_gap and leftover_reconstructable(val):
                problems.append(
                    f"{loc}: reconstructable gap (%, $, bps, signed diff, beat/miss) still in {col}"
                )
    return problems


def main() -> int:
    index_rows, all_rows, log_rows = build_labels()
    problems = verify_labels(all_rows)
    if problems:
        print(f"VERIFICATION FAILED ({len(problems)} issues). No values printed.", file=sys.stderr)
        for p in problems:
            print(p, file=sys.stderr)
        return 1

    list_rows, file_rows = build_documents()

    write_csv(
        OUT / "labels_index.csv",
        index_rows,
        [
            "pair", "ticker", "quarter", "labeler", "reconciled_gold", "rubric",
            "original_path", "handoff_path", "n_rows", "n_material", "n_high_priority",
        ],
    )
    all_fields = ["pair", "label_file"] + CHANGE_COLUMNS
    write_csv(OUT / "labels_all.csv", all_rows, all_fields)
    write_csv(
        OUT / "redaction_log.csv",
        log_rows,
        ["pair", "source_file", "handoff_file", "change_id", "field", "reason"],
    )
    write_csv(
        OUT / "document_list.csv",
        list_rows,
        [
            "ticker", "quarter", "bank_set", "labeled",
            "has_release", "n_release_files",
            "has_supplement", "n_supplement_files",
            "has_sec_report", "sec_report_forms", "n_sec_report_files",
            "has_pipeline_deck", "pipeline_deck_source",
            "has_edgar_deck", "has_boosted_deck", "has_boosted_report", "n_deck_files",
            "has_transcript", "transcript_sources", "n_transcript_files",
            "has_xbrl", "notes",
        ],
    )
    write_csv(
        OUT / "document_files.csv",
        file_rows,
        ["ticker", "quarter", "doc_kind", "source", "doc_id", "filename"],
    )

    # Summary only — counts, no label values
    n_missing_deck = sum(1 for r in list_rows if r["has_pipeline_deck"] != "true")
    n_no_supp = sum(1 for r in list_rows if r["has_supplement"] != "true")
    n_no_xbrl = sum(1 for r in list_rows if r["has_xbrl"] != "true")
    n_no_tr = sum(1 for r in list_rows if r["has_transcript"] != "true")
    n_no_rel = sum(1 for r in list_rows if r["has_release"] != "true")
    n_no_sec = sum(1 for r in list_rows if r["has_sec_report"] != "true")
    print("handoff build ok")
    print(f"  official label files: {len(index_rows)}")
    print(f"  label rows (all files): {len(all_rows)}")
    print(f"  redaction log rows: {len(log_rows)}")
    print(f"  document_list bank-quarters: {len(list_rows)}")
    print(f"  document_files rows: {len(file_rows)}")
    print(f"  missing pipeline deck: {n_missing_deck}")
    print(f"  missing supplement: {n_no_supp}")
    print(f"  missing transcript: {n_no_tr}")
    print(f"  missing release: {n_no_rel}")
    print(f"  missing SEC report: {n_no_sec}")
    print(f"  missing xbrl flag: {n_no_xbrl}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
