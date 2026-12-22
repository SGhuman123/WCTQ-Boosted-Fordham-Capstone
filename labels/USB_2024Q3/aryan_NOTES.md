# USB 2024Q2 -> 2024Q3: notes on aryan.csv

## Disclosure

**The rows in `aryan.csv` were drafted by an AI assistant (Grok Bot) at Aryan's direction on 11 Nov 2026, under labeling guide v2.1 (`labeling_guide_v2.md`). Aryan reviewed every row against the documents on 2026-11-11 and kept all 29 material rows; five are flagged for team discussion (below).**

- Drafted only from the source documents listed below.
- The draft was made **without opening any other USB labels** (`an.csv`), `gold.csv` files, pipeline outputs, briefs, B1 or B2 output, or the commits/notes that log other labelers' USB minutes.
- The v2.2 draft guide was read for context only; v2.1 was applied, as the v2.2 draft says USB 2024Q3 is labeled under v2.1.
- After review every row's `source` stays `human:aryan`.

## Sources read

| Role | doc_id |
|---|---|
| 3Q24 earnings release | USB_8-K_2024-10-16_0000036104-24-000062_EX-99.1 |
| 3Q24 financial supplement | USB_8-K_2024-10-16_0000036104-24-000062_EX-99.2 |
| 3Q24 deck | USB_8-K_2024-10-16_0000036104-24-000062_EX-99.3 |
| 3Q24 call | USB_2024Q3_2024-10-16_hf_kurry |
| 3Q24 10-Q (buyback authorization) | USB_10-Q_2024-09-30_0000036104-24-000072_10-Q |
| 2Q24 release / supplement / deck | USB_8-K_2024-07-17_0000036104-24-000048_EX-99.1 / _EX-99.2 / _EX-99.3 |
| 2Q24 call | USB_2024Q2_2024-07-17_hf_kurry |
| 3Q23 release (Q3 card seasonality check only) | USB_8-K_2023-10-18_0001193125-23-258045_EX-99.1 |
| 3Q23 (YoY) | comparative columns of the 3Q24 release and supplement |
| Category 1 consensus | WRDS I/B/E/S summary (`raw/restricted/wrds`), ticker FNAC, mean at statpers 2024-09-19 (last before the 16 Oct release). EPS from `ibes_consensus`, SAL and PRE from `ibes_consensus_other_adj` |

Release locations use the release's printed page numbers; deck locations are slide numbers.

## Conventions used

- Credit lines are category 4; capital, buybacks, dividends and balances category 10 (guide Section 5).
- Credit card and CRE are loan categories, not reported segments. Their NCO rates are written as category 4 rows with the firm-wide 10 bp rule applied by analogy.
- Segment YoY-growth tests compare 3Q24 (3Q24 release, recast basis) with 2Q24 YoY growth as printed in the 2Q24 release (pre-recast); those rows carry a `recast:` flag.
- Securities losses ($89mn after tax) are not a USB notable item but pass the 5%-of-net-income rule, so they are a category 4 notable-item row. Line moves were not adjusted for them.
- Transcript content is paraphrased; only short phrases are quoted.

## Aryan's review (2026-11-11)

All rows kept as drafted (35 rows, 29 material, 6 high priority). Nothing dropped, so the team can weigh in.

**Kept material but flagged for team discussion (Aryan leans not material):**

| Row | What | Aryan's reason |
|---|---|---|
| 004 | NII vs 3Q24 same-quarter guidance (category 1) | v2.1 dropped vs-guidance rows, and 013 covers NII |
| 007 | Expense guide "$16.8B or less" to "$16.8B" | Effectively the same guide |
| 025 | WCCIB revenue YoY sign flip (+2.4% to -0.4%) | The swing is noise |
| 028 | Deposit-beta chart dropped from the deck (category 5) | No rubric rule covers a dropped chart |
| 032 | Freight-lap delay as a tone shift | Weak call commentary |

**Confirmed as drafted:** 016 reserve build turning into a release (material, normal priority); 012 tax settlements notable item (normal); 017 card NCO rate and 018 CRE NCO rate (kept, firm-wide rule by analogy); 026 Payment Services average loans +2.0% (kept); 027 segment recast (kept); 013 NII QoQ driver `company`.

Minutes: logged as text in the first row's `notes` (`minutes=75` for the AI draft; Aryan's review minutes TBD). The schema has no minutes column.

## Considered and left out

- NII YoY -2.4% (below 5%), NIM YoY -7 bp (below 10 bp), deposit cost -4 bp, NIB mix -0.3 pp, average loans -0.2% and deposits -1.0% QoQ, expense +0.4% adjusted, provision -1.9%, firm NCO ratio +2 bp, ACL ratio +1 bp, NPAs flat.
- Commercial products +12.1% YoY is not IB fees; trust fees +2.8% QoQ are below 3%.
- 2Q24 FDIC notable item: $19mn after tax, below 5%.
- Segment KPIs at or above 2% on tiny or treasury lines: PS deposits -2.0%, Treasury and Corporate Support loans and deposits.
- Narrative: credit tone (stable, as expected, both quarters), CRE office (reserve ~10.8% vs over 10%), buyback-pace questions (folded into 021), securities repositioning Q&A (folded into 011), Edward Jones partnership and the Salucro acquisition (no near-term metric), AI and branch questions (no named line or estimate), 2025 expense comment (similar to 2Q24's).
- No category 9 (contradiction) rows found.
