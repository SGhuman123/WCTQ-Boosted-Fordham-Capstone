# Boosted / Stuart deck coverage

Prepared from `inventory/boosted_decks_log.csv` (Stuart's PDFs, hashed only) and
the same-day EDGAR deck rule in `reference/exhibit_map.csv` (a deck counts only
when it is filed on the same day as the Item 2.02 earnings release). Window:
2023Q1–2026Q3, all 20 banks (300 bank-quarters).

Boosted files are a **separate source** (`source=boosted`). The pipeline uses a
Boosted presentation as the `deck` input only when no same-day EDGAR deck is
present. Annual or unquartered `kind=report` files are logged and may be
converted, but they are not used as the quarterly earnings deck.

Converted text stays under `raw/restricted/boosted/decks_text/` and is not
committed. Test-bank Q3 2026 decks are converted by script only; this note
prints counts, paths and character lengths, never the text.

## Conversion status

- Converted this run: 109 files (5 sealed).
- Logged presentations: 95 files covering 94 bank-quarters. Logged reports: 14.
- Banks in the Boosted presentation set: C, COF, HBAN, MS, SCHW.
- Banks with no Boosted presentation: JPM, BAC, GS, BNY, USB, TFC, MTB, KEY, WFC, STT, NTRS, PNC, FITB, RF, CFG.

## Bank-quarters in the window

| Source of the earnings deck | Count |
|---|---|
| Both EDGAR same-day and Boosted presentation | 4 |
| EDGAR same-day only | 222 |
| Boosted presentation only (fills an EDGAR gap) | 51 |
| Neither (no pipeline deck) | 23 |
| Total | 300 |

## Bank-quarters with no earnings deck

No same-day EDGAR deck and no Boosted presentation. A Boosted *report* for the
same quarter, if any, is noted but is not used as the deck.

| Bank | Quarter | Set | Boosted report only? |
|---|---|---|---|
| MTB | 2023Q1 | dev |  |
| HBAN | 2026Q1 | dev |  |
| COF | 2026Q1 | dev |  |
| COF | 2026Q2 | dev |  |
| MS | 2026Q1 | test |  |
| MS | 2026Q2 | test |  |
| MS | 2026Q3 | test |  |
| PNC | 2023Q1 | test |  |
| PNC | 2023Q2 | test |  |
| SCHW | 2023Q1 | test | yes |
| SCHW | 2023Q2 | test | yes |
| SCHW | 2023Q3 | test |  |
| SCHW | 2023Q4 | test |  |
| SCHW | 2024Q1 | test |  |
| SCHW | 2024Q2 | test | yes |
| SCHW | 2024Q3 | test | yes |
| SCHW | 2024Q4 | test | yes |
| SCHW | 2025Q1 | test | yes |
| SCHW | 2025Q2 | test | yes |
| SCHW | 2025Q3 | test | yes |
| SCHW | 2025Q4 | test | yes |
| SCHW | 2026Q1 | test | yes |
| SCHW | 2026Q2 | test | yes |

## Held-out-relevant quarters (2025Q3, 2026Q2, 2026Q3)

| Bank | Quarter | Set | Pipeline deck source |
|---|---|---|---|
| JPM | 2025Q3 | dev | edgar |
| JPM | 2026Q2 | dev | edgar |
| JPM | 2026Q3 | dev | edgar |
| BAC | 2025Q3 | dev | edgar |
| BAC | 2026Q2 | dev | edgar |
| BAC | 2026Q3 | dev | edgar |
| GS | 2025Q3 | dev | edgar |
| GS | 2026Q2 | dev | edgar |
| GS | 2026Q3 | dev | edgar |
| BNY | 2025Q3 | dev | edgar |
| BNY | 2026Q2 | dev | edgar |
| BNY | 2026Q3 | dev | edgar |
| USB | 2025Q3 | dev | edgar |
| USB | 2026Q2 | dev | edgar |
| USB | 2026Q3 | dev | edgar |
| TFC | 2025Q3 | dev | edgar |
| TFC | 2026Q2 | dev | edgar |
| TFC | 2026Q3 | dev | edgar |
| MTB | 2025Q3 | dev | edgar |
| MTB | 2026Q2 | dev | edgar |
| MTB | 2026Q3 | dev | edgar |
| HBAN | 2025Q3 | dev | boosted |
| HBAN | 2026Q2 | dev | boosted |
| HBAN | 2026Q3 | dev | boosted |
| KEY | 2025Q3 | dev | edgar |
| KEY | 2026Q2 | dev | edgar |
| KEY | 2026Q3 | dev | edgar |
| COF | 2025Q3 | dev | boosted |
| COF | 2026Q2 | dev | MISSING |
| COF | 2026Q3 | dev | boosted |
| C | 2025Q3 | test | boosted |
| C | 2026Q2 | test | boosted |
| C | 2026Q3 | test | boosted |
| WFC | 2025Q3 | test | edgar |
| WFC | 2026Q2 | test | edgar |
| WFC | 2026Q3 | test | edgar |
| MS | 2025Q3 | test | boosted |
| MS | 2026Q2 | test | MISSING |
| MS | 2026Q3 | test | MISSING |
| STT | 2025Q3 | test | edgar |
| STT | 2026Q2 | test | edgar |
| STT | 2026Q3 | test | edgar |
| NTRS | 2025Q3 | test | edgar |
| NTRS | 2026Q2 | test | edgar |
| NTRS | 2026Q3 | test | edgar |
| PNC | 2025Q3 | test | edgar |
| PNC | 2026Q2 | test | edgar |
| PNC | 2026Q3 | test | edgar |
| FITB | 2025Q3 | test | edgar |
| FITB | 2026Q2 | test | edgar |
| FITB | 2026Q3 | test | edgar |
| RF | 2025Q3 | test | edgar |
| RF | 2026Q2 | test | edgar |
| RF | 2026Q3 | test | edgar |
| CFG | 2025Q3 | test | edgar |
| CFG | 2026Q2 | test | edgar |
| CFG | 2026Q3 | test | edgar |
| SCHW | 2025Q3 | test | MISSING |
| SCHW | 2026Q2 | test | MISSING |
| SCHW | 2026Q3 | test | boosted |

## Outstanding files still expected from Stuart

From the 14 November task split (and the 13 November minutes). None of these
have a Boosted presentation in the log. MS 2026Q3 is the held-out test quarter.

| Bank | Quarter | EDGAR same-day deck? | Pipeline deck source |
|---|---|---|---|
| COF | 2026Q1 | false | MISSING |
| COF | 2026Q2 | false | MISSING |
| SCHW | 2023Q4 | false | MISSING |
| SCHW | 2024Q1 | false | MISSING |
| HBAN | 2026Q1 | false | MISSING |
| MS | 2026Q1 | false | MISSING |
| MS | 2026Q2 | false | MISSING |
| MS | 2026Q3 | false | MISSING |

## Late-deck rule

Files arriving after this inventory are included only if they can be added to
the manifest before the system freeze (proposed Saturday 21 November). The same
rule applies to every bank. Otherwise they are recorded as missing and reported
as a limitation.

