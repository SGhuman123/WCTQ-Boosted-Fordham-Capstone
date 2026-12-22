# Boosted.ai and Fordham Graduate Projects

> **Public copy.** This is the public release of the WCTQ capstone (Fordham MSQF, fall 2026, sponsored by Boosted.ai). It contains the code, rubric, documentation, redacted answer keys, final report and slides. Licensed data (WRDS, Bloomberg, call transcripts, files supplied by Boosted.ai) and all raw data files have been removed. [docs/DATA_ACCESS.md](docs/DATA_ACCESS.md) explains how each dataset was collected and how to rebuild it with your own access.

This repository supports two applied research projects focused on making financial AI more useful, reliable, and auditable for investment professionals. Both teams work with public-company information and share a common emphasis on evidence-based results and reproducible evaluation.

## Project Teams

| Project | Students | Mentor |
| --- | --- | --- |
| What Changed This Quarter? (WCTQ) | An Pham, Aryan Jhaveri, James Huang | Mr Stuart Kozola |
| Can You Trust the Answer? (CYTA) | Ciara Wacker, Niharika Madana | Mr Stuart Kozola |

## Project Overviews

### What Changed This Quarter? (WCTQ)

WCTQ investigates how an AI system can compare company earnings across quarters, identify material changes, and explain why they matter. The project focuses on changes in financial metrics and guidance, segment performance, management commentary, and earnings-call discussions. It delivered a working prototype with verifiable citations, a written materiality rubric, answer keys for 12 bank-quarters, and a frozen held-out test on ten unseen US banks (Q3 2026). Results, limitations and next steps are in the [final report](Final%20Report/WCTQ_Final_Report.pdf).

### Can You Trust the Answer? (CYTA)

CYTA examines how to evaluate whether AI-generated financial answers are accurate, adequately supported, and appropriately cautious. The project develops a benchmark grounded in public financial documents, covering tasks such as data retrieval, table interpretation, calculation, quarter-to-quarter comparison, multi-document synthesis, and abstention when evidence is insufficient. Planned outputs include a benchmark dataset, an automated evaluation harness, a model leaderboard, and a taxonomy of common failure modes.

## WCTQ: setup, run, and score

The steps below are for someone new to the repository who wants to rerun the WCTQ pipeline for one bank and quarter and score it. More detail on stages and flags is in [wctq_pipeline/README.md](wctq_pipeline/README.md). The frozen held-out run procedure is in [docs/frozen_run_runbook.md](docs/frozen_run_runbook.md).

### 1. Setup

Python 3.12 is recommended (the pipeline README uses a conda env named `wctq`):

```bash
git clone https://github.com/SGhuman123/WCTQ-Boosted-Fordham-Capstone.git
cd WCTQ-Boosted-Fordham-Capstone

conda create -n wctq python=3.12
conda activate wctq
# or: python3.12 -m venv .venv && source .venv/bin/activate

pip install -r wctq_pipeline/requirements.txt
```

Run commands from the repository root, with `PYTHONPATH` set to that root if the package is not installed.

### 2. API key and environment

Copy [.env.example](.env.example) to `.env` in the repository root and fill in the values. `.env` is gitignored; never commit it or print the key.

```bash
cp .env.example .env
```

| Variable | Required for | What it is |
| --- | --- | --- |
| `WCTQ_DATA_ROOT` | every pipeline command | Absolute path to your local `BoostedAI_bloomberg/wctq_banks` folder |
| `ANTHROPIC_API_KEY` | `--mode full` only | Anthropic API key. Not needed for `--mode b1` |

`scripts/reproduce.sh` loads `.env` automatically. You can instead export the same variables in your shell. Do not put keys in the repository, in command logs, or in committed output.

### 3. Data folder

Point `WCTQ_DATA_ROOT` at your copy of `BoostedAI_bloomberg/wctq_banks`. A typical layout is:

```text
BoostedAI_bloomberg/wctq_banks/
  inventory/          document lists and coverage (no licensed values)
  reference/          exhibit map, concept map, ID crosswalk
  raw/public/         EDGAR filings, XBRL, FRED, Yahoo (shareable once terms are checked)
  raw/restricted/     licensed data (WRDS, Bloomberg, transcripts, Boosted decks)
```

This public copy has no data files. Rebuild them with the collection scripts as described in [docs/DATA_ACCESS.md](docs/DATA_ACCESS.md); never commit `raw/`, Bloomberg workbooks or `outputs/` (all gitignored). The original label files are not included; the redacted answer keys are in [`handoff/labels/`](handoff/labels/) (consensus values and call quotes removed).

See [DATA_SOURCES.md](DATA_SOURCES.md) for collection, coverage and how to refresh public filings, and [docs/data_licensing.md](docs/data_licensing.md) for the public vs licensed split.

### 4. Run and score (one command)

```bash
./scripts/reproduce.sh JPM 2024Q3
```

That runs the full system for JPMorgan 2024Q3. In this public copy, score against the redacted gold list by adding `--gold handoff/labels/JPM_2024Q3_gold.csv`. Outputs go to `outputs/JPM_2024Q3/repro/` so a recorded run in the default folder is not overwritten.

A full run calls the Anthropic API and typically costs a few dollars per bank. Use `--dry-run` to print the commands without running them, or `--mode b1` for the structured-data baseline (no LLM, no API key):

```bash
./scripts/reproduce.sh --dry-run JPM 2024Q3
./scripts/reproduce.sh --mode b1 JPM 2024Q3
./scripts/reproduce.sh --score-only --out-dir outputs/JPM_2024Q3/repro JPM 2024Q3
```

Held-out test banks (C, WFC, MS, STT, NTRS, PNC, FITB, RF, CFG, SCHW) are sealed. The pipeline refuses them unless you pass `--frozen-heldout-run`. For those 2026Q3 pairs, pass the redacted label file from `handoff/labels/` with `--gold`.

Equivalent commands without the script (from the repo root):

```bash
export PYTHONPATH="$PWD"
python -m wctq_pipeline.run_pair --ticker JPM --quarter 2024Q3 --mode full \
    --out-dir outputs/JPM_2024Q3/repro
python -m wctq_pipeline.evaluation.score --pair JPM_2024Q3 \
    --gold handoff/labels/JPM_2024Q3_gold.csv \
    --system outputs/JPM_2024Q3/repro/system_changes.csv \
    --out outputs/JPM_2024Q3/repro/scores.csv
```


### 5. Where to run from

Run the script and the `python -m` commands from the repository root. After the 29 November deck-path fix, relative Boosted deck paths are read from `WCTQ_DATA_ROOT`, so the pipeline finds those decks wherever it is started from. The held-out results were produced by the frozen code (`frozen-heldout-2026-11-21`) run from the data folder; this fix does not change them. Details are in [docs/freeze_checklist.md](docs/freeze_checklist.md).

`--from-data-folder` is optional and is not required. It starts the pipeline with the data folder as the working directory, matching the frozen-run cwd.

## Repository Materials

- [WCTQ final report](Final%20Report/WCTQ_Final_Report.pdf): results, method, evaluation, limitations, next-semester plan, and reproduction and handoff steps.
- [WCTQ final presentation](Final%20Slides/WCTQ%20Final%20Presentation%20%E2%80%93%20Fixed%20(Dec%209%2C%202026).pptx): the 25-slide deck presented on 9 December 2026.
- [Student project opportunities](Boosted.ai_Student_Project_Opportunities.pdf): descriptions of both project tracks and their expected outcomes.
- [WCTQ project proposal v2 (updated Oct 15)](WCTQ%20Project%20Proposal%20v2%20(updated%20Oct%2015).pdf): research scope, methodology, and development plan for WCTQ, revised for the 20-bank scope. Earlier versions are in [WCTQ_archive_proposals](WCTQ_archive_proposals/).
- [Data sources and collection log](DATA_SOURCES.md): data coverage, collection methods, reproducibility decisions, and known limitations across the projects.
- [Rebuilding the data](docs/DATA_ACCESS.md): what was removed from this public copy and how to collect each dataset again.
- [WCTQ data collection scripts and supporting files](BoostedAI_bloomberg/): scripts and inventories (no data files). See the [scripts README](BoostedAI_bloomberg/wctq_data_scripts/wctq_data/README.md) for setup and execution guidance.
- [WCTQ pipeline](wctq_pipeline/README.md): system stages, command flags, and scoring.
- [WCTQ labels](labels/README.md): gold-list layout and labeling notes.

## Data Handling

Data access and sharing are subject to the terms of each source. Licensed WRDS, Bloomberg, transcript and Boosted.ai data are not included in this repository and must not be added to it. The [data sources guide](DATA_SOURCES.md) and [docs/data_licensing.md](docs/data_licensing.md) document the distinction between public and restricted materials and describe known coverage gaps.
