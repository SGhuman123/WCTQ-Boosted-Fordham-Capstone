# Data Sources and Collection Log

> **Current scope (December 2026):** WCTQ now covers 20 US banks, not the 42-company watchlist below. See [handoff/README.md](handoff/README.md) for current coverage and document lists. This file remains the record of the original October collection.

**Projects:** What Changed This Quarter (WCTQ) and Can You Trust the Answer (CYTA), Boosted.ai × Fordham MSQF
**Collected by:** James Huang, 2–3 October 2026
**Status:** Collection complete for every source currently available. Known gaps are listed in [Known gaps and limitations](#known-gaps-and-limitations).

This file explains where every dataset came from, how it was pulled, what was changed along the way, and what to watch out for when using it. Every number in the data was retrieved directly from the source system by the scripts or Bloomberg formulas described below; nothing was typed in by hand.

---

## 1. Scope

| Item | Choice |
|---|---|
| Watchlist | 42 companies: the Dow 30 as of 29 June 2026 (Alphabet replaced Verizon that day) plus 12 sector fill-ins |
| Dow 30 | AAPL, AMGN, AMZN, AXP, BA, CAT, CRM, CSCO, CVX, DIS, GOOGL, GS, HD, HON, IBM, JNJ, JPM, KO, MCD, MMM, MRK, MSFT, NKE, NVDA, PG, SHW, TRV, UNH, V, WMT |
| Fill-ins | XOM, LIN, NEE, DUK, PLD, AMT, META, BAC, LLY, UNP, AMD, PEP |
| Proposed pilot | MSFT, GOOGL, JPM, JNJ, CAT, KO, CVX, NEE |
| Structured data window | 1 Jan 2021 onward (so every quarter has a year-ago comparison) |
| Document window | 2024 Q1 onward (10 quarters, giving 8 quarters with both a prior and a year-ago comparison) |
| Held-out test quarter | Calendar Q3 2026 (reported mid-October to mid-November 2026) |

The watchlist is set in `config.py`. Changing it there changes every script.

---

## 1a. Why each dataset matters

WCTQ asks whether a system can find what materially changed in a company's quarter and explain it with citations. CYTA asks whether a financial AI answer can be trusted. Each dataset plays a specific role in one or both.

| Dataset | Role in WCTQ (change detection) | Role in CYTA (trust benchmark) |
|---|---|---|
| **Press releases (8-K EX-99.1)** | The first and most-read earnings document: headline results, non-GAAP figures, guidance. The main input for number-based changes | Source documents for questions and citations |
| **10-Q / 10-K** | MD&A narrative, segment notes, risk factors: where quiet changes in language and disclosure appear | The core documents most existing benchmarks (e.g. FinanceBench) are built on |
| **Call transcripts** | The only source for tone shifts, topics appearing or disappearing, first-time analyst questions, and tension between prepared remarks and Q&A (4 of the 11 change categories) | Optional: multi-document synthesis questions |
| **XBRL facts, as first reported** | The answer key: every number the LLM extracts is checked against what the company tagged. Also the input to deterministic change calculations | The answer key for numeric accuracy scoring |
| **Restated-value log** | Flags comparisons that would be wrong if restated numbers were used | Ready-made "wrong period or comparison base" test cases |
| **Compustat** | Cross-check on extracted figures; report dates; fiscal-to-calendar mapping; history back to 2021 for year-over-year comparisons | Cross-check on answer keys |
| **I/B/E/S consensus and actuals** | The "versus expectations" reference point: a beat or miss against consensus is often the most material change | Questions about surprises and expectations |
| **I/B/E/S analyst-level estimates** | Analysts revising after a release is an **outside signal of materiality**, independent of our own labels: changes analysts reacted to should rank high | — |
| **Prices and returns (CRSP, Yahoo), market factors** | The stock's abnormal return around a release is a second outside materiality signal, and the starting point for any Phase 2 forecast work | — |
| **Bloomberg as-reported fundamentals and consensus** | A second, independent source to validate WRDS and XBRL figures; forward-year consensus and target prices for Phase 2–3 | Cross-check source |
| **Bloomberg snapshot (expected report dates)** | Schedules collection of the held-out Q3 2026 quarter as each company reports | — |
| **FRED macro series** | Context for *why* a change matters (rates for banks and utilities, oil for energy, consumer data for retail) | — |
| **QA benchmarks (FinanceBench, FinQA, ConvFinQA, TAT-QA)** | Reusable grading ideas | Starting point for question design, difficulty tiers and scoring |
| **Document manifest (stable IDs, hashes)** | Every citation points to an exact, unchanged file | Citation checks need identical source copies across both teams |

---

## 1b. Key decisions and why they were made

| Decision | Reason | Alternative considered |
|---|---|---|
| **Dow 30 plus 12 fill-ins (42 companies)** | Within Stuart's suggested 30–50; large, liquid, widely covered companies have consensus estimates and transcripts. Fill-ins cover sectors the Dow underweights (utilities, real estate, energy, materials) | Dow 30 alone: lighter, but leaves sectors with one company or none |
| **Calendar-quarter reporters preferred for fill-ins and pilot** | Quarters compare cleanly across companies; off-calendar companies need mapping | Any large company |
| **Pilot of 8, one per sector** | Enough variety to test whether one approach works across very different businesses (a bank, a utility, an energy company) while staying small enough to label by hand | Full universe from the start: too slow to iterate |
| **Structured data from 2021, documents from 2024** | Structured data is cheap to store and query, and 5+ years allows year-over-year comparisons. Documents are what the LLM processes, so their volume drives cost; 10 quarters gives 8 briefs with both a prior and a year-ago quarter | Stuart's 15–30 quarters for documents: extend only if Phase 2 forecasting needs it |
| **Q3 2026 as the held-out test** | Reported after the training cutoff of current models, so results cannot reflect memorised answers. Labelled before the system runs; system frozen before testing | A historical quarter: risks contamination |
| **As-first-reported figures** (XBRL earliest filing, Bloomberg `FILING_STATUS=OR`) | A "what changed" comparison must use the numbers investors saw at the time. Restatements (e.g. after spin-offs) silently change history and would create false changes or false errors | Latest values: simpler but wrong for this purpose |
| **Match companies on CIK, not ticker** | Tickers get reused and changed; CIKs and GVKEYs are permanent. The XOM case (new registrant in 2026) showed why IDs must be checked | Ticker matching |
| **Unadjusted I/B/E/S tables** | Directly comparable with reported EPS. Split-adjusted figures would not match the release | Adjusted tables |
| **I/B/E/S, not Bloomberg, for next-quarter consensus history** | Bloomberg's relative-period (`1FQ`) history is patchy; I/B/E/S records each forecast against a fixed fiscal period | Bloomberg only |
| **Analyst-level estimates only from 2024** | Only needed for the document window; keeps the pull light | Full history |
| **Everything labelled by calendar quarter** | Lets WMT, HD, NKE and others line up with calendar reporters. Rules (period end minus 45 days; release minus 75 days) were tested on the hardest cases | Fiscal labels: misaligned comparisons |
| **Yahoo for 2026 prices** | Fordham's CRSP is the annual edition and ends 2025; Yahoo is free and current. CRSP stays the source of record for 2021–2025 | Bloomberg daily prices: uses terminal time and licence limits |
| **BAA10Y added alongside the ICE high-yield spread** | FRED only shows three years of ICE data; Baa minus 10-year has full history | ICE only |
| **Public transcript dataset for history** | Free, covers all 42 companies through early 2025, no duplicates | Bloomberg one-by-one: hundreds of manual downloads |
| **Manual Bloomberg transcripts stopped after one** | One file per call does not scale (over 200 missing); agreed with the professor. A bulk feed request to Boosted.ai is the scalable fix | Collecting by hand |
| **Develop the pilot on 2024 quarters** | 2024 is the latest period where filings, transcripts, XBRL, Compustat and I/B/E/S are all complete, so no gap blocks development | Wait for recent transcripts |
| **Bloomberg used only for gap-filling** | Academic licence limits downloads and sharing; WRDS and SEC are reproducible and shareable | Bloomberg as primary source |
| **Raw files never edited; licensed data kept separate** | Hashes in the manifest prove each citation points at the original. Public versus restricted folders make it clear what can be shared with the other team and Boosted.ai | One mixed folder |
| **Every number retrieved by script or formula, none typed** | Reproducibility and auditability: anyone can rerun the scripts and get the same files | Copying figures by hand |

---

## 2. Folder layout

```text
BoostedAI_bloomberg/
  bloomberg_session_2026-10-02.xlsx        Bloomberg workbooks (values pasted, formulas removed)
  bbg_loader_2_fundamentals_more.xlsx
  bbg_loader_3_consensus_detail.xlsx
  bbg_loader_4_snapshot_guidance.xlsx
  wctq_data_scripts/wctq_data/             collection scripts 01-11, config.py, sec.py
  wctq_data/
    reference/      watchlist_ids.csv, filings_index.csv, id_crosswalk.csv
    inventory/      wrds_access.csv, wrds_keyword_tables.csv, doc_manifest.csv,
                    coverage_long.csv, coverage_matrix.csv, gaps.csv
    raw/public/     edgar/  xbrl/  fred/  yahoo/  benchmarks/        (shareable)
    raw/restricted/ wrds/  bloomberg/tidy/  transcripts/             (licensed: team only)
```

**Rule:** `raw/public/` can be shared with the CYTA team and eventually Boosted.ai. `raw/restricted/` holds WRDS, Bloomberg and transcript data under licence and stays within the team. Raw files are never edited after download; any cleaning goes in a separate folder.

---

## 3. SEC EDGAR filings (both teams)

**Scripts:** `02_edgar_index.py` (list of filings), `03_edgar_download.py` (download)
**Source:** SEC EDGAR, free. Endpoints: `www.sec.gov/files/company_tickers.json` (ticker to CIK), `data.sec.gov/submissions/CIK##########.json` (filing history), each filing's `-index.htm` page (list of documents).
**Access rules followed:** User-Agent header with name and email; at most about 7 requests per second (SEC's limit is 10).

**What was kept**
- All 10-K and 10-Q filings (and amendments) filed from 1 Jan 2024: the main document only.
- All 8-K filings under Item 2.02 (results of operations) and Item 7.01 (Reg FD): the 8-K itself plus every EX-99.x exhibit. EX-99.1 (or plain EX-99) is normally the earnings press release; EX-99.2 is often slides or CFO commentary.

**Outputs**
- `reference/filings_index.csv`: one row per filing (ticker, CIK, form, filing date, period date, acceptance time, accession number, 8-K items).
- `raw/public/edgar/<TICKER>/<form>_<period>_<accession>/<doctype>_<filename>`: original files, unchanged.
- `inventory/doc_manifest.csv`: one row per document, with a stable `doc_id`, the source URL and a SHA-256 hash, so citations can point at an exact file and both teams use identical copies.

**Issues found and fixed**
- **Heavy filers:** JPM, GS and BAC file thousands of prospectuses, which push earnings filings out of SEC's "recent" list. The script also reads the older history pages.
- **Amended filings:** document types such as `10-Q/A` contain a slash, which broke file paths on Windows. The slash is now removed from file names.
- **ExxonMobil:** since September 2026, SEC's ticker file maps XOM to a new registrant, "ExxonMobil Holdings Corp" (CIK 2115436). All earlier filings sit under Exxon Mobil Corp (CIK 34088). Both CIKs are now used for XOM (`EXTRA_CIKS` in `config.py`). The reorganisation itself is a corporate event worth keeping as a test case.
- **Exhibit naming:** NEE and HON label their press release `EX-99` instead of `EX-99.1`; both are treated as releases.

---

## 4. XBRL financial facts (both teams: the numeric answer key)

**Script:** `04_xbrl_facts.py`
**Source:** SEC company facts API, `data.sec.gov/api/xbrl/companyfacts/CIK##########.json`, free. These are the figures each company tagged in its own filings.

**Method**
- Every fact for every concept (us-gaap, dei and other standard taxonomies) with a period ending on or after 1 Jan 2021 is flattened into one long table.
- Each fact keeps the filing it came from (accession number, form, filing date).
- Periods are classified by length: quarter (80–100 days), half, nine months, year, or instant (balance-sheet date).
- **As first reported:** for each company, concept, unit and period, the value from the **earliest** filing is kept. This avoids restated numbers overwriting what investors originally saw.

**Outputs** (`raw/public/xbrl/`)
- `facts_long.parquet`: every fact from every filing.
- `facts_first_reported.parquet`: one value per period, as first reported.
- `restated_values.csv`: every period where a later filing changed the number. These are a natural source of "wrong period or comparison base" test cases.

**Limits**
- Company facts carry no segment breakdowns (XBRL dimensions). Segment detail needs the SEC Financial Statement and Notes data sets (not yet pulled) or Compustat segments.
- Fiscal Q4 is usually reported only as a full year in the 10-K. Derive Q4 as full year minus nine months.

---

## 5. WRDS (Wharton Research Data Services)

**Scripts:** `01_wrds_inventory.py` (what the subscription includes), `05_wrds_pull.py` (the pull)
**Access:** Fordham WRDS account, via the `wrds` Python package (Duo two-factor on connection). All WRDS data is licensed and kept in `raw/restricted/wrds/`.

### 5.1 What Fordham's subscription includes (checked 2 Oct 2026)

| Library | Access | Notes |
|---|---|---|
| Compustat (`comp`), segments (`comp_segments_hist_daily`) | Yes | |
| CRSP (`crsp`, `crsp_a_ccm`, `crsp_a_indexes`, `crsp_a_stock`) | Yes | **Annual edition only:** stock data ends 2025-12-31 |
| I/B/E/S (`ibes`) | Yes | Consensus, actuals, detail. Guidance tables refused |
| Capital IQ common IDs (`ciq_common`) | Yes | |
| WRDS link tables, Fama-French (`ff`) | Yes | |
| Capital IQ Transcripts | **No** | Tables listed but permission denied |
| I/B/E/S Guidance | **No** | Permission denied |
| Capital IQ Key Developments | **No** | Permission denied |
| Compustat Snapshot (point-in-time) | Not visible | XBRL first-reported values cover this need |
| OptionMetrics, RavenPack | Not visible | Optional |

### 5.2 Tables pulled

| File | Source table | Filter and notes |
|---|---|---|
| `compustat_fundq.parquet` | `comp.fundq` | Matched on CIK; standard filters `indfmt='INDL'`, `datafmt='STD'`, `popsrc='D'`, `consol='C'`; from 2021. Includes `rdq` (report date), `datacqtr` (calendar quarter) and `datafqtr` (fiscal quarter) |
| `compustat_segments.parquet` | `comp_segments_hist_daily.wrds_segmerged` | Mostly annual, so coarse |
| `crsp_daily.parquet` | `crsp.dsf_v2` | Daily returns, prices, market cap, volume; ends 2025-12-31 |
| `market_daily.parquet` | `ff.factors_daily` | Market, size, value, momentum and risk-free factors; ends late summer 2026 |
| `ibes_actuals.parquet` | `ibes.actu_epsus` | Unadjusted actual EPS with announcement date **and time** |
| `ibes_consensus.parquet` | `ibes.statsumu_epsus` | Monthly unadjusted EPS consensus (mean, median, count, spread, high, low) |
| `ibes_consensus_other.parquet` | `ibes.statsumu_xepsus` | Revenue, FFO and other measures |
| `ibes_detail.parquet` | `ibes.detu_epsus` | Analyst-level estimates from 2024, used to see revisions after each release |
| `reference/id_crosswalk.csv` | Link tables | Ticker, CIK, GVKEY, PERMNO, I/B/E/S ticker |

**ID links:** GVKEY from Compustat (matched on CIK, more reliable than tickers); PERMNO via `crsp.ccmxpf_lnkhist` (link types LU/LC, primary links only); I/B/E/S ticker via `wrdsapps_link_crsp_ibes.ibcrsphist` (best score per PERMNO).

**Issues found and fixed**
- **Prologis (PLD) had no I/B/E/S link.** It was looked up manually in `ibes.idsum`: today's Prologis Inc (CUSIP 74340W10) carries the legacy code **AMBP** (AMB Property was the surviving entity of the 2011 merger). Its four I/B/E/S tables were pulled separately, appended, and the crosswalk updated.
- **Legacy I/B/E/S tickers are correct, not errors:** HON = ALD (AlliedSignal), JPM = CHL (Chemical Bank), BAC = NCB (NationsBank), CVX = CHV, XOM = XON, NEE = FPL, TRV = STPL (St. Paul), META = FBK, GOOGL = GOOG.
- **Share classes:** GOOGL maps to the class A share (PERMNO 90319).
- **REITs (PLD, AMT):** analysts forecast FFO rather than EPS, so EPS detail is thin. Use the FFO measure in `ibes_consensus_other`.
- **GVKEY formatting:** Compustat stores GVKEY as six characters with leading zeros; the crosswalk CSV drops them. Pad to six characters before joining.

---

## 6. Bloomberg Terminal (Fordham lab, 2 Oct 2026)

**Method:** four Excel workbooks with Bloomberg Excel add-in formulas (`BDH` for history, `BDS` for tables, `BDP` for current values), refreshed on the terminal, then **pasted as values** so they open anywhere. Each company is a block of columns; the formula sits in row 4 and fills downward. `11_tidy_bloomberg.py` turns each workbook into tidy CSVs in `raw/restricted/bloomberg/tidy/` and prints sense-checks.

| Workbook / sheet | Formula and fields | Settings |
|---|---|---|
| `bloomberg_session` FUND_Q | BDH: SALES_REV_TURN, GROSS_PROFIT, IS_OPER_INC, NET_INCOME, IS_DILUTED_EPS, IS_COMP_EPS_ADJUSTED, CF_FREE_CASH_FLOW | `Per=Q`, from 2021, latest (restated) values |
| FUND_Q_OR | Same fields | Plus `FILING_STATUS=OR`: **as originally reported** |
| CONSENSUS | BDH: BEST_EPS, BEST_SALES | `Per=M`, `BEST_FPERIOD_OVERRIDE=1FQ` (next fiscal quarter) |
| EARN_DATES | BDS: EARN_ANN_DT_TIME_HIST_WITH_EPS | Full announcement history with dates and times |
| `loader_2` FUND_MORE / FUND_MORE_OR | BDH: EBITDA, IS_SGA_EXPENSE, IS_RD_EXPEND, IS_INT_EXPENSE, IS_INC_TAX_EXP, IS_SH_FOR_DILUTED_EPS, CF_CASH_FROM_OPER, CAPITAL_EXPEND, CF_DVD_PAID, CF_DECR_CAP_STOCK, BS_TOT_ASSET, BS_CASH_NEAR_CASH_ITEM, SHORT_AND_LONG_TERM_DEBT, BS_INVENTORIES | `Per=Q`; latest and `FILING_STATUS=OR` |
| FIN_BANKS (JPM, BAC, GS) | BDH: NET_INTEREST_INCOME, NET_INT_MARGIN, IS_PROV_FOR_LOAN_LOSS, BS_TOT_LOAN, BS_CUSTOMER_DEPOSITS, BS_TIER1_COM_EQUITY_RATIO, NON_INT_INC (EFFICIENCY_RATIO invalid) | `Per=Q`, as originally reported |
| FIN_INSURERS (TRV) | Field names invalid; empty | To redo with correct names from `FLDS` |
| `loader_3` CONS_NEXT_Q | BDH: BEST_EPS_HI/LO/NUMEST/STDDEV, BEST_SALES_HI/LO, BEST_GROSS_MARGIN, BEST_EBITDA, BEST_NET_INCOME | `Per=M`, `1FQ` |
| CONS_NEXT_FY | BDH: BEST_EPS, BEST_SALES | `Per=M`, `BEST_FPERIOD_OVERRIDE=1BF` (blended forward year) |
| TARGET_RATING | BDH: BEST_TARGET_PRICE, BEST_ANALYST_RATING | `Per=M` |
| `loader_4` SNAPSHOT | BDP: NAME, ID_CUSIP, ID_ISIN, GICS sector and industry, EQY_FISCAL_YR_END, CUR_MKT_CAP, EXPECTED_REPORT_DT, EXPECTED_REPORT_TIME, LATEST_ANNOUNCEMENT_DT, BEST_EPS | Current values as of 2 Oct 2026 |
| GUIDANCE | Not filled (field names not found in time) | |

**Checks and caveats**
- **As-originally-reported works:** the restatement files show many differences between original and latest values, concentrated in spin-offs and reorganisations (J&J/Kenvue, 3M/Solventum, IBM/Kyndryl and others).
- **Future months removed:** monthly sheets were set to end on 31 Dec 2026, so Bloomberg filled October to December 2026 with copied-forward values. `11_tidy_bloomberg.py` drops every row dated after the day it runs. Next refresh: set the End date to yesterday.
- **Next-quarter consensus (`1FQ`) is patchy:** gaps for most companies, and none for long stretches for AMZN, GOOGL, AMT and META. The forward-year series (`1BF`) is complete. **Use I/B/E/S on WRDS for next-quarter consensus history.**
- **Line items not originally reported:** where the as-originally-reported sheet is blank but the latest sheet has a value (e.g. interest expense for AAPL and AXP), Bloomberg filled the item in later. Prefer XBRL first-reported values for those fields.
- **Expected blanks:** banks, insurers, Visa, REITs, utilities and UNP do not report gross profit, SG&A, R&D or inventory; banks have no EBITDA or free cash flow.
- **Known single gaps:** NEE 2021 Q4 (fill from Compustat or XBRL); Nike's newest quarter not yet in the as-reported series.
- **EARN_DATES columns 4–6 have no headers** (they appear to be reported EPS, comparable EPS and the estimate). Confirm with `FLDS` before use.
- **Licensing:** Fordham's terminals are for academic use. Keep Bloomberg data out of anything shared with Boosted.ai until the usage rules are confirmed.

---

## 7. Earnings-call transcripts

| Source | Coverage | How |
|---|---|---|
| Public research dataset [`kurry/sp500_earnings_transcripts`](https://huggingface.co/datasets/kurry/sp500_earnings_transcripts) (Hugging Face) | Calls from May 2020 to Feb–May 2025: complete runs through calendar Q4 2024 for every company, Q1 2025 for most | `08_transcripts_public.py`; one text file per call, named `<TICKER>_<FiscalYear>Q<q>_<call date>.txt`, plus `index.csv` |
| Bloomberg Terminal (manual) | MSFT 2026 Q2 (fiscal Q4 FY2026, call of 29 July 2026) | `EVTS` → filter to the company, Earnings Call, date range → transcript icon → Actions → Download → save as PDF |

**Notes**
- No duplicate calls in the public dataset (checked); the call date is part of each file name so no file can overwrite another.
- The public dataset uses **fiscal** quarter labels. The coverage script places each call in its calendar quarter by date.
- The dataset is MIT-licensed for research, but the transcripts originate from a commercial provider. Keep it in `raw/restricted/` and check with Boosted.ai before sharing outputs built on it.
- Bloomberg transcripts are named by **calendar** quarter, e.g. `MSFT_2026Q2_bbg.pdf`, and stored in `raw/restricted/transcripts/manual/`.
- Manual Bloomberg downloads were stopped after one file (agreed with the professor): one file per call does not scale. The remaining gap is a request for a bulk feed.

---

## 8. Other sources

**FRED macro series** (`06_fred_macro.py`, free API key; `raw/public/fred/`): DFF, DGS2, DGS10, T10Y2Y, MORTGAGE30US, BAMLH0A0HYM2, BAA10Y, CPIAUCSL, CPILFESL, PCEPI, RSAFS, UMCSENT, UNRATE, PAYEMS, INDPRO, GDPC1, HOUST, DCOILWTICO, DHHNGSP, DTWEXBGS, VIXCLS, all from 2021, plus a metadata file with titles, units and last-update dates. FRED only shows the last three years of ICE BofA series, so the high-yield spread (BAMLH0A0HYM2) starts in late 2023; BAA10Y was added as a full-history credit spread.

**Yahoo Finance** (`07_yahoo.py`, `raw/public/yahoo/`): daily prices for the 42 companies plus SPY and the 11 sector SPDR ETFs, and each company's recent and upcoming earnings dates. Used for 2026 returns (CRSP ends 2025) and for scheduling the Q3 2026 archive. `yfinance` is unofficial; CRSP is the source of record where it exists.

**QA benchmarks for CYTA** (`09_benchmarks.py`, `raw/public/benchmarks/`): GitHub clones of FinanceBench (patronus-ai, with the source filing PDFs), FinQA and ConvFinQA (czyssrs) and TAT-QA (NExTplusplus).

---

## 9. Coverage and conventions

**Coverage check:** `10_coverage.py` writes `inventory/coverage_matrix.csv` (company × calendar quarter) using letters: F filing, R press release, S EX-99.2, D deck, T transcript, X XBRL quarterly fact, C Compustat, I I/B/E/S actual. `inventory/gaps.csv` lists what is missing in the document window.

**Calendar quarters:** all data is labelled by calendar quarter so off-calendar companies (WMT, HD, CSCO, NKE, CRM, NVDA) line up with everyone else.
- 10-Q, 10-K and XBRL: the calendar quarter containing the middle of the fiscal quarter (period end minus 45 days).
- Press releases, transcripts and I/B/E/S announcements: release date minus 75 days (a typical reporting lag plus half a quarter). This was checked against Nike, the banks, Walmart and Home Depot.
- Compustat: its own `datacqtr` field.

**Result as of 3 Oct 2026, 2024 Q1 to 2026 Q2:** filings, press releases and Compustat are complete for every company and quarter. XBRL quarterly facts are complete except fiscal Q4 (derive from the annual figure). I/B/E/S is complete except the most recent September reporters (CRM, NVDA, NKE), which are awaiting Fordham's next monthly update.

### Known gaps and limitations

| Gap | Effect | Status / next step |
|---|---|---|
| Transcripts, calendar Q2 2025 to Q2 2026 (plus Q1 2025 for CRM, HD, NVDA, WMT) | Language, topic, new-question and Q&A-tension categories cannot be tested on recent quarters | Request a bulk feed from Boosted.ai; development can proceed on 2024 quarters, where transcripts are complete |
| Transcripts for Q3 2026 (held-out test) | Needed as each call happens | Bulk feed, or Bloomberg downloads for the 8 pilot companies |
| Investor decks | Only decks filed as EX-99.2 are in hand (about half the companies) | Collect from IR sites for the pilot; list older gaps for Boosted.ai |
| Management guidance history | No structured answer key for guidance changes | I/B/E/S Guidance not subscribed; extract from releases and calls, or find Bloomberg fields via `FLDS` |
| CRSP after 2025 | No CRSP returns for 2026 | Yahoo prices; SPY as the market return after Fama-French ends |
| Bloomberg next-quarter consensus | Patchy history | Use I/B/E/S |
| Bloomberg insurer fields, bank efficiency ratio, guidance fields | Invalid or unfilled | Find correct names with `FLDS` at the next terminal session |
| Segment data | Compustat segments are mostly annual; XBRL company facts have no segments | SEC Financial Statement and Notes data sets if needed |
| LLM API budget and gold-standard examples | Not data, but needed for the next phase | Joint request with the CYTA team |

---

## 10. Reproducing or updating the data

**Environment:** Python **3.12** (conda environment `wctq`). Python 3.14 crashed with some compiled libraries; Python 2.7 cannot reach modern servers. On a Mac with several Pythons installed, call `python3.12` explicitly.

```bash
conda create -n wctq python=3.12 -y
conda activate wctq
python3.12 -m pip install -r requirements.txt openpyxl
```

In `config.py`, set `DATA_ROOT` (path to the `wctq_data` folder), `WRDS_USERNAME`, `FRED_API_KEY` and `SEC_USER_AGENT`.

**Run order:** `01` WRDS access check → `02` filing list → `03` downloads → `04` XBRL → `05` WRDS pull → `06` FRED → `07` Yahoo → `08` public transcripts → `09` benchmarks → `11` Bloomberg tidy-and-check (one run per workbook) → `10` coverage. Scripts `03` and `04` can be re-run safely; already-downloaded files are skipped.

**Maintenance during Q3 2026 earnings season (mid-October to mid-November):**
- Weekly: `03_edgar_download.py` and `07_yahoo.py` to archive new releases and prices.
- In a few weeks: `05_wrds_pull.py` again to pick up late I/B/E/S updates.
- As calls happen: transcripts for the pilot companies (Bloomberg) unless a bulk feed arrives.
- Then `10_coverage.py` to confirm.
