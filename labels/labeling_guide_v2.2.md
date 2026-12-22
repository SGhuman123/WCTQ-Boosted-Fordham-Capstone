# WCTQ labeling guide, v2.2

**Final, 18 November 2026 (James).** Drafted 9 November; Aryan's 11 comments and An's 8 gaps (both from labeling USB) folded in; finalised on the date the task split of 14 November set. **Every test-bank label (Q3 2026) uses this version** (Section 14). Existing label files are not re-tagged: JPM 2024Q3 and USB 2024Q3 stay under v2.1 (`labeling_guide_v2.md`), and both JPM scores are reported. The draft is kept unchanged in `labeling_guide_v2.2_DRAFT.md` for the record. Frozen with the system on 21 November: no changes after that until the held-out run is scored.


Version 2.1, **31 October 2026**: v2 (draft of 24 October) amended with Stuart's guidance from the 29 October meeting (see "What changed in v2.1" below). Drafted by James, for agreement by James and Aryan; An labels to it as the third labeler. v1 (17 October, An) is kept unchanged in `labels/labeling_guide_v1.md` for the record.
Applies to: every human label from now on, starting with the re-tag of JPM 2024Q3 (Section 11).
Companion files: `labels/change_record_template.csv`, `docs/shared_formats.md` (column meanings), `wctq_pipeline/schemas/change_record.py` (what the loader accepts).

**Why v2.** Three independent JPM 2024Q3 label sets agreed on category (kappa 0.61 to 0.83) but not on which changes to list (F1 0.25 to 0.47, target 0.7). The gap was scope: one set listed many call-commentary changes, another none. On 19 October Stuart asked for shared materiality rules, with an example for each category, before relabeling or scoring. This version supplies them.

## What changed from v1

| Section | v1 | v2 |
|---|---|---|
| 1, 4 | Materiality by each labeler's judgment; thresholds as reference points | **One inclusion test** (Stuart's wording) and **numeric thresholds as rules**. Departures need a written reason (Section 4.5) |
| 4 | Call commentary judged case by case | **Call commentary counts only when tied to a concrete outlook or figure**; tone alone never counts (Section 4.3) |
| 4 | Short "not material" list | **Exclusion list** (Section 4.4) |
| 4 | Silent on list length | **List every material change**; the brief's top 12 is scored separately (Section 4.6) |
| 10 | One partial worked example | **An included and an excluded example for each of the 11 categories** (Section 10.1); v1's worked example kept (10.2) |
| 11 | n/a | **How to re-tag v1 labels to v2** |
| 13 | Six open points | Decisions on each, plus the proposed rule on AI help |

## What changed in v2.1 (Stuart, 29 October)

| Section | v2 | v2.1 |
|---|---|---|
| 4.3 | Tone alone is never enough | **A clear change in tone or sentiment about a named business line, risk or the outlook counts**, even with no figure attached. Generic caution, and tone management itself calls unchanged, stay out |
| 4.3 | Analyst questions count only if tied to a metric | **Analyst questions count when they surface a new issue about a business line, a loan book, a credit line or management's tone**, even with few figures |
| 4.6, 4.7, 7 | Full list, no ranking | Full list kept; **each material row gets `priority` (`high` / `normal`) and `driver` (`external` / `company`)**. Recall is reported on all rows and on `high` rows |
| 2 (point 6), 13 | AI for mechanical help only (proposed) | **AI may draft labels**, with disclosure and the same blind rules (client-approved 31 October) |

Re-tagging from v2 to v2.1 is one extra pass, not a redo (Section 11).

## What changed in v2.2 (JPM 2024Q3 reconciliation and An's review, 5 November; Aryan's and An's comments from labeling USB, 11 and 18 November)

| Section | v2.1 | v2.2 |
|---|---|---|
| 4.2, Segments | Segment rule in one sentence | **Segment KPIs spelled out with examples** (Card average loans, Card allowance ratio). Most of one labeler's misses came from reading this rule too narrowly |
| 4.2, Segments | Silent on Markets sub-lines | **Equities and fixed income are lines inside Markets**; only total Markets revenue has a rule |
| 4.2, Credit | NCO ratio QoQ only | **NCO ratio: 20 bp YoY added** (proposed: double the QoQ rule, as for NIM) |
| 4.2, Credit | Reserve flip with no basis | **Reserve build/release flip is judged QoQ** |
| 4.3 | Silent on informal views | **An informal view on next year's consensus is not guidance** unless management gives its own figure; judged as tone |
| 4.4, 6 | Section 6 made Q3 card YoY-only; 4.4 said only if the move repeats | **4.4 governs. "Repeats" is defined**: same direction and at least half the size |
| 4.4 | Restated detail, no example | **An implied quarter derived from full-year guidance is restated detail** |
| 7 | Direction list | **Category 6 is always `shift`; categories 7 and 8 are `emerged` or `disappeared`** |
| 2 (point 6), 13 | No AI help for test banks | **AI may draft test-bank labels, with every row reviewed by a person** (Stuart, 10 November) |
| 7 | Definitions in the concept map only | **Buybacks, IB fees and the source for actuals** stated here (concept map v1.1) |
| 4.2 Results | Same-quarter guidance kept in 4.2 but "dropped" in 13 | **Kept only for a numeric guide for that quarter**; a qualitative guide ("relatively stable") is not tested (Aryan, point 1) |
| 4.2 Credit, 4.7 | Any reserve flip material and typically `high` | **A flip counts only if the swing is at least 10% of the quarter's provision** (point 2) |
| 4.2 Credit | Silent on loan categories | **Loan categories of at least 10% of loans (and card) use the firm-wide NCO rules**, as category 4 (point 3) |
| 4.2 Segments | Any sign flip material; any segment KPI past the firm-wide rule | **A sign flip needs a move of at least 3 pp; segment KPIs only for segments of at least 10% of revenue, never treasury or corporate** (points 4, 5) |
| 4.2 | "At or above", figure unclear | **Judge on the printed figure; exactly at the threshold is material** (point 6) |
| 4.2 Guidance | Silent on wording and call-only changes | **Dropping a qualifier or moving within a range is `narrowed`; a change said only on the call counts** (point 7) |
| 3 pass 5, 5 | Supplement line lists only | **A KPI added or dropped across all earnings documents (release, supplement, deck) counts**; moving between documents does not (point 8) |
| 4.4, 8 | Bank-flagged one-offs; explained recasts | **Unflagged one-offs with a stated amount, and unexplained restatements, are covered** (Aryan points 9, 10; An points 5, 7) |
| 4.2 Results | No rule for net income vs consensus | **Net income vs consensus: 5%, on net income applicable to common shareholders** (An, point 1; threshold from proposal 7.1) |
| 4.2 Results | Basis of the consensus unstated | **Compare like with like** (street vs GAAP EPS, FTE vs GAAP revenue); where unclear, GAAP reported, with the other basis in `notes` (An, point 8) |
| 4.4, 6 | Implied quarters only; "prior guide" undefined | **A stated next-quarter guide under an unchanged full-year guide is detail of the full-year row; the prior guide is the one in the prior quarter's earnings documents**, not an investor day in between (An, points 3, 6) |
| 4.2 Capital | Authorization change, no example | **A new buyback authorization counts even with nothing bought yet** (An) |
| 2 (point 6) | AI drafting: every row reviewed | **Plus an independent omissions pass, the AI draft kept in git history, the model named, and what the tool may read** (point 11) |
| 14 (new) | n/a | **Test banks, Q3 2026:** which pair, which documents (Boosted decks where EDGAR has none), which consensus, file names and timing (13 November meeting; task split of 14 November) |

Not decided in v2.2: deposit margin and earnings-at-risk stay `no rule:` rows, since one bank is not enough to set a threshold; provision year on year stays a `no rule:` row.

---

## 1. What you are producing

For one bank-quarter pair (quarter t compared with t-1, t-4, prior guidance and pre-release consensus), a CSV with **one row per change that passes the inclusion test in Section 4**. Each row says what changed, against what, in which direction, by how much, and where it is written.

Your list is the answer key the system and the baselines are scored against. Apply Section 4 as written. Where you disagree with a rule, still apply it and say why in `notes` (Section 4.5); those notes are how the rules get calibrated.

## 2. Before you start

1. **Label alone.** Do not open anyone else's file, any system output (`outputs/`), the B1 diff or the B2 answer until your file is finished and loads. If you saw any of them first, say so in `notes` on the first row.
2. **Gather the documents for both sides of the pair.** For quarter t and t-1: earnings release (8-K Ex. 99.1), financial supplement (Ex. 99.2/99.3), investor deck, call transcript, 10-Q. For t-4: release and supplement only (for YoY). Doc_ids are in `BoostedAI_bloomberg/wctq_banks/inventory/doc_manifest.csv`; transcripts are found under `raw/restricted/transcripts/` (`hf_kurry` first, then `boosted`).
3. **Record what is missing.** If a document does not exist for either side, write the abstention rows in Section 9 before you start reading.
4. **Use only what was public at the release.** Consensus is the last snapshot *before* the release date. Ignore later restatements, later news and anything you remember about how the stock reacted.
5. **Never label a test bank for practice.** C, WFC, MS, STT, NTRS, PNC, FITB, RF, CFG, SCHW are labeled only for the held-out set, once the schedule says so. Their Q3 2026 documents, including transcripts, stay sealed until then. USB is labeled only for the agreement check and gate set, never used as an example.
6. **AI help (client-approved, 31 October; Section 13).** An AI tool may draft your labels, including what changed and whether it is material, under these conditions: you direct it and the file is yours (`source=human:<yourname>`); the tool is kept to the files a labeler may open (point 1 applies to the tool too: no `outputs/`, no other labels); and the first row's `notes` say which tool, what it did, and whether you reviewed every row. **Test banks (Stuart, 10 November):** AI may draft test-bank labels too, on the same conditions, with three additions: every labeler uses this version of the guide; a person reviews every row against the documents, and the first row's `notes` say so; and the tool is kept to that bank's documents. Where you can, draft with a different model from the one the system runs on, so the answer key does not share the system's blind spots. **Also, for every AI-drafted file:**
   - (a) **One independent pass for omissions** after reviewing the rows: release page 1, the outlook slide (or guidance in the call), and the call Q&A. Reviewing rows checks what the tool wrote, not what it missed.
   - (b) **Keep the draft in git history:** commit the AI draft first (first-row `notes`: `AI draft, not reviewed`), then the reviewed file at the same path, and log in the first row's `notes` how many rows the review changed, added and removed.
   - (c) **What the tool may read:** the bank's documents for the pair and its own earlier earnings documents (for the seasonality check in 4.4), and the consensus for your bank (Section 14). Nothing else.
   - (d) **Name the model** in the first row's `notes` (e.g. `drafted with <tool and model>`), not just "AI".

## 3. Procedure (about 2 to 3 hours per pair)

Work in this order. Each pass maps onto the category it mostly feeds.

| Pass | Read | Look for | Categories |
|---|---|---|---|
| 1 | Release page 1 and the results table | Headline results vs consensus and vs any quarterly guidance; notable items | 1, 4 |
| 2 | Supplement: income statement, NII/NIM, credit, balance sheet, capital pages | Line items moving QoQ or YoY | 4, 10 |
| 3 | Supplement: segment pages | Segment revenue/income inflections | 3 |
| 4 | Deck outlook slide, then the t-1 deck outlook slide side by side | Every guided item: raised, lowered, initiated, withdrawn, narrowed, reaffirmed | 2 |
| 5 | Supplement line list vs t-1 line list, then the deck's KPI charts vs t-1's; footnotes | KPIs added, dropped, redefined (across all earnings documents); recasts, restatements, non-GAAP definition changes | 5, 11 |
| 6 | Transcript prepared remarks, then t-1 prepared remarks | Tone shifts, topics that appear or disappear | 6, 7 |
| 7 | Transcript Q&A, then t-1 Q&A | Questions asked for the first time; issues analysts press on (a business line, a loan book, a credit line); management's tone in its answers; remarks that contradict the numbers | 8, 9, 6 |
| 8 | 10-Q MD&A, only for items found above | Stated causes, segment notes, comparability | supports 3, 4, 11 |

Then check your file loads (command in `labels/README.md`).

## 4. Is it material?

### 4.1 The inclusion test (applies to every row)

> **Include a change only if it could meaningfully affect the bank's financial metrics, an analyst's model or target price, or market expectations.** (Stuart, 19 October 2026)

Sections 4.2 to 4.4 turn that test into rules. If a change passes a rule in 4.2 or 4.3 and is not excluded by 4.4, write it with `material=true`.

### 4.2 Numeric changes: thresholds are rules

A numeric change is material if it reaches the threshold below and no exclusion in 4.4 applies. Below the threshold it is not material, however interesting it looks.

| Area | Rule (material at or above) |
|---|---|
| Results vs expectations | EPS vs consensus: 3% or $0.05, whichever is larger. Revenue vs consensus: 2%. Pre-tax income vs consensus: 5%. Net income vs consensus: 5%, using **net income applicable to common shareholders** (the basis I/B/E/S NET matched on USB 2024Q3). **Compare like with like:** street (adjusted) EPS consensus against the bank's adjusted EPS where it reports one, GAAP EPS consensus against diluted GAAP EPS; revenue and pre-tax on the basis the consensus uses (FTE or GAAP). Where the basis is unclear, use GAAP reported, give the other basis's result in `notes`, and use `confidence=medium` if the two bases give different answers. NII outside the guided range, or at least 1% from the guided point: **only when the bank gave a numeric guide for that quarter** (a point or a range). A qualitative guide ("relatively stable", "up modestly") is not tested; the move is covered by the QoQ row |
| Net interest | NII: 2% QoQ or 5% YoY. NIM: 5 bp QoQ or 10 bp YoY. Deposit cost or cumulative beta: 10 bp QoQ |
| Fees and expense | Noninterest income: 5% QoQ **excluding notable items**. IB fees: 15% YoY. Trading or Markets revenue: 10% YoY. Custody AUC/A or servicing fees: 3% QoQ. Expense: 3% QoQ, or outside guidance. Efficiency ratio: 100 bp QoQ (200 bp for GS, MS, SCHW) |
| Credit | Provision: 15% QoQ, or a reserve build turning into a release (or the reverse) QoQ **if the swing between the two quarters' build or release is at least 10% of the current quarter's provision** (smaller flips are judged by the provision rule alone). NCO ratio: 10 bp QoQ (25 bp for COF card) or 20 bp YoY. ACL/loans: 5 bp QoQ. NPA/NPL: 10% QoQ. COF card 30+ delinquency: 20 bp YoY. **Loan categories that are not segments** (card, CRE, residential mortgage, C&I): the same NCO rules apply to a category the bank reports an NCO ratio for, if it is at least 10% of total loans or is card; write it as category 4 with the category in `metric_or_topic` |
| Balance sheet | Average loans or deposits: 2% QoQ (organic). Noninterest-bearing deposit mix: 1 pp QoQ. SCHW sweep/BDA cash: 5% QoQ; core net new assets: 20% QoQ |
| Capital | CET1: 20 bp QoQ. Any change to the CET1 target or SCB. Any change in buyback or dividend pace, authorization, pause or resumption. A **new authorization counts even if nothing has been bought under it yet**: one category 10 row, `kpi=buybacks`, `direction=na`, the authorized amount in `current_value`, and `new authorization, none repurchased yet` in `notes` |
| Segments | A change in YoY growth of 10 pp or more; a sign flip in growth **if growth moves by at least 3 pp** (+2.4% to −0.4% is not enough); or, for a segment that is at least 10% of revenue, a move of 10% or more. **Applies to a reported segment's total revenue and net income only.** A segment's own KPI (its NCO rate, allowance ratio, or average loans or deposits) counts **if it passes the firm-wide rule for that KPI and the segment is at least 10% of revenue**; treasury, corporate and other funding segments (e.g. USB Treasury and Corporate Support, JPM Corporate) never count for KPIs: for example, Card average loans +3% QoQ passes the 2% rule, and the Card allowance ratio +31 bp QoQ passes the 5 bp rule. Lines inside a segment (segment NII, sub-segment or business-line revenue such as Banking & Wealth Management within CCB, segment fees, AUM, and Equities or Fixed Income within Markets) are not separate segment changes (agreed 31 October, JPM 2024Q3 reconciliation; Markets sub-lines added in v2.2) |
| Notable items | Any one-time item of at least 5% of quarterly net income (after-tax where the bank gives it) |
| Guidance | Any change except a plain reaffirmation. Dropping a qualifier ("$16.8B or less" to "$16.8B") or pointing to one part of the same range ("the higher end") is `narrowed` and material. A change said only on the call counts the same as one on the slide; cite the transcript |

**At the threshold.** Judge on the figure as the source prints it ("+2.0%" passes a 2% rule: material at or above). If the source does not print the change, judge on the change computed from the printed values at their printed precision.

Thresholds come from proposal v2 Section 7.1. They are frozen for the held-out test; any calibration happens on development pairs only.

**A metric or basis with no rule in the table** (for example provision or net income year on year, total revenue quarter on quarter, a dollar net charge-off amount): include it only if it passes the inclusion test in 4.1 **and** no exclusion in 4.4 applies, and start `notes` with `no rule:` plus one phrase saying what an analyst would do with it. These rows are reviewed first at reconciliation; each one settled there becomes a rule in the next version.

### 4.3 Call commentary (categories 6 to 9): a figure, an outlook, or a clear shift in tone

A narrative change is material only if **both** hold:

1. It is **about something specific**, in one of two ways:
   - (a) **tied to a concrete outlook or figure**: it names, or plainly concerns, a reported or guided item (NII, margin, expenses, credit costs or charge-offs, loan or deposit growth, capital ratios, buybacks or dividends, segment revenue, a target such as ROTCE), or a direction for one; or
   - (b) **a clear change in tone or sentiment about a named business line, risk or the outlook** (for example management turning cautious on card credit, or confident on investment banking), even if no figure moves with it. A cautious outlook alongside strong reported numbers counts: Stuart (29 October) singled out the gap between the figures and management's characterization of the business.
2. It is **different from the prior quarter's call** (for 6 and 7), or **new this quarter** (for 8), or **contradicts the numbers** (for 9).

**Still excluded:** generic caution not about a named line, risk or outlook ("uncertainty remains", "we remain vigilant"), and tone management itself describes as unchanged (generic caution that management describes as unchanged).

A new **analyst question** (category 8) counts if it is about something that could move a metric or an estimate, **or** if it surfaces a new issue about a specific business line, loan book, credit line or other activity, or a shift in tone (Stuart, 29 October: analyst questions reveal detail beyond the reports). If the question only restates a change you already listed (e.g. "why did provision rise?"), do not add a row.

**Informal views on next year.** A remark about next year's consensus ("in the ballpark", "looks light") is not guidance unless management gives its own figure. If it passes this section, write it as a narrative row under Section 5 with the consensus figure in `notes`.

Use `confidence=low` for rows that pass only on 1(b).

### 4.4 Exclusions (never material, even above a threshold)

- **Same meaning, new words:** rewording, reordering, or a slide redesigned with the same content.
- **Boilerplate:** safe-harbor language, standard risk-factor wording, greetings and thanks.
- **Seasonal moves that repeat the year-ago pattern:** Q1 compensation, Q1 Markets revenue jumps, Q3 card, Q4 notable items. Check the same move a year earlier. It repeats if it went the same direction and was at least half the size; then write at most a YoY row. If it does not repeat, apply the rule as normal.
- **One-off items the bank itself flags** (notable or significant items): the line moves they cause are judged with the item taken out (Section 8), unless the item changes guidance. The item itself is one category 4 row if it meets the 5% rule.
- **One-offs the bank does not flag:** an item the bank describes separately with a dollar amount (for example securities losses on a portfolio repositioning) is treated like a flagged item if it is at least 5% of quarterly net income after tax: one category 4 notable-item row, with `notes` saying `not flagged by the bank`. An item with no stated amount gets no notable-item row; mention it in `notes` on the line it moves.
- **A footnote repeating an earlier change** (a recast or definition change already made in a previous quarter).
- **Restated detail of a change already listed:** one change, one row (Section 5, tie-break rules). A quarter implied by full-year guidance (for example, a fourth-quarter figure that is arithmetic from the full-year guide) is restated detail of the guidance row. So is a **stated guide for the next quarter that rolls forward under an unchanged full-year guide** (USB 2024Q3: "4Q NII relatively stable" replacing the 3Q guide, inside the same full-year range); if there is no full-year guide for that line, the new quarterly guide is its own category 2 row.

### 4.5 Departing from a rule

You may still disagree with a rule. Then apply the rule and add a `notes` entry starting `rule says X, I would say Y:` with one phrase of why. Do not change `material`. These notes, not individual judgment, are how the thresholds are recalibrated on development data.

### 4.6 How many rows

**List every change that passes Sections 4.1 to 4.4**, not only the most important. The answer key must be complete so recall is meaningful. On 29 October Stuart asked for changes to be prioritised by impact rather than capped, so each material row also gets a priority (Section 4.7) instead of the list being cut to a top five or ten. The system's brief shows at most 12 items; its ranking is scored separately against the full list (how many of the brief's 12 are on the answer key, and how many of the answer key's `high` rows reach the brief).

### 4.7 Priority and driver (material rows only)

**`priority`** (Stuart, 29 October: weight changes by their potential impact on the stock price or the economics of the business):

- `high`: an analyst would change an estimate, a target price or the investment view because of it. Typical: results vs consensus at or beyond twice the 4.2 threshold; any change to full-year guidance on NII, expense or credit; a reserve build turning into a release (or the reverse) that passes the 10% floor in 4.2; a change in buyback or dividend pace; a segment inflection in a segment of at least 10% of revenue; a tone shift on the outlook for a major business line.
- `normal`: every other material row.

Aim for `high` on roughly a quarter to a third of material rows; if most of your rows are `high`, the field stops separating anything. Where you hesitate, choose `normal` and say why in `notes`.

**`driver`** (Stuart's two dimensions):

- `external`: the change comes mainly from market or macroeconomic conditions the bank does not control: interest rates and the yield curve, FX, market levels and volatility, the credit cycle, regulation. Question it answers: *what is the bank exposed to?*
- `company`: the change comes mainly from management's own decisions or execution: pricing, product and segment choices, expense programmes, capital return, acquisitions, reserve policy. Question it answers: *is the bank making good decisions?*

Use the bank's stated cause where it gives one (e.g. "NII down on lower rates" is `external`; "expense up on investment in bankers" is `company`). If the bank gives none and both apply, pick the larger one and note the other in `notes`.

Leave both fields blank on rows with `material=false` and on abstention rows.

## 5. Which category (the convention the system also uses)

Category mismatches lower kappa even when both labelers found the same change, so pick by this table, not by feel. The numeric rows match what `wctq_pipeline/pipeline/compare.py` does today (James's interim convention, confirmed here).

**Numeric changes**

| The change is about | Category | `kpi` examples |
|---|---|---|
| An actual vs **pre-release consensus**, or vs **guidance for that same quarter** | 1 | `eps_diluted`, `total_net_revenue`, `pretax_income`, `nii` |
| A **guided figure itself** changing (new guide vs prior guide) | 2 | `nii`, `nii_ex_markets`, `noninterest_expense`, `nim`, `cet1_ratio` |
| A line reported **for a named segment or business line** (segment revenue, segment income, a segment's KPI) | 3 | `segment_revenue`, `segment_net_income` |
| A **firm-wide** P&L line or ratio: NII, NIM, deposit cost, noninterest income, IB fees, markets revenue, custody fees, expense, efficiency, **credit (provision, NCO, ACL, NPL)**, a notable item | 4 | `nii`, `nim`, `provision`, `nco_ratio`, `ib_fees`, `notable_item` |
| **Balance sheet and capital**: loans, deposits, NIB mix, CET1 and other capital ratios, buybacks, dividends, debt issuance, M&A close, restructuring | 10 | `avg_loans`, `avg_deposits`, `cet1_ratio`, `buybacks`, `dividend_per_share` |
| A KPI **newly disclosed, dropped or redefined** in the bank's earnings documents taken together (release, supplement, deck). A KPI that only moves between documents, or a redesigned slide, does not count | 5 | the KPI key, or `other` |
| A **reporting change**: restatement, segment recast or reorganization, non-GAAP definition change | 11 | blank or `other` |

**Narrative changes** (need a transcript on both sides, Section 9)

| Test, in this order | Category |
|---|---|
| Does management's commentary conflict with the numbers or with its own Q&A answers? | 9 (always also flagged for human review) |
| Did the theme first appear in an **analyst question** this quarter? | 8 |
| Is a topic **newly raised, or no longer mentioned**, in prepared remarks? | 7 |
| Otherwise: a change in **tone** on demand, pricing, costs or risk on a topic discussed both quarters | 6 |

**Tie-break rules**

1. One change, one row, one category. If an item fits two categories, use the first that applies in this order: 11, 2, 1, 10, 3, 4, 5, then the narrative order above.
2. A guidance change that management explains with a narrative (for example "NII guide cut on deposit competition") is **one** category 2 row. Put the reason in `notes`. Do not add a category 6 row for the same statement.
3. A merger is category 10 **once**, at the close quarter. In later quarters, changes caused by it keep their own category and carry a `comparability_flag` (Section 8).
4. A notable item that also moves a line (for example an FDIC charge inflating expense) is two rows: the notable item (category 4, `kpi=notable_item`) and the line move with a `comparability_flag` naming the item.

## 6. Which basis, and how many rows

`basis` must match for the scorer to pair two rows, so follow these rules exactly.

- **One row per metric per basis you judge material.** If NII is material both QoQ and YoY, that is two rows (`qoq`, `yoy`).
- **Seasonal items that repeat the year-ago pattern** (Section 4.4; typically Q1 compensation, Q4 notable items, Q3 card): YoY row only.
- **Consensus and same-quarter guidance comparisons** (category 1): `basis=consensus` or `basis=guidance`.
- **Guidance changes** (category 2): `basis=guidance`, comparing the new guide with the most recent prior guide for the same period **in the prior quarter's earnings documents** (release, supplement, deck, call). Guidance given between earnings (an investor day, a conference) is not the prior guide, since it is outside the document set; if you know of it, mention it in `notes`.
- **No numeric comparison** (new KPI, narrative, notable item, reporting change): `basis=none`.
- Segment items: one row per segment per basis.

## 7. Filling the columns

| Column | Rule |
|---|---|
| `change_id` | `<TICKER>_<QUARTER>_<yourname>_<nnn>`, e.g. `JPM_2024Q3_an_001`, numbered in reading order |
| `source` | `human:<yourname>` |
| `metric_or_topic` | Plain words, using the bank's own term, plus the segment name for category 3 ("Markets revenue - CIB"). The scorer falls back on these words when `kpi` is blank, so be specific |
| `kpi` | Key from `docs/shared_formats.md` section 3. Use `other` for a bank-specific KPI and name it in `metric_or_topic`. Blank for narrative rows |
| `direction` | Numbers: `up`, `down`, `flat`. vs consensus or same-quarter guidance: `beat`, `miss`, `in_line`. Guidance: `raised`, `lowered`, `initiated`, `withdrawn`, `narrowed`, `widened`, `reaffirmed`. KPI disclosure: `added`, `dropped`, `redefined`. Topics and new analyst questions (categories 7 and 8): `emerged`, `disappeared`. Tone (category 6): always `shift`. Notable items and reporting changes: `na` |
| `size` | As the source states it ("down 4%", "+12 bp"). If the source does not state it, **leave it blank** and fill the two values instead. Do not do arithmetic; code computes every number |
| `size_value`, `size_unit` | Only when the source states the size: the number and `pct`, `bp`, `usd`, `usd_per_share`, `count` |
| `current_value`, `prior_value`, `value_unit` | As printed, at the source's precision, in the source's units: `12.9` + `usd_bn`, `22,757` becomes `22757` + `usd_mn`, `3.32` + `pct`. Do not convert or round. For guidance, the point or midpoint as written ("~$89B" is `89`) |
| `citations` | `doc_id|location`, both sides where there are two (current first). Location = page, slide, table title or transcript speaker. Several separated by ` ; `. Consensus: `IBES:<ibes_ticker>|EPS mean, statpers <date>`, or `Bloomberg:<ticker>|<field>, as of <date>` |
| `confidence` | `high` = number read from a table or explicit statement; `medium` = clear but needed interpretation; `low` = a judgment call (most category 6 and 9 rows) |
| `material` | Section 4 |
| `abstained`, `abstain_reason` | Section 9 |
| `comparability_flag` | Section 8 |
| `notes` | Stated cause if the bank gives one; organic or ex-acquisition figures; "managed basis" if you used a managed-basis figure; anything an adjudicator should know |
| `priority` | `high` or `normal` (Section 4.7); blank on non-material and abstention rows |
| `driver` | `external` or `company` (Section 4.7); blank on non-material and abstention rows |

**Definitions (concept map v1.1).** *Buybacks:* the figure the bank states in its earnings release, with gross or net in `notes`; if the basis differs between quarters, use `comparability_flag`. *IB fees:* one category 4 row on the firm-wide income-statement line, with any segment headline in `notes`; add a category 3 row only if the segment tells a different story. *Actuals:* take the figure from the release first, since it is what both labelers and the system read first.

**Reported vs managed vs adjusted.** Prefer the GAAP reported figure in `current_value`/`prior_value` when a table gives both, so code can check it against XBRL. If the bank only states the change on a managed or adjusted basis (JPM states NII changes on a managed basis), use that and write `managed basis` or `adjusted basis` in `notes`. GAAP diluted EPS is `eps_diluted`; adjusted EPS is a separate `eps_adjusted` row only if it is material on its own.

## 8. Comparability

Fill `comparability_flag` whenever a reader could misread the change:

| Situation | Flag text (start with the type) | Also |
|---|---|---|
| Acquisition in either period of the comparison (COF-Discover, HBAN-Veritex/Cadence; earlier ones such as JPM-First Republic) | `merger: <target> (closed <date>)` | Put organic or ex-acquisition growth in `notes` if the bank discloses it. Category 10 row only at the close quarter |
| Notable item in either period | `notable item: <item, amount, quarter>` | Separate category 4 notable-item row if it meets Section 4 |
| Segment recast or restated prior period | `recast: <what>` | Category 11 row at the quarter the recast first appears; later quarters compare recast figures. **An unexplained restatement counts too** (prior-period segment or firm figures in t's documents differ from those published at t-1, even with only a generic "prior periods restated" line). For the segment growth test, use recast figures where both periods are given on the new basis; otherwise the figures as first published (earlier releases) with the `recast:` flag and `confidence=medium` |
| Different basis between quarters (definition change, managed vs reported) | `basis difference: <what>` | |

Merger rules for held-out FITB and PNC (v2 Section 6.5, proposed): QoQ is comparable; YoY only as reported with the flag, or vs management pro forma if disclosed.

## 9. Missing documents and abstentions

Check eligibility first (v2 Section 6.5, proposed rules; gold labels follow them too).

| Missing | Effect | Write |
|---|---|---|
| Transcript on either side | Categories 6 to 9 not assessed | Four rows, one per category 6, 7, 8, 9: `abstained=true`, `material=false`, `basis=none`, `direction=na`, `metric_or_topic=Call narrative`, `abstain_reason=not assessed: transcript missing for <quarter>`, citations blank |
| Transcript **and** deck on either side | Category 2 not assessed | One category 2 row, `metric_or_topic=Guidance`, `basis=guidance`, otherwise as above |
| Supplement | Use release tables and 10-Q | `notes` on affected rows: `no supplement; from release` |
| Consensus snapshot | Category 1 vs consensus not assessed | One category 1 row, `basis=consensus`, abstained |

Abstention rows are the only rows allowed with no citation.

## 10. Examples

### 10.1 One included and one excluded example for each category

All examples come from **JPM 2024Q1 vs 2023Q4** unless stated. This pair is outside the pilot, the scored development pairs and the test banks, so studying it does not bias anyone's labels. Every figure and quote was checked against the documents on 24 October 2026.

Documents: 1Q24 release `JPM_8-K_2024-04-12_0000019617-24-000315_EX-99.1`, supplement `JPM_8-K_2024-04-12_0000019617-24-000315_EX-99.2`, deck `JPM_8-K_2024-04-12_0000019617-24-000318_EX-99`, call `JPM_2024Q1_2024-04-12_hf_kurry`; 4Q23 deck `JPM_8-K_2024-01-12_0000019617-24-000063_EX-99`, supplement `JPM_8-K_2024-01-12_0000019617-24-000049_EX-99.2`, call `JPM_2023Q4_2024-01-12_hf_kurry`. Consensus: I/B/E/S ticker CHL.

| Cat | | Example | Why (rule) | Where |
|---|---|---|---|---|
| 1 | **In** | Diluted EPS $4.44 vs consensus [consensus value removed: licensed I/B/E/S data], a beat of more than 3% (`beat`) | Above 3% / $0.05 (4.2). Excluding the FDIC item, EPS was $4.63: put that in `notes`, the row uses reported EPS | Release p.1 results table; `IBES:CHL|EPS mean, statpers 2024-03-14` ([estimate count removed]) |
| 1 | Out | Book value per share $106.81 vs consensus [consensus value removed], a gap well under 1% | Not a results-vs-expectations measure in 4.2, and tiny | Release p.1; `IBES:CHL|BPS mean, statpers 2024-03-14` |
| 2 | **In** | FY2024 NII ex Markets guidance ~$89B vs ~$88B (`raised`) | Any guidance change (4.2) | Outlook slides of both decks |
| 2 | Out | FY2024 NII guidance ~$90B vs ~$90B (`reaffirmed`) | Plain reaffirmation (4.2); may be written with `material=false` | Outlook slides of both decks |
| 3 | **In** | Card Services net charge-off rate 3.32% vs 2.79% QoQ (+53 bp); 2.07% a year earlier | A segment's KPI, so category 3; NCO-ratio rule 10 bp QoQ (4.2) | 1Q24 deck, CCB slide |
| 3 | Out | CIB net revenue $13,633mm vs $10,958mm QoQ (+24%), but flat YoY ($13,600mm) | Seasonal: a year earlier CIB rose 28% from 4Q22 ($10,598mm) to 1Q23 ($13,600mm). Excluded (4.4); YoY is flat, so no YoY row either | 1Q24 release, CIB table; 4Q23 supplement, segment revenue |
| 4 | **In** | Provision for credit losses $1,884mm vs $2,762mm, −32% QoQ | Provision rule 15% QoQ (4.2) | Release p.2, Results for JPM |
| 4 | Out | Net yield excluding Markets 3.83% vs 3.86% QoQ (−3 bp) | Below the 5 bp NIM rule. The headline net yield (2.71% vs 2.81%, −10 bp) is a separate row that **is** material: pick the basis the rule names | 1Q24 supplement, net yield table |
| 5 | **In** | *(No instance in this pair.)* Type: the supplement adds a line it never published before (e.g. a deposit-cost or a new segment KPI), drops one, or changes how one is defined | Direction `added`, `dropped` or `redefined`; compare the t and t-1 line lists (pass 5) | Replace with a real development-pair example when found |
| 5 | Out | A footnote saying the 1Q23 HQLA figure was revised to an end-of-period basis | The same change already appeared in the 4Q23 deck (for 4Q22): a footnote repeating an earlier change (4.4) | 1Q24 deck note 3, slide 11; 4Q23 deck note 4 |
| 6 | **In** | Tone on the Basel III capital rules. 4Q23 (Barnum): capital distributions held to a modest pace while building towards the proposed Basel III Endgame requirements. 1Q24 (Dimon): Basel III Endgame now expected to be less severe than the worst case. (Paraphrased; call quotes removed: licensed transcript.) | Tied to capital and buyback capacity (4.3); changed from the prior call. `direction=shift`, `confidence=low` | Both calls |
| 6 | Out | 1Q24 (Barnum): economic, geopolitical and regulatory uncertainties described as still prominent and unchanged (paraphrased; call quote removed) | Generic caution, and management itself says it is unchanged (4.3, still excluded in v2.1) | 1Q24 call, closing remarks |
| 7 | **In** | "Deposit margin compression" newly raised in prepared remarks (absent from the 4Q23 call), named as the offset to NII ex Markets, described as largely offset by deposit margin compression and lower CCB deposit balances (paraphrased; call quote removed) | New topic, tied to NII (4.3). `direction=emerged` | 1Q24 call, Barnum's prepared remarks |
| 7 | Out | Silicon Valley Bank and Signature Bank newly mentioned, only to explain the $725mm FDIC special assessment increase | Already the category 4 notable-item row; one change, one row (4.4) | 1Q24 call, Barnum |
| 8 | **In** | First question on dividend timing (Betsy Graseck): why the dividend was raised mid-cycle, before CCAR (paraphrased; call quote removed) | New theme about capital return (a figure), beyond the dividend row itself (4.3) | 1Q24 call, Q&A |
| 8 | Out | An analyst question on where future growth will come from (paraphrased; call quote removed) | Strategic colour about no named business line, loan book or estimate (4.3) | 1Q24 call, Q&A |
| 9 | **In** | *(No instance in this pair.)* Type: management calls credit "stable" while the charge-off rate jumps beyond its own guidance; or describes deposit costs as peaking while they rise faster | Contradiction between remarks and reported numbers; always flag for review (Section 5) | Replace with a real development-pair example when found |
| 9 | Out | Dimon (release): "we remain alert to a number of significant uncertain forces", alongside net income up 6% YoY | Caution about the future does not contradict current results; and it is generic caution, not about a named line or risk (4.3) | 1Q24 release, CEO commentary |
| 10 | **In** | Common dividend $1.15 vs $1.05 per share (+10%) | Any change in dividend pace (4.2) | 1Q24 release p.1, Capital distributions; 4Q23 release |
| 10 | Out | Standardized CET1 ratio 15.0% vs 15.0%; average loans flat QoQ | Below the 20 bp and 2% rules (4.2) | 1Q24 deck, balance sheet and capital slides |
| 11 | **In** | *(JPM 2023Q3 vs 2023Q2.)* Certain CIB Markets revenue in Commercial Banking reclassified from Payments to Investment Banking, prior periods revised | A reporting change, written once, in the quarter it first appears (Section 8) | 1Q24 deck, slide 12, notes for slide 6 (Commercial Banking), note 3: "In the third quarter of 2023, certain revenue from CIB Markets products was reclassified..." |
| 11 | Out | In 1Q24: segment reorganization announced on 25 January 2024, effective 2Q24 | Not yet applied in this quarter's figures: no row now. The row belongs to the quarter the recast first appears | 1Q24 supplement, notes |

### 10.2 v1 worked example (kept)

This pair is outside every split (pilot, development, gate, held-out), so studying it does not bias anyone's JPM 2024Q3 labels. It is partial: it shows the conventions, not a full answer key. Figures were checked against the documents on 17 Oct 2026.

Documents: 1Q24 release `JPM_8-K_2024-04-12_0000019617-24-000315_EX-99.1`, 1Q24 deck `JPM_8-K_2024-04-12_0000019617-24-000318_EX-99`, 4Q23 release `JPM_8-K_2024-01-12_0000019617-24-000049_EX-99.1`, 4Q23 deck `JPM_8-K_2024-01-12_0000019617-24-000063_EX-99`.

| # | What | Cat | Basis | Direction | Values | Why this category and these fields |
|---|---|---|---|---|---|---|
| 1 | FY2024 NII ex Markets guidance | 2 | guidance | raised | 89 vs 88 `usd_bn` | A guided figure changed. Cite both outlook slides |
| 2 | FY2024 adjusted expense guidance | 2 | guidance | raised | 91 vs 90 `usd_bn` | Flag: the new guide includes the $725mn 1Q24 FDIC charge, so most of the raise is that item |
| 3 | FY2024 NII guidance | 2 | guidance | reaffirmed | 90 vs 90 `usd_bn` | `material=false`: plain reaffirmation |
| 4 | Noninterest expense | 4 | qoq | down | 22757 vs 24486 `usd_mn` | Size stated as (7)% in the table. Flag both quarters' FDIC charges: most of the decline is the smaller charge ($725mn vs $2.9bn) |
| 5 | FDIC special assessment increase | 4 | none | na | 725 `usd_mn` | Notable item. After-tax impact $550mn is 4.1% of net income, **below** the 5% reference, but JPM headlines it, so `material=true` with a `below threshold:` note |
| 6 | Provision for credit losses | 4 | qoq | down | 1884 vs 2762 `usd_mn` | Credit moves are category 4. Size stated as (32)% |
| 7 | Common dividend per share | 10 | qoq | up | 1.15 vs 1.05 `usd_per_share` | Capital return is category 10. Size as stated: "10% increase" |

The same rows in CSV form (`source=human:example`):

```csv
change_id,ticker,quarter,source,category,metric_or_topic,kpi,basis,direction,size,size_value,size_unit,current_value,prior_value,value_unit,citations,confidence,material,abstained,abstain_reason,comparability_flag,notes
JPM_2024Q1_example_001,JPM,2024Q1,human:example,2,FY2024 NII excluding Markets guidance,nii_ex_markets,guidance,raised,,,,89,88,usd_bn,JPM_8-K_2024-04-12_0000019617-24-000318_EX-99|Outlook slide ; JPM_8-K_2024-01-12_0000019617-24-000063_EX-99|Outlook slide,high,true,false,,,"~$89B vs ~$88B, market dependent"
JPM_2024Q1_example_002,JPM,2024Q1,human:example,2,FY2024 adjusted expense guidance,noninterest_expense,guidance,raised,,,,91,90,usd_bn,JPM_8-K_2024-04-12_0000019617-24-000318_EX-99|Outlook slide ; JPM_8-K_2024-01-12_0000019617-24-000063_EX-99|Outlook slide,high,true,false,,notable item: new guide includes $725mn FDIC special assessment increase (1Q24),most of the $1B raise is the FDIC item
JPM_2024Q1_example_003,JPM,2024Q1,human:example,2,FY2024 NII guidance,nii,guidance,reaffirmed,,,,90,90,usd_bn,JPM_8-K_2024-04-12_0000019617-24-000318_EX-99|Outlook slide ; JPM_8-K_2024-01-12_0000019617-24-000063_EX-99|Outlook slide,high,false,false,,,reaffirmed; recorded for completeness
JPM_2024Q1_example_004,JPM,2024Q1,human:example,4,Noninterest expense,noninterest_expense,qoq,down,(7)%,-7,pct,22757,24486,usd_mn,JPM_8-K_2024-04-12_0000019617-24-000315_EX-99.1|Results for JPM table p.2,high,true,false,,notable item: FDIC special assessment $2.9bn in 4Q23 and $725mn in 1Q24,most of the decline is the smaller FDIC charge
JPM_2024Q1_example_005,JPM,2024Q1,human:example,4,FDIC special assessment increase,notable_item,none,na,$725 million,,,725,,usd_mn,JPM_8-K_2024-04-12_0000019617-24-000315_EX-99.1|p.1 Significant items ; JPM_8-K_2024-04-12_0000019617-24-000318_EX-99|Financial highlights slide,high,true,false,,notable item: FDIC special assessment (1Q24),"below threshold: after-tax $550mn is 4.1% of net income, but headlined on page 1; $0.19 EPS impact"
JPM_2024Q1_example_006,JPM,2024Q1,human:example,4,Provision for credit losses,provision,qoq,down,(32)%,-32,pct,1884,2762,usd_mn,JPM_8-K_2024-04-12_0000019617-24-000315_EX-99.1|Results for JPM table p.2,high,true,false,,,
JPM_2024Q1_example_007,JPM,2024Q1,human:example,10,Common dividend per share,dividend_per_share,qoq,up,10% increase,10,pct,1.15,1.05,usd_per_share,JPM_8-K_2024-04-12_0000019617-24-000315_EX-99.1|p.1 Capital distributions ; JPM_8-K_2024-01-12_0000019617-24-000049_EX-99.1|p.1 Capital distributions,high,true,false,,,announced in March 2024
```

Note on row 5: a notable item has one value, so it goes in `current_value` with `value_unit=usd_mn`, and `size_value` stays blank (`usd` there would mean 725 dollars). For notable items, compare the **after-tax** impact with net income when the bank gives it.

## 11. Re-tagging v1 labels to v2

1. **Do not open** system output, B1 or B2 for the pair until your v2 file is finished (Section 2). If you already saw any, say so in `notes` on the first row.
2. Copy your v1 file to `labels/<PAIR>/<yourname>_v2.csv`. Keep the v1 file unchanged.
3. For every row, apply Section 4: set `material` by the rule (not by judgment); fix `category` (Section 5) and `basis` (Section 6); delete rows that an exclusion in 4.4 removes, or keep them with `material=false` and a note.
4. Then do one fresh pass through the documents for changes the rules include that your v1 file missed, especially numeric rules you had not applied and call commentary tied to a figure.
5. Log minutes spent in the first row's `notes` (`minutes=60`).
6. Check the file loads (command in `labels/README.md`).
7. Agreement is run on the `_v2` files. This cycle it is **two labelers (James and Aryan)**; the report says so. An's file is added after 2 November as the third labeler.

**From v2 to v2.1** (if your `_v2` file is already finished): keep the same file and make one extra pass, not a redo.

1. Re-read both calls for rows that now pass on 4.3 1(b) (a clear tone shift about a named line, risk or the outlook) or on the widened analyst-question rule. Add them; check you are not duplicating a row you already have (one change, one row).
2. Fill `priority` and `driver` on every material row (Section 4.7).
3. Add `v2.1 pass, minutes=<n>` to the first row's `notes`, and check the file loads.

If you had not started the v2 re-tag, apply v2.1 directly.

**From v2.1 to v2.2:** existing label files are not re-tagged. New label sets, including the test banks, use v2.2. Changes to `labels/JPM_2024Q3/gold.csv` are made as a new version after the 13 November score, and both scores are reported (`disagreements.md`, questions for the next gold version).

## 12. After labeling

1. Check your file loads, then tell the adjudicator. Do not open the other labeler's file.
2. Run the agreement check (`labels/README.md`). Proceed to scale-up only at F1 of at least 0.7 and kappa of at least 0.6 (v2 Section 8.1). Otherwise we revise this guide and re-check.
3. The adjudicator writes `gold.csv` and `disagreements.md`: one entry per disagreement with the two rows, the decision, and the guide rule it creates or changes. Each recurring disagreement becomes a rule in v2 of this guide.
4. Labels that quote or cite call transcripts, I/B/E/S or other licensed data are licensed-derived. They stay in the private data repository, never in a public copy of the code.

## 13. Decisions on the v1 open points

| v1 point | Decision in this draft | Status |
|---|---|---|
| 1. Category convention (Section 5) | **Adopted as written** | Agreed; applied by all three labelers on JPM and USB |
| 2. Basis rule: one row per metric per material basis (Section 6) | **Adopted as written** | Agreed; applied by all three labelers on JPM and USB |
| 3. Materiality by judgment | **Replaced** by Stuart's inclusion test and threshold rules (Section 4); disagreement goes in `notes`, not in `material` | Stuart, 19 Oct |
| 4. Category 1 vs same-quarter guidance | **Kept only for a numeric guide for that quarter** (4.2); few banks give one; consensus comparisons stay | Settled 18 Nov (Aryan's point 1) |
| 5. Adjudicator | **This cycle:** James and Aryan reconcile together; each settled case and its rule goes in `disagreements.md`; anything they cannot settle is recorded as open, not forced. An reviews on her return | Agreed for this cycle |
| 6. Time per pair | **Kept:** log minutes in the first row's `notes` | No change |
| New: AI help | **Adopted (31 Oct):** an AI tool may draft labels, including materiality, if a named labeler directs it, it is kept blind to system output and other labels, and the tool, its role and whether every row was reviewed are disclosed in `notes`. **v2.2:** test banks too, with every row reviewed by a person (Section 2) | Stuart approved AI-assisted labeling (relayed by James, 31 Oct), and extended it to the test banks on 10 Nov. Earlier proposal (An): AI for mechanical help only |
| New: list length | **Adopted:** list every material change, with a `priority` on each (Sections 4.6, 4.7); the brief's top 12 is scored separately | Stuart, 29 Oct: prioritise by impact; did not ask for a cap |
| New (v2.2): JPM reconciliation questions | **Adopted:** see "What changed in v2.2" | Draft shared 9 Nov; final 18 Nov |
| New (v2.2): test banks | **Adopted:** Section 14 | 13 Nov meeting; task split of 14 Nov |
| New (v2.2): Aryan's 11 points from labeling USB | **Adopted** in 4.2, 4.4, 4.7, 5, 8 and 2 (point 6); 11(e) settled by finalising on 18 Nov; 11(f) a second labeler stays optional (Stuart) | Aryan, 11 Nov; folded in 18 Nov |
| New (v2.2): An's 8 gaps from labeling USB | **Adopted** in 4.2, 4.4, 6 and 8. Points 2, 4, 5 and 7 overlap with Aryan's and use the same rules; on sign flips the 3 pp floor is kept (An's alternative, one side at least 2%, would still count USB's +2.4% to −0.4%) | An, 18 Nov; folded in 18 Nov |
| New (v2.1): tone and analyst questions | **Adopted:** a clear tone shift about a named line, risk or the outlook counts; analyst questions count when they surface a new issue (Section 4.3) | Stuart, 29 Oct |

## 14. Test banks, Q3 2026 (held-out labels)

Owners (task split of 14 November): James C, WFC, PNC, FITB; Aryan MS, STT, NTRS, SCHW; An RF, CFG if she can (backup: James RF, Aryan CFG).

1. **When.** Start only after the system is frozen and tagged (`frozen-heldout-2026-11-21`), so nothing in the labels can influence the system. Push every file **by Tuesday 24 November**, before the frozen run. Nobody opens a test bank's system output before its label file is pushed.
2. **The pair.** Quarter t = **2026Q3**, compared with **2026Q2** (QoQ, guidance and the call) and **2025Q3** (YoY), as in Section 1.
3. **Only your own banks.** Open the Q3 2026 documents of the banks you label and no others (Section 2, point 5). An AI tool you use is kept to the same documents.
4. **Documents.** As Section 2, from `inventory/doc_manifest.csv`. **Deck:** the EDGAR deck where one was filed on release day; otherwise the Boosted deck Stuart sent (`raw/restricted/boosted/`, listed in `inventory/boosted_decks_manifest.csv`), cited by its `doc_id`. This is the same rule the system uses. Where neither exists (MS 2026Q2 and 2026Q3), say so in the first row's `notes`; category 2 is still assessed from the transcript (Section 9 abstains only when transcript **and** deck are both missing).
5. **Consensus.** WRDS I/B/E/S stops on 20 August 2026, too early for a mid-October release. Use the Bloomberg pre-release consensus for your bank (the test-bank workbook under `raw/restricted/bloomberg/`, your own banks' columns only), cited as `Bloomberg:<ticker>|<field>, as of <date>`. If your bank has no Bloomberg figure for a measure, write the Section 9 consensus abstention row for it. Never copy a consensus value into a file that could be made public (Section 12, point 4).
6. **AI drafting.** Allowed with every row reviewed by you against the documents (Section 2, point 6). The system runs on `claude-sonnet-5-5`; where you can, draft with a different model, and name the tool in the first row's `notes`.
7. **File.** `labels/<TICKER>_2026Q3/<yourname>.csv` (for example `labels/PNC_2026Q3/james.csv`), `source=human:<yourname>`, minutes in the first row's `notes`. Check it loads (`labels/README.md`) before pushing.
8. **Mergers.** Follow Section 8 for PNC and FITB: QoQ is comparable; YoY only as reported with the flag, or against management's pro forma if disclosed.

