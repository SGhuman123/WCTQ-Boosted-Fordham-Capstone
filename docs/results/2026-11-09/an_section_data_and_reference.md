## Data and reference (An)

### Private data repository: set up 6 Nov

- **Repo:** `ankhanhpham/WCTQ-private-data` (private). Invited: James, Aryan, Stuart.
- **Contents (27 files, about 7 MB):** public-source data (SEC XBRL facts, FRED, Yahoo prices and earnings dates), the inventory (document manifest, coverage, gaps, Boosted transcript and deck logs) and the reference tables (concept map, exhibit map, ID crosswalk). Snapshot of the code repository's `wctq_banks` folder.
- **Not included:** EDGAR filings (3.2 GB; the manifest records each URL and SHA-256 hash, so they can be re-downloaded and verified) and script console logs (they may print licensed values).
- **`raw/restricted/` is empty** until licence terms are confirmed per source. The Boosted transcripts are currently in the private code repository (commit `7818ac3`, 22 Oct) and move to the data repository once terms are confirmed. **Question for Stuart:** which of the Boosted transcripts and decks may be stored there, and may they stay in the private code repository until then?

### Boosted.ai documents: logged 6 Nov

- **Boosted transcripts (22 Oct):** 447 imported, closing all 100 transcript gaps in the study window. **Q2 and Q3 2026 calls are in hand for all 20 banks, including the 10 test banks**, so the held-out evaluation can score categories 6 to 9 instead of treating them as abstention-only (proposal v2 Section 6.5). Test banks' Q3 2026 transcripts are stored but sealed until the held-out labeling starts; only the import script has parsed them [to confirm: no team member has opened them].
- **HBAN 2026Q3 transcript** imported with script 16. It is "undated" until HBAN's Q3 release is in the manifest (data scripts 02/03 rerun).
- **109 decks and earnings reports** logged in `inventory/boosted_decks_log.csv` by hash only, never opened. Sealed: C and SCHW 2026Q3 decks, SCHW FY2025, FY2026, FY2026 (1) reports; the SCHW transcript with no quarter (FY0Q0); and the Q3 2026 transcripts of the 10 test banks (C, WFC, MS, STT, NTRS, PNC, FITB, RF, CFG, SCHW).
- **Coverage now counts Boosted files** (change to `10_coverage.py`). Gaps in the study window, 2023Q1 to 2026Q2:

| Missing | Before | After |
|---|---|---|
| Transcript | 100 | 0 |
| Deck | 69 | 11 |
| Supplement | 61 | 61 |

Boosted files fill 58 of the 69 deck gaps: 47 investor decks and 11 earnings reports, which coverage currently counts as decks. Coverage reads quarters from file names; the transcript log flags any file whose text names a different quarter.

- **Deck gaps left:** MS 2026Q1–Q2, HBAN 2026Q1, COF 2026Q1–Q2, SCHW 2023Q3–2024Q1, PNC 2023Q1–Q2, MTB 2023Q1. Outside the window: **MS 2026Q3** (held-out quarter). James raises these with Stuart on 13 Nov.

**Decision needed before the held-out run (week of 16 Nov), not only before the 30 Nov freeze:** the pipeline finds decks only through `doc_manifest.csv`, so the Boosted decks are not used in a run yet. C and SCHW have no decks on EDGAR and MS has few, so for those test banks the held-out run would go without decks. Options: (a) add the Boosted decks to the manifest before the held-out run, for development and test banks alike; (b) run without them and report it as a limitation. Either way it must be the same for all banks, and decided before labeling the held-out pairs.

### Stuart's BAC example (full note: `docs/bac_example_note.md`)

- His report is a short 8-quarter story with 6 headline metrics and 4 "what changed" bullets, each sentence cited at document level. Ours is a ranked single-quarter list measured against guidance and consensus, with location-level citations.
- **Implications for the brief after 9 Nov:** a 3 to 5 item headline section on top of the full list; a code-computed 8-quarter trend table as context (scope addition, needs Stuart's yes); reported and adjusted figures side by side when the bank states both.
- **Questions for Stuart:** (1) Is 3 to 5 headline items the right length? (2) Trend table in Phase 1 or later? (3) Is this Boosted's production format, to match?
