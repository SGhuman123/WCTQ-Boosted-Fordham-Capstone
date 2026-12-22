"""
Step 7 (convenience, not the source of record): Yahoo Finance.

Why keep it: quick prices for sector ETFs (to judge a stock's reaction
against its sector) and Yahoo's earnings calendar, which lists UPCOMING
report dates - handy for scheduling the Q3 2026 archive.
CRSP (step 5) stays the source of record for returns; yfinance is an
unofficial library and can break without notice.

Run:   python 07_yahoo.py
Output: raw/public/yahoo/prices.parquet, earnings_dates.csv
"""
import pandas as pd
import yfinance as yf
from config import PUBLIC, WATCHLIST, STRUCTURED_START

OUT = PUBLIC / "yahoo"
OUT.mkdir(parents=True, exist_ok=True)

SECTOR_ETFS = ["SPY", "XLK", "XLC", "XLY", "XLP", "XLV", "XLI",
               "XLE", "XLB", "XLU", "XLRE", "XLF",
               "KBE", "KRE"]   # SPDR S&P Bank and Regional Banking ETFs


def main():
    tickers = WATCHLIST + SECTOR_ETFS
    prices = yf.download(tickers, start=STRUCTURED_START, auto_adjust=False,
                         group_by="ticker", progress=True)
    long = prices.stack(level=0).reset_index()
    long.columns = [str(c).lower() for c in long.columns]
    long.to_parquet(OUT / "prices.parquet", index=False)

    rows = []
    for ticker in WATCHLIST:
        try:
            dates = yf.Ticker(ticker).get_earnings_dates(limit=24)
        except Exception as error:
            print(f"{ticker}: no earnings dates ({error})")
            continue
        if dates is None:
            continue
        dates = dates.reset_index()
        dates["ticker"] = ticker
        rows.append(dates)
        print(f"{ticker:6s} {len(dates)} earnings dates")
    if rows:
        pd.concat(rows).to_csv(OUT / "earnings_dates.csv", index=False)


if __name__ == "__main__":
    main()
