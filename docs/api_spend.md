# API spending

Model runs and their cost at list price (Claude Sonnet 5.5: $2 per million input tokens, $10 per million output tokens), from the run logs. Costs only; no keys.

## On Stuart's key (from 16 November 2026; budget $1,000)

| Date | Run | Who | Cost |
|---|---|---|---|
| 16 Nov | BAC 2024Q3 full run (check of the brief fix; 50 paid calls) | James | $5.24 |
| 16 Nov | B2 plain prompt on USB 2024Q3 | Aryan | $0.66 (Stuart's key, confirmed by Aryan 18 Nov) |
| 24 Nov | Frozen held-out run 1, ten test banks (327 calls) | James | $31.52 |
| 24 Nov | B2 plain prompt, ten test banks (20 calls) | James (Aryan's baseline) | $7.60 |
| 24 Nov | Frozen held-out repeat 2, ten test banks (319 calls, none from the cache) | James | $30.35 |
| 24 Nov | Frozen held-out repeat 3, ten test banks (324 calls, none from the cache) | James | $30.94 |
| | **Total so far** | | **$106.31 of $1,000** |

Reruns from the cache (`--reuse-extraction`) cost nothing and are not listed. B1 uses no model ($0).

The frozen held-out run (three repeats plus B2) cost $100.41, under the $138 planned.

## Before Stuart's key (James's own account)

| Period | What | Cost |
|---|---|---|
| 17 Oct | Prepaid by James (receipt sent to Stuart for reimbursement, 11 Nov) | $21.78 paid |
| 18 Oct to 2 Nov | JPMorgan full run, B2 runs, retrieval runs, tests | about $15 of it used |
| 11 to 12 Nov | USB 2024Q3 full run | about $3.00 |

Before 17 October James also spent about $5.61 on early runs, which he chose not to claim (18 Oct minutes).
