# System freeze checklist (Saturday 21 November 2026)

Owners: James and Aryan (task split of 14 November). After the freeze, nothing the held-out run reads may change: code, prompts, thresholds, models, consensus files, document list and rubric. The frozen run on the ten test banks follows in the week of 23 November.

## Before the freeze: must be done

| # | Item | Owner | Status (21 Nov) |
|---|---|---|---|
| 1 | **Sync the Q3 2026 archive into the data folder the pipeline reads.** An's archive (commit `1e94387`) is in the repository: 106 filings from Q3 2026 for all 20 banks. James's data folder has 16, for 4 banks, so the frozen run would find no documents for most test banks. Copy the archive's EDGAR files and `inventory/doc_manifest.csv` across without opening the test banks' files, then confirm with a document-list check (`save_doc_list`) for each test bank | James | **Done 16 Nov:** 90 filings copied, all matching their SHA-256; previous inventory backed up in `inventory/_backup_before_q3_2026_sync_2026-11-16/`. Every test bank has release, 10-Q and transcript for Q3 2026, Q2 2026 and Q3 2025. No EDGAR deck for C, MS, SCHW (item 3); no supplement for FITB, SCHW. HBAN's Q3 2026 call is not found (development bank; not needed for the test) |
| 2 | **Bloomberg consensus for the test banks.** The loader reads only the development-bank file (`bbg_q3_2026_consensus_2026-11-02.xlsx`) unless `--frozen-heldout-run` is set, in which case test banks use the sealed TEST file (`bbg_q3_2026_consensus_TEST_2026-11-02.xlsx`, path via `WCTQ_BLOOMBERG_TEST_PATH` / `WCTQ_BLOOMBERG_TEST_FILE`; no personal path is hardcoded). Without the flag, behaviour is unchanged (WRDS fallback). Logs row counts, tickers and the source filename, never values. | Aryan (loader), with James | **Implemented 17 Nov** on `aryan/freeze-bbg-gate` (not yet merged). Unit tests use a synthetic fixture only; the real TEST file is never opened by the tests. |
| 3 | **Boosted decks** read into the pipeline for all banks, as a separate source, with missing bank-quarters recorded | Aryan | **Code merged 16 Nov** (`bf3a7a0`); used only where no same-day EDGAR deck exists. **Still to do:** the machine that runs the frozen run needs the converted decks (`inventory/boosted_decks_manifest.csv` and `raw/restricted/boosted/decks_text/`); they exist on Aryan's machine only. Either run Aryan's conversion script (`18_import_boosted_decks.py`) on James's data folder, or decide that Aryan runs the frozen run. **17 Nov:** James ran scripts 17 and 18; script 19 matches all 109 PDF hashes and page counts but 56 text hashes differ (pdftotext version). **Done 17 Nov:** Aryan's conversion (pdftotext 25.03.0) copied into James's data folder; script 19: 109/109 match. James's own conversion backed up in `inventory/_backup_decks_pdftotext26.10_2026-11-17/`. The freeze manifest hashes the deck list and all converted deck text |
| 4 | **Late decks** from Stuart: included only if added before the freeze | James, Aryan | **Closed 16 Nov:** Stuart has none of the outstanding decks (COF 2026 Q1–Q2, SCHW 2023 Q4 and 2024 Q1, HBAN 2026 Q1, MS 2026 Q1–Q2, MS Q3 2026); work with what we have. MS's test pair runs without Q2 and Q3 2026 decks: report as a limitation |
| 5 | **Brief fix for repeated guidance**, checked on BAC Q3 2024 and confirmed not to change JPM scores | James | **Done 16 Nov:** one slot per guided KPI, at most 4 guidance items in the top 12 (`12fcfa0`); checked on BAC Q3 2024, JPM scores unchanged (`docs/pilot_runs.md`) |
| 6 | **Rubric v2.2** final, saved as `labels/labeling_guide_v2.2.md` | James | **Done 18 Nov** (`labels/labeling_guide_v2.2.md`) |
| 7 | All branches the run needs merged into `main`; tests pass on a full checkout | James, Aryan | **Done 17 Nov:** `aryan/freeze-bbg-gate` merged; 83 tests pass on a full checkout; JPM Q3 2024 brief unchanged. Recheck on freeze day if anything else is merged |
| 8 | API key in place (`~/.wctq.env`, budget $1,000); spend so far recorded in `docs/api_spend.md` | James | Done (16 Nov) |

## The freeze itself

**Done Saturday 21 November 2026** (James and Aryan, online). TEST workbook loaded once with the frozen flag: 875 rows, all 10 test banks, all 6 fields (counts only, no values). Manifest `docs/freeze_manifest.json`: code at `28fa128`, 49 files hashed, missing: none, uncommitted changes: False; checked by Aryan. Committed as `beddb7d` and tagged **`frozen-heldout-2026-11-21`**. From here, no commits to `wctq_pipeline/` until the frozen run is done.

1. On a clean, up-to-date `main` (no uncommitted changes in `wctq_pipeline/` or `labels/`):
   ```
   python -m wctq_pipeline.freeze_manifest --out docs/freeze_manifest.json
   ```
   This records the commit, the models, the thresholds and the SHA-256 of every code, prompt, config and input-data file (hashes only, no data values). It must report `missing: none` and `uncommitted changes: False`.
2. Commit the manifest, then tag that commit and push the tag:
   ```
   git tag -a frozen-heldout-2026-11-21 -m "System frozen for the held-out test"
   git push origin frozen-heldout-2026-11-21
   ```
3. Tell the team the tag. From now on, no commits to `wctq_pipeline/` until the frozen run is done; labels and docs may still be added.

## The frozen run (week of 23 November)

**Known issue, found 21 Nov (after the freeze; code not changed):** `inventory/boosted_decks_manifest.csv` stores `text_path` relative to the data folder (`raw/restricted/boosted/decks_text/...`), and `docs._local_path` only rebuilds paths containing `/wctq_banks/`, so a relative path resolves against the current working directory. Started from the repo, the pipeline finds no Boosted deck (C and SCHW would run without one). Started from the data folder, it finds them. Agreed by James and Aryan: keep the frozen code and **run every Wednesday command from the data folder**, with the repo on `PYTHONPATH` and **absolute** `--out-dir` paths. The in-sample runs (JPM, USB, BAC) are unaffected: all three quarters of each used same-day EDGAR decks (`docs*.json` in their output folders show `source: edgar`).

**Fixed after the frozen run (29 Nov, branch `james/deck-path-fix`):** `docs._local_path` now reads a relative path from `WCTQ_DATA_ROOT`, so the pipeline finds the Boosted decks wherever it is started from (test `test_relative_deck_path_resolves_from_data_root`). The held-out results were produced by the frozen code (`frozen-heldout-2026-11-21`) run from the data folder, which found the decks; this fix does not change them. Because it changes `wctq_pipeline/`, `freeze_manifest --check` now reports `code/pipeline/docs.py` as changed; to check the frozen system, check out the tag first.

**Before run 1 (Aryan's check):** from the data folder, confirm a development bank's Boosted deck is found:
```
cd "$WCTQ_DATA_ROOT" && PYTHONPATH=<repo> python -c "from wctq_pipeline.pipeline import docs; print(docs.find_documents('COF','2026Q3').get('deck'))"
```
It must show `COF_2026Q3_deck_boosted` with `source: boosted`. After each test run, its saved `docs.json` must show `source: boosted` for C and SCHW.

1. Check that nothing changed since the freeze:
   ```
   python -m wctq_pipeline.freeze_manifest --check docs/freeze_manifest.json
   ```
   It must print `unchanged since the freeze`.
2. Check that every test bank's label file is pushed. Nobody opens a test bank's output before its label file is pushed.
3. Run each test bank with the flag (the code refuses test banks without it):
   ```
   cd "$WCTQ_DATA_ROOT" && PYTHONPATH=<repo> python -m wctq_pipeline.run_pair --ticker <TICKER> --quarter 2026Q3 --mode full --frozen-heldout-run --out-dir <repo>/outputs/<TICKER>_2026Q3/run_1
   ```
   Repeats 2 and 3 add `--repeat 2` or `--repeat 3` and their own folder (`run_2`, `run_3`). A repeat calls the model again rather than replaying run 1's cached answers (added 16 Nov). With the $1,000 budget, three repeats (about $138 at list price) are affordable.
4. Run the manifest check again after the last run, and keep its output with the results.

## Rules
- Nobody reads a test bank's Q3 2026 documents except for labeling their own banks.
- Fixes found during the frozen run are recorded, not applied; any later rerun is reported separately.
- The frozen system, its manifest and the scores are what the final report describes.
