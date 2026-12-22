# Aryan's comments on labeling guide v2.2, 11 Nov 2026

## A. Labeling guide v2.2 draft (`labels/labeling_guide_v2.2_DRAFT.md`)

Most of these came up while I labeled USB 2024Q3 under v2.1. The USB row numbers are in `labels/USB_2024Q3/aryan.csv`.

1. **Section 13, point 4 vs Section 4.2 / 5 / 6 (same-quarter guidance).** Point 4 says category 1 vs same-quarter guidance is "dropped for v2". But the 4.2 table still has "NII outside the guided range, or at least 1% from the guided point". Section 5 still lists "vs guidance for that same quarter" under category 1, and Section 6 still has `basis=guidance` for it. Please pick one. On USB, Q3 NII came in +2.8% against a "relatively stable" guide. I kept it as a row and flagged it (004), because the NII QoQ row (013) already covers the move.

2. **Section 4.7 priority, reserve flips.** 4.7 lists "a reserve build turning into a release" as typically `high`, and 4.2 makes any flip material. On USB the flip was a $30mn build in Q2 to a $7mn release in Q3, on a provision of about $557mn. I'd add a size floor for both the material call and the `high` label. One option: the swing must be at least 10% of the quarter's provision.

3. **Section 4.2 Credit, loan categories vs segments.** The NCO rule is firm-wide, and the segment rule covers a reported segment's KPIs. Neither says what to do with loan categories that aren't segments. USB credit card sits inside Payment Services; CRE is a loan type. I applied the 10 bp rule to them by analogy (017, 018). Please say yes or no. The new 20 bp YoY rule raises the same question.

4. **Section 4.2 Segments, sign flips on tiny moves.** WCCIB revenue YoY growth went from +2.4% to -0.4%. That's a "sign flip", so it's material by rule, but it's a 2.8 pp wiggle on a flat line (025). I'd add a floor, e.g. the flip counts only if the growth rate moves by at least 3 pp.

5. **Section 4.2 Segments (v2.2 KPI wording), small and treasury segments.** The new wording makes a segment's average loans or deposits count whenever they pass 2%. On USB that would also pull in Payment Services deposits (-2.0%, on about $2.7bn) and Treasury and Corporate Support balances, which are funding lines. I left those out. I'd exclude treasury/corporate segments and add a minimum size.

6. **Section 4.2 header "material at or above", exact-threshold cases.** USB Payment Services average loans were exactly +2.0% printed (026). Please say whether we judge on the printed, rounded figure or on the figure code computes (Section 7 says code computes every number). The two can fall on different sides of the line.

7. **Section 4.2 Guidance "any change except a plain reaffirmation", wording-only changes.** USB moved expense guidance from "$16.8B or less" to "$16.8B" (007). It moved NII from "in the $16.1B to $16.4B range" to "the higher end" of the same range, on the call only; the deck slide was unchanged. Please say whether dropping "or less" or moving within a range is `narrowed` (material) or `reaffirmed`. Also say whether a change said only on the call counts the same as one on the slide.

8. **Section 5 category 5 / pass 5, deck disclosures.** Pass 5 compares supplement line lists only. USB dropped its cumulative deposit-beta chart from the deck between Q2 and Q3 (028). Nothing in the guide says whether a dropped deck chart or deck KPI counts. I'd either add deck disclosures to pass 5 or say they're out.

9. **Section 8 recasts, unexplained restatements.** Section 8 says to write a category 11 row in the quarter a recast first appears. USB's Q3 documents changed Q2 segment figures and reorganized the WCCIB sub-lines, with only the generic "prior period results were restated" sentence (027). Please say whether an unexplained restatement counts. Also say how to run the segment YoY-growth test when t-1's growth exists only on the old basis; I used the as-reported figure with a `recast:` flag.

10. **Section 4.4 and 8, one-off items the bank doesn't flag.** 4.4 handles items "the bank itself flags". USB's Q3 securities losses weren't a USB notable item but were about 5% of net income after tax (011). The offsetting tax settlements had no dollar amount at all (012). Please add a line for unflagged one-offs, and for one-offs with no stated amount.

11. **Section 2 point 6, AI-drafted test-bank labels (tightening).** Stuart's 10 Nov email says "same rubric applied and ... human reviews of the results to verify them". The clause matches that. Things I'd tighten:
    - **(a)** "A person reviews every row" only checks rows the AI wrote, not ones it missed. Add one required independent pass for omissions: release page 1, the outlook slide, and the call Q&A.
    - **(b)** Keep the AI draft as its own version (commit the draft, then the reviewed file) and log how many rows the reviewer changed, added or removed. That's our evidence the review happened. I did this for USB.
    - **(c)** "The tool is kept to that bank's documents": say whether the vendor consensus (WRDS/Bloomberg) and the bank's own year-ago release (for the seasonality check) are allowed. Both are needed and neither is a "document" in the manifest sense.
    - **(d)** The first-row note should name the model used, not just "AI". That makes the "different model from the system" point checkable.
    - **(e)** "Every labeler uses this version" means v2.2 has to be agreed before anyone starts a test bank. Can we fix a date, e.g. Thursday night?
    - **(f)** With one labeler per test bank, there's no agreement check. Could we double-label one test bank, or a sample of rows, as a spot check?
