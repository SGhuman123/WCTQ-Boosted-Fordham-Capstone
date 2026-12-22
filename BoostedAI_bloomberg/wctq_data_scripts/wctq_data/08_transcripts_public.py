"""
Step 8: fill the transcript gap from a public research dataset.

Use this only if 01_wrds_inventory.py shows Capital IQ Transcripts is NOT
available. The Hugging Face dataset kurry/sp500_earnings_transcripts has
about 33,000 S&P 500 call transcripts from 2005 to 2025 (2025 partial).
It covers the development quarters but NOT 2026, so recent quarters still
need Bloomberg or company IR sites (see the playbook).

Licence note: the dataset is published under MIT for research, but the
transcripts originate from a commercial provider. Use it for research,
keep it in raw/restricted/, and ask Stuart before sharing outputs built on it.

Run:   pip install datasets   then   python 08_transcripts_public.py
Output: raw/restricted/transcripts/hf_kurry/<TICKER>/<TICKER>_<YEAR>Q<Q>.txt
        raw/restricted/transcripts/hf_kurry/index.csv
Check: open one file; it should contain prepared remarks and Q&A.
"""
import pandas as pd
from datasets import load_dataset
from config import RESTRICTED, WATCHLIST

OUT = RESTRICTED / "transcripts" / "hf_kurry"
OUT.mkdir(parents=True, exist_ok=True)

# The dataset still uses some old tickers. Map dataset symbol -> our ticker.
#   BK: Bank of New York Mellon, now ticker BNY (same SEC CIK 1390777)
SYMBOL_ALIASES = {"BK": "BNY"}


def pick(columns, options):
    for name in options:
        if name in columns:
            return name
    raise KeyError(f"None of {options} found in columns {columns}")


def main():
    data = load_dataset("kurry/sp500_earnings_transcripts", split="train")
    df = data.to_pandas()
    print("Columns:", list(df.columns))
    tcol = pick(df.columns, ["symbol", "ticker", "Ticker", "Symbol"])
    ycol = pick(df.columns, ["year", "fiscal_year", "Year"])
    qcol = pick(df.columns, ["quarter", "fiscal_quarter", "Quarter"])
    textcol = pick(df.columns, ["content", "transcript", "text"])
    datecol = pick(df.columns, ["date", "call_date"])

    for old_symbol in SYMBOL_ALIASES:
        df.loc[df[tcol] == old_symbol, tcol] = SYMBOL_ALIASES[old_symbol]
    df = df[df[tcol].isin(WATCHLIST)]
    df = df[df[ycol].astype(int) >= 2021]
    index_rows = []
    for _, row in df.iterrows():
        ticker = row[tcol]
        call_date = str(row[datecol])[:10]
        # date in the name so two calls with the same fiscal label never overwrite each other
        name = f"{ticker}_{int(row[ycol])}Q{int(row[qcol])}_{call_date}.txt"
        folder = OUT / ticker
        folder.mkdir(exist_ok=True)
        (folder / name).write_text(str(row[textcol]), encoding="utf-8")
        index_rows.append({"ticker": ticker, "fiscal_year": int(row[ycol]),
                           "fiscal_quarter": int(row[qcol]), "call_date": call_date,
                           "file": str(folder / name),
                           "source": "hf:kurry/sp500_earnings_transcripts"})
    index = pd.DataFrame(index_rows)
    index.to_csv(OUT / "index.csv", index=False)
    print(index.groupby("ticker").size().to_string())
    dup = index.groupby(["ticker", "fiscal_year", "fiscal_quarter"]).size()
    print("Fiscal quarters with more than one call:", int((dup > 1).sum()))
    last = index.groupby("ticker")["call_date"].max()
    print("Latest call date: earliest company", last.min(), "| latest company", last.max())
    print("First call date overall:", index["call_date"].min())
    missing = [t for t in WATCHLIST if t not in set(index["ticker"])]
    print("No transcripts for:", missing)


if __name__ == "__main__":
    main()
