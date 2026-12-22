# Rebuilding the WCTQ data

This public repository holds the code, rubric, documentation, redacted answer keys, final report and slides for WCTQ ("What Changed This Quarter?"), a Fordham MSQF capstone sponsored by Boosted.ai (fall 2026).

**No data files are included.** Some of the data is licensed (WRDS, Bloomberg, call transcripts, files supplied by Boosted.ai) and cannot be redistributed. The rest (SEC filings, XBRL, FRED, Yahoo) is public but large (about 5 GB) and can be downloaded again with the scripts. This guide explains how the data was collected so a future team with its own access can rebuild it.

## What was removed from this copy

| Removed | Why | How to get it back |
|---|---|---|
| `BoostedAI_bloomberg/*/raw/public/` (EDGAR filings, XBRL, FRED, Yahoo, QA benchmarks) | Large and rebuildable | Scripts 02–04, 06, 07, 09 |
| `BoostedAI_bloomberg/*/raw/restricted/wrds/` (I/B/E/S, Compustat, CRSP) | WRDS academic licence: no redistribution | Script 05, with your own WRDS account |
| `BoostedAI_bloomberg/*/raw/restricted/bloomberg/` and the four `BoostedAI_bloomberg/*.xlsx` workbooks | Bloomberg terminal licence | Bloomberg pulls described below |
| `BoostedAI_bloomberg/*/raw/restricted/transcripts/` | Transcripts come from commercial providers | Script 08 (public research dataset) and Boosted.ai files (scripts 16–18) |
| `BoostedAI_bloomberg/*/raw/restricted/boosted/` (transcripts and company decks sent by Boosted.ai) | Supplied by the sponsor for the project only | Ask Boosted.ai |
| `outputs/` (pipeline runs) | Contain transcript quotes and consensus values | Rerun the pipeline |
| Original label files under `labels/<BANK>_<QUARTER>/*.csv` | Contain consensus values and some call quotes | Redacted copies are in [`handoff/labels/`](../handoff/labels/); see [`handoff/README.md`](../handoff/README.md) |
| A few consensus figures and call quotes in the labeling guides and notes | Licensed | Marked in the text as "removed" or "paraphrased" |
| `docs/q3_2026_consensus_status.md` | Analyst counts and consensus checks | Rebuild from the Bloomberg pull |
| `BoostedAI_bloomberg/wctq_banks/inventory/15_output.txt` | Printout of I/B/E/S identifier tables | Rerun script 15 |

Inventory files (`BoostedAI_bloomberg/*/inventory/`) are kept. They list file names, URLs, SHA-256 hashes, row counts and coverage, never licensed values, so you can check a rebuild against them. [`docs/data_licensing.md`](data_licensing.md) describes the split between licensed and public data as it stood in the team's private repository during the project.

## Folder layout to recreate

Set `WCTQ_DATA_ROOT` to the bank data folder. The pipeline and scripts expect:

```text
BoostedAI_bloomberg/wctq_banks/            <- WCTQ_DATA_ROOT
  inventory/            kept in this repo (manifests, coverage, logs)
  reference/            kept in this repo (exhibit map, concept map, ID crosswalk)
  raw/public/
    edgar/              scripts 02-03
    xbrl/               script 04
    fred/               script 06
    yahoo/              script 07
  raw/restricted/       never commit this folder (it is gitignored)
    wrds/               script 05 (ibes_consensus.parquet, ibes_consensus_other_adj.parquet, ...)
    bloomberg/          bbg_q3_2026_consensus_2026-11-02.xlsx (+ the TEST workbook), tidy/
    transcripts/
      hf_kurry/         script 08
      boosted/          script 16
    boosted/
      original/transcripts/   files as received from Boosted.ai
      original/decks/         PDFs as received from Boosted.ai
      decks_text/             script 18
```

`BoostedAI_bloomberg/wctq_data/` is the earlier 42-company dataset (October 2026) built with `wctq_data_scripts/wctq_data/previous_42_company/`. WCTQ moved to 20 US banks after that; the pipeline only needs `wctq_banks`.

## Setup

Python 3.12 (Python 3.14 crashed with some compiled libraries).

```bash
conda create -n wctq python=3.12 -y && conda activate wctq
pip install -r BoostedAI_bloomberg/wctq_data_scripts/wctq_data/requirements.txt openpyxl
pip install -r wctq_pipeline/requirements.txt
```

Create `BoostedAI_bloomberg/wctq_data_scripts/wctq_data/local_settings.py` (gitignored) with:

```python
SEC_USER_AGENT = "Your Name your.email@example.edu"   # SEC requires a contact in the User-Agent
WRDS_USERNAME = "your_wrds_username"
FRED_API_KEY = "your_free_fred_key"
DATA_ROOT = "/full/path/to/BoostedAI_bloomberg/wctq_banks"
```

The bank list, date window (`STRUCTURED_START = 2021-01-01`, `DOCS_START = 2023-01-01`) and other settings are in `config.py`.

## Source by source

Scripts are in [`BoostedAI_bloomberg/wctq_data_scripts/wctq_data/`](../BoostedAI_bloomberg/wctq_data_scripts/wctq_data/). Full collection notes, including the issues found and how they were fixed, are in [`DATA_SOURCES.md`](../DATA_SOURCES.md).

### 1. SEC EDGAR filings and XBRL (public, free)

- `02_edgar_index.py` lists 10-K, 10-Q and 8-K filings with their exhibits; `03_edgar_download.py` downloads them (releases are 8-K EX-99.1, supplements EX-99.2, decks EX-99.x). `04_xbrl_facts.py` pulls XBRL company facts (first-reported, latest and restated values).
- `12_exhibit_map.py` classifies exhibits; `13_q3_archive_log.py` logs the Q3 2026 archive.
- Check the rebuild against `inventory/doc_manifest.csv` (URL and SHA-256 for every file). Scripts 03 and 04 skip files already downloaded, so they can be re-run safely.
- See `DATA_SOURCES.md` sections 3 and 4.

### 2. WRDS: I/B/E/S, Compustat, CRSP (licensed)

- Needs an institutional WRDS subscription. Fordham's (checked 2 October 2026) included Compustat, CRSP (annual edition, ending 2025-12-31), I/B/E/S consensus, actuals and detail, and Capital IQ IDs. It did **not** include I/B/E/S Guidance, Capital IQ Transcripts or Key Developments.
- Connect with the `wrds` Python package (Duo two-factor on connection).
- Run order: `01_wrds_inventory.py` (what your subscription includes) → `05_wrds_pull.py` (the pull) → `15_wrds_bank_checks.py` (I/B/E/S codes for banks the crosswalk misses, such as USB and KEY; Compustat financial-services format; non-EPS measures).
- Tables pulled: `comp.fundq`, `comp_segments_hist_daily.wrds_segmerged`, `crsp.dsf_v2`, `ff.factors_daily`, `ibes.actu_epsus`, `ibes.statsumu_epsus` (EPS consensus), `ibes.statsumu_xepsus` and `ibes.statsum_xepsus` (revenue, net income, pre-tax and other measures), `ibes.detu_epsus` (analyst-level).
- Many banks have legacy I/B/E/S tickers (for example JPM = CHL, BAC = NCB). The crosswalk is in `reference/`.
- `check_ibes_latest.py` shows how current I/B/E/S is. During the project the last consensus snapshot was 20 August 2026, about two months before the banks reported Q3 2026, which is why Bloomberg was used for the Q3 2026 consensus.
- Output: `raw/restricted/wrds/*.parquet`. See `DATA_SOURCES.md` section 5.

### 3. Bloomberg Terminal (licensed)

Two separate pulls, both through the Bloomberg Excel add-in on a university terminal. After loading, every sheet was **pasted as values** so the workbook opens without a terminal.

**a) Q3 2026 analyst consensus for the 20 banks (used by the pipeline).** Pulled on 2 November 2026.

- Securities: `<TICKER> US Equity` for JPM, BAC, GS, BK, USB, TFC, MTB, HBAN, KEY, COF (development) and C, WFC, MS, STT, NTRS, PNC, FITB, RF, CFG, SCHW (held-out test).
- Fields (BEst consensus; confirm each in `FLDS`): `BEST_EPS`, `BEST_EPS_GAAP`, `BEST_SALES`, `BEST_NET_INCOME`, `BEST_PTP`, `BEST_EPS_NUMEST`.
- Period: the quarter ending 30 September 2026, set with the override `BEST_FPERIOD_OVERRIDE` (pick the Q3 2026 code in the Import Data wizard). Fallback: relative period `1FQ`, using only dates before each bank's results date.
- Dates: daily, trading days only, 1 September to 23 October 2026.
- Example: `=BDH("JPM US Equity","BEST_EPS","9/1/2026","10/23/2026","BEST_FPERIOD_OVERRIDE","<Q3 2026 code>")`
- Layout: one tab per field (`EPS`, `EPS_GAAP`, `SALES`, `NET_INCOME`, `PTP`, `EPS_NUMEST`), dates down the first column, one column per bank, plus a `NOTES` tab (who pulled it, when, field names used, period setting, anything odd).
- Files: the development banks go in `raw/restricted/bloomberg/bbg_q3_2026_consensus_2026-11-02.xlsx` and the held-out banks in a separate TEST workbook (`bbg_q3_2026_consensus_TEST_2026-11-02.xlsx`). The pipeline reads only the development workbook unless the frozen held-out run is switched on. Paths can be overridden with `WCTQ_BLOOMBERG_DEV_PATH`, `WCTQ_BLOOMBERG_TEST_PATH` or `WCTQ_BLOOMBERG_TEST_FILE` (see `wctq_pipeline/settings.py`).
- For a new quarter, change the override period and date window to that quarter.

**b) Fundamentals, consensus history and snapshot for the earlier 42-company set.** Pulled on 2 October 2026 into four workbooks (`bloomberg_session_2026-10-02.xlsx`, `bbg_loader_2_fundamentals_more.xlsx`, `bbg_loader_3_consensus_detail.xlsx`, `bbg_loader_4_snapshot_guidance.xlsx`) using `BDH` (history), `BDS` (tables) and `BDP` (current values), with quarterly fundamentals both latest and as originally reported (`FILING_STATUS=OR`). `11_tidy_bloomberg.py` turns each workbook into tidy CSVs in `raw/restricted/bloomberg/tidy/`. The full field list and settings are in `DATA_SOURCES.md` section 6.

### 4. Earnings-call transcripts (licensed)

- `08_transcripts_public.py` downloads the Hugging Face research dataset `kurry/sp500_earnings_transcripts` (calls from 2020 to early 2025) into `raw/restricted/transcripts/hf_kurry/`. The dataset is published for research, but the transcripts come from a commercial provider, so keep them out of anything public.
- Later quarters (2025–2026) came from Boosted.ai. Put the files as received in `raw/restricted/boosted/original/transcripts/` and run `16_import_boosted_transcripts.py`, which writes `raw/restricted/transcripts/boosted/<TICKER>/<TICKER>_<QUARTER>_<call date>.txt` and logs every file in `inventory/boosted_transcripts_log.csv`.
- Without Boosted.ai access, a future team needs another transcript source (a Bloomberg or Capital IQ feed, or company IR sites). See `DATA_SOURCES.md` section 7.

### 5. Company decks from Boosted.ai (sponsor-supplied)

Put the PDFs in `raw/restricted/boosted/original/decks/`, then run `17_log_boosted_decks.py` (hashes and log), `18_import_boosted_decks.py` (text and manifest) and `19_check_boosted_decks_manifest.py` (check). The pipeline uses these only where EDGAR has no same-day deck. Coverage is in `docs/boosted_decks_coverage.md`.

### 6. Other public sources

FRED macro series (`06_fred_macro.py`, free API key) and Yahoo Finance prices and earnings dates (`07_yahoo.py`; Yahoo terms restrict redistribution). `09_benchmarks.py` cloned public QA benchmarks for the CYTA project. `10_coverage.py` writes the coverage matrix and gap list. See `DATA_SOURCES.md` section 8.

## Run order

`01` → `02` → `03` → `04` → `05` → `15` → `06` → `07` → `08` → `16` → `17` → `18` → `19` → `11` (once per Bloomberg workbook) → `12` → `10`. Then follow the README to run and score the pipeline.

## Labels and scoring

The answer keys in [`handoff/labels/`](../handoff/labels/) are the team's labels with licensed values removed: consensus `prior_value` cells are blank, consensus-related numbers are `<REDACTED>`, and three verbatim call quotes are replaced. Every change is listed in `handoff/redaction_log.csv`, and `handoff/DATA_DICTIONARY.md` describes the columns. Scoring matches system rows to gold rows on direction, category and topic, not on consensus values, so the redacted files still work as gold lists (pass them with `--gold`). With your own consensus data you can refill the blank `prior_value` cells.

## Rules if you continue the project

- Never commit anything under `raw/`, any Bloomberg workbook, `outputs/`, `.env` or `local_settings.py`. The `.gitignore` blocks all of these.
- Do not quote call transcripts or show consensus values in anything public, including slides, reports and READMEs. Counts and percentages are fine.
- Check your own WRDS, Bloomberg and transcript licence terms before sharing anything built from them.
