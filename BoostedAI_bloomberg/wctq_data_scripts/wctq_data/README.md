# WCTQ / CYTA data collection scripts

Run these on your own computer (they need WRDS, SEC and FRED access).
The playbook doc explains each step, why it matters, and how to check it.

1. `pip install -r requirements.txt`
2. Edit the four EDIT lines in `config.py`.
3. Run in order, checking each step's output before the next:

| Script | What it gets | Teams |
| --- | --- | --- |
| 01_wrds_inventory.py | What Fordham's WRDS subscription includes | Both |
| 02_edgar_index.py | Ticker to CIK table; list of 10-K, 10-Q, earnings 8-Ks | Both |
| 03_edgar_download.py | The filings and EX-99 exhibits, with a manifest | Both |
| 04_xbrl_facts.py | XBRL facts, as first reported (answer key) | Both |
| 05_wrds_pull.py | Compustat, CRSP, I/B/E/S, Capital IQ transcripts | WCTQ (CYTA optional) |
| 06_fred_macro.py | 20 macro series | WCTQ |
| 07_yahoo.py | Sector ETF prices, upcoming earnings dates | WCTQ |
| 08_transcripts_public.py | Public transcript dataset (only if WRDS lacks transcripts) | WCTQ |
| 09_benchmarks.py | FinanceBench, FinQA, ConvFinQA, TAT-QA | CYTA |
| 10_coverage.py | Coverage matrix and gap list | Both |

`raw/public/` can be shared with the other team. `raw/restricted/` (WRDS,
Bloomberg, transcripts) stays inside the team.
