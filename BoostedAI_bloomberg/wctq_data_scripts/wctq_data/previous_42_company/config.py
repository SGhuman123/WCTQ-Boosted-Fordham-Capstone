"""
Shared settings for every collection script.

Edit the four values marked EDIT before running anything.
"""
from pathlib import Path

# ---------------------------------------------------------------- EDIT
# Personal settings live in local_settings.py, which is never shared.
import local_settings as private
SEC_USER_AGENT = private.SEC_USER_AGENT
WRDS_USERNAME = private.WRDS_USERNAME
FRED_API_KEY = private.FRED_API_KEY
DATA_ROOT = Path(private.DATA_ROOT)
# --------------------------------------------------------------------

# Time window
# Structured data: 5+ years so year-over-year comparisons exist for every quarter.
STRUCTURED_START = "2021-01-01"
# Documents: 10 quarters (2024 Q1 to 2026 Q2) -> 8 briefs with both a prior
# quarter and a year-ago quarter available. Q3 2026 is the held-out archive.
DOCS_START = "2024-01-01"
END_DATE = "2026-12-31"   # leave open so the Q3 2026 archive is picked up

# Provisional watchlist. An owns the final list (proposal Section 4);
# change it here and every script follows.
# Dow 30 as of June 29, 2026 (Alphabet replaced Verizon).
DOW30 = [
    "AAPL", "AMGN", "AMZN", "AXP", "BA", "CAT", "CRM", "CSCO", "CVX", "DIS",
    "GOOGL", "GS", "HD", "HON", "IBM", "JNJ", "JPM", "KO", "MCD", "MMM",
    "MRK", "MSFT", "NKE", "NVDA", "PG", "SHW", "TRV", "UNH", "V", "WMT",
]
# Sector fill-ins (calendar-quarter reporters, sectors the Dow underweights).
FILL_INS = [
    "XOM",   # energy
    "LIN",   # materials
    "NEE", "DUK",   # utilities
    "PLD", "AMT",   # real estate
    "META",  # communication services
    "BAC",   # banks
    "LLY",   # health care
    "UNP",   # industrials / transport
    "AMD",   # technology
    "PEP",   # consumer staples
]
WATCHLIST = DOW30 + FILL_INS

# Proposed 8-company pilot: one per sector, calendar-quarter reporters.
PILOT = ["MSFT", "GOOGL", "JPM", "JNJ", "CAT", "KO", "CVX", "NEE"]

# Folder layout
RAW = DATA_ROOT / "raw"
PUBLIC = RAW / "public"          # EDGAR, FRED, benchmarks: shareable
RESTRICTED = RAW / "restricted"  # WRDS, Bloomberg: never share outside the team
REFERENCE = DATA_ROOT / "reference"
INVENTORY = DATA_ROOT / "inventory"

for folder in [PUBLIC, RESTRICTED, REFERENCE, INVENTORY]:
    folder.mkdir(parents=True, exist_ok=True)
