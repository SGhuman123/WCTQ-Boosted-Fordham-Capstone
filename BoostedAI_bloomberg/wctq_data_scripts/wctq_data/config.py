"""
Shared settings for every collection script.

Edit the four values marked EDIT before running anything.
"""
import os
from pathlib import Path

# ---------------------------------------------------------------- EDIT
# Personal settings live in local_settings.py, which is never shared.
import local_settings as private
SEC_USER_AGENT = private.SEC_USER_AGENT
WRDS_USERNAME = private.WRDS_USERNAME
FRED_API_KEY = private.FRED_API_KEY
DATA_ROOT = Path(private.DATA_ROOT)
# Optional override without editing local_settings.py:
#   export WCTQ_DATA_ROOT="/full/path/to/wctq_banks"
if os.environ.get("WCTQ_DATA_ROOT"):
    DATA_ROOT = Path(os.environ["WCTQ_DATA_ROOT"])
# --------------------------------------------------------------------

# Safety check: the 42-company dataset (Dow 30 + fill-ins) lives in
# BoostedAI_bloomberg/wctq_data and must not be overwritten by the bank
# rebuild. The original 42-company config is in previous_42_company/.
OLD_DATA_ROOT = Path(__file__).resolve().parent.parent.parent / "wctq_data"
if DATA_ROOT.resolve() == OLD_DATA_ROOT.resolve():
    raise ValueError("DATA_ROOT still points at the 42-company folder " + str(OLD_DATA_ROOT)
                     + ". Set DATA_ROOT in local_settings.py to the new wctq_banks folder.")

# Time window
# Structured data: 5+ years so year-over-year comparisons exist for every quarter.
STRUCTURED_START = "2021-01-01"
# Documents from 2023 so that every 2024 development quarter has a year-ago
# quarter. Q3 2026 is the held-out archive.
DOCS_START = "2023-01-01"
END_DATE = "2026-12-31"   # leave open so the Q3 2026 archive is picked up

# US banks (handoff Section 4.1). An owns the final list;
# change it here and every script follows.
BANKS = [
    "JPM", "BAC", "C", "WFC", "GS", "MS", "BNY", "STT", "NTRS", "USB",
    "PNC", "TFC", "MTB", "FITB", "HBAN", "RF", "KEY", "CFG", "COF", "SCHW",
]
WATCHLIST = BANKS

# Earnings 8-Ks that SEC's filing index does not tag as Item 2.02, although
# the 8-K text itself says Item 2.02. Checked by hand; 02_edgar_index.py keeps them.
#   C 2024-07-12: "Item 2.02 ... results for the quarter ended June 30, 2024"
#                 (SEC index lists only item 9.01)
EXTRA_ACCESSIONS = {
    "C": ["0001104659-24-079431"],
}

# I/B/E/S tickers the CRSP-I/B/E/S link table gets wrong or misses. Checked in
# ibes.idsum (15_wrds_bank_checks.py, 13 Oct 2026): name and CUSIP match, and the
# latest quarterly actual falls on the same day as the bank's earnings 8-K.
#   USB -> FNAC  "US BANCORP", CUSIP 90297330 (no link returned)
#   KEY -> SOCI  "KEYCORP", CUSIP 49326710 (link returned the 1980s code KEY)
IBES_TICKER_OVERRIDES = {"USB": "FNAC", "KEY": "SOCI"}

# Development / test split, stratified by sub-type (handoff Section 4.3)
DEV = ["JPM", "BAC", "GS", "BNY", "USB", "TFC", "MTB", "HBAN", "KEY", "COF"]
TEST = ["C", "WFC", "MS", "STT", "NTRS", "PNC", "FITB", "RF", "CFG", "SCHW"]

# Pilot bank, then a development bank not used for prompt tuning
PILOT = ["JPM"]
PILOT_SECOND = ["USB"]

# Fail immediately on a typo in the lists above
for t in DEV + TEST:
    if t not in WATCHLIST:
        raise ValueError(t + " is in DEV/TEST but not in WATCHLIST")
for t in DEV:
    if t in TEST:
        raise ValueError(t + " is in both DEV and TEST")
for t in WATCHLIST:
    if t not in DEV and t not in TEST:
        raise ValueError(t + " is in WATCHLIST but in neither DEV nor TEST")
for t in PILOT + PILOT_SECOND:
    if t not in DEV:
        raise ValueError(t + " is a pilot bank but not in DEV")

# Folder layout
RAW = DATA_ROOT / "raw"
PUBLIC = RAW / "public"          # EDGAR, FRED, benchmarks: shareable
RESTRICTED = RAW / "restricted"  # WRDS, Bloomberg: never share outside the team
REFERENCE = DATA_ROOT / "reference"
INVENTORY = DATA_ROOT / "inventory"

for folder in [PUBLIC, RESTRICTED, REFERENCE, INVENTORY]:
    folder.mkdir(parents=True, exist_ok=True)
