# Pilot runs

Counts only. The run outputs themselves (`outputs/`) stay out of git because they contain I/B/E/S values and transcript quotes (see `.gitignore` and `docs/data_licensing.md`).

The run tables below are validation and output counts. Scores against the reconciled gold list (1 November) are in the last section.

## JPM 2024Q3

| | 16 Oct | 18 Oct (full run) | 18 Oct (rebuilt) |
|---|---|---|---|
| Code | skeleton, interim chunker and concept map | An's concept map, Aryan's chunker | + deck/call guidance merged |
| Extraction | `claude-sonnet-5-5` | `claude-sonnet-5-5`, fresh | reused from the 18 Oct run (`--reuse-extraction`) |
| Runtime | | about 30 min (10:47-11:17 EDT) | seconds |
| LLM calls / tokens | | 39 calls: 34 logged (399k input, 278k output) + 5 cut off at the 16k output cap (~102k input estimated, 80k output) | 1 call, from cache |
| Cost at list price ($2 / $10 per M tokens) | | **about $4.60** (corrected 24 Oct; earlier quoted as $3.60, which left out the 5 cut-off calls) | $0 |
| Numbers matching XBRL (`verified_xbrl`) | 105 | 111 | 111 |
| Definition differences (`definition_gap`) | 18 (counted as mismatches then) | 15 | 15 |
| Genuine XBRL mismatches | | 0 | 0 |
| Candidate changes | | 142 | 138 |
| Material candidates | | 35 | 32 |
| Brief items (cap 12) | | 12 | 12 |

Notes on the 18 Oct brief:

- **Full run:** 3 of the 12 items were duplicates. JPM gave its FY2024 NII, NII ex-Markets and adjusted expense guidance in both the deck and the call, and each was recorded twice. A further 2 items (Corporate revenue QoQ, efficiency ratio QoQ) came from Q2 2024's one-off Visa gain.
- **Rebuilt:** duplicates merged (one record, citations from both documents). Three items still come from the Q2 Visa gain (Corporate revenue QoQ, efficiency ratio QoQ, noninterest income QoQ), so 9 of 12 items are valid Q3 changes. Next fix: notable items (pipeline README, known limits).
- **Rebuilt again, 18 Oct evening** (notable items, same saved extraction, $0): the three Visa-gain items leave the brief. With the Q2 significant items taken out, noninterest income is -4.4% QoQ (rule: 5%), expense -0.7%, efficiency ratio -6 bp, Corporate revenue +9.2% (rule: 10%); all flagged `notable item`, none material. A second fix stopped the value table dropping a figure printed at two precisions ($22,565mm and $22.6bn) as a conflict, which restored Q3 expense and net income: net income vs consensus (+12.7%) now appears. 147 candidates, 30 material, 12 brief items, all 12 valid Q3 changes (Corporate revenue +97% YoY is the weakest). Buybacks now compare gross with gross (+19.6%, $6.4bn vs $5.3bn); the earlier +12.8% compared Q3 net with Q2 gross.
- 5 of the 39 calls in the full run hit the 16,000-token output limit and were split and retried. They were logged without usage (the cut-off error is raised before usage is read), so the first cost figure ($3.60) missed about $1.00 of them. Fixed on 24 Oct: cut-off calls now log the output cap and their input count. Shorter extraction output is the main cost lever.
- **Reference for the retrieval comparison:** `outputs/JPM_2024Q3/` holds the full-document run, rebuilt with the 18 Oct evening fixes (same extraction as the 10:47 run): `system_changes.csv` (147 candidates, 30 material), `extracted_2024Q3.json`, `extracted_2024Q2.json`, `validated_2024Q3.json`, `system_value_table.csv`, the `docs*.json` document lists, and `usage_full_document_run_2026-10-18.csv` (the run's 39 token-log rows).

## JPM 2024Q3: baseline B2 (plain prompt)

One call with the documents and `prompts/b2_naive_v1.md` ("What changed materially this quarter? Cite sources."), then one call converting the answer to the change-record format. No 10-Q, as in the system's extraction. Run record per run: `outputs/JPM_2024Q3/b2_input_manifest.json`. Counts only; B2's score against the gold list is in the last section.

| | 24 Oct, first run (archived in `b2_run_2026-10-24/`) | 24 Oct, rerun (current) |
|---|---|---|
| Documents | 8: release, supplement, deck, transcript for 2024Q3 and 2024Q2 | 12: the same plus 2023Q3 (year-ago); none missing |
| Input | 187k tokens | 291k tokens (counted before sending; nothing truncated) |
| Model | `claude-sonnet-5-5`, Anthropic API | `claude-sonnet-5-5` (confirmed as served), Anthropic API |
| Runtime | about 1.5 min | about 2 min (38 s answer, 78 s conversion) |
| Tokens (both calls) | 192k input, 17k output | 298k input, 21k output, plus a first conversion attempt cut off at the 16k output cap (6k input) |
| Cost at list price ($2 / $10 per M tokens) | about $0.56 | about $0.81, about **$0.98** with the cut-off attempt |
| Changes / uncited claims | 47 / 3 | 66 / 1 |

The `est_cost_usd` in both manifests ($0.83 and $1.21) was computed at $3 / $15 per M tokens; the prices above match the system's figure. `baselines/b2.py` now uses $2 / $10 (29 Oct).

## JPM 2024Q3: scores against the gold list (1 November)

Gold: `labels/JPM_2024Q3/gold.csv`, 39 material changes (10 high priority), reconciled from James's and Aryan's v2.1 labels (`labels/JPM_2024Q3/disagreements.md`). Scored with `evaluation/score.py`; misses from `evaluation/diagnose.py`.

| | System (18 Oct full run, rebuilt) | B1 (data only) | B2 (24 Oct rerun) |
|---|---|---|---|
| Recall, all 39 | 33% (13) | 15% (6) | 36% (14) |
| Recall, 10 high-priority | 70% (7) | 20% (2) | 60% (6) |
| Numeric accuracy, matched figures | 83% (10 of 12) | 83% (5 of 6) | 93% (13 of 14) |
| XBRL-verified / source-only | 2 of 3 / 8 of 9 | 2 of 3 / 3 of 3 | 0 of 0 / 13 of 14 |
| Citation completeness | 100% | 100% | 100% |
| Precision, first pass | 43% (13 of 30 material) | 67% (6 of 9) | |
| Brief items on the gold list | 8 of 12 | n.a. | n.a. |

- **B2** (scored by Aryan, 1 November; rechecked by James) does about as well as the system: slightly higher recall and numeric accuracy, fewer high-priority changes, no ranked brief.
- **Numeric mismatches (system):** neither is a wrong figure. Buybacks: gross repurchases ($6.36bn vs $5.32bn) against gold's net ($6.0bn vs $4.9bn). IB fees: the firm-wide line against gold's CIB segment line. Three guidance rows first scored as mismatches because the scorer did not read the unit `usd billions`; fixed on 1 November.
- **Why the system misses gold changes:** of 39, 8 in the brief, 5 found and material but ranked below the 12, 11 found but judged not material (mostly segment results and segment ratios, for which the system has no materiality rule), 15 not paired by the scorer (9 of them earnings-call items). *Corrected 3 Nov:* a hand check found the system lists 3 of those call items clearly and 2 plausibly in other words; the scorer's word-overlap match missed them. The full run already reads whole transcripts.
- **Next fixes:** the segment rule (labeling guide 4.2) in the system's materiality step, and reviewed matches for the call items. Done 5 November: see the next section.

The results note for Stuart (2 November) is `docs/results/JPM_2024Q3_first_results.pdf`. Retrieval v2's comparison with the full run is on `aryan/retrieval-extraction` (`outputs/JPM_2024Q3/retrieval_v2_vs_full.md`).

## JPM 2024Q3: rescore after the segment rule (5 November, before 9 November)

Same 18 Oct extraction (`--reuse-extraction`, narrative comparison from the cache): $0, no API calls. Same gold list (39, frozen until 9 November). Run kept apart from the shared reference run: `outputs/JPM_2024Q3/run_2026-11-05_segment_rule/` (`run_pair --out-dir`). B2 is not rerun, only rescored. Scored with `--reviewed labels/JPM_2024Q3/reviewed_matches.csv`.

What changed in the system (general rules, none written for a gold row):

- **Segment rule** (guide 4.2, `compare.segment_total_test`): a segment's total revenue or net income is material if the segment is at least 10% of firm revenue and moves 10% or more, or, year on year, if its YoY growth changes by 10 pp or more or flips sign (the prior quarter's YoY growth comes from the prior quarter's own documents). A segment's own ratio or balance (NCO rate, ACL ratio, NIM, efficiency, loans, deposits) uses the firm-wide rule. Any other line reported for a segment (segment NII, fees, expense, AUM, sub-segment revenue) is listed but never material.
- **KPI variants take the base KPI's rule:** NII ex Markets uses the NII rule, as the guide's own example does for net yield ex Markets.
- **Segment names:** `AWM` and `Asset & Wealth Management` are one segment; one series printed under two segments (card NCO rate on the CCB and Card Services pages) is kept once.
- **Buybacks on the release's basis** (An's concept map v1.1 draft): both quarters as each quarter's release states them; for JPM, net of employee issuance: $6.0bn vs $4.9bn (+22.4%), where the system used gross from the supplement before ($6.36bn vs $5.32bn).
- **IB fees:** no change. The system already uses the firm-wide income-statement line (XBRL-checked), the v1.1 basis; gold row 012 uses CIB's figure (see `labels/JPM_2024Q3/disagreements.md`).

What changed in the scorer:

- With the same `kpi`, the two rows must name the same segment. Before, "Net income - CIB" could pair with Corporate's net income. Labeler agreement is unchanged (James vs Aryan F1 0.44, kappa 0.87; An vs gold F1 0.64, kappa 1.0). On the 2 Nov run, recall is unchanged (33%) but numeric accuracy is 92% (11 of 12) instead of 83%, because gold 012 (CIB IB fees) now pairs with the system's CIB row rather than the firm-wide one.
- Reviewed matches: 7 call pairs marked by James and Aryan (they differed on gold 022; An decided clear, 5 Nov), and one automatic pair rejected (gold 015; James and Aryan). Recall with reviewed matches is a range: clear pairs only, then plus plausible pairs. A pair counts only on a run whose output has that topic: ids are not carried across runs (fixed 6 Nov).

| | System, 2 Nov | System, 5 Nov | B2 (24 Oct rerun) |
|---|---|---|---|
| Material changes listed | 30 | 35 | 66 |
| Recall, automatic | 33% (13) | **49% (19)** | 36% (14) |
| Recall, with reviewed matches | 41-46% (16-18) | **54-59% (21-23)** | 38-41% (15-16) |
| High-priority recall, automatic | 70% | 90% | 60% |
| High-priority recall, reviewed | 70-80% | 80-90% | 70-80% |
| Numeric accuracy, automatic | 92% (11 of 12) | 89% (16 of 18) | 93% (13 of 14) |
| Numeric accuracy, reviewed (clear pairs) | 92% | 94% (16 of 17) | 93% |
| XBRL-verified / source-only, automatic | | 2 of 3 / 14 of 15 | |
| Precision, first pass | 43% | 54% (19 of 35) | 21% |
| Citation completeness | 100% | 100% | 100% |
| Brief items on the gold list | 9 of 12 (8 with the 1 Nov matcher) | 9 of 12 | n.a. |

The 2 Nov column is rescored with the corrected matcher, so it differs from the results note (numeric 83%, brief 8 of 12 there). The brief count did not improve: the 9th item on the 2 Nov run is gold 012, which the corrected matcher pairs with the system's CIB fee row (Aryan's check, 7 Nov).

**Remaining errors, system 5 Nov** (all 39 gold changes, lower bound):

| Of the 39 | Count | Gold rows | Cause |
|---|---|---|---|
| Found (clear) | 21 | | 9 in the brief, the rest ranked below the brief's 12 |
| Plausible call pairs | 2 | 025, 036 | Overlapping, but the output describes a narrower or different change |
| Automatic pair rejected | 1 | 015 | Gold row is Banking & Wealth Management revenue, a line inside CCB; the system row is CCB's total revenue |
| Call changes truly missed | 4 | 021, 024, 038; 037 | 021, 024, 038: both quarters' statements were extracted, but the comparison step did not list a change (it listed 12, none removed by the quote check). 037 (office CRE no longer called out): not extracted from the Q2 call |
| Numbers never extracted | 6 | 016, 017, 018, 028, 031, 039 | Implied 4Q24 guidance points, CCB deposit margin, card ACL ratio, Card Services average loans, earnings-at-risk: not in the extraction for either quarter |
| Segment KPI without both quarters | 3 | 029, 030, 032 | CCB NCO rate extracted for Q3 only; CIB average client deposits and AWM average loans not extracted; the scorer pairs them with the firm-wide line, which is not material |
| No rubric rule the system can apply | 2 | 002, 003 | Card NCO rate YoY is a `no rule:` gold row; Equity Markets revenue is a line inside CIB under the segment rule, but gold lists it as a firm-wide line |

Numeric mismatches: automatic 2 of 18, gold 012 (IB fees: firm-wide $2,231mm in the system, CIB's $2,267mm in gold; a definition difference) and gold 015 (the wrong pair above). With gold 015 rejected, gold 012 is the only one (16 of 17, 94%). The automatic high-priority figure (90%) still counts gold 015; the reviewed figure does not.

Other observations for the error review:

- **Ranking:** Corporate segment revenue (+97% YoY) and net income (+123% YoY) now rank 8th and 11th in the brief. Corporate is under 10% of revenue; both pass on the YoY growth change, which is large because Corporate swings with one-off items. Gold lists neither.
- **System rows not in gold that pass a 4.2 rule** (gold review after 9 Nov): CCB total revenue YoY (growth flips sign, -3.1% after +2.7%), Corporate revenue and net income YoY, AWM period-end deposits and loans QoQ, net income vs consensus (+12.7%).
- **What would move recall most:** extraction coverage for bank-specific lines (the 6 numbers and the 3 segment KPIs, a paid re-extraction), and the narrative comparison listing every topic present in both calls (one paid call). Neither has been run.

## USB 2024Q3: first unseen development bank (11-12 November)

USB 2024Q3 against 2024Q2 and 2023Q3, run once on the code at `766ad53` after both label sets were pushed. **No fix may be made because of USB errors** (agreed 10 November); a fix inspired by it has to be checked on another bank. No single answer key yet: the system is scored against An's and Aryan's sets separately (`labels/USB_2024Q3/agreement.md`: F1 0.79 between them with hand-matched pairs, kappa 1.0).

Full run: 117 candidates, 42 material, 12 brief items; about $3.00 at list price ($2 / $10 per M tokens), 40 model calls. It was paused once and resumed from the cache. B1: 26 candidates, 3 material.

| Against | An's set (19) | Aryan's set (29) |
|---|---|---|
| Recall, automatic | 53% (10) | 34% (10) |
| Recall, with reviewed matches | **74% (14)** | **52% (15)** |
| High priority, automatic / reviewed | 2 of 4 / **3 of 4** | 2 of 6 / **5 of 6** |
| Numeric accuracy | 86% (6 of 7) | 88% (7 of 8) |
| Brief items on the set (of 12) | 1 | 1 |
| B1 recall | 11% | 7% |

Reviewed matches (`labels/USB_2024Q3/reviewed_matches.csv`, James, 12 November, single reviewer): the $5B buyback authorization (the system records it as new guidance), the FY2024 noninterest income and expense guides (the system leaves them as "wording changed, human review"), deposit pricing, and the operating leverage outlook. A 2025 loan-growth row was judged a different change from the labels' muted loan demand.

What USB shows:

- **The brief is the weak point.** 11 of its 12 items are guidance rows, and the $5B buyback authorization appears as five separate rows worded differently. Guidance duplicates are merged only when the figures match, and guidance ranks first. Not seen on JPM.
- **Recall is in line with JPM** (54-59% reviewed there), between the two labelers' sets.
- **Category conventions differ** between the system and the labels for new authorizations (guidance vs capital) and qualitative guidance (wording changed vs narrowed or lowered), so automatic matching undercounts.
- **One label against the rubric:** Aryan's EPS beat ($1.03 vs $0.99): the rule is 3% or $0.05, whichever is larger, so a $0.04 gap is in line, as the system says.

## Brief fix for repeated guidance, checked on BAC 2024Q3 (16 November)

USB showed the brief filled with guidance repeated in different words. The fix is general and changes only the brief's ranking, so recall, precision and numeric scores cannot change (`pipeline/brief.py`):

- One brief slot per guided KPI; repeats move to the appendix.
- At most 4 guidance items in the top 12.
- Among guidance: guidance on NII, expense or credit first (rubric 4.7 treats changes to it as high priority); then changed figures, then new items, then wording changes.

Checked on a development bank other than USB, as agreed with Stuart on 13 November. **BAC 2024Q3** (one full run on Stuart's key, $5.24; 129 candidates, 30 material): the brief had 9 guidance items, NII three times; after the fix it has 4, no repeats, and keeps the expense and NII guidance, with 8 other changes (segments, deposits, dividend, a tone shift). BAC has no answer key, so this checks the brief's make-up, not recall. **JPMorgan** (rerun from the cache, $0): change list, scores (49% automatic, 54–59% reviewed) and the 12 brief items (9 on the answer key) unchanged. **USB was not used.**

Still open: a small segment's large swing (JPM's Corporate, BAC's All Other) ranks high in the brief; not changed, to avoid tuning to these banks.
