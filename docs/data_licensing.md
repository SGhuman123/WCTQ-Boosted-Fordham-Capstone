# WCTQ data: licensed vs public

Version 1, 17 October 2026. Owner: An (task split 4.4). Status: draft; per-source permissions are still to confirm with Stuart (v2 Open decisions).

**Rule (Stuart, Oct 15):** licensed data never goes into a public repository. Licensed files enter the private data repository only after their terms are confirmed.

## Public: may go in the private data repo now, and later in the code repo

| Data | Source | Where it lives | Size | Notes |
|---|---|---|---|---|
| 10-K, 10-Q, 8-K and EX-99 exhibits | SEC EDGAR | `wctq_banks/raw/public/edgar/` | 3.2 GB | Rebuildable with scripts 02 and 03; do not upload the raw files, upload the manifest |
| XBRL facts (first reported, long, restated) | SEC EDGAR company facts | `wctq_banks/raw/public/xbrl/` | 3.7 MB | |
| Macro series | FRED | `wctq_banks/raw/public/fred/` | 92 KB | |
| Prices and earnings dates | Yahoo Finance | `wctq_banks/raw/public/yahoo/` | 1.6 MB | Yahoo terms restrict redistribution: keep out of anything public until checked |
| Inventories, coverage, gap lists, archive log | Our own scripts | `wctq_banks/inventory/` | 1.3 MB | Contains no licensed values (check `request_for_stuart.csv` before sharing outside the team) |
| Reference tables (exhibit map, concept map, IDs) | Our own scripts | `wctq_banks/reference/` | 0.5 MB | |

## Licensed: restricted folder only, private repo only after permission

| Data | Source | Where it lives | Files | Open question |
|---|---|---|---|---|
| Compustat, CRSP, I/B/E/S extracts | WRDS (Fordham licence) | `*/raw/restricted/wrds/` | 20 | Academic licence: no redistribution. May Stuart and CYTA see derived values (e.g. consensus in briefs)? |
| Bloomberg exports | Bloomberg terminal (Fordham) | `*/raw/restricted/bloomberg/`, `BoostedAI_bloomberg/*.xlsx` | 15 + 4 | Bloomberg terms are the strictest; assume team-only |
| Call transcripts | Hugging Face dataset (kurry); manual Bloomberg downloads | `*/raw/restricted/transcripts/` | 1,805 | The HF dataset's licence is not yet checked; if permissive, the HF files could move to public |
| Labels and outputs that quote transcripts or show I/B/E/S values | Derived | `labels/`, `outputs/` | | Licensed-derived: private repo only |

## Current state (17 Oct, from Friday's clone)

- No API keys, `.env` or `local_settings.py` have ever been committed.
- 1,840 restricted files and 4 Bloomberg workbooks **are committed** to `Fordham-Capstone-BoostedAI` (all added in commit `bc5d0c1`, "Add Bloomberg data and benchmark files"). The repo is private, so this is not a public leak, but the history must never be made public.
- `.gitignore` now blocks new restricted files, `*.xlsx` in `BoostedAI_bloomberg/` and `local_settings.py`. Files already committed stay tracked until someone runs `git rm --cached` (see the order below).

## Untracking the committed licensed files: safe order

Running `git rm --cached` and pushing makes git **delete those files from teammates' computers on their next pull**, which would break the pipeline (it reads I/B/E/S and transcripts).

1. Create the private data repo and confirm James and Aryan have a copy of `raw/restricted/` outside the git folder (or in the data repo).
2. Tell the team, then run:
   ```bash
   git rm -r --cached BoostedAI_bloomberg/wctq_banks/raw/restricted BoostedAI_bloomberg/wctq_data/raw/restricted
   git rm --cached BoostedAI_bloomberg/*.xlsx
   git commit -m "Stop tracking licensed data (kept locally; moves to private data repo)"
   git push
   ```
3. Rewriting history to remove them completely is destructive and needs explicit team agreement (v2 Open decisions). Not proposed yet.

## Private data repository

- Name: `WCTQ-private-data` (private). Members: An, James, Aryan, Stuart.
- Layout mirrors `wctq_banks/`: `raw/public/{xbrl,fred,yahoo}`, `raw/restricted/` (empty until permissions are confirmed), `inventory/`, `reference/`, plus `labels/` and `outputs/` later.
- EDGAR raw files are not uploaded (3.2 GB, rebuildable); `inventory/doc_manifest.csv` records each file's URL and SHA-256 hash, so anyone can re-download and verify them.
