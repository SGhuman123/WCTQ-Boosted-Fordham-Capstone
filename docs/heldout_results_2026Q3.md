# Held-out test results, 2026Q3 (frozen system, run 24 November 2026)

Frozen system: tag `frozen-heldout-2026-11-21`; `freeze_manifest --check` unchanged before and after the run. Ten test banks, quarter 2026Q3 vs 2026Q2 and 2025Q3. Labels: one labeler per bank under rubric v2.2, all pushed before the run. Steps and problems: `docs/frozen_run_runbook.md`.

**Automatic scores only** (before hand-checked matches). Counts and percentages only; the outputs themselves stay off GitHub (licensed values and quotes).

| Bank | Labeler | Labeled material (high) | Recall run 1 / 2 / 3 | High-priority recall run 1 / 2 / 3 | Numeric accuracy run 1 / 2 / 3 | B2 recall (high) |
|---|---|---|---|---|---|---|
| C | James | 44 (10) | 52% / 57% / 52% | 50% / 60% / 50% | 91% / 92% / 95% | 25% (40%) |
| WFC | James | 41 (8) | 39% / 37% / 37% | 75% / 75% / 75% | 100% / 100% / 100% | 34% (50%) |
| PNC | James | 36 (10) | 33% / 42% / 42% | 40% / 50% / 50% | 73% / 64% / 64% | 39% (50%) |
| FITB | James | 39 (10) | 36% / 31% / 31% | 40% / 30% / 40% | 82% / 91% / 90% | 28% (50%) |
| MS | Aryan | 24 (5) | 62% / 62% / 62% | 40% / 40% / 40% | 79% / 79% / 79% | 50% (80%) |
| STT | Aryan | 16 (4) | 50% / 50% / 50% | 75% / 75% / 75% | 100% / 100% / 100% | 38% (50%) |
| NTRS | Aryan | 22 (7) | 41% / 41% / 41% | 43% / 43% / 43% | 71% / 71% / 71% | 45% (43%) |
| SCHW | Aryan | 13 (4) | 46% / 46% / 46% | 50% / 50% / 50% | 83% / 83% / 83% | 77% (100%) |
| RF | An | 23 (3) | 13% / 17% / 13% | 33% / 33% / 33% | 67% / 75% / 67% | 22% (67%) |
| CFG | An | 22 (3) | 32% / 36% / 23% | 33% / 67% / 0% | 100% / 100% / 100% | 23% (67%) |
| **All ten** | | **280 (64)** | **40% / 42% / 40%** (113 / 117 / 111 matched) | **48% / 52% / 48%** | | **35% (55%)** |

**Notes**

- Run-to-run spread: four of ten banks (MS, STT, NTRS, SCHW) had identical overall recall in all three runs, and six of ten identical high-priority recall (corrected 1 Dec; the earlier wording mixed the two, found by Aryan); the largest spreads were CFG (14 pp) and PNC (8 pp). Time per bank, from the run logs: 8–38 minutes (about 19 on average), five banks at a time. Repeats 2 and 3 called the model afresh (no cached answers).
- System vs the plain prompt (B2, run once): overall recall 41% (mean of three runs) vs 35%; high-priority recall 49% vs 55%. The system is ahead overall and B2 on high-priority changes, the same mixed picture as USB 2024Q3.
- B1 (structured data only) produced no rows: the frozen XBRL file predates the Q3 2026 10-Qs, so B1 could not be scored out of sample.
- Labels differ in depth by bank type and labeler (13 to 44 material changes per bank); recall is per bank against that bank's own label file. RF and CFG labels were drafted and reviewed in one commit (noted in their first row).
- **Run 1 with reviewed match decisions** (`labels/<BANK>_2026Q3/reviewed_matches_run_1.csv`, 77 pairs): recall **54%–59%** (150–165 of 280; clear pairs only, then plus plausible), high-priority **67%–75%** (43–48 of 64). By bank: C 66%, WFC 49–56%, PNC 58–64%, FITB 46%, MS 67–75%, STT 62%, NTRS 41–55%, SCHW 69–77%, RF 22–30%, CFG 59–68%.
- **How those decisions were made (wording from Aryan's commit `69a5623`):** an AI drafted all 77 decisions; Aryan checked "the 5 needs_review pairs (C 029 rejected; WFC 050, FITB 054, FITB 057, CFG 022 clear) and the repaired automatic pairs (MS 021, PNC 030-032, RF 004 re-pointed; SCHW 012 rejected, SCHW 013 plausible)", and approved the rest as drafted; "He did not re-check all 77 pairs row by row. 0 rows changed from the draft." Almost all of the rise from 40% comes from 55 clear or plausible pairs on rows the scorer could not pair, which no person has yet checked. - **Person check of those 55 pairs (done 25 Nov):** James checked the 29 for C, WFC, PNC and FITB, and Aryan the 26 for MS, STT, NTRS, SCHW, RF and CFG (both AI-assisted: an AI tool proposed each decision and the person checked every pair; all 55 agreed with the draft; recorded in the `james` and `aryan` columns). With Aryan's earlier check of the 10 flagged and re-pointed pairs, **every match that counts toward the 54–59% was checked by a person.** The 12 rejected pairs on rows the scorer could not pair were AI-decided and not re-checked; they can only understate recall. The 54–59% range can therefore be set beside the JPM (54–59%) and USB (52–74%) reviewed figures.
- Cost of the run: $100.41 at list price (`docs/api_spend.md`).
