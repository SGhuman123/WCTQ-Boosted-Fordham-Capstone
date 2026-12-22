"""
Step 6: macro series from FRED (WCTQ only; used to explain sector drivers
such as rates, oil, consumer demand and the dollar).

Run:   python 06_fred_macro.py
Output: raw/public/fred/fred_series.parquet (long: series, date, value)
        raw/public/fred/fred_metadata.csv  (title, units, frequency, last update)
Check: metadata shows a recent last_updated for daily series.
"""
import pandas as pd
from fredapi import Fred
from config import FRED_API_KEY, PUBLIC, STRUCTURED_START

OUT = PUBLIC / "fred"
OUT.mkdir(parents=True, exist_ok=True)

SERIES = {
    # rates and credit (banks, utilities, real estate)
    "DFF": "Fed funds effective rate",
    "DGS2": "2-year Treasury yield",
    "DGS10": "10-year Treasury yield",
    "T10Y2Y": "10y-2y spread",
    "MORTGAGE30US": "30-year mortgage rate",
    "BAMLH0A0HYM2": "High-yield credit spread",
    "BAA10Y": "Baa corporate minus 10-year Treasury spread",
    # bank sector (codes confirmed with get_series_info / search on 13 Oct 2026)
    "TOTLL": "Loans and leases in bank credit, all commercial banks (H.8, weekly)",
    "DPSACBW027SBOG": "Deposits, all commercial banks (H.8, weekly)",
    "DRTSCILM": "Net % of banks tightening C&I standards, large/middle firms (SLOOS)",
    "CORALACBS": "Charge-off rate on all loans, all commercial banks (SA)",
    "CORCCACBS": "Charge-off rate on credit card loans, all commercial banks (SA)",
    "CORCREXFACBS": "Charge-off rate on CRE loans excl. farmland, all commercial banks (SA)",
    # inflation and the consumer (staples, discretionary, retail)
    "CPIAUCSL": "CPI, all items",
    "CPILFESL": "Core CPI",
    "PCEPI": "PCE price index",
    "RSAFS": "Retail sales",
    "UMCSENT": "Consumer sentiment",
    # labour and activity (industrials, everything)
    "UNRATE": "Unemployment rate",
    "PAYEMS": "Nonfarm payrolls",
    "INDPRO": "Industrial production",
    "GDPC1": "Real GDP",
    "HOUST": "Housing starts",
    # commodities and FX (energy, materials, multinationals)
    "DCOILWTICO": "WTI crude oil",
    "DHHNGSP": "Henry Hub natural gas",
    "DTWEXBGS": "Trade-weighted US dollar",
    # risk
    "VIXCLS": "VIX",
}


def main():
    fred = Fred(api_key=FRED_API_KEY)
    frames = []
    meta = []
    for series_id, description in SERIES.items():
        values = fred.get_series(series_id, observation_start=STRUCTURED_START)
        frame = values.rename("value").reset_index().rename(columns={"index": "date"})
        frame["series"] = series_id
        frames.append(frame)
        info = fred.get_series_info(series_id)
        meta.append({"series": series_id, "description": description,
                     "title": info["title"], "units": info["units"],
                     "frequency": info["frequency"], "last_updated": info["last_updated"]})
        print(f"{series_id:14s} {len(frame):6d} obs  {info['title']}")
    pd.concat(frames).to_parquet(OUT / "fred_series.parquet", index=False)
    pd.DataFrame(meta).to_csv(OUT / "fred_metadata.csv", index=False)


if __name__ == "__main__":
    main()
