# wctq_pipeline

The system that turns a bank's quarterly documents into a cited "what changed" brief (proposal v2, Section 6), plus the scorer that checks its output against the gold list (Section 8). Owner: James (task split sections 5.2 to 5.4).

## Setup

```bash
conda activate wctq                       # Python 3.12
pip install -r wctq_pipeline/requirements.txt
export WCTQ_DATA_ROOT="/path/to/BoostedAI_bloomberg/wctq_banks"
export ANTHROPIC_API_KEY=...              # only for --mode full
```

Run everything from the repository root.

## Run one bank-quarter

```bash
python -m wctq_pipeline.run_pair --ticker JPM --quarter 2024Q3 --mode b1     # no LLM, runs now
python -m wctq_pipeline.run_pair --ticker JPM --quarter 2024Q3 --mode full   # the system
python -m wctq_pipeline.run_pair --ticker JPM --quarter 2024Q3 --mode full --reuse-extraction   # reruns stages 3-6 on the saved extractions, no LLM cost
python -m wctq_pipeline.run_pair --ticker JPM --quarter 2024Q3 --mode full --reuse-extraction \
    --out-dir outputs/JPM_2024Q3/run_<date>   # same, written to its own folder so the shared run is not replaced
```

| Mode | What it is | Needs |
|---|---|---|
| `b1` | Baseline B1: structured data only. Current figures from XBRL, prior figures from the card, consensus from I/B/E/S. Categories 1, 3, 4 and 10 for tagged GAAP lines. | data only |
| `full` | The six-stage system: extraction (LLM), validation, comparison, ranking, brief. | API key |

Outputs (in `outputs/<TICKER>_<QUARTER>/`): `docs.json` (documents used), `card.json`, `extracted_<Q>.json`, `validated_<Q>.json`, `<mode>_value_table.csv` (every number used and its source), `<mode>_changes.csv` (change-record format), `<mode>_brief.md`.

Test banks are sealed: `run_pair` refuses them unless `--frozen-heldout-run` is given (only for the single held-out run, week of 16 November).

## Score against the gold list

```bash
python -m wctq_pipeline.evaluation.score --pair JPM_2024Q3 --gold labels/JPM_2024Q3/gold.csv \
    --system outputs/JPM_2024Q3/system_changes.csv --system outputs/JPM_2024Q3/b1_changes.csv \
    --system outputs/JPM_2024Q3/b2_changes.csv
```

This writes `scores.csv` (recall, numeric accuracy, precision, citation completeness, recall by category) and `scores_matches.csv` (each gold item and what it matched, with matches to confirm by hand).

Why a gold change was missed (in the brief / ranked below the top 12 / found but not material / not found), grouped into credit, call commentary and other, plus numeric accuracy split into XBRL-verified and source-only numbers:

```bash
python -m wctq_pipeline.evaluation.diagnose --gold labels/JPM_2024Q3/gold.csv --system outputs/JPM_2024Q3/system_changes.csv
```

## Tests

```bash
python -m unittest discover -s wctq_pipeline/tests -t .
```

## Stages and where they live

| Stage | File | Status (18 Oct) |
|---|---|---|
| 1 Ingestion: find documents, chunk them | `pipeline/docs.py` | Works for JPM. Chunks come from Aryan's chunker (`retrieval/search.load_chunks`), so chunk_ids match his search. `find_chunks()` calls his `search()`, but extraction does not use it yet: documents are read in full. 10-Q not read in full (about 900k characters); left for retrieval. |
| Pre-earnings card | `pipeline/card.py`, `pipeline/structured.py` | Works. XBRL first-reported Q2 2024 and Q3 2023 figures, I/B/E/S EPS, SAL, NET and PRE consensus dated before the release, prior guidance and narrative from last quarter's extraction. Refuses anything filed on or after the release date. |
| 2 Extraction | `pipeline/extract.py`, `prompts/extract_v1.md` | Runs. Full JPM 2024Q3 run on 18 Oct (10:47 to 11:17, `claude-sonnet-5-5`). Responses cached by input hash; usage in `cache/usage_log.csv`. |
| 3 Validation | `pipeline/validate.py` | Quote must be verbatim in the cited chunk; numbers checked against XBRL at the printed precision, using An's concept map and per-bank overrides. Failures become gaps; a disagreement on a KPI whose XBRL concept is defined differently from the headline figure is `definition_gap`. |
| 4 Comparison | `pipeline/compare.py` | QoQ, YoY, versus consensus, versus prior guidance, KPIs added or dropped (code); narrative categories 6 to 9 labeled by the LLM, quotes re-checked by code. |
| 5 and 6 Ranking and brief | `pipeline/brief.py` | Template sentences; every number comes from a record field; a final check withholds any sentence with a number that is not in the record. |
| Evaluation | `evaluation/score.py` | Recall, numeric accuracy, precision, citation completeness, by category; labeler agreement (F1, kappa). |

## Depends on teammates

- **An:** concept map delivered (`reference/bank_concept_map.csv`, used ahead of `config/interim_concept_map.csv`). Still open: the category convention (labeling guide Section 12).
- **Aryan:** retrieval layer, B2 script and the B2 output for JPM 2024Q3 delivered (`outputs/JPM_2024Q3/b2_changes.csv`, rerun on 24 Oct with the year-ago quarter's documents; the first run is archived in `b2_run_2026-10-24/`). Each run writes `b2_input_manifest.json` (documents, model, tokens, cost, commit). B2 scoring waits for the reconciled gold list; labelers re-tag before opening the B2 output.

## Known limits of the skeleton

- Thresholds are the proposal's proposed starting points, not calibrated.
- Notable items (full mode only): one-off items the documents call significant, or at least 5% of net income, flag every comparison they touch (`comparability_flag`), and materiality is judged with them taken out (labeling guide Sections 4, 5 and 8). Reported figures stay in `current_value`/`prior_value`. Net income and EPS are flagged but not adjusted, since the items are pretax. Revenue vs expense side is decided by keywords in the item's label. B1 has no extraction, so it still flags JPM 2024Q3 noninterest income down about 30% QoQ (Q2 2024 Visa gain).
- One value-table slot per KPI, segment and quarter: figures on different bases with different `basis_note`s can end up compared with each other. Buybacks are taken from each quarter's release on both sides (concept map v1.1, 5 Nov); other lines are not. Segment names are normalized by initials (`CCB` = `Consumer & Community Banking`).
- Segment rule (labeling guide 4.2, 5 Nov): only a segment's total revenue and net income are segment changes; a segment's own ratios and balances use the firm-wide rule; other lines inside a segment are listed, never material. The 4.4 exclusions (seasonality) are not applied, and a small segment's large YoY swings (JPM's Corporate, driven by one-off items) rank high in the brief.
- I/B/E/S EPS may exclude items the bank calls notable, and the SAL revenue definition is unconfirmed. Both comparisons carry a flag.
- The interim concept map validates GAAP lines only. Managed-basis (FTE) release figures are never compared with GAAP XBRL.
- Reserve build/release flips, industry-wide ranking and seasonality rules from proposal 7.1 are not implemented yet.
- Current models do not take a temperature setting. Reruns are reproducible through the response cache, not through sampling settings.
