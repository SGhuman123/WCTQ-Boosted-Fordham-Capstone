# JPM 2024Q3: reconciliation of the v2.1 label sets

Started 31 October 2026 (James). Reconciled by James and Aryan over text; the result is `gold.csv`.

## The two label sets

| File | Labeler | How it was made |
|---|---|---|
| `james_v2.csv` (on `main`, 33a2361) | James | Drafted with GitHub Copilot under rubric v2.1, starting from James's v1 labels (`james.csv`) and the source documents; Copilot kept away from `outputs/` and other labels. Not reviewed row by row by James before the agreement run; reviewed by him on 2 Nov, after gold was built, with no changes (first row's notes) |
| `aryan_v2.csv` (branch `aryan/labels-v2.1`, 495e104) | Aryan | AI-assisted draft under rubric v2.1, reviewed by Aryan (commit messages). The tool was given the rubric, the source documents and Aryan's v1 labels (`aryan.csv`), and nothing from `outputs/` (Aryan, 31 Oct). Aryan himself had seen the B2 output before labeling, since he ran it |

AI-assisted labeling was approved by the client on 31 October (rubric Section 2, point 6).

## Agreement before reconciling

`python -m wctq_pipeline.evaluation.score --agreement labels/JPM_2024Q3/james_v2.csv labels/JPM_2024Q3/aryan_v2.csv`

| Measure | Result | Target |
|---|---|---|
| Material rows | James 51, Aryan 35 | |
| Matched by the scorer | 19 (2 on topic words) | |
| F1 on which changes are listed | 0.44 | 0.7 |
| Kappa on category (matched rows) | 0.87 | 0.6 |

Sources of the gap: (1) earnings-call changes both sets list in different words, which the scorer's word-overlap match does not pair; (2) lines inside a business segment (segment NII, sub-segment revenue, segment fees, card KPIs): 13 of James's 32 unmatched rows, which the rubric's segment rule (Section 4.2) does not settle.

## Rule decisions (one round of tightening)

| # | Question | Decision | Rubric change |
|---|---|---|---|
| R1 | Do lines inside a segment count under the segment rule? | **Agreed 31 Oct (James, Aryan):** only a segment's total revenue and net income, plus a segment's own KPI if it passes the firm-wide threshold for that KPI; sub-lines inside a segment do not count | 4.2, Segments row (commit on `main`) |
| R2 | When both sets list the same call change in different categories (6 vs 8), which wins? | **Agreed for the six pairs below:** 6 (tone shift) unless the analyst question itself was new this quarter (8). Pairs e and f: neither side marked the question as new, so 6 by default (1 Nov) | None; applies the existing Section 5 narrative table |

## Same change, different words (agreed 31 Oct)

| | James | Aryan | Same change? | Category |
|---|---|---|---|---|
| a | Deposit balance outlook | Deposit balance outlook improves | Yes | 6 (both) |
| b | Consumer spending and card health | Consumer tone | Yes | 6 (both) |
| c | Repo spike and reserve levels | End of QT, September repo spike | Yes | 8 (both) |
| d | Acquiring private-label card portfolios | Appetite for portfolio acquisitions | Yes | 8 (both) |
| e | Private-credit opportunity | Direct lending / private credit stance | Yes | 6 (R2 default) |
| f | Loan growth and investment-banking pipeline conversion | IB pipeline tone | Yes | 6 (R2 default) |

With these six pairs, 25 changes are on both lists: F1 = 0.58 (precision 25/35, recall 25/51), before the segment rule and the row decisions.

## Row decisions

Each person judged the other's unmatched rows; Aryan also judged the 9 matched rows that differed. The full decision and rubric reason for every row are in the two sheets:

- `reconcile_sheet.csv`: James's half (decisions on Aryan's 10 unmatched rows; drafted with Copilot)
- `reconcile_sheet_aryan.csv`: Aryan's half (decisions on James's 26 unmatched rows and the 9 differing matched rows), returned 1 Nov

Neither side disputed the other's calls, so they stand as made.

| Group | Rows | Outcome |
|---|---|---|
| Matched, identical on category, priority and driver | 10 | Kept as labelled |
| Matched, differing | 9 | Kept with Aryan's call on the differing field: Equity Markets revenue and IB fees (CIB) move to category 4 as firm-wide lines (Section 5); 4 driver changes, 3 priority changes |
| Same change, different words (pairs a to f) | 6 | Kept once each; categories as in the table above |
| James only | 26 | 7 kept, 19 dropped. Dropped: 10 lines inside a segment (R1); 3 restated detail of guidance or the EPS beat (4.4); 2 call items not new or already covered (4.3); provision and dollar NCOs below or outside the 4.2 rules; CCB average deposits below 2%; NCO rate YoY (no rule) |
| Aryan only | 10 | 7 kept, 3 dropped: implied 4Q24 outlook (not a new KPI, duplicates guidance), CEO geopolitical tone (release wording, not a changed call tone), capital-return tone (no distinct policy shift) |

Corrections made while keeping rows:

- James's "Net charge-off rate (firmwide)" QoQ (1.35% vs 1.47%) used CCB's figures, not the firm's (0.65% vs 0.71%): kept as "Net charge-off rate - CCB", category 3 (Aryan's reason).
- CIB average client deposits, Card average loans and AWM average loans: category 10 to 3, as segment lines that pass the firm-wide 2% rule.

## The answer key

`gold.csv`: **39 material changes**, 10 high priority and 29 normal; driver 25 external, 14 company. By category: 1: 3, 2: 5, 3: 12, 4: 6, 6: 5, 7: 1, 8: 4, 10: 3. Of each labeler's material rows, 32 of James's 51 and 32 of Aryan's 35 are in it.

Built from the two sheets on 1 November; `change_id` is `JPM_2024Q3_gold_NNN`, `source=gold`.

## Third labeler (An, added 2 Nov)

`an_v2.csv` (main, dda5dbd): labelled separately under rubric v2.1 with an AI tool under An's direction, kept away from `outputs/`, the other labels and `gold.csv`; An reviewed every row (first row's notes). 27 material rows. Not used to build `gold.csv`.

| Against | F1 on which changes | Kappa on category |
|---|---|---|
| `gold.csv` | 0.64 (21 matched) | 1.00 |
| `james_v2.csv` | 0.51 | 0.88 |

The gap with gold is coverage: 18 gold changes are not in An's set, and 6 of An's are not in gold. To review this week.

## Reviewed matches with system and B2 output (5 Nov)

`reviewed_matches.csv`: pairs between gold and an output's rows that the scorer's word match does not pair, checked by hand (2 Nov minutes). James marked them on 2 Nov (presented as the hand check), Aryan on 4 Nov (`call_pairs_review_aryan.csv`, his reasons copied in).

| Gold | Output row | James | Aryan | Final |
|---|---|---|---|---|
| 019 Non-bank market makers in fixed-income trading | system: Competition from private-venue market makers | clear | clear | clear |
| 023 Acquiring private-label card portfolios | system: Private label credit card | clear | clear | clear |
| 022 Repo spike and reserve levels | system: Year-end market liquidity and QT risk | clear | plausible | clear (An, 5 Nov) |
| 036 Forward tone on results | system: NII trajectory and over-earning | plausible | plausible | plausible |
| 025 Loan growth and IB pipeline conversion | system: Investment banking / capital markets conditions | plausible | plausible | plausible |
| 020 Deposit balance outlook | B2: Deposits: consumer deposits near trough | clear | clear | clear |
| 036 Forward tone on results | B2: Credit outlook: results somewhat challenged | plausible | plausible | plausible |
| 015 Banking & Wealth Management revenue - CCB | system (5 Nov run): Segment revenue - Consumer & Community Banking | rejected | rejected | rejected |

The last row is an automatic pair from the 5 Nov run: the scorer paired them on the KPI key, but gold's row is a line inside CCB (-11% YoY) and the system's is CCB's total revenue (-3.1% YoY).

## Questions for the next gold version (after 9 November)

Gold stays frozen until the 9 November score is out (task split 3 Nov, section 2). Each item below is a proposal; it changes gold only once James and Aryan agree, and both scores are then reported.

| Gold | Question | Proposal |
|---|---|---|
| 016, 017 (James and Aryan agree, 5 Nov) | Implied 4Q24 guidance (NII ex Markets ~$22.1bn, adjusted expense ~$23.0bn). Kept as "both" rows, but Aryan's matching rows (aryan_007, aryan_008) were about early-2025 framing against consensus, not the implied 4Q24 point. The same kind of row was dropped elsewhere as restated detail (4.4): james_018 (implied 4Q24 total NII) and aryan_009 (outlook slide adds implied 4Q24 figures) | Drop 016 and 017 under 4.4 after 9 November, as for james_018 and aryan_009 (the implied quarter is arithmetic from the FY guidance, rows 001 and 013). Separately decide whether the early-2025 framing is its own change (An has the same open question: an_034, an_035) |
| 015 | Banking & Wealth Management revenue (a line inside CCB, high priority) conflicts with R1 (sub-segment revenue is not a segment change) | Drop under R1, or record why it is an exception. CCB's total revenue YoY, which flips sign (-3.1% after +2.7% in 2Q24) and is not in gold, would take its place under 4.2 |
| 012 | IB fees: gold uses CIB's figure ($2,267mm, +31% YoY); concept map v1.1 (An's draft) sets the firm-wide line ($2,231mm, +29.6%) as the basis, with the CIB headline in notes | James: firm-wide, as v1.1 proposes. Move gold 012 to the firm-wide figure once v1.1 is final |
| 002 | Card NCO rate YoY is a `no rule:` row | Write the rule (for example NCO ratio 25 bp YoY) into v2.2, or drop |
| 003 | Equity Markets revenue (CIB) is listed as a firm-wide line (category 4), but under R1 it is a line inside CIB | Decide whether a firm's Markets sub-lines count when the bank reports Markets only in one segment |
| (new) | 5 Nov system rows that pass a 4.2 rule but are not in gold: CCB total revenue YoY (sign flip); Corporate revenue and net income YoY; AWM period-end deposits and loans QoQ; net income vs consensus (+12.7%) | Review each under 4.1 to 4.4 |

## An's review: an_v2.csv against gold (5 Nov)

Gold stays frozen until the 9 November score (task split 3 Nov, section 2). Every "gold gap" below is a **proposal** for the next gold version; it changes gold only once James and Aryan agree.

**Matching by hand.** 22 of An's 27 material rows are in gold (scorer: 21). The extra hand match is a call pair the scorer misses on direction: an_037 and an_038 say `shift`, gold_025 and gold_024 say `emerged` (see "Other issues"). By hand: F1 0.67 (precision 0.81, recall 0.56), still below the 0.7 target. So **17 gold changes are not in An's set, and 5 of An's are not in gold** (the 18 + 6 in the agreement note count the scorer's pairing).

**Verdicts.** Mine = gap in An's set. Gold = gap in gold (proposal). Rubric = the rubric does not settle it.

### Gold changes not in An's set (17)

| Gold | Change | Verdict | Reason |
|---|---|---|---|
| 003 | Equity Markets revenue (CIB) +27% YoY | Rubric | Already listed: Markets sub-line inside CIB under R1. An judged firm-wide Markets (+8%, an_022) instead |
| 015 | Banking & Wealth Management revenue (CCB) -11% YoY | Gold | Already listed: sub-line inside CCB, excluded by R1. CCB total revenue (an_027) should replace it |
| 016 | Implied 4Q24 NII ex Markets | Gold | Already listed: restated detail of FY guidance (4.4) |
| 017 | Implied 4Q24 adjusted expense | Gold | As 016 |
| 018 | CCB deposit margin -12 bp QoQ | Rubric | `no rule:` row. R1 counts a segment KPI only at a firm-wide threshold, and there is no firm-wide deposit-margin rule (nearest: deposit cost 10 bp) |
| 021 | Consumer spending and card health tone | Mine | Missed call change; James and Aryan both found it (pair b) |
| 022 | Repo spike and reserve levels | Mine | Missed new question (pair c) |
| 023 | Acquiring private-label card portfolios | Mine | Missed new question (pair d) |
| 027 | Card NCO rate -26 bp QoQ | Rubric | I applied guide Section 6 (Q3 card: YoY row only, an_013 false). Gold applied v2 7.1 (exclude only moves that match the year-ago pattern; 3Q23 rose 8 bp). The two rules conflict: v2.2 should keep one |
| 028 | Card ACL ratio +31 bp QoQ | Mine | Segment KPI passing the firm-wide 5 bp rule (R1) |
| 029 | CCB NCO rate -12 bp QoQ | Mine | Segment KPI passing 10 bp (R1); the seasonality question in 027 also applies, since CCB includes Card |
| 030 | CIB average client deposits +3% QoQ | Mine | Segment KPI passing 2% (R1) |
| 031 | Card average loans +3% QoQ | Mine | As 030 |
| 032 | AWM average loans +2% QoQ | Mine | As 030 |
| 037 | Office CRE charge-offs no longer called out | Mine | Missed topic disappearance (category 7) |
| 038 | CCB deposit margin normalization path (new question) | Rubric, leaning mine | an_036 cites the same Saul Martinez exchange inside the deposit-outlook tone row; gold splits it into 020 and 038. Separate rows if the 2 to 2.5% margin anchor is new information |
| 039 | Earnings-at-risk falls ($2.8B to $2.1B) | Rubric | `no rule:` row from the 10-Q; category 4 vs 10 already debated |

Totals: mine 9, gold 3, rubric 5.

**Main finding:** 6 of my 9 misses (028 to 032, plus 029) come from one rule. My notes read 4.2 as "segment total revenue and net income only". R1 (31 Oct) also counts a segment's own KPI that passes the firm-wide threshold. The agreement gap is mostly this one reading, not scattered misses. Rubric v2.2 should state R1 in 4.2 with two examples (Card average loans, Card ACL ratio).

### An's changes not in gold (5)

| An | Change | Verdict | Reason |
|---|---|---|---|
| 001 | Provision +125% YoY | Rubric | Credit rule is QoQ only (15%); gold dropped James's provision row for the same reason. Either add a YoY provision rule in v2.2, or treat it as covered by the reserve flip (an_014) |
| 014 | Reserve release (3Q23) to build (3Q24) | Rubric | The rule says "reserve build/release flip" without a basis. The flip is YoY only (2Q24 was already a build). If the rule allows YoY, this is a gold gap |
| 027 | CCB total revenue YoY sign flip (+3% to -3%) | Gold | Already proposed as the replacement for 015; also found by the 5 Nov system run |
| 034 | FY2025 NII ex Markets view given informally on the call [figure and quote removed: licensed transcript] | Rubric, leaning gold | Same open question as Aryan's early-2025 framing (aryan_007, 008). Decide whether an informal view on consensus counts as guidance "initiated" |
| 035 | FY2025 expense view relative to consensus [consensus value and quote removed] | Rubric, leaning gold | As 034 |

### Other issues found in matched rows

1. **gold_024 and gold_025:** category 6 with direction `emerged`. Guide Section 7 uses `shift` for category 6 and `emerged` for new topics or questions. Gold notes call both "new question", which under R2 would be category 8. Either 8 + `emerged`, or 6 + `shift`. This is also why the scorer misses one of my pairs.
2. **gold_004 vs an_018 (pre-tax income):** gold has $16,978mn (release, p.3); I have $16,982mn (10-Q income statement). A $4mn source difference. Concept map should name one source for actuals (proposal: the release, as both sides read it first).

### Decisions recorded today

- Reviewed match gold_022 vs system_144: **clear** (An, 5 Nov). Same category 8 question in the same Q&A exchange; the system frames it as year-end liquidity and QT. Note for the system: it writes direction `na` on category 8 rows where gold uses `emerged`.
