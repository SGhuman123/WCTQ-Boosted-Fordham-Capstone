# WCTQ labeling guide, v1

Version 1, 17 October 2026. Owner: An (proposal v2 Section 11). Reviewers: James, Aryan.
Applies to: every human label (agreement check, development pairs, held-out pairs).
Companion files: `labels/change_record_template.csv`, `docs/shared_formats.md` (column meanings), `wctq_pipeline/schemas/change_record.py` (what the loader accepts).

**Status of the rules below.** Section 5 (category conventions) and Section 6 (basis rules) are new in this guide and need a yes from James and Aryan before the agreement check is scored. Thresholds in Section 4 are *proposed* in v2 and not agreed with Stuart. Who adjudicates is still open (v2 Open decisions).

---

## 1. What you are producing

For one bank-quarter pair (quarter t compared with t-1, t-4, prior guidance and pre-release consensus), a CSV with **one row per change an analyst covering the bank would mention in a note or might revise an estimate on** (v2 Section 7). Each row says what changed, against what, in which direction, by how much, and where it is written.

Your list is the answer key the system is scored against, and the data we use to calibrate the thresholds. So you judge materiality yourself (Section 4). Do not just apply the threshold table; if you do, calibration becomes circular.

## 2. Before you start

1. **Label alone.** Do not open anyone else's file, any system output (`outputs/`), the B1 diff or the B2 answer until your file is finished and loads. If you saw any of them first, say so in `notes` on the first row.
2. **Gather the documents for both sides of the pair.** For quarter t and t-1: earnings release (8-K Ex. 99.1), financial supplement (Ex. 99.2/99.3), investor deck, call transcript, 10-Q. For t-4: release and supplement only (for YoY). Doc_ids are in `BoostedAI_bloomberg/wctq_banks/inventory/doc_manifest.csv`.
3. **Record what is missing.** If a document does not exist for either side, write the abstention rows in Section 9 before you start reading.
4. **Use only what was public at the release.** Consensus is the last snapshot *before* the release date. Ignore later restatements, later news and anything you remember about how the stock reacted.
5. **Never label a test bank for practice.** C, WFC, MS, STT, NTRS, PNC, FITB, RF, CFG, SCHW are labeled only for the held-out set, once the schedule says so. USB is labeled only for the agreement check and gate set, never used as an example.

## 3. Procedure (about 2 to 3 hours per pair)

Work in this order. Each pass maps onto the category it mostly feeds.

| Pass | Read | Look for | Categories |
|---|---|---|---|
| 1 | Release page 1 and the results table | Headline results vs consensus and vs any quarterly guidance; notable items | 1, 4 |
| 2 | Supplement: income statement, NII/NIM, credit, balance sheet, capital pages | Line items moving QoQ or YoY | 4, 10 |
| 3 | Supplement: segment pages | Segment revenue/income inflections | 3 |
| 4 | Deck outlook slide, then the t-1 deck outlook slide side by side | Every guided item: raised, lowered, initiated, withdrawn, narrowed, reaffirmed | 2 |
| 5 | Supplement line list vs t-1 line list; footnotes | KPIs added, dropped, redefined; recasts, restatements, non-GAAP definition changes | 5, 11 |
| 6 | Transcript prepared remarks, then t-1 prepared remarks | Tone shifts, topics that appear or disappear | 6, 7 |
| 7 | Transcript Q&A, then t-1 Q&A | Questions asked for the first time; remarks that contradict the numbers | 8, 9 |
| 8 | 10-Q MD&A, only for items found above | Stated causes, segment notes, comparability | supports 3, 4, 11 |

Then check your file loads (command in `labels/README.md`).

## 4. Is it material?

**Test:** would an analyst covering this bank mention it in a "what changed" note, or might it change an estimate? Use the table below as the reference point, not as the rule.

| You think | Threshold crossed? | Write |
|---|---|---|
| Material | Yes | a row with `material=true` |
| Material | No | a row with `material=true`, and `notes` starting `below threshold:` plus one phrase of why |
| Not material | Yes | a row with `material=false`, and `notes` starting `crossed threshold, not material:` plus why |
| Not material | No | nothing |

Rows with `material=false` are ignored by the scorer, so they never hurt recall or agreement. They tell us where the thresholds are too loose or too tight.

**Proposed thresholds (v2 Section 7.1, not yet agreed):**

| Area | Reference point |
|---|---|
| Results vs expectations | EPS vs consensus at least 3% or $0.05, whichever is larger; revenue at least 2%; pre-tax income at least 5%; NII outside the guided range or at least 1% from the guided point |
| Net interest | NII at least 2% QoQ or 5% YoY; NIM at least 5 bp QoQ or 10 bp YoY; deposit cost or cumulative beta at least 10 bp QoQ |
| Fees and expense | Noninterest income at least 5% QoQ ex notable items; IB fees at least 15% YoY; trading at least 10% YoY; custody AUC/A or servicing fees at least 3% QoQ; expense at least 3% QoQ or outside guidance; efficiency ratio at least 100 bp QoQ (200 bp for GS, MS, SCHW) |
| Credit | Provision at least 15% QoQ or a reserve build/release flip; NCO ratio at least 10 bp QoQ (25 bp for COF card); ACL/loans at least 5 bp QoQ; NPA/NPL at least 10% QoQ; COF card 30+ delinquency at least 20 bp YoY |
| Balance sheet | Average loans or deposits at least 2% QoQ (organic); noninterest-bearing mix at least 1 pp QoQ; SCHW sweep/BDA cash at least 5% QoQ, core NNA at least 20% QoQ |
| Capital | CET1 at least 20 bp QoQ; any change to CET1 target or SCB; any change in buyback or dividend pace, authorization, pause or resumption |
| Segments | Growth changes at least 10 pp QoQ, sign flips, or a segment that is at least 10% of revenue moves at least 10% |
| Notable items | Any one-time item at least 5% of quarterly net income |
| Guidance | Any change except a plain reaffirmation |

**Not material:** rewording with the same meaning, safe-harbor and other boilerplate, seasonal moves that match the year-ago pattern (Q1 compensation, Q4 notable items, Q3 card), and reaffirmed guidance (write it with `material=false` only if you want to record it).

**Industry-wide moves:** label them like any other change. Code tags moves within one standard deviation of the peer median as industry-wide; you do not compute peer statistics.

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
| A KPI **newly disclosed, dropped or redefined** | 5 | the KPI key, or `other` |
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
- **Seasonal items** (Q1 compensation, Q4 notable items, Q3 card): YoY row only.
- **Consensus and same-quarter guidance comparisons** (category 1): `basis=consensus` or `basis=guidance`.
- **Guidance changes** (category 2): `basis=guidance`, comparing the new guide with the most recent prior guide for the same period.
- **No numeric comparison** (new KPI, narrative, notable item, reporting change): `basis=none`.
- Segment items: one row per segment per basis.

## 7. Filling the columns

| Column | Rule |
|---|---|
| `change_id` | `<TICKER>_<QUARTER>_<yourname>_<nnn>`, e.g. `JPM_2024Q3_an_001`, numbered in reading order |
| `source` | `human:<yourname>` |
| `metric_or_topic` | Plain words, using the bank's own term, plus the segment name for category 3 ("Markets revenue - CIB"). The scorer falls back on these words when `kpi` is blank, so be specific |
| `kpi` | Key from `docs/shared_formats.md` section 3. Use `other` for a bank-specific KPI and name it in `metric_or_topic`. Blank for narrative rows |
| `direction` | Numbers: `up`, `down`, `flat`. vs consensus or same-quarter guidance: `beat`, `miss`, `in_line`. Guidance: `raised`, `lowered`, `initiated`, `withdrawn`, `narrowed`, `widened`, `reaffirmed`. KPI disclosure: `added`, `dropped`, `redefined`. Topics: `emerged`, `disappeared`. Tone: `shift`. Notable items and reporting changes: `na` |
| `size` | As the source states it ("down 4%", "+12 bp"). If the source does not state it, **leave it blank** and fill the two values instead. Do not do arithmetic; code computes every number |
| `size_value`, `size_unit` | Only when the source states the size: the number and `pct`, `bp`, `usd`, `usd_per_share`, `count` |
| `current_value`, `prior_value`, `value_unit` | As printed, at the source's precision, in the source's units: `12.9` + `usd_bn`, `22,757` becomes `22757` + `usd_mn`, `3.32` + `pct`. Do not convert or round. For guidance, the point or midpoint as written ("~$89B" is `89`) |
| `citations` | `doc_id|location`, both sides where there are two (current first). Location = page, slide, table title or transcript speaker. Several separated by ` ; `. Consensus: `IBES:<ibes_ticker>|EPS mean, statpers <date>` |
| `confidence` | `high` = number read from a table or explicit statement; `medium` = clear but needed interpretation; `low` = a judgment call (most category 6 and 9 rows) |
| `material` | Section 4 |
| `abstained`, `abstain_reason` | Section 9 |
| `comparability_flag` | Section 8 |
| `notes` | Stated cause if the bank gives one; organic or ex-acquisition figures; "managed basis" if you used a managed-basis figure; anything an adjudicator should know |

**Reported vs managed vs adjusted.** Prefer the GAAP reported figure in `current_value`/`prior_value` when a table gives both, so code can check it against XBRL. If the bank only states the change on a managed or adjusted basis (JPM states NII changes on a managed basis), use that and write `managed basis` or `adjusted basis` in `notes`. GAAP diluted EPS is `eps_diluted`; adjusted EPS is a separate `eps_adjusted` row only if it is material on its own.

## 8. Comparability

Fill `comparability_flag` whenever a reader could misread the change:

| Situation | Flag text (start with the type) | Also |
|---|---|---|
| Acquisition in either period of the comparison (COF-Discover, HBAN-Veritex/Cadence; earlier ones such as JPM-First Republic) | `merger: <target> (closed <date>)` | Put organic or ex-acquisition growth in `notes` if the bank discloses it. Category 10 row only at the close quarter |
| Notable item in either period | `notable item: <item, amount, quarter>` | Separate category 4 notable-item row if it meets Section 4 |
| Segment recast or restated prior period | `recast: <what>` | Category 11 row at the quarter the recast first appears; later quarters compare recast figures |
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

## 10. Worked example: JPM 2024Q1 vs 2023Q4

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

## 11. After labeling

1. Check your file loads, then tell the adjudicator. Do not open the other labeler's file.
2. Run the agreement check (`labels/README.md`). Proceed to scale-up only at F1 of at least 0.7 and kappa of at least 0.6 (v2 Section 8.1). Otherwise we revise this guide and re-check.
3. The adjudicator writes `gold.csv` and `disagreements.md`: one entry per disagreement with the two rows, the decision, and the guide rule it creates or changes. Each recurring disagreement becomes a rule in v2 of this guide.
4. Labels that quote or cite call transcripts, I/B/E/S or other licensed data are licensed-derived. They stay in the private data repository, never in a public copy of the code.

## 12. Open points for the team

1. **Category convention (Section 5):** confirm. It keeps James's system convention (credit under 4; loans, deposits, capital under 10) and adds firm-wide fee lines under 4 and anything for a named segment under 3.
2. **Basis rule (Section 6):** confirm one row per metric per material basis. The alternative (QoQ only unless seasonal) gives shorter lists but loses YoY changes analysts do write about.
3. **Materiality by judgment, with `material=false` rows (Section 4):** confirm. This is what makes threshold calibration non-circular.
4. **Category 1 vs same-quarter guidance:** the system does not yet create these rows (only vs consensus). James to decide whether to add it, or we drop it from the guide for v1.
5. **Adjudicator:** still open in v2. Proposal: the person not double-labeling a given pair adjudicates it, rotating.
6. **Time per pair:** log your minutes in the first row's `notes` (`minutes=150`), so we can check the labeling plan against the timeline.
