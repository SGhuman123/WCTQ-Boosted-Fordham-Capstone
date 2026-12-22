# WCTQ shared formats: change record and chunk

Version 1, 16 October 2026 (James, task 5.2). For An, Aryan and the CYTA team.

There are two formats. The **change record** is how every detected change is written down, whether it comes from our system, from a baseline (B1, B2) or from a person labeling by hand. The **chunk** is how a piece of a document is passed from the search layer to the extraction step. If we all use these, the pieces fit together on Sunday and the scorer can compare any two lists automatically.

The Python definitions are in `wctq_pipeline/schemas/` (`change_record.py`, `chunk.py`). JSON Schema copies for anyone not using our code are in `wctq_pipeline/schemas/json/`.

## 1. Change record

One row per change. Save as CSV with exactly the columns in `labels/change_record_template.csv` (in this order). Empty cells are fine where a field does not apply.

| Column | What to write | Example |
|---|---|---|
| `change_id` | Unique within the file: `<TICKER>_<QUARTER>_<source>_<number>` | `JPM_2024Q3_james_004` |
| `ticker` | Bank ticker | `JPM` |
| `quarter` | Calendar quarter of the results | `2024Q3` |
| `source` | `system`, `b1`, `b2`, or `human:<name>` | `human:an` |
| `category` | 1 to 11 (table below) | `2` |
| `metric_or_topic` | What changed, in plain words | `Full-year NII guidance` |
| `kpi` | KPI key from the list in section 3, blank for narrative items | `nii` |
| `basis` | `qoq`, `yoy`, `guidance`, `consensus`, or `none` | `guidance` |
| `direction` | One word from the list below | `raised` |
| `size` | Size as the source states it, as text | `+3%`, `+12 bp`, `about $1bn higher` |
| `size_value`, `size_unit` | Optional: size as a number and its unit (`pct`, `bp`, `usd`, `usd_per_share`) | `12`, `bp` |
| `current_value`, `prior_value` | Optional: the two values compared | `12.9`, `13.2` |
| `value_unit` | Unit of those values. People may write as printed: `usd_bn`, `usd_mn`, `pct`, `usd_per_share`. The system writes `usd` (dollars). | `usd_bn` |
| `citations` | `doc_id|location`, several separated by ` ; `. doc_id comes from `inventory/doc_manifest.csv` (transcripts: the file name plus source, e.g. `JPM_2024Q3_2024-10-11_hf_kurry`). Location is a page, table name or chunk_id. | `JPM_8-K_2024-10-11_0000019617-24-000555_EX-99.1|page 1` |
| `confidence` | `high`, `medium`, `low` | `medium` |
| `material` | `true` or `false` (gold lists normally contain only material changes) | `true` |
| `abstained` | `true` when a category could not be assessed (e.g. no transcript). Then citations may be empty. | `false` |
| `abstain_reason` | Why it was not assessed | `transcript missing for 2026Q2` |
| `comparability_flag` | Merger, segment recast, basis difference, notable item | `Q2 included a one-time gain` |
| `notes` | Anything else | |
| `priority` | Labelers, material rows only (labeling guide v2.1, 4.7): `high` or `normal`. Blank otherwise; the system leaves it blank | `high` |
| `driver` | Labelers, material rows only (labeling guide v2.1, 4.7): `external` (rates, markets, credit cycle, regulation) or `company` (management's own decisions). Blank otherwise | `external` |

**Every change needs at least one citation**, unless it is an abstention. The code rejects a row without one.

**Directions:** `up`, `down`, `flat`, `beat`, `miss`, `in_line`, `raised`, `lowered`, `initiated`, `withdrawn`, `narrowed`, `widened`, `reaffirmed`, `added`, `dropped`, `redefined`, `emerged`, `disappeared`, `shift` (tone change with no numeric direction), `na`.

**Categories** (proposal v2, Section 7.2):

| # | Category | # | Category |
|---|---|---|---|
| 1 | Results versus expectations | 7 | Topic emergence or disappearance |
| 2 | Guidance change | 8 | New analyst questions |
| 3 | Segment inflection | 9 | Internal tension |
| 4 | Margin and cost drivers | 10 | Capital allocation and balance sheet |
| 5 | KPI disclosure change | 11 | Accounting and reporting |
| 6 | Management language shift | | |

**Open point for the labeling guide (An):** the eleven categories have no slot for a plain credit move (provision, charge-offs, reserves). For now the system files those under **4** (cost drivers: credit cost), and loan, deposit and capital moves under **10**. Please confirm or change this in the labeling guide, so the system and the gold list use the same convention. Category mismatches lower kappa even when both lists found the same change.

### How the scorer matches two lists

Two changes match when they have the same `basis`, compatible `direction` (for example `up` and `beat` count as the same claim), and either the same `kpi` key or enough overlap in the `metric_or_topic` words. With the same `kpi`, the segment named in `metric_or_topic` (after ` - `, or in a final bracket such as `(CIB)`) must be the same segment; `AWM` and `Asset & Wealth Management` count as the same (5 November). Matches made on topic words alone are marked `needs_review` for a person to confirm. Numbers count as correct when they agree within rounding: half of the last printed digit for amounts written in `usd_bn` or `usd_mn`, otherwise 0.5% relative. So filling in `kpi` and `value_unit` carefully makes scoring more accurate.

**Reviewed matches** (`labels/<PAIR>/reviewed_matches.csv`, read with `--reviewed`). One row per pair checked by hand, overriding the automatic match for that gold row:

| Column | Meaning |
|---|---|
| `gold_id` | the gold row |
| `output_file`, `output_change_id`, `output_topic` | the output row; found by `output_topic` first, because change ids are renumbered when a rerun changes the candidate list |
| `james`, `aryan`, `an` | each reviewer's decision: `clear`, `plausible` or `rejected` |
| `final` | the agreed decision (An decides where James and Aryan differ); blank while pending |
| `reason_james`, `reason_aryan`, `reviewed_run`, `updated` | why, on which run, when |

The scorer then reports recall as a range: `recall_reviewed` counts pairs whose `final` is `clear`; `recall_reviewed_upper` also counts `plausible` and pending pairs. A `rejected` pair never counts.

## 2. Chunk

The search layer returns a list of chunks; the extraction step reads them.

| Field | Meaning |
|---|---|
| `chunk_id` | `<doc_id>#<running number>`, stable across runs |
| `doc_id` | From `inventory/doc_manifest.csv`, or the transcript doc_id |
| `ticker`, `quarter` | e.g. `JPM`, `2024Q3` |
| `doc_type` | `release`, `supplement`, `deck`, `10q`, `10k`, `transcript`, `other` |
| `section` | Nearest heading, table title, or for transcripts `prepared_remarks - <speaker>` / `qa - <speaker>` |
| `page` | Page number if the source has pages, else empty |
| `is_table` | true for table chunks |
| `text` | The text. Table rows one per line, cells joined with ` | ` |

Rules: chunks follow the document's own sections, and **a table row is never split across chunks**. When a table is too long for one chunk, it is split between rows and the header rows are repeated at the top of each part.

**Search function the pipeline calls (Aryan):** `wctq_pipeline/retrieval/search.py` should expose

```python
def search(query: str, ticker: str, quarter: str,
           doc_types: list[str] | None = None, k: int = 8) -> list[Chunk]
```

Until that file exists, the pipeline uses an interim chunker and keyword search in `wctq_pipeline/pipeline/docs.py`. Once `search.py` is there, the pipeline switches to it with no other change. The interim chunker may be a useful starting point for your section and table handling.

## 3. KPI keys

`total_net_revenue, nii, nii_ex_markets, noninterest_income, noninterest_expense, ppnr, provision, pretax_income, net_income, eps_diluted, eps_adjusted, rotce, roe, tbvps, nim, efficiency_ratio, avg_loans, avg_deposits, period_end_loans, period_end_deposits, acl, acl_ratio, nco, nco_ratio, npl, cet1_ratio, slr, buybacks, dividend_per_share, ib_fees, markets_revenue, fixed_income_markets, equity_markets, card_nco_rate, card_delinquency_30plus, auc_a, aum, client_assets, net_new_assets, deposit_cost, segment_revenue, segment_net_income, notable_item, other`

Use `other` for a bank-specific metric and name it in `metric_or_topic`.

## 4. For CYTA

- Citations: we cite as `doc_id|location` (page, table or chunk_id). If you use the same doc_ids from our manifest, both teams' answers point at the same files.
- Our held-out test labels (Q3 2026, test banks) must not be used to build your development questions.
- CYTA's holdout (agreed 2 November): CYTA sent WCTQ only the 32 tune questions (3 November, `docs/cyta/`). WCTQ does not open the questions or split files in CYTA's repository, and gives no AI tool access to them. Citations in our answers use CYTA's `doc_id` (`corpus_documents.csv` maps it to ours).
- Gold labels that quote transcripts or other licensed sources stay in the private data repository.
