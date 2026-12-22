# JPM 2024Q2 -> 2024Q3: notes on aryan.csv

## Disclosure

**The rows in `aryan.csv` were first drafted by an AI assistant (Grok Bot) from the source documents, before the labeling guide was read. On Oct 18, 2026 Aryan reviewed every row himself against labeling guide v1 and the sources and kept all rows without edits.**

- The draft was made from the source documents listed below and the proposal v2 §7 rules (the 11 categories, the bank materiality thresholds table and the subtype KPI templates).
- It was made **before the labeling guide (`labels/labeling_guide_v1.md`) was read**.
- It was made **without looking at any other labels** (an.csv, james.csv, gold.csv), pipeline outputs, briefs, change lists or B2 output.
- Field definitions come only from `labels/change_record_template.csv` and `docs/shared_formats.md`.
- After Aryan's review, every row's `source` is `human:aryan`.
- Every number was checked against the source text by script. Every quote in `notes` and in this file was checked word for word against the source text.

## Sources read

| Role | doc_id |
|---|---|
| 3Q24 earnings release | JPM_8-K_2024-10-11_0000019617-24-000555_EX-99.1 |
| 3Q24 financial supplement | JPM_8-K_2024-10-11_0000019617-24-000555_EX-99.2 |
| 3Q24 deck | JPM_8-K_2024-10-11_0000019617-24-000558_EX-99 |
| 3Q24 call transcript | JPM_2024Q3_2024-10-11_hf_kurry |
| 3Q24 10-Q (EaR, SCB, buyback authorization) | JPM_10-Q_2024-09-30_0000019617-24-000611_10-Q |
| 2Q24 release / supplement / deck | JPM_8-K_2024-07-12_0000019617-24-000446_EX-99.1 / _EX-99.2 ; JPM_8-K_2024-07-12_0000019617-24-000448_EX-99 |
| 2Q24 call transcript | JPM_2024Q2_2024-07-12_hf_kurry |
| 2Q24 10-Q (EaR) | JPM_10-Q_2024-06-30_0000019617-24-000453_10-Q |
| 3Q23 (YoY) | taken from the 3Q24 release, supplement and deck comparative columns |
| Category 1 consensus | WRDS I/B/E/S summary files (`raw/restricted/wrds`). Mean estimate at statpers 2024-09-19, the last snapshot before the Oct 11 release. These files are not manifest documents, so only the actual figure is cited. |

Supplement page numbers follow the supplement's own table of contents. Deck locations are slide numbers.

## Conventions used

- **Credit moves** (ACL ratio, card NCO rate) are filed under category **4**. **Capital, buyback, dividend and balance-sheet moves** are filed under category **10**. This follows the interim convention in shared_formats.md, which the labeling guide may change.
- Q3 card seasonality is compared YoY (proposal §7.1).
- Segment rule: a segment is material on a sign flip in YoY growth, a change in YoY growth of 10 pp or more, or (if it is at least 10% of revenue) a move of 10% or more.
- 2Q24 included significant items: the $7.9B Visa gain, the $1.0B Foundation donation and $546mm of securities losses. These are recorded once, as row 024 (category 11 comparability). QoQ moves that come only from them are not listed separately.

## Borderline calls for Aryan

1. **001-003, category 1 vs consensus.** They depend on using I/B/E/S, which is outside the document set. Revenue (002) clears the 2% threshold only on the reported basis (+2.1%). The I/B/E/S SAL definition is unverified.
2. **007-008, informal 2025 NII and expense framing.** These are filed as category 2 "initiated", but management said formal guidance would come next quarter. They could be dropped, or moved to category 6.
3. **011, NII ex-Markets +2.2% QoQ.** Just over the threshold.
4. **014, ACL ratio +5 bp.** Exactly at the threshold.
5. **018-020, segment YoY flips.** CCB revenue: the 2Q24 YoY growth had a First Republic base effect. CCB net income: -10.7 pp, at the threshold. AWM net income: a mechanical flip while revenue hit a record.
6. **023, earnings-at-risk.** Filed as category 10 (balance sheet / duration). It could also be category 4.
7. **024, notable-item row.** Category 11 and direction `disappeared` are judgment calls, because the proposal has no notable-item category.
8. **026-028, tone shifts.** Deposits, geopolitics and the IB pipeline could be read as same-meaning rewording.
9. **029, direct lending stance.** The transcript reads "$20 million", probably a transcription error for $20 billion.
10. **030, Office CRE disappearance.** Inferred from the absence of an Office call-out in the 3Q24 deck and call.
11. **035, Dimon government-service question.** New, but not financial.

## Considered and not listed (below threshold or covered elsewhere)

- **Expense -5% QoQ and overhead ratio 47% -> 52%.** Driven by the 2Q24 Foundation donation and Visa gain. Ex those items, expense was about -0.7% QoQ.
- **Noninterest revenue QoQ ex notable items:** about -4.9%, just under 5%.
- **Revenue -15%, net income -29% and EPS -29% QoQ:** covered by row 024.
- **NIM QoQ:** -4 bp. **NII YoY:** +3%. **Total Markets YoY:** +8%. **Fixed Income Markets:** flat.
- **Firm NCO rate QoQ:** -6 bp. **Provision QoQ:** +2%, still a reserve build (no flip). **Nonaccrual loans:** +4% QoQ.
- **CET1:** flat at 15.3%. **SLR:** 6.1% -> 6.0%. **Average loans and deposits:** +1% QoQ. **CCB average deposits:** -1.8% QoQ.
- **Noninterest-bearing deposit mix:** period-end -1.0 pp QoQ but average -0.7 pp. Not listed; Aryan may want to add it under category 10.
- **SCB 2.9% -> 3.3% and the $30B buyback authorization:** both announced June 28 (in the 2Q24 period). In 3Q24 they were only affirmed or took effect.
- **Card NCO ~3.4% FY2024 guide:** reaffirmed. Reaffirmations are not listed as changes under §7.1.
- **Category 9 (internal tension):** none found.

## Abstentions

None. Transcripts exist for both quarters, so categories 6-9 are eligible. No bank-line consensus (NII, NIM, provision) exists, so category 1 covers only EPS, revenue and pre-tax income.

## Licensing

Several rows (for example 007-008 and 025-035) quote the licensed call transcript (hf_kurry). Under shared_formats §4, keep this file in the private repository only.

## Extended file: `aryan_extended.csv`

This is a second copy made at Aryan's request, so that every reviewed candidate can be seen in one place. **`aryan.csv` is unchanged and remains the proposed gold list.**

- **Rows 001-035** are identical, byte for byte, to `aryan.csv`.
- **Rows 036-046** are the items listed above under "Considered and not listed", added back as excluded candidates. On each of them:
  - `source` = `human:aryan` (originally `human:aryan (AI-drafted, excluded-candidate: <reason>)`; the reason is kept in `notes`)
  - `material` = `false`
  - `confidence` = `low`
  - `notes` starts with "EXCLUDED CANDIDATE (not material / borderline; not in aryan.csv)"
- Like the rest of the file, these rows were AI-drafted under the same rules: no labeling guide, no other labels, no outputs, no B2. Every number and quote was checked by script against the sources, and Aryan reviewed these rows along with the rest on Oct 18.

| id | Item | Reason |
|---|---|---|
| 036 | Expense -5% QoQ (about -0.7% ex the 2Q24 Foundation donation) | one-off driven |
| 037 | Managed overhead ratio 47% -> 52% | one-off driven |
| 038 | Noninterest revenue QoQ ex notable items, about -4.9% (labeler calculation) | below threshold (borderline) |
| 039 | NIM QoQ -4 bp | below threshold |
| 040 | Firm NCO rate QoQ -6 bp | below threshold |
| 041 | Provision +2% QoQ, still a build | below threshold |
| 042 | CET1 flat at 15.3% | below threshold |
| 043 | Noninterest-bearing deposit mix -0.7 pp average / -1.0 pp period-end | below threshold on average basis (borderline) |
| 044 | SCB 2.9% -> 3.3% | already announced Q2 |
| 045 | $30B buyback authorization | already announced Q2 |
| 046 | Card NCO ~3.4% FY2024 guide | reaffirmed |

**How the code treats it.**
- `read_changes` and the JSON Schema accept the file (46 rows).
- `evaluation/score.py` drops rows with `material=false` (`_usable`) in both scoring and the agreement check. Scoring or comparing `aryan_extended.csv` therefore gives the same result as `aryan.csv`: 35 usable rows.
- The file does not break the scorer, but it adds nothing to recall or kappa. Use `aryan.csv` for gold and agreement.
- `source` is not parsed by the code, so the long source strings are harmless.
