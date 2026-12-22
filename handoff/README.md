# WCTQ handoff dataset

Package for the incoming team: the official hand-labeled answer keys for the 12 labeled bank-quarters, a document list for all 20 banks from 2023Q1 through 2026Q3, and a data dictionary. Nothing licensed is included — no transcript or deck text, no I/B/E/S or Bloomberg consensus values, and no pipeline outputs.

Rebuild the CSVs with `python handoff/build_handoff.py` from the repo root. The script never writes back to `labels/` (including `gold.csv`).

## What's in this folder

| File | What it is |
|---|---|
| `labels/` | One redacted copy of each official answer key (13 files) |
| `labels_all.csv` | The same 13 keys stacked, with `pair` and `label_file` columns added |
| `labels_index.csv` | Which file is official for each bank-quarter, labeler, rubric, and row counts |
| `document_list.csv` | One row per bank-quarter (300 rows): availability flags only |
| `document_files.csv` | One row per source file (filenames and ids only, no document text) |
| `redaction_log.csv` | Which label fields were cleared or altered, and why (no original values) |
| `DATA_DICTIONARY.md` | Column-by-column definitions for every file above |
| `build_handoff.py` | How the CSVs were built and redacted |

## Official answer keys

Twelve bank-quarters are labeled. The official file for scoring is the one listed in `labels_index.csv`:

- **JPMorgan 2024Q3** — `gold.csv`, the reconciled key from James's and Aryan's v2.1 labels (39 material changes, 10 high priority).
- **U.S. Bancorp 2024Q3** — no reconciled gold. The system was scored against An's set (19 material, 4 high priority) and Aryan's set (29 material, 6 high priority) separately.
- **Ten held-out 2026Q3 test banks** — one labeler per bank under rubric v2.2: James (C, WFC, PNC, FITB), Aryan (MS, STT, NTRS, SCHW), An (RF, CFG). Together these have 280 material changes, of which 64 are high priority.

Other files under `labels/` in the repo (earlier JPM drafts, reconcile sheets, reviewed-match files) are not part of this package. Reviewed matches stay in the repo at `labels/<PAIR>/reviewed_matches*.csv` and are used only for scoring, not as answer keys.

The 11 change categories and the column meanings follow `docs/shared_formats.md` and `labels/labeling_guide_v2.2.md`.

## Licensing redactions

Every official key was scanned. Licensed content was removed in the copies here only; the originals in `labels/` were not changed.

- **Consensus estimates.** 38 rows have `basis=consensus` (results versus expectations). On those rows `prior_value` is the consensus estimate and was cleared. Reported company results in `current_value` were kept.
- **Figures next to a licensed-source keyword.** Where notes or another free-text field mentioned consensus, I/B/E/S, Street, or Bloomberg, every number in that field was replaced with `<REDACTED>` (dates, form names and quarter tags are kept).
- **Reconstructable gaps.** On consensus-basis rows, and on any row whose notes mention those licensed sources, percentage, dollar, or numeric gap / difference / beat / miss figures in free-text fields were redacted, including signed amounts, basis points, and “beat by” / “is −X%” constructions. That stops a reader combining `current_value` with a stated gap to recover the estimate. Company-reported levels in notes (unsigned dollar amounts) and qoq/yoy `size` on non-consensus rows are kept.
- **Estimate counts.** NUMEST / `EPS_NUMEST` values and counts written as “N estimates (EPS_NUMEST)” were redacted.
- **Verbatim quotes.** Three notes on the JPMorgan gold list quoted source language (guidance wording). The quoted spans were replaced with `[redacted verbatim source quote]`.
- **82 field-level redactions** in all, logged in `redaction_log.csv` without the original values.

Citations may still point at a transcript, a Boosted file, I/B/E/S, or Bloomberg (`doc_id|location` only). Those are pointers, not the licensed values themselves.

## Document coverage (2023Q1–2026Q3, 20 banks, 300 bank-quarters)

Availability only. File names and `doc_id`s are in `document_files.csv`.

| Source document | Present | Missing |
|---|---|---|
| Earnings release | 300 | 0 |
| 10-Q (or 10-K in Q4) | 300 | 0 |
| Transcript | 300 | 0 (HF Kurry through 2025Q1, then Boosted; filenames only) |
| Pipeline earnings deck | 277 | **23** — no same-day EDGAR deck and no Boosted presentation (11 of the 23 have a Boosted *report* that is not used as the deck) |
| Supplement (EX-99.2) | 235 | 65 — all 15 window quarters for GS, MTB, FITB and SCHW, plus USB 2023Q1–Q4 and CFG 2024Q1 |
| XBRL quarterly extract | 240 | 60 — all 20 banks in 2026Q3 (the frozen company-facts file predates those 10-Qs), most year-end quarters, plus C 2026Q1 and C and HBAN 2026Q2 |

The 23 bank-quarters with no pipeline deck are listed in `document_list.csv` (`has_pipeline_deck=false`) and in `docs/boosted_decks_coverage.md`.

## Not in this package (on purpose)

- Transcript text, deck text, or exhibit snippets
- I/B/E/S, Compustat, or Bloomberg values, including the Bloomberg TEST workbook
- Pipeline `outputs/` and `decks_text`
- `labels/*/gold.csv` as a modified original (JPM's official key is copied and redacted here; the file under `labels/JPM_2024Q3/` is unchanged)
- Anything under `wctq_pipeline/` (frozen)

## Known gaps for the next team

- U.S. Bancorp 2024Q3 still has two label sets and no reconciled gold list.
- Held-out labels are one labeler per bank.
- 2026Q3 XBRL is missing, which is why the structured-data baseline (B1) produced no rows on the frozen held-out run.
- 23 bank-quarters have no pipeline earnings deck.
- Some first-row label notes are review logs that mentioned consensus or Bloomberg; numbers in those notes were redacted, so dates and row counts in those cells may also appear as `<REDACTED>`.
