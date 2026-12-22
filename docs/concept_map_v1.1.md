# Concept map v1.1: definition-gap metrics

Owner: An. Task split 3 Nov. Used by: James's definition alignment (5 Nov).
Status: **agreed for buybacks and IB fees** (Aryan 4 Nov, James 5 Nov); pipeline updated by James on 5 Nov. Section 4 rows are proposals, not yet checked against `wctq_banks/reference/bank_concept_map.csv` (v1.0) or `wctq_pipeline/config/interim_concept_map.csv`.

**Decisions**
- Buybacks: the figure the bank states in its release, basis recorded. JPM 3Q24: $6.0B net vs $4.9B net, matching gold_011. The system previously took $6.361B gross from the supplement (system_019).
- IB fees: one row on the firm-wide income-statement line; the segment headline goes in `notes`. The system already uses the firm-wide line (system_044). Gold_012 uses CIB's $2,267mn; it moves to firm-wide after Nov 9 (gold frozen until then), recorded in `disagreements.md`.

## 1. Purpose

On JPM 2024Q3, both numeric mismatches (accuracy 83%) came from definition differences, not wrong numbers: the answer key and the system measured different things. This file sets **one basis per metric**, used by both the gold labels and the system.

## 2. Rules

1. **One basis for both sides.** Gold and system use the same definition. A mismatch is never relabelled as correct; we fix the definition, then rescore.
2. **General, not JPM-specific.** Each rule must work for all 20 banks (task split Section 2). No rule may be written to catch one gold row.
3. **Firm-wide vs segment follows the labeling guide (Section 5).** Firm-wide line = category 4 or 10. Same line for a named segment = category 3, separate row, segment name in `metric_or_topic`.
4. **Checkable against XBRL where possible.** Prefer the basis code can validate (proposal Section 6.3).
5. **If a bank only discloses another basis:** use it, write `basis difference: <what>` in `comparability_flag`, and report the row under "definition difference", not as a numeric error.
6. **Reporting.** Definition differences are reported apart from errors in the Nov 9 note, with both scores shown (task split Section 2).

## 3. Confirmed definition gaps (JPM 2024Q3)

### 3.1 Buybacks (`buybacks`, category 10)

**What JPM 3Q24 actually discloses** (checked 4 Nov against EDGAR):
- Release (EX-99.1, p.1 capital bullets): "$6.0 billion of common stock net repurchases", footnote 12: "Includes the net impact of employee issuances. Excludes excise tax and commissions." No gross figure in the release.
- Gross repurchases are only in the 10-Q (issuer purchases table) and the cash-flow statement (treasury stock purchased, year-to-date).

So there are two true numbers for the same event, in different documents.

| | |
|---|---|
| **Proposed basis** | **The figure the bank states in its earnings release**, with its basis recorded (gross or net). For JPM that is net: $6.0B |
| Why | (1) One rule that works for every bank, read from the document both labelers and the system read first. (2) Change detection compares a bank with itself, so the basis only has to be consistent within a bank, not across banks. (3) No need to wait for the 10-Q |
| Recording the basis | `notes`: `net of employee issuance` or `gross`. If a bank switches basis between quarters: `comparability_flag = basis difference: <what>` |
| Validation | Net figures are not XBRL facts, so the check is against the release text (code checks the quoted span); a gross figure can be checked against the 10-Q |
| Not | 10-Q or cash-flow gross figures when the release states another basis; share counts instead of dollars; preferred stock |
| Alternative considered | Gross for all banks (read from the 10-Q or cash flow). More comparable across banks, but JPM rows would need the 10-Q. Not chosen |
| JPM 3Q24 rows | gold_011: $6.0B net (release). system_019: $6.361B gross (supplement), now aligned to net |

### 3.2 Investment banking fees (`ib_fees`, category 4)

**What JPM 3Q24 actually discloses** (checked 4 Nov against EDGAR):
- Firm-wide line, supplement p.4 consolidated income statement, "Investment banking fees" ($mn): 3Q24 2,231; 2Q24 2,304; 3Q23 1,722. Code-computed change: about +30% YoY, -3% QoQ.
- Headline, release p.1: "Investment Banking fees up 31% YoY, down 4% QoQ". This is the **CIB** figure, not the income-statement line.
- CIB also reports "Investment Banking revenue" ($2.4B, up 29%), a third measure.

So "IB fees" can mean three different numbers, and the headline percentage does not match the income-statement line.

| | |
|---|---|
| **Proposed basis** | **Firm-wide** "Investment banking fees" line in the consolidated income statement |
| One row, not two | The firm-wide move and the bank's segment headline are the same change. Write **one** category 4 row on the firm-wide basis; put the bank's headline segment figure in `notes` (e.g. `CIB headline: up 31% YoY`). Add a category 3 segment row only if the segment tells a **different** story (for example the segment grows while firm-wide falls) |
| Not | "Investment banking revenue" (net of revenue sharing or markdowns); a segment figure in `current_value` |
| Why firm-wide | Matches labeling guide Section 5 (firm-wide fee lines under 4); the line exists for every bank with IB fees; checkable against XBRL at firm level |
| JPM 3Q24 rows | gold_012: CIB $2,267mn, +31% YoY (moves to firm-wide after Nov 9). system_044: firm-wide $2,231mn. system_046: CIB $2,267mn, a second row for the same change |
| System rule (general) | One row per fee line: keep the firm-wide row and drop a segment row for the same line unless the segment moves differently |
| Still to check | JPM's XBRL concept for the firm-wide line |

## 4. Other metrics to check against the v1.0 gap list

Not yet confirmed as gaps. Listed so the same rule is written once, before they cause a mismatch.

| Metric (`kpi`) | Proposed basis | Other basis it gets confused with | Handling |
|---|---|---|---|
| `nii` | GAAP reported | Managed / fully taxable-equivalent (JPM states changes on a managed basis) | Labeling guide Section 7 rule: reported in values; `managed basis` in notes if only managed is stated |
| `nii_ex_markets` | Separate key, as the bank defines it | `nii` | Never compared with `nii` |
| `total_net_revenue` | GAAP reported | Managed (FTE) | As `nii` |
| `noninterest_expense` | GAAP reported for actuals | Adjusted (ex notable items), which banks often use for guidance | Guidance rows (category 2) use the basis of the guide as written; actuals use reported; notable items get their own row (guide Section 5, tie-break 4) |
| `avg_loans`, `avg_deposits` | Quarterly average balance | Period-end balance | Period-end is a different metric; only label it if material on its own, key `other` |
| `cet1_ratio` | The ratio the bank headlines (usually Standardized) | Advanced approach | Write the approach in `notes` |
| `eps_diluted` | GAAP diluted | Adjusted EPS | Adjusted is `eps_adjusted`, separate row only if material (guide Section 7) |
| `markets_revenue` | Bank's markets / trading revenue line | "Principal transactions" in the income statement | Separate concepts; do not cross-match |
| `pretax_income` (actual vs consensus) | The release figure | 10-Q income statement | JPM 3Q24: gold_004 $16,978mn (release p.3) vs an_018 $16,982mn (10-Q). Proposal: release, as both sides read it first. Found in An's review (5 Nov) |

## 5. Next

- After Nov 9: move gold_012 to the firm-wide basis (new gold version, both scores reported).
- Check the Section 4 rows against `bank_concept_map.csv` and `interim_concept_map.csv`, and keep the two copies in step.

## 6. Sources checked (4 Nov 2026)

- JPM 3Q24 earnings release, EX-99.1: https://www.sec.gov/Archives/edgar/data/0000019617/000001961724000555/a3q24erfexhibit991narrative.htm
- JPM 3Q24 earnings supplement, EX-99.2: https://www.sec.gov/Archives/edgar/data/19617/000001961724000555/a3q24erfex992supplement.htm
