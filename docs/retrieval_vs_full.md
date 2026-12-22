# JPM 2024Q3: retrieval v3 vs the verified 5 November full run

Updated 9 November 2026. Licensed values and transcript quotes stay out of
this note. Matching is the same as earlier retrieval comparisons: numeric
rows on (kpi, basis, segment), categories 5–8 on topic similarity
(difflib ≥ 0.6 and the same category).

## Verification of the 5 November file

The 9 November attachment is **not** the older 30-material run. It has
**132 candidates and 35 material changes** for JPM 2024Q3. It was copied
only to ignored local output
`outputs/JPM_2024Q3/full_run_2026-11-05_received_2026-11-09/system_changes.csv`
and was **not committed**.

Scored with an exact `origin/main` checkout of the scorer, frozen gold, and
`labels/JPM_2024Q3/reviewed_matches.csv`:

| | Full, 5 Nov | Retrieval v3 |
|---|---:|---:|
| Candidates / material | 132 / 35 | 149 / 37 |
| Automatic recall | **19/39 = 48.72% (49%)** | 21/39 = 53.85% |
| Reviewed recall, lower–upper | **21–23/39 = 53.85–58.97% (54–59%)** | 21–21/39 = 53.85–53.85% |
| High-priority recall, automatic | 90% | 80% |
| High-priority recall, reviewed | 80–90% | 70% |
| Numeric accuracy, automatic | 88.89% (16 of 18) | 89.47% (17 of 19) |
| Numeric accuracy, reviewed | 94.12% (16 of 17) | 94.44% |
| Precision, first pass | 54.29% (19 of 35) | 56.76% (21 of 37) |
| Citation completeness | 100% | 100% |

These full-run figures independently reproduce the 5 November column in
`docs/pilot_runs.md` (49% automatic, 54–59% reviewed, 90% high-priority,
89% / 94% numeric, 54% precision). The earlier 7 November attachment was a
30-material file and is superseded; it is no longer used.

## Material changes the full run finds and v3 loses: **7 of 35**

All seven are call items (categories 6–8). No numeric KPI from the 5 November
material list is lost under the matcher. Full-run IDs below are the last three
digits of `JPM_2024Q3_system_*`. Gold IDs, where a reviewed or automatic pair
exists, are the last three digits of `JPM_2024Q3_gold_*`.

| Full id | Gold | Type | Topic |
|---:|---:|---|---|
| 122 | — | earnings-call comment (6) | Share buybacks |
| 123 | 036 (plausible on the full run) | earnings-call comment (6) | NII trajectory and over-earning |
| 124 | 025 (plausible on the full run) | earnings-call comment (6) | Investment banking / capital markets conditions |
| 125 | — | outlook / target (7) | Regulatory recalibration of SLR, ECLR and CET1 |
| 126 | — | outlook / target (7) | 2025 expense outlook and investment spending |
| 127 | — | outlook / target (7) | ROTCE target and normalized returns |
| 130 | 019 (clear on the full run) | analyst question (8) | Competition from private-venue market makers |

Notes, without treating them as matches:

- v3 has a differently worded buyback comment (similarity 0.41, below 0.6).
  That is the one recovered citation the hand-check marked **wrong**.
- v3 has a category-8 analyst question on 2025 expense priorities (similarity
  0.72 to the lost category-7 outlook). The matcher requires the same
  category, so the outlook item remains a loss.
- v3 automatically pairs gold 019 with a differently worded market-maker
  question, so gold 019 is not missing from v3 even though full-run change
  130 is unmatched.

## Gold the v3 run finds that the full run does not

Automatic matcher: **019, 023 and 032**. After reviewed pairs (clear only):
**032 only**. Gold 019 and 023 are added to the full run as clear reviewed
pairs, so they are no longer unique to v3. Gold 032 is AWM average loans,
quarter on quarter, a numeric segment line.

The full run uniquely finds gold 020 automatically (deposit-balance outlook).
v3 has a related deposit comment that does not pair with that gold row.

## Adopt rule

Rule: lose no change the full run finds, at about ≤ $2.50 per run.
v3 reuse-extraction cost remains $0 paid (~$0.04 uncached-equivalent at
$2/$10 per million tokens). A prior cold retrieval extraction was about
$2.40 paid. Cost is within the budget, but **v3 loses 7 of 35 material
full-run changes**. The citation hand-check remains **7 OK, 2 partial,
1 wrong**.

**Do not adopt retrieval.** Higher gold recall is not the adoption test,
and semantic citation errors remain.

## Pilot_runs check status (updated 9 November)

- 5 November system column: **verified** against this file.
- B2 and older-system columns: already verified on 7 November and unchanged.
- The 7 November “blocked / wrong attachment” status is withdrawn for this
  recount only. Historical notes below are left as a record of that mismatch.

---

## Earlier notes (kept for history)

> **SUPERSEDED (11 November 2026).** Everything below this line is the 6–7 November working history. The "blocked" / "run not found" statuses no longer apply: the 5 November full run was received and the recount above (9 November) is the current result. Do not quote figures or statuses from below this line.

# JPM 2024Q3: strict retrieval v3 review (6 November 2026)

This supersedes the v3 conclusions based on the 18 October full run. **No
18 October substitute is used here.** Licensed values and transcript text
remain only in ignored local outputs; this note contains aggregates and
paraphrased review conclusions.

## Main merge and fixes

Merged `origin/main` at `dffab33` into `aryan/retrieval-extraction` (merge
`75c8ec9`). `labels/JPM_2024Q3/reviewed_matches.csv` is exactly main's version,
including An's 022 decision and Aryan's 015 rejection. Rescoring uses James's
fix that prevents stale reviewed row IDs from attaching to another run.

- Bloomberg consensus now takes the fiscal quarter and returns `None` unless
  it is `2026Q3`, before any workbook access. The caller passes the quarter.
- Consensus citations and EPS/SAL comparability flags use `cons["source"]`.
- Citation recovery fills only blank fields, preserving all supplied fields.
  Unknown chunks and quotes not found in the source drop the change. Every
  recovered quote must pass the loaded-chunk check; there is no trust bypass.
  A shift needs both source sides. Synthetic regression tests cover these cases.

## Rerun and scores

Latest presentation-only rerun:
`outputs/JPM_2024Q3_retrieval_v3_readable_2026-11-06/`.
The prior strict rerun remains at
`outputs/JPM_2024Q3_retrieval_v3_reviewed_2026-11-06/`.
Only consensus flags/citations changed between their change tables; IDs,
values, materiality and narrative evidence are identical. Card consensus
entries now carry `source_label` and `citation_doc_id` for display while
retaining `source` for machine provenance. Human flags use I/B/E/S or
Bloomberg; citations preserve the vendor ticker (IBES:CHL / Bloomberg: JPM).
The templated brief renders these readable fields rather than filenames.
Reused v3 extractions; ran `--mode full --retrieval --reuse-extraction` with
`metric_queries_v2.csv` and the separate `--out-dir`. The old v3 and shared
JPM output files were not overwritten. Narrative compare was a cache hit;
network API access was disabled for this rerun, with a stop on cache miss.

Scored with `python -m wctq_pipeline.evaluation.score --pair JPM_2024Q3
--gold labels/JPM_2024Q3/gold.csv --system <new-out-dir>/system_changes.csv
--reviewed labels/JPM_2024Q3/reviewed_matches.csv --out <new-out-dir>/scores.csv`.

| Metric | Strict v3 |
|---|---:|
| Candidates / material | 149 / 37 |
| Automatic recall | 21/39 = 53.85% |
| Reviewed recall, lower–upper | 21/39–21/39 = 53.85%–53.85% |
| Automatic high-priority recall | 80% |
| Reviewed high-priority recall | 70% |
| Numeric accuracy, automatic / reviewed | 89.47% / 94.44% |
| Citation completeness | 100% |
| Latest readable-label rerun runtime | 15.271 s |
| Paid tokens / cost ($2/$10 per million in/out) | 0 / $0 |
| Cached input / output tokens | 15,106 / 863 |
| Cache-equivalent cost | $0.03884 |

Reviewed application: 023 and 022 clear; 015 rejected; 019, 036 and 025 not
found by the fixed topic matching. No reviewed ID was borrowed from the old
run. The unchanged automatic score is not proof of semantic citation quality.

## Hand-check of recovered citations

Reviewed all 10 recovered changes (13 source citations), not just quote
substring presence. Every recovered quote is present in its cited chunk.
Semantic verdicts: **7 OK, 2 partial, 1 wrong**. Full chunk IDs and concise
reasons are in `retrieval_v3_citation_handcheck_2026-11-06.csv`.

For current transcript chunks below, `T3#nnnn` expands to
`JPM_2024Q3_2024-10-11_hf_kurry#nnnn`; `T2#nnnn` expands to
`JPM_2024Q2_2024-07-12_hf_kurry#nnnn`. `S3#0034` is
`JPM_8-K_2024-10-11_0000019617-24-000555_EX-99.2#0034`.
All change IDs below have prefix `JPM_2024Q3_system_`.

| Change | Topic | Current / prior chunk | Verdict | Reason |
|---|---|---|---|---|
| 140 | Consumer deposit balances | T3#0002 / T2#0013 | partial | Both chunks discuss deposit trends; current source supports stabilization, but not the later tailwind claimed. |
| 141 | Duration extension and NII | T3#0016 / T2#0034 | partial | Current source supports conditional NII neutrality; prior source expresses duration caution, not the specific risk/timing stance claimed. |
| 142 | Buybacks / capital return | S3#0034 / T2#0057 | wrong | Current citation is a repurchase-authorization footnote, not management commentary on valuation, patience, or repurchase pace. |
| 143 | Non-bank market makers and market structure risk | T3#0061 | ok | Current chunk explicitly discusses non-bank market makers, changing market structure, and regulatory-perimeter risk. |
| 144 | Dimon government service | T3#0053 | ok | Current analyst question directly concerns possible government service. |
| 145 | Private label credit card | T3#0082 | ok | Current analyst question directly raises private-label credit cards. |
| 146 | Year-end market liquidity and QT risk | T3#0063 | ok | Current analyst question explicitly addresses year-end liquidity and QT timing. |
| 147 | Non-bank market makers disrupting fixed income trading | T3#0060 | ok | Current analyst question directly addresses non-bank market makers and fixed-income disruption. |
| 148 | 2025 expense growth and investment priorities | T3#0012 | ok | Current analyst question asks about expense deployment and investment priorities for next year. |
| 149 | Preferred yield curve shape for NII | T3#0023 | ok | Current analyst question contrasts rate-cut and curve-shape scenarios for bank NII. |

Scope caveat: “ok” for the emerging questions and market-structure theme means
the cited current chunk supports the question/theme. It does not independently
establish absence from the entire previous-quarter transcript. The checks do
not relabel gold or modify reviewed pairs. In particular, 142 remains a
semantic recovery error despite passing literal quote validation; 140/141
have only partial support. They are reported, not silently removed to improve
scores. Topic similarity alone is not a sufficient semantic support test.

## Comparison against the 5 November full run — blocked (SUPERSEDED: resolved 9 November, see top of file)

James reports 35 material changes, 49% automatic recall and 54–59% reviewed
for the 5 November full run. The updated main docs corroborate those headline
figures, but **the corresponding output is not on the box in the locations
searched**. Searched run/output filenames, manifests, dated directories, and
archives under `/workspace`, `/home/box`, and `/tmp`, excluding raw data,
credentials, environment directories, and unrelated app data.

All located full-system `system_changes.csv` files in `wt-main`, `wt-b2`, and
`wt-v21` have 147 candidates and 30 material changes and identical hashes.
They are the older reference, not the requested 35-material 5 November run.
Other located outputs are retrieval v1/v2/v3. No 5 November run manifest or
35-material full output was found. File modification dates alone are not
sufficient provenance for a run.

**Loss count versus the 35: not computable until that exact full-run output
is supplied.** `retrieval_vs_full.csv` records a missing comparator and blank
loss count, not zero. No loss count from 18 October is carried forward.

Adopt rule remains “no full-run change lost at about $2.50/run.” Incremental
rerun cost is fine, but adoption cannot be established without the correct
reference, and the hand-check also exposes unsupported semantic recovery.
No adoption recommendation is made. Full outputs and the run manifest remain
local and ignored. Nothing was pushed; frozen gold and test-bank data were
not changed or opened.

### Delivery recheck (6 November, late evening EST)

Rechecked workspace outputs, manifests, dates, user uploads, box download
locations, and this bot's attachment filenames/schemas. The older system CSV
attachment is byte-for-byte identical to the 30-material full output. No new
5 November / 35-material full run was found. **Recount: still blocked; run not
found.** No 18 October substitute was used. The hand-check remains **7 OK,
2 partial, 1 wrong**; readable consensus labels do not change those verdicts.
All **67 tests pass**, including synthetic card-to-brief vendor/ticker tests.

## 7 November attachment verification and main-scorer check (SUPERSEDED: see top of file)

Merged `origin/main` at `bcd8329` (merge `5da62f4`). The supplied CSV
`01M6VFX22X630JJTCC9XK7ACAS.csv` was copied only to ignored local output
`outputs/JPM_2024Q3/full_run_2026-11-05_received_2026-11-07/system_changes.csv`.
**It has 147 candidates and 30 material changes, not 35.** Its SHA-256 is
`ace68d6216ec2aa76e458be568f50edf9698d2e1e905494ec451d09baf7ecf0d`;
it is byte-for-byte identical to the existing old full output. A filename or
teammate label cannot override this data/provenance mismatch.

The exact scorer from an ignored `git archive origin/main` snapshot was run
on the attachment, old system, B2 and v3, with main's frozen gold and reviewed
pairs. Scorer/gold/reviewed source files also match the merged branch exactly.

| Input | Material | Automatic recall | Reviewed recall | Auto numeric accuracy | Precision | Citations |
|---|---:|---:|---:|---:|---:|---:|
| Supplied “5 Nov” attachment | 30 | 33.33% (13/39) | 41.03–46.15% | 91.67% (11/12) | 43.33% | 100% |
| Older system | 30 | 33.33% (13/39) | 41.03–46.15% | 91.67% (11/12) | 43.33% | 100% |
| B2 | 66 | 35.90% (14/39) | 38.46–41.03% | 92.86% (13/14) | 21.21% | 100% |
| Retrieval v3 | 37 | 53.85% (21/39) | 53.85–53.85% | 89.47% (17/19) | 56.76% | 100% |

**Requested recount remains blocked.** Neither losses against the actual
35-material full run nor gold changes unique to v3 against that run can be
certified from the supplied 30-material file. CSV cells remain blank, not
zero. No comparison against the old file is presented as a substitute.

A separate attempt to reproduce main's documented full-run procedure from
saved full extractions reached narrative comparison, then stopped on an
LLM cache miss **before any API call**. It is not a completed full run and
was not relabelled as the 5 November artifact. No paid re-extraction was run.

### Pilot table audit

- `docs/pilot_runs.md` older-system column: material count, automatic and
  reviewed recall, automatic/reviewed numeric accuracy, high-priority recall,
  precision and citation completeness reproduce at the displayed rounding.
- B2 column: all those reported metrics reproduce, including 36% automatic,
  38–41% reviewed, 60% automatic / 70–80% reviewed high-priority recall,
  93% numeric accuracy and 66 material changes.
- Main scorer labeler agreement also reproduces: James/Aryan F1 0.4419,
  kappa 0.8690; An/gold F1 0.6364, kappa 1.0000.
- **5 November column cannot be verified**: the attachment does not reproduce
  its 35 material / 49% automatic / 54–59% reviewed figures. This is an input
  artifact mismatch, not evidence that the scorer's published figures are
  wrong. Its 90% high-priority and 16/18 numeric counts likewise remain
  unverified. Verification requires the actual separate run output.
- One additional discrepancy: recomputing the old system's top 12 with main's
  `brief.rank` and matcher yields **9/12** on gold (automatic and clear-review
  matching), versus **8/12** in the older-system pilot column. The historical
  rendered brief was not supplied, so this is explicitly a current-code
  reranking discrepancy, not a claim about the unseen historical brief.

### Cost and adopt verdict

The readable v3 rerun cost $0 paid (one cached narrative comparison; 15,106
input / 863 output tokens, $0.03884 uncached-equivalent at $2/$10 per million).
The prior v2 extraction setup records $2.40 paid or $2.76 including cached-call
replacement, not a measured fresh v3 cost. Do not equate a cheap reused run
with a proven sub-$2.50 cold run. **Do not adopt retrieval yet**: zero losses
against the correct full run is not demonstrated, and the semantic citation
hand-check remains **7 OK, 2 partial, 1 wrong**. Completeness of citation fields
is not the same as source support. No licensed values or transcript quotes
are included in these docs/CSV.
