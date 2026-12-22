# USB 2024Q3: agreement between the two label sets

USB 2024Q3 (against 2024Q2 and 2023Q3) is our unseen development bank: it was labeled blind, and **no fix to the system may be made because of USB errors** (agreed by James, Aryan and An, 10 November).

| File | Labeler | How it was made |
|---|---|---|
| `an.csv` | An | AI-drafted (Claude) under rubric v2.1 at An's direction, every row reviewed; 19 material rows, 4 high priority; 25 minutes (first row's notes) |
| `aryan.csv` | Aryan | AI-drafted (Grok) under rubric v2.1 at Aryan's direction, every row reviewed; 29 material rows, 6 high priority; 5 rows flagged for team discussion (`aryan_NOTES.md`) |

Neither labeler opened the other's file, any system output or the JPM answer key (first row's notes and `aryan_NOTES.md`).

## Agreement

| Measure | Automatic | With hand-matched pairs |
|---|---|---|
| Changes on both lists | 13 | **19** |
| F1 on which changes are listed (target 0.7) | 0.54 | **0.79** |
| Kappa on category (target 0.6) | 1.0 | 1.0 (19 of 19 in the same category) |

All 19 of An's changes are in Aryan's set. The gap is Aryan's 10 extra changes. Priority differs on 4 of the 19 pairs (An 001/Aryan 013, An 004/022, An 015/009, An 014/006); driver agrees on all 19.

**Scorer fix, 12 November.** The automatic figure was first F1 0.38: the segment check added on 5 November read "Payment Services, YoY growth" and "(FTE)" as segment names. The check now applies only to segment rows (category 3), and a name that starts the other counts as the same segment. The JPM figures are unchanged (labeler agreement, both system runs, B2).

## Hand-matched pairs (James, 11 November)

Pairs the automatic matcher does not make, judged from both rows side by side (topic, figures, sources, notes): same change or not, not which label is right.

| # | An | Aryan | Same change? | Why |
|---|---|---|---|---|
| 1 | 006 Share repurchase program authorized | 021 New $5B repurchase authorization; buybacks to resume by early 2025 | Yes | Same $5B authorization and planned resumption |
| 2 | 007 Allowance: reserve build turns to release | 016 Reserve build turning into a release | Yes | Same move from build to small release; one names the allowance, the other the provision |
| 3 | 014 FY2024 noninterest income guidance | 006 FY2024 noninterest income guidance | Yes | Same guide moving to the low end of mid-single-digit growth; they differ on direction (narrowed vs lowered) |
| 4 | 016 Deposit pricing on rate cuts | 030 Deposit pricing in the rate-cut cycle | Yes | Same beta commentary: about 30% on the first cut, above 50% terminal |
| 5 | 017 Loan demand: tone turns more muted | 031 Commercial loan demand | Yes | Same muted demand, capital-markets paydowns, low utilization |
| 6 | 019 Analyst question: search for new Payments head | 034 New analyst question on payments leadership search | Yes | Same new question |

## Aryan's changes not in An's set (10)

004 NII vs same-quarter guidance (category 1; flagged by Aryan); 008 4Q24 NII guidance (an implied quarter, which v2.2 would treat as restated detail); 012 favorable tax settlements; 017 card NCO ratio QoQ; 018 CRE NCO ratio QoQ; 026 Payment Services average loans QoQ; 028 deposit-beta chart dropped (flagged); 029 noninterest-bearing deposit rotation; 032 corporate payments freight comparison; 035 new analyst question on a 3% NIM path.

## Next

An answer key for USB is reconciled after the 13 November meeting. Until then, the system is scored against each label set separately.
