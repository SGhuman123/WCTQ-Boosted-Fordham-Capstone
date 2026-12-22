# What Stuart's BAC example implies for our brief

An, 5 Nov 2026 (task split 3 Nov). Source: Boosted.ai / Alfa Research, "Bank of America quarterly analysis, 2024 Q4 to 2026 Q3" (Boosted AI/Reference/). Feeds rubric v2.2 and the brief after Nov 9. BAC is a development bank, so reading it breaks no test-bank rule.

## What the example does

| Aspect | BAC example | Our brief today |
|---|---|---|
| Layout | Overview (4 short paragraphs), one paragraph block per quarter for 8 quarters, "What changed since last quarter" (4 bullets), numbered sources | Ranked list of changes for one quarter pair, rest in an appendix |
| Number of items | 4 "what changed" bullets; 6 metrics tracked | Up to 12 in the brief; JPM 2024Q3 gold has 39 |
| Time span | 8 quarters, every metric QoQ and YoY | One pair (t-1 to t) plus YoY |
| How a change is explained | Metric, level, % QoQ and YoY, then one driver from management where given; one-off item shown reported and adjusted ($1.2B settlement; adjusted net income) | Same template slots; driver in one or two sentences |
| Compared against | Prior quarters only | Prior quarter, year-ago, guidance, consensus |
| Coverage | NII, noninterest income, revenue, expense, net income, CET1 | Also credit, NIM, segments, capital return, guidance, call narrative |
| Citations | Document-level footnotes | Document plus location; abstentions shown |

## What it implies

1. **Lead with a short headline section.** 3 to 5 changes on top, written like the example's "what changed" bullets, then the full ranked list. The gold key stays complete; only the brief's layout changes.
2. **Add a code-computed trend table as context.** 8 quarters of the universal KPIs from XBRL, QoQ and YoY. No LLM involvement, so it fits our design rule. It is a scope addition: confirm with Stuart first.
3. **Show reported and adjusted when the bank states both.** Matches our notable-item rule; make it a fixed template slot.
4. **Keep what the example lacks.** Expectations (guidance, consensus), credit and the call narrative are where H1 says structured data falls short. The example shows the gap.
5. **Citations: ours are stricter, keep them.** Several example sources say "data 2023-11-18 to 2024-11-11" but are cited for 2026 figures. A location-level citation check would flag this. Worth showing CYTA as a citation-accuracy case.

## Risk to note

The report shows BAC's 2026Q3 changes. If we run the optional split (development banks, 2026Q2 to Q3), BAC's Q3 labels should come from someone who has not read this report, or the report should be noted as seen in the label file.

## Questions for Stuart (Nov 9)

1. Is a 3 to 5 item headline section the length you want on top of the full list?
2. Should Phase 1 include the multi-quarter trend table, or is that later?
3. Is this example Boosted's production format, so we should match its sections or fields?
