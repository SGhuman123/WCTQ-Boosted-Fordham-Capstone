# WCTQ handoff data dictionary

This describes every column in the files under `handoff/`. Empty cells mean the field does not apply or was redacted. Licensed values and verbatim source quotes do not appear in these files; see `README.md` and `redaction_log.csv`.

The 11 change categories (column `category`) are:

| # | Category |
|---|---|
| 1 | Results versus expectations |
| 2 | Guidance change |
| 3 | Segment inflection |
| 4 | Margin and cost drivers |
| 5 | KPI disclosure change |
| 6 | Management language shift |
| 7 | Topic emergence or disappearance |
| 8 | New analyst questions |
| 9 | Internal tension |
| 10 | Capital allocation and balance sheet |
| 11 | Accounting and reporting |

---

## `labels_index.csv`

One row per official answer-key file (13 rows).

| Column | Definition |
|---|---|
| `pair` | Bank-quarter id, `TICKER_YYYYQn` (e.g. `JPM_2024Q3`) |
| `ticker` | Bank ticker |
| `quarter` | Calendar quarter of the results |
| `labeler` | `gold` (reconciled key), or `james` / `an` / `aryan` |
| `reconciled_gold` | `true` only for JPMorgan 2024Q3 |
| `rubric` | Labeling rubric used for that file |
| `original_path` | Path of the unchanged file in the repo (`labels/...`) |
| `handoff_path` | Path of the redacted copy in this package |
| `n_rows` | Number of change rows in the file |
| `n_material` | Rows with `material=true` |
| `n_high_priority` | Rows with `priority=high` |

---

## `labels/*.csv` and `labels_all.csv`

One row per labeled change. Individual files use the change-record columns plus `redacted_fields`. `labels_all.csv` adds `pair` and `label_file` at the front (454 data rows).

| Column | Definition |
|---|---|
| `pair` | (`labels_all.csv` only) Bank-quarter id |
| `label_file` | (`labels_all.csv` only) Basename of the official file copy |
| `change_id` | Unique within the file: `TICKER_QUARTER_<source>_<number>` |
| `ticker` | Bank ticker |
| `quarter` | Calendar quarter of the results |
| `source` | `gold` or `human:<name>` |
| `category` | Integer 1–11, table above |
| `metric_or_topic` | What changed, in plain words. Consensus figures, if any, are replaced with `<REDACTED>` |
| `kpi` | KPI key from `docs/shared_formats.md` section 3; blank for narrative items |
| `basis` | `qoq`, `yoy`, `guidance`, `consensus`, or `none` |
| `direction` | One of: `up`, `down`, `flat`, `beat`, `miss`, `in_line`, `raised`, `lowered`, `initiated`, `withdrawn`, `narrowed`, `widened`, `reaffirmed`, `added`, `dropped`, `redefined`, `emerged`, `disappeared`, `shift`, `na` |
| `size` | Size as the source states it, as text |
| `size_value`, `size_unit` | Optional numeric size and its unit (`pct`, `bp`, `usd`, `usd_per_share`) |
| `current_value` | Optional. For most rows, the current reported figure (public). Kept even on `basis=consensus` rows |
| `prior_value` | Optional. The comparison value. **Cleared when `basis=consensus`**, because that cell held the consensus estimate |
| `value_unit` | Unit of `current_value` / `prior_value` (e.g. `usd_bn`, `usd_mn`, `pct`, `usd_per_share`) |
| `citations` | `doc_id|location`, several separated by ` ; `. Pointers only; may name a transcript, Boosted file, I/B/E/S measure, or Bloomberg source without including their values or text |
| `confidence` | `high`, `medium`, or `low` |
| `material` | `true` or `false` |
| `abstained` | `true` when a category could not be assessed |
| `abstain_reason` | Why it was not assessed |
| `comparability_flag` | Merger, segment recast, basis difference, or notable item |
| `notes` | Other commentary. Verbatim quoted source language is replaced with `[redacted verbatim source quote]`. If the note mentions consensus, I/B/E/S, Street, or Bloomberg, every number in that cell is replaced with `<REDACTED>` (dates and form names are kept). On consensus-basis rows, and on rows whose notes mention those sources, percentage, dollar, or numeric gap / beat / miss figures are also replaced with `<REDACTED>`. NUMEST and other estimate counts are removed |
| `priority` | On material rows: `high` or `normal`. Blank otherwise |
| `driver` | On material rows: `external` or `company`. Blank otherwise |
| `redacted_fields` | Which fields were cleared or altered in this copy, and why (e.g. `prior_value; notes (consensus_figures)`). Empty if nothing was redacted |

---

## `redaction_log.csv`

One row per field that was changed in a handoff copy (82 rows). Original values are not stored.

| Column | Definition |
|---|---|
| `pair` | Bank-quarter id |
| `source_file` | Original path under `labels/` |
| `handoff_file` | Path of the redacted copy |
| `change_id` | The change row |
| `field` | Column that was changed (`prior_value`, `notes`, or `metric_or_topic`) |
| `reason` | `consensus_estimate` (cleared `prior_value` on a `basis=consensus` row); `consensus_figures` (numbers removed from a field that mentioned consensus or a related licensed source); `consensus_gap` (a percentage, signed dollar or numeric gap, beat/miss, or similar figure that could be combined with `current_value` to recover an estimate); `numest` (an estimate count such as NUMEST / EPS_NUMEST); or `verbatim_quote` (quoted source language removed) |

---

## `document_list.csv`

One row per bank-quarter in the study window (20 banks × 15 quarters = 300 rows). Flags and counts only; file names live in `document_files.csv`.

| Column | Definition |
|---|---|
| `ticker` | Bank ticker |
| `quarter` | Calendar quarter, 2023Q1–2026Q3 |
| `bank_set` | `dev` or `test`, from `docs/boosted_decks_coverage.csv` |
| `labeled` | `true` if this bank-quarter has an official answer key in this package |
| `has_release` | `true` if an EDGAR earnings-release exhibit (`role=release`) is in the exhibit map |
| `n_release_files` | Number of those release files |
| `has_supplement` | `true` if an EDGAR supplement exhibit (`role=supplement`) is in the exhibit map |
| `n_supplement_files` | Number of those supplement files |
| `has_sec_report` | `true` if a 10-Q or 10-K (including amendments) is in the document manifest for this quarter |
| `sec_report_forms` | Forms present, separated by `;` (e.g. `10-Q` or `10-K`) |
| `n_sec_report_files` | Number of those SEC report files |
| `has_pipeline_deck` | `true` if the pipeline has an earnings deck (same-day EDGAR deck, or a Boosted presentation when EDGAR has none) |
| `pipeline_deck_source` | `edgar`, `boosted`, or empty when there is no pipeline deck |
| `has_edgar_deck` | `true` if an EDGAR deck exhibit exists (not always same-day, and not always the pipeline input) |
| `has_boosted_deck` | `true` if a Boosted *presentation* is logged |
| `has_boosted_report` | `true` if a Boosted *report* is logged (these are not used as the quarterly earnings deck) |
| `n_deck_files` | Number of files with `doc_kind=deck` (EDGAR and Boosted presentations; excludes Boosted reports) |
| `has_transcript` | `true` if at least one transcript *filename* is listed (no transcript text is included) |
| `transcript_sources` | `hf_kurry`, `boosted`, or both, separated by `;` |
| `n_transcript_files` | Number of transcript files listed |
| `has_xbrl` | `true` if `coverage_long.csv` records a quarterly XBRL extract for this bank-quarter |
| `notes` | Short gap notes (missing pipeline deck, supplement, or 2026Q3 XBRL). No licensed values |

The 23 rows with `has_pipeline_deck=false` are the bank-quarters with no pipeline earnings deck.

---

## `document_files.csv`

One row per source file or availability pointer (filenames and ids only).

| Column | Definition |
|---|---|
| `ticker` | Bank ticker |
| `quarter` | Calendar quarter |
| `doc_kind` | `release`, `supplement`, `deck`, `boosted_report`, `10-q`, `10-q-a`, `10-k`, `10-k-a`, `transcript`, or `xbrl` |
| `source` | `edgar`, `boosted`, `hf_kurry`, or `sec_company_facts` |
| `doc_id` | Stable document id (exhibit map or manifest id; for transcripts, the file stem plus `_hf_kurry` or `_boosted`) |
| `filename` | File name only. No directory path, no document text, no exhibit snippets |

XBRL rows point at the shared extract `xbrl_facts_first_reported.parquet`. They mark that a quarterly extract exists for that bank-quarter; the file itself and its values are not in this package.

Sources used to build these two document files (read for names and flags only): `BoostedAI_bloomberg/wctq_banks/reference/exhibit_map.csv` (no `snippet` column), `BoostedAI_bloomberg/wctq_banks/inventory/doc_manifest.csv` (no machine paths), `docs/boosted_decks_coverage.csv`, `BoostedAI_bloomberg/wctq_banks/inventory/boosted_decks_log.csv`, `BoostedAI_bloomberg/wctq_banks/inventory/coverage_long.csv` (XBRL flags; I/B/E/S and Compustat rows were ignored), `BoostedAI_bloomberg/wctq_banks/inventory/boosted_transcripts_log.csv`, and transcript **filenames** under `raw/restricted/transcripts/` (files were not read).
