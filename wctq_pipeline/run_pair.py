"""
Run the pipeline for one bank-quarter, every stage once, start to finish.

    python -m wctq_pipeline.run_pair --ticker JPM --quarter 2024Q3 --mode b1
    python -m wctq_pipeline.run_pair --ticker JPM --quarter 2024Q3 --mode full

Modes
  b1    Structured data only, no LLM (baseline B1, proposal 8.3): current figures
        from XBRL, prior figures from the card, consensus from I/B/E/S.
        Runs today without an API key.
  full  The system: extraction (LLM) -> validation -> comparison -> ranking ->
        brief. Needs ANTHROPIC_API_KEY. LLM responses are cached, so a rerun
        costs nothing unless the prompts or documents change.

Outputs go to outputs/<TICKER>_<QUARTER>/ with prefix b1_ or system_.
"""
import argparse
import json
import shutil
from pathlib import Path

from wctq_pipeline import settings
from wctq_pipeline.pipeline import bloomberg, card as card_stage
from wctq_pipeline.pipeline import compare, extract, llm, validate
from wctq_pipeline.pipeline.brief import write_brief
from wctq_pipeline.pipeline.docs import save_doc_list
from wctq_pipeline.retrieval.search import load_chunks  # same chunker as extraction
from wctq_pipeline.pipeline.periods import prev_quarter, year_ago
from wctq_pipeline.schemas.change_record import write_changes


def check_sealing(ticker: str, quarter: str, frozen_run: bool) -> None:
    """Sealing rule (task split 4.1): nobody runs the system on test banks while
    building or tuning. Only the single frozen held-out run may."""
    if ticker in settings.TEST and not frozen_run:
        raise SystemExit(ticker + " is a held-out test bank. The pipeline only runs on it in the frozen "
                         "held-out run (add --frozen-heldout-run, week of 16 Nov, system frozen).")
    if ticker not in settings.DEV and ticker not in settings.TEST:
        raise SystemExit(ticker + " is not in the 20-bank list")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ticker", required=True)
    ap.add_argument("--quarter", required=True, help="e.g. 2024Q3")
    ap.add_argument("--mode", choices=["b1", "full"], default="b1")
    ap.add_argument("--frozen-heldout-run", action="store_true")
    ap.add_argument("--retrieval", action="store_true",
                    help="full mode only: extract from retrieved passages (query config) instead of full "
                         "documents. Outputs go to outputs/<T>_<Q>/retrieval_run/. Default off.")
    ap.add_argument("--query-config", default=None, help="query CSV (default retrieval/metric_queries_v1.csv)")
    ap.add_argument("--k-extra", type=int, default=0, help="add this many passages to every query's k")
    ap.add_argument("--dry-run", action="store_true", help="with --retrieval: retrieve and report size only, no LLM")
    ap.add_argument("--reuse-extraction", action="store_true",
                    help="full mode: load the saved extracted_<Q>.json files instead of calling the LLM, "
                         "to rerun validation, comparison and the brief at no cost")
    ap.add_argument("--out-dir", help="write outputs here instead of outputs/<TICKER>_<QUARTER>/, so a rerun "
                                      "does not replace the shared run; with --reuse-extraction the saved "
                                      "extractions are copied in from the default folder")
    ap.add_argument("--repeat", type=int, default=1,
                    help="full mode: repeat number of this run (1 = normal). Repeats 2 and up call the model "
                         "again instead of reusing run 1's cached answers; needs --out-dir")
    args = ap.parse_args()
    if args.repeat > 1:
        if args.mode != "full" or args.reuse_extraction:
            raise SystemExit("--repeat needs --mode full and fresh extraction (no --reuse-extraction)")
        if not args.out_dir:
            raise SystemExit("--repeat needs --out-dir, so each repeat keeps its own outputs")
        llm.set_repeat(args.repeat)
    ticker = args.ticker.upper()
    quarter = args.quarter.upper()
    check_sealing(ticker, quarter, args.frozen_heldout_run)
    bloomberg.set_frozen_heldout_run(args.frozen_heldout_run)

    out_dir = settings.OUTPUTS / (ticker + "_" + quarter)
    if args.retrieval:
        if args.mode != "full":
            raise SystemExit("--retrieval needs --mode full")
        out_dir = out_dir / "retrieval_run"
    if args.out_dir:
        default_dir = settings.OUTPUTS / (ticker + "_" + quarter)
        # Prefer the prior retrieval_run extractions when reusing a retrieval pass.
        if args.retrieval and (default_dir / "retrieval_run").is_dir():
            default_dir = default_dir / "retrieval_run"
        out_dir = Path(args.out_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        if args.reuse_extraction:
            for q in (prev_quarter(quarter), quarter):
                name = "extracted_" + q + ".json"
                if not (out_dir / name).exists() and (default_dir / name).exists():
                    shutil.copy(default_dir / name, out_dir / name)
    prefix = "b1_" if args.mode == "b1" else "system_"
    source = "b1" if args.mode == "b1" else "system"
    q_prev = prev_quarter(quarter)

    print("[1] documents")
    docs = save_doc_list(ticker, quarter, out_dir / "docs.json")
    docs_prev = save_doc_list(ticker, q_prev, out_dir / ("docs_" + q_prev + ".json"))
    docs_yago = save_doc_list(ticker, year_ago(quarter), out_dir / ("docs_" + year_ago(quarter) + ".json"))
    for label, d in [(quarter, docs), (q_prev, docs_prev), (year_ago(quarter), docs_yago)]:
        print("   ", label, ", ".join(sorted(d.keys())))
    transcripts_both = "transcript" in docs and "transcript" in docs_prev
    guidance_both = (("transcript" in docs or "deck" in docs)
                     and ("transcript" in docs_prev or "deck" in docs_prev))

    current_ex = None
    prior_ex = None
    validated = None
    chunks_by_id = {}
    if args.mode == "full":
        print("[2] extraction (LLM)")
        frozen = args.frozen_heldout_run
        if args.retrieval:
            queries = extract.load_query_config(args.query_config)
            if args.dry_run:
                for q in (q_prev, quarter):
                    ch, _ = extract.retrieve_chunks(ticker, q, queries, k_extra=args.k_extra,
                                                    allow_test_banks=frozen)
                    n = sum(len(c.text) for c in ch)
                    print("   ", q, len(ch), "chunks,", n, "chars, ~", n // 4, "input tokens")
                return
        if args.reuse_extraction:
            prior_ex = extract.load_extraction(out_dir, q_prev)
            current_ex = extract.load_extraction(out_dir, quarter)
            if prior_ex is None or current_ex is None:
                raise SystemExit("--reuse-extraction: extracted_" + q_prev + ".json or extracted_" + quarter
                                 + ".json missing in " + str(out_dir))
            print("    reusing saved extractions")
            if args.retrieval:
                chunks, _ = extract.retrieve_chunks(ticker, quarter, queries, k_extra=args.k_extra,
                                                    allow_test_banks=frozen)
                prev_chunks, _ = extract.retrieve_chunks(ticker, q_prev, queries, k_extra=args.k_extra,
                                                         allow_test_banks=frozen)
        elif args.retrieval:
            prior_ex = extract.extract_quarter(ticker, q_prev, out_dir, retrieval_queries=queries,
                                               k_extra=args.k_extra, allow_test_banks=frozen)
            prev_chunks = extract.extract_quarter.last_chunks
            current_ex = extract.extract_quarter(ticker, quarter, out_dir, retrieval_queries=queries,
                                                 k_extra=args.k_extra, allow_test_banks=frozen)
            chunks = extract.extract_quarter.last_chunks
        else:
            prior_ex = extract.extract_quarter(ticker, q_prev, out_dir, allow_test_banks=frozen)
            current_ex = extract.extract_quarter(ticker, quarter, out_dir, allow_test_banks=frozen)
        if not args.retrieval:
            chunks, _ = load_chunks(ticker, quarter, extract.EXTRACT_DOC_TYPES, allow_test_banks=frozen)
            prev_chunks, _ = load_chunks(ticker, q_prev, extract.EXTRACT_DOC_TYPES, allow_test_banks=frozen)
        for c in chunks + prev_chunks:
            chunks_by_id[c.chunk_id] = c

    print("[3] pre-earnings card")
    card = card_stage.build_card(ticker, quarter, docs, out_dir)
    print("    cutoff", card["information_cutoff"], "| consensus:",
          ", ".join(m for m in card["consensus"] if card["consensus"][m]))

    if args.mode == "full":
        print("[4] validation")
        validated = validate.validate_metrics(ticker, current_ex, chunks_by_id, [quarter, q_prev, year_ago(quarter)])
        counts = validate.save_validation(validated, out_dir / ("validated_" + quarter + ".json"))
        print("   ", counts)

    print("[5] comparison")
    release_docs = {}
    for q, d in [(quarter, docs), (q_prev, docs_prev)]:
        if "release" in d:
            release_docs[q] = d["release"]["doc_id"]
    values = compare.build_value_table(ticker, quarter, card, validated, use_xbrl_current=(args.mode == "b1"),
                                       prior_ex=prior_ex, release_docs=release_docs)
    compare.write_value_table(values, out_dir / (prefix + "value_table.csv"))
    ids = compare._Ids(ticker, quarter, source)
    records = []
    records.extend(compare.consensus_candidates(ticker, quarter, values, card, source, ids))
    notable = {}
    if args.mode == "full":
        notable = compare.collect_notable_items([prior_ex, current_ex], values)
    records.extend(compare.numeric_candidates(ticker, quarter, values, card, source, ids, notable))
    if args.mode == "full":
        records.extend(compare.notable_item_candidates(ticker, quarter, notable, values, source, ids))
        records.extend(compare.guidance_candidates(ticker, quarter, prior_ex, current_ex, guidance_both, source, ids))
        records.extend(compare.kpi_disclosure_candidates(ticker, quarter, prior_ex, current_ex, source, ids))
        records.extend(compare.narrative_candidates(ticker, quarter, prior_ex, current_ex, transcripts_both,
                                                    chunks_by_id, source, ids))
    write_changes(out_dir / (prefix + "changes.csv"), records)
    n_material = 0
    for r in records:
        if r.material and not r.abstained:
            n_material = n_material + 1
    print("   ", len(records), "candidate changes,", n_material, "material")

    print("[6] brief")
    header = ["Mode: " + ("B1 structured-data baseline (no LLM)" if args.mode == "b1" else "full system"),
              "Compared with " + q_prev + " (QoQ), " + year_ago(quarter) + " (YoY), pre-release consensus"
              + (" and prior guidance" if args.mode == "full" else "") + ".",
              "Information cutoff for the card: " + card["information_cutoff"] + ".",
              "Thresholds are the proposed starting points (proposal v2 Section 7.1), not yet calibrated."]
    if args.mode == "b1":
        header.append("B1 takes current figures from the 10-Q's XBRL, so it covers only tagged GAAP lines and "
                      "is not a release-day view. Guidance and narrative (categories 2, 5-9) are out of B1's reach.")
    summary = write_brief(out_dir / (prefix + "brief.md"), ticker, quarter, records, header)
    print("   ", json.dumps(summary))
    print("done ->", out_dir)


if __name__ == "__main__":
    main()
