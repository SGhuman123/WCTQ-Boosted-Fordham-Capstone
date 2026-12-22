# Aryan's draft sections for the results note

Drafted 7 November 2026. Plain-English conclusions and aggregate metrics only.
Nothing has been pushed. This is a draft, not a message sent to teammates.

## Retrieval

Retrieval v3 uses retrieved passages for extraction and then builds the same
change cards as the full system. The latest strict, readable-label rerun lists
149 candidates, including 37 material changes. Against the frozen 39-change
JPM answer key it finds 21 automatically: 53.85% recall. With the corrected
reviewed-pair scorer, both the lower and upper reviewed figures are 53.85%.
Automatic numeric accuracy is 89.47%; reviewed numeric accuracy is 94.44%.

The 5 November full run is now verified (132 candidates, 35 material; not the
older 30-material file). On main's scorer it scores **48.72% automatic
(19/39, 49%)** and **53.85–58.97% reviewed (21–23/39, 54–59%)**, matching
`docs/pilot_runs.md`. High-priority recall is 90% automatic and 80–90%
reviewed; numeric accuracy is 89% automatic and 94% reviewed.

v3 loses **7 of those 35 material changes**, all earnings-call comments or
outlook items: share buybacks; NII trajectory and over-earning (gold 036,
plausible on the full run); investment-banking and capital-markets conditions
(gold 025, plausible); SLR/ECLR/CET1 recalibration; the 2025 expense outlook;
the ROTCE target; and competition from private-venue market makers (gold 019,
clear on the full run). No numeric KPI from that material list is lost. On
the automatic gold matcher, v3 finds gold 019, 023 and 032 that the full run
does not; after reviewed clear pairs, only gold 032 (AWM average loans,
quarter on quarter) remains unique to v3.

Citation recovery fills only blank model fields. Every recovered quote must
be found in a loaded source chunk; invalid supplied citations are not
replaced. We checked all ten recovered changes, comprising thirteen citations:
**7 OK, 2 partial, 1 wrong**. The wrong one cites a repurchase-authorization
footnote for a claim about management's valuation and buyback stance. The two
partial cases support only part of the claimed deposit/duration change.
The other seven support their current topics/questions, but that alone does
not prove the topic was absent from the previous quarter.

At $2 per million input tokens and $10 per million output tokens, the latest
reuse-extraction rerun incurred no paid calls and used one cached narrative
comparison (about $0.04 uncached-equivalent). The prior retrieval extraction
setup cost $2.40 paid. Our adoption rule is to lose no change found by the
full run at around $2.50 per run. **Do not adopt retrieval**: cost is inside
the budget, but seven material full-run changes are still missing, and the
semantic citation errors remain.

Main's rescore now verifies the published 5 November system column as well as
the B2 figures (36% automatic and 38–41% reviewed, 66 material) and the
older-system recall and labeler-agreement figures. A current-code reranking
of the older system still yields nine of twelve brief items matched to gold.

## Bloomberg consensus check

The loader reads only the development-bank Bloomberg workbook. It maps the
fields into long form, treats missing entries as missing, and selects the
latest usable snapshot before the release. It is restricted to fiscal
2026Q3; any other quarter returns no Bloomberg estimate. The pipeline then
falls back to the same-quarter WRDS estimate, labelled stale when appropriate,
or leaves consensus missing. Human output says I/B/E/S or Bloomberg and keeps
the vendor ticker in citations rather than displaying a filename.

Bloomberg BEST_EPS is consistent with I/B/E/S's primary or street basis. For
JPM, the closest available same-quarter comparison differs by **−0.10%**.
JPM's adjusted and GAAP estimates are too close to distinguish the basis on
that bank alone. COF provides the stronger cross-check: BEST_EPS differs from
I/B/E/S by **+0.86%**, whereas BEST_EPS_GAAP differs by **−13.9%**. Use BEST_EPS,
not BEST_EPS_GAAP, when replacing the WRDS expectation. The as-of dates are
not identical because WRDS stops on 20 August while Bloomberg starts in
September; estimate revisions and analyst coverage are therefore caveats,
not evidence of exact equality. Test-bank Bloomberg data remain sealed.

## Query interface

The proposed query interface uses only the locked CYTA corpus and our change
cards as retrieval aids. Cards cannot introduce sources outside the corpus
or leak documents excluded for a question. Retrieval filters company, period,
permissions and document exclusions before searching cards and source chunks.
Answers follow the existing JSON contract, with numerical values, units,
source quotations and CYTA's mapped document IDs. The human view uses readable
source labels, but those labels never replace required CYTA citation IDs.

The interface abstains when required evidence is missing, excluded, conflicting
or outside the allowed company/quarter scope. Every quotation must occur in
the source, and the cited evidence must support the claim. Calculations use
cited admissible inputs rather than model guesses. No outside-repo lookup or
web fallback is part of answering these questions.

Only the eighteen development-bank questions from the thirty-two-question
tune split may be used. The fourteen PNC/RF/WFC questions remain unread.
CYTA's eight holdout questions remain inaccessible until the agreed handoff,
after WCTQ's held-out run. Gold never enters prompts. Code, prompts, corpus
hashes and retrieval settings are frozen before holdout evaluation.

The provided parser can check the answer contract; the full CYTA scoring
implementation and numeric tolerances still need clarification. We will
report numeric accuracy, citation validity/support, abstention, false-premise
handling and rubric results separately. WCTQ change recall is not a substitute
for question-answer accuracy. At the agreed token prices, a planning budget
of 6,000 input and 1,000 output tokens is about $0.022 per answer, or $0.40
for eighteen uncached answers. This is a budget example, not a measured query
run. The interface is a design, not yet an implemented or scored result.
