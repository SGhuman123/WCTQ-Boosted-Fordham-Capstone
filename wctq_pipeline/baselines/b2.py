"""
Baseline B2, naive prompt (proposal v2 Section 8.3; Aryan):

    "the same LLM receives the current and prior documents with one prompt:
     'What changed materially this quarter? Cite sources.' No schema, no
     validation. It shows what the pipeline adds over a plain prompt."

Step 1 (B2 proper): one call to settings.MODEL_EXTRACT (the model the system
uses) with the current, prior and year-ago quarter's release, financial supplement, deck
and call transcript as plain text, followed by prompts/b2_naive_v1.md. Free-text
answer, no schema, no validation. The 10-Q is left out, as in the system's
extraction stage (about 900k characters per quarter for JPM).

Step 2 (conversion for scoring only): the free-text answer is transcribed into
change records (docs/shared_formats.md) by a separate structured call with
prompts/b2_convert_v1.md, which may only copy what the answer says. Code then
writes outputs/<PAIR>/b2_changes.csv with exactly the columns of
labels/change_record_template.csv. Claims the answer gives no source for cannot
be change records (the schema requires a citation); they go to
b2_uncited.csv and count against B2's citation completeness.

Responses are cached under cache/llm/ like the rest of the pipeline. Outputs
(outputs/ is not in git: they hold transcript-derived text):
  b2_input_manifest.json   documents, sizes, prompt hash (written before any call)
  b2_raw_response.md       B2's free-text answer
  b2_changes.csv           change records (template columns)
  b2_uncited.csv           claims without a source

    python -m wctq_pipeline.baselines.b2 --ticker JPM --quarter 2024Q3 --dry-run
    python -m wctq_pipeline.baselines.b2 --ticker JPM --quarter 2024Q3
    python -m wctq_pipeline.baselines.b2 --ticker JPM --quarter 2024Q3 --convert-only   # reuse b2_raw_response.md
"""
import argparse
import csv
import hashlib
import json
import os
import sys
from datetime import datetime, timezone
from typing import Literal, Optional

from pydantic import BaseModel, Field

from wctq_pipeline import settings
from wctq_pipeline.pipeline.periods import prev_quarter, quarter_end, year_ago
from wctq_pipeline.retrieval.search import load_chunks
from wctq_pipeline.schemas.change_record import (CSV_COLUMNS, ChangeRecord, Citation, Confidence,
                                                 write_changes)
from wctq_pipeline.schemas.extraction import KPI_KEYS

B2_DOC_TYPES = ["release", "supplement", "deck", "transcript"]
PROMPT_FILE = "b2_naive_v1.md"
CONVERT_PROMPT_FILE = "b2_convert_v1.md"
B2_MAX_TOKENS = 16000
# Conversion output is JSON, ~270 tokens per item; 16k cut off on the year-ago run.
# ~21k is the most a non-streaming call allows (SDK timeout guard).
B2_CONVERT_MAX_TOKENS = 21000
CHARS_PER_TOKEN = 2.2          # rough, for the size estimate only (Oct 24 run: 415,779 chars = 187,426 tokens)
RUN_METHOD = "Anthropic API (Messages API, scripted via wctq_pipeline/baselines/b2.py)"
# USD per million tokens, for the cost estimate in the manifest only. claude-sonnet-5-5 list price,
# as in docs/pilot_runs.md (the 24 Oct manifests used $3 / $15, the previous Sonnet's rate).
PRICE_PER_MTOK = {"input": 2.0, "output": 10.0}
CONTEXT_LIMIT_TOKENS = int(os.environ.get("WCTQ_B2_CONTEXT_LIMIT", "1000000"))

DirectionWord = Literal["up", "down", "flat", "beat", "miss", "in_line", "raised", "lowered", "initiated",
                        "withdrawn", "narrowed", "widened", "reaffirmed", "added", "dropped", "redefined",
                        "emerged", "disappeared", "shift", "na"]


class B2Citation(BaseModel):
    doc_id: str
    location: str = ""


class B2Item(BaseModel):
    category: int = Field(ge=1, le=11)
    metric_or_topic: str
    kpi: str = ""
    basis: Literal["qoq", "yoy", "guidance", "consensus", "none"]
    direction: DirectionWord
    size: str = ""
    size_value: Optional[float] = None
    size_unit: str = ""
    current_value: Optional[float] = None
    prior_value: Optional[float] = None
    value_unit: str = ""
    citations: list[B2Citation] = Field(default_factory=list)
    comparability_flag: str = ""
    b2_excerpt: str = ""


class B2Conversion(BaseModel):
    items: list[B2Item] = Field(default_factory=list)


# ---------------------------------------------------------------- inputs
def render_document(chunks, doc: dict, doc_type: str, quarter: str) -> str:
    """A document as plain text in reading order, with page markers (or
    speaker sections for the transcript) so the model can cite a location."""
    out = ['<document doc_id="' + doc["doc_id"] + '" type="' + doc_type + '" quarter="' + quarter + '">']
    last_page = None
    for c in chunks:
        if c.page and c.page != last_page:
            out.append("[page " + c.page + "]")
            last_page = c.page
        out.append(c.text)
    out.append("</document>")
    return "\n".join(out)


def input_periods(quarter: str) -> list[tuple[str, str]]:
    """Periods B2 sees, as in run_pair (current, prior quarter, year-ago)."""
    return [(year_ago(quarter), "year-ago quarter"), (prev_quarter(quarter), "prior quarter"),
            (quarter, "current quarter")]


def build_input(ticker: str, quarter: str, allow_test_banks: bool = False) -> tuple[str, dict]:
    q_prev = prev_quarter(quarter)
    q_yago = year_ago(quarter)
    parts = []
    manifest = {"ticker": ticker, "quarter": quarter, "prior_quarter": q_prev, "year_ago_quarter": q_yago,
                "documents": []}
    for q, label in input_periods(quarter):
        chunks, docs = load_chunks(ticker, q, B2_DOC_TYPES, allow_test_banks)
        for doc_type in B2_DOC_TYPES:
            if doc_type not in docs:
                manifest["documents"].append({"quarter": q, "role": label, "doc_type": doc_type, "missing": True})
                continue
            cs = [c for c in chunks if c.doc_type == doc_type]
            text = render_document(cs, docs[doc_type], doc_type, q)
            parts.append(text)
            manifest["documents"].append({"quarter": q, "role": label, "doc_type": doc_type,
                                          "doc_id": docs[doc_type]["doc_id"], "chars": len(text)})
    header = ("Bank: " + ticker + ". Current quarter: " + quarter + " (period end " + quarter_end(quarter)
              + "). Prior quarter: " + q_prev + ". Year-ago quarter: " + q_yago
              + ". Each document's quarter attribute gives its period.\n\n")
    question = settings.PROMPTS.joinpath(PROMPT_FILE).read_text(encoding="utf-8").strip()
    user_text = header + "\n\n".join(parts) + "\n\n" + question
    manifest["missing_documents"] = [d["quarter"] + " " + d["doc_type"] for d in manifest["documents"]
                                     if d.get("missing")]
    manifest.update({"run_method": RUN_METHOD, "model": settings.MODEL_EXTRACT, "prompt_file": PROMPT_FILE,
                     "prompt_sha256": hashlib.sha256(question.encode()).hexdigest(),
                     "input_sha256": hashlib.sha256(user_text.encode()).hexdigest(),
                     "input_chars": len(user_text),
                     "input_tokens_estimate": int(len(user_text) / CHARS_PER_TOKEN)})
    return user_text, manifest


# ---------------------------------------------------------------- LLM calls
def missing_credentials() -> list[str]:
    """What is missing for the Claude API call (names only, never values)."""
    if os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_AUTH_TOKEN"):
        return []
    return ["ANTHROPIC_API_KEY"]


def call_naive(user_text: str) -> str:
    """B2 proper: one plain call, free-text answer, cached by input hash."""
    from wctq_pipeline.pipeline import llm
    model = settings.MODEL_EXTRACT
    key = hashlib.sha256(("b2-naive\n" + model + "\n" + user_text).encode()).hexdigest()
    cache_dir = settings.CACHE / "llm"
    cache_dir.mkdir(parents=True, exist_ok=True)
    cache_file = cache_dir / (key + ".json")
    if cache_file.exists():
        saved = json.loads(cache_file.read_text(encoding="utf-8"))
        llm._log_usage("b2 naive", model, saved.get("usage", {}), True)
        return saved["text"], dict(saved.get("usage", {}), from_cache=True, served_by=saved.get("served_by"))
    client = llm._get_client()
    n_in = client.messages.count_tokens(model=model, messages=[{"role": "user", "content": user_text}]).input_tokens
    if n_in + B2_MAX_TOKENS > CONTEXT_LIMIT_TOKENS:
        raise RuntimeError("B2 input is " + str(n_in) + " tokens; with max_tokens it exceeds the context limit "
                           + str(CONTEXT_LIMIT_TOKENS) + ". Not truncating; nothing was sent.")
    # Streaming: a long answer from a ~110k-token input would trip the SDK's
    # non-streaming timeout guard.
    with client.messages.stream(model=model, max_tokens=B2_MAX_TOKENS,
                                messages=[{"role": "user", "content": user_text}]) as stream:
        msg = stream.get_final_message()
    text = "".join(getattr(b, "text", "") for b in msg.content)
    usage = {"input_tokens": msg.usage.input_tokens, "output_tokens": msg.usage.output_tokens}
    cache_file.write_text(json.dumps({"task": "b2 naive", "model": model, "served_by": msg.model,
                                      "stop_reason": msg.stop_reason, "usage": usage, "text": text},
                                     indent=1), encoding="utf-8")
    llm._log_usage("b2 naive", model, usage, False)
    if msg.stop_reason == "max_tokens":
        print("warning: B2 answer hit max_tokens; it is used as is (B2 has no retries)", file=sys.stderr)
    return text, dict(usage, from_cache=False, served_by=msg.model, stop_reason=msg.stop_reason)


def last_usage(task: str) -> dict:
    """Usage of the latest usage-log row for task (llm.parse logs it there)."""
    path = settings.CACHE / "usage_log.csv"
    if not path.exists():
        return {}
    with open(path, newline="", encoding="utf-8") as f:
        rows = [r for r in csv.DictReader(f) if r["task"] == task]
    if not rows:
        return {}
    r = rows[-1]
    return {"input_tokens": int(r["input_tokens"] or 0), "output_tokens": int(r["output_tokens"] or 0),
            "from_cache": r["from_cache"] == "True"}


def est_cost(usage: dict) -> float:
    return round(sum(u.get("input_tokens", 0) * PRICE_PER_MTOK["input"]
                     + u.get("output_tokens", 0) * PRICE_PER_MTOK["output"] for u in usage.values()) / 1e6, 4)


def git_commit() -> str:
    import subprocess
    try:
        h = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True,
                           cwd=os.path.dirname(__file__), check=True).stdout.strip()
        dirty = subprocess.run(["git", "status", "--porcelain", "--", "."], capture_output=True, text=True,
                               cwd=os.path.dirname(os.path.dirname(__file__))).stdout.strip()
        return h + ("-dirty" if dirty else "")
    except Exception:
        return "unknown"


def convert(ticker: str, quarter: str, b2_text: str, doc_ids: list[str]) -> B2Conversion:
    from wctq_pipeline.pipeline import llm
    user_text = ("Bank: " + ticker + "\nQuarter: " + quarter + "\nkpi list: " + ", ".join(KPI_KEYS)
                 + "\ndoc_ids given to the model:\n" + "\n".join(doc_ids)
                 + "\n\n<answer>\n" + b2_text + "\n</answer>")
    result = llm.parse("b2 convert " + ticker + " " + quarter, settings.MODEL_EXTRACT, CONVERT_PROMPT_FILE,
                       user_text, B2Conversion, max_tokens=B2_CONVERT_MAX_TOKENS)
    if result is None:
        raise RuntimeError("conversion call was refused")
    return result


# ---------------------------------------------------------------- records
def to_records(ticker: str, quarter: str, conv: B2Conversion, doc_ids: list[str]):
    """Change records for cited items; uncited items returned separately."""
    records, uncited = [], []
    n = 0
    for item in conv.items:
        kpi = item.kpi.strip()
        if kpi != "" and kpi not in KPI_KEYS:
            kpi = "other"
        cites = [Citation(doc_id=c.doc_id.strip(), location=c.location.strip())
                 for c in item.citations if c.doc_id.strip() != ""]
        notes = ["confidence not stated by B2"]
        unknown = sorted({c.doc_id for c in cites if c.doc_id not in doc_ids})
        if unknown:
            notes.append("doc_id not in the input: " + ", ".join(unknown))
        if not cites:
            uncited.append(item)
            continue
        n += 1
        records.append(ChangeRecord(
            change_id=ticker + "_" + quarter + "_b2_" + str(n).zfill(3), ticker=ticker, quarter=quarter,
            source="b2", category=item.category, metric_or_topic=item.metric_or_topic, kpi=kpi,
            basis=item.basis, direction=item.direction, size=item.size, size_value=item.size_value,
            size_unit=item.size_unit, current_value=item.current_value, prior_value=item.prior_value,
            value_unit=item.value_unit, citations=cites, confidence=Confidence.MEDIUM, material=True,
            comparability_flag=item.comparability_flag, notes="; ".join(notes)))
    return records, uncited


def template_columns() -> list[str]:
    with open(settings.LABELS / "change_record_template.csv", newline="", encoding="utf-8") as f:
        return next(csv.reader(f))


def write_outputs(out_dir, records, uncited) -> None:
    path = out_dir / "b2_changes.csv"
    write_changes(path, records)
    with open(path, newline="", encoding="utf-8") as f:
        header = next(csv.reader(f))
    if header != template_columns() or header != CSV_COLUMNS:
        raise RuntimeError("b2_changes.csv columns differ from labels/change_record_template.csv")
    with open(out_dir / "b2_uncited.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["metric_or_topic", "category", "basis", "direction", "size", "b2_excerpt"])
        for it in uncited:
            w.writerow([it.metric_or_topic, it.category, it.basis, it.direction, it.size, it.b2_excerpt])


# ---------------------------------------------------------------- main
def main(argv=None):
    from wctq_pipeline.run_pair import check_sealing
    ap = argparse.ArgumentParser(description="Baseline B2 (naive prompt), proposal v2 Section 8.3")
    ap.add_argument("--ticker", required=True)
    ap.add_argument("--quarter", required=True)
    ap.add_argument("--dry-run", action="store_true", help="build the input and manifest, call nothing")
    ap.add_argument("--convert-only", action="store_true",
                    help="skip the B2 call; convert an existing outputs/<pair>/b2_raw_response.md")
    ap.add_argument("--frozen-heldout-run", action="store_true")
    args = ap.parse_args(argv)
    ticker, quarter = args.ticker.upper(), args.quarter.upper()
    check_sealing(ticker, quarter, args.frozen_heldout_run)
    from wctq_pipeline.pipeline import bloomberg as bbg_loader
    bbg_loader.set_frozen_heldout_run(args.frozen_heldout_run)
    out_dir = settings.OUTPUTS / (ticker + "_" + quarter)
    out_dir.mkdir(parents=True, exist_ok=True)

    import time
    t0 = time.time()
    user_text, manifest = build_input(ticker, quarter, allow_test_banks=args.frozen_heldout_run)
    manifest["built_utc"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    manifest["run_datetime"] = datetime.now().astimezone().isoformat(timespec="seconds")
    manifest["git_commit"] = git_commit()
    manifest["frozen_heldout_run"] = args.frozen_heldout_run
    manifest_path = out_dir / "b2_input_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    doc_ids = [d["doc_id"] for d in manifest["documents"] if "doc_id" in d]
    print("[b2] input:", len(doc_ids), "documents,", manifest["input_chars"], "characters, about",
          manifest["input_tokens_estimate"], "tokens; model", manifest["model"])
    if args.dry_run:
        print("[b2] dry run: manifest written, no LLM call")
        return 0
    missing = missing_credentials()
    if missing:
        print("[b2] STOP before the LLM call: missing " + ", ".join(missing) + " in the environment. "
              "Input and manifest are built; nothing was sent.", file=sys.stderr)
        return 2

    raw_path = out_dir / "b2_raw_response.md"
    usage = {}
    if args.convert_only:
        if not raw_path.exists():
            print("[b2] --convert-only needs " + str(raw_path), file=sys.stderr)
            return 1
        b2_text = raw_path.read_text(encoding="utf-8")
    else:
        b2_text, u = call_naive(user_text)
        manifest["model_served"] = u.pop("served_by", None)
        usage["naive"] = u
        raw_path.write_text(b2_text, encoding="utf-8")
    task = "b2 convert " + ticker + " " + quarter
    conv = convert(ticker, quarter, b2_text, doc_ids)
    usage["convert"] = last_usage(task)
    records, uncited = to_records(ticker, quarter, conv, doc_ids)
    write_outputs(out_dir, records, uncited)
    manifest.update({"usage": usage, "pricing_usd_per_mtok": PRICE_PER_MTOK, "est_cost_usd": est_cost(usage),
                     "runtime_seconds": round(time.time() - t0, 1), "n_changes": len(records),
                     "n_uncited": len(uncited)})
    manifest_path.write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    print("[b2] wrote b2_changes.csv:", len(records), "rows;", len(uncited), "uncited claims in b2_uncited.csv")
    return 0


if __name__ == "__main__":
    sys.exit(main())
