# WCTQ weekly updates

Team: James Huang, An Pham, Aryan Jhaveri. Advisor: Stuart Kozola (Boosted.ai).
One entry per week, newest first. Sources: git history, proposal v2, task splits and meeting notes. Scores are in `docs/results/` and `docs/pilot_runs.md`, not repeated here.

---

## Week of 2 November

- **Meeting with Stuart and CYTA (2 Nov).** First scored JPM 2024Q3 results presented: 39-change answer key (10 high priority); system finds 7 of 10 high-priority changes; recall 33% on the automatic scorer, about 41% on a hand check of earnings-call matches, against about 38% for B2, so no clear advantage over a single prompt yet; numeric accuracy 83%, with both mismatches definition differences (gross vs net buybacks, firm-wide vs segment IB fees). Stuart asked for an updated score and a breakdown of the remaining errors at the 9 November checkpoint. He accepted the CYTA holdout (8 of 40 questions held out, 32 for tuning) on condition it is never used for tuning. Minutes in the team minutes folder.
- **Third labeler (2 Nov):** An's v2.1 labels added (`an_v2.csv`): F1 0.64 and kappa 1.0 against the gold list (`labels/JPM_2024Q3/disagreements.md`).
- **Consensus (2 Nov):** Bloomberg BEst Q3 2026 consensus pulled for all 20 banks; development banks have snapshots 1 to 15 days before release, so none is stale. Held-out banks' file stays sealed (`docs/q3_2026_consensus_status.md`).
- **Results note corrected (3 Nov):** the hand check of earnings-call matches replaces the earlier reading that the system finds only 1 of the call changes; the full run already reads whole transcripts (`docs/results/`).
- **Follow-ups sent (2 Nov):** email to Stuart listing the missing HBAN 2026Q3 transcript and investor decks; Stuart sent an example quarterly analysis report (BAC). CYTA added James to their repository.
- **Planned before 9 Nov (James and Aryan):** segment rules in the materiality step; confirm the hand-matched call pairs and store them as reviewed matches; align the buyback and IB-fee definitions; check the 4 call changes and 6 numbers truly missed; rescore the system and B2 against the same gold list, with an error breakdown; fix missing citations for retrieval call items and update the comparison (Aryan); query interface for CYTA questions (Aryan); freeze the CYTA holdout before any tuning; read the Bloomberg consensus into the pipeline.
- **Open:** 9 November gate criteria; HBAN 2026Q3 transcript and missing decks (Stuart).

## Week of 26 October

- **Meeting with Stuart (29 Oct).** Guidance: tone and sentiment shifts and analyst questions count as material; prioritise by impact on the stock or the business, with external vs company-controlled drivers; about $2 a run is the target, $2.50 acceptable; recall 75% and numeric accuracy 98% are benchmarks, not pass or fail; use an older estimate for the correct quarter if nothing newer exists, never a prior quarter's; design cross-team testing with CYTA; investigate API spending controls.
- **Rubric and labeling guide v2.1 (31 Oct):** tone, analyst questions, priority and driver columns; AI may draft labels (client-approved 31 Oct); segment rule limited to total revenue and net income.
- **Gold answer key (1 Nov):** JPM 2024Q3 reconciled by James and Aryan, with disagreements recorded.
- **First scores (1 Nov):** system and B1 scored against the gold list; B2 scored; results note for 2 Nov in `docs/results/`.
- **B2 pricing:** priced at Sonnet 5.5 list ($2 / $10 per M tokens), the same as the system.
- **Retrieval:** first run about 12 minutes instead of about 30 and under $2, but misses some changes, including call changes; not adopted yet.
- **API access:** plan to run on the API credits in James's Claude Max plan, in a project workspace with a spend limit and no auto-reload.

## Week of 19 October

- **Meeting with Stuart (19 Oct).** A stale consensus may be compared but never presented as the release-day expectation.
- **Transcripts (22 Oct):** Boosted.ai earnings-call transcripts from Stuart added as a source for all 20 banks, through 2026Q3 for every bank except HBAN (2026Q3 missing); this covers both sides of the held-out pairs. Existing sources preferred where both exist.
- **B2 baseline (24 Oct):** first run, then a rerun with year-ago (2023Q3) documents and a run manifest (method, model, tokens, cost, commit); first run archived.
- **Labeling guide v2 draft (24 Oct):** materiality rules per Stuart, per-category examples, rule for metrics and bases with no threshold.
- **Consensus (24 Oct):** WRDS I/B/E/S ends 20 August 2026 for every company; pipeline flags estimates more than 45 days before the release as stale. Per-bank status in `docs/q3_2026_consensus_status.md`.
- **Diagnostics:** `diagnose.py` explains why each gold change was missed and splits XBRL-verified from source-only accuracy.
- **Cost correction:** full JPM run is about $4.60 at list price (earlier $3.60 left out 5 cut-off calls).

## Week of 12 October

- **Data (13 Oct):** filings, releases and structured data collected for the 20 banks.
- **Meeting with Stuart (15 Oct):** 20 US banks, 10 development / 10 held-out, subtypes on both sides, endorsed; licensed data never public, private data repository; Claude model guidance. Proposal v2 written (15 Oct).
- **Repository (15-16 Oct):** data scripts, pipeline skeleton, shared formats, scoring script.
- **Labeling and data docs (17 Oct, An):** labeling guide v1, exhibit map, concept map v1, data licensing list; `.gitignore` blocks restricted files.
- **Retrieval and B2 (17-18 Oct, Aryan):** search layer, chunker, naive-prompt baseline; merged and wired into the pipeline.
- **First answer keys (18 Oct):** An, James and Aryan each labeled JPM 2024Q3.
- **First full JPM run (18 Oct):** 111 figures match SEC XBRL, 0 genuine mismatches, 15 definition gaps excluded; about 30 minutes. Guidance repeated in deck and call merged; materiality judged ex notable items.

## Before the repository (28 September to 11 October)

- **Kickoff with Stuart (28 Sep):** data discovery and a written proposal first; objective left open.
- **Proposal v1 (3 Oct)** and review (week of 5 Oct): change detection first, forecasting and target prices only after a gate.
