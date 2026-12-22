"""
Read-only check: how current is I/B/E/S on WRDS for our 20 banks?
Prints the consensus snapshot dates since July 2026, the latest individual
estimate and the latest actual. Downloads and saves nothing.
If a snapshot after 2026-08-20 appears, rerun 05_wrds_pull.py.

Usage (from anywhere):
    /Users/a65911/miniconda3/envs/wctq/bin/python -I check_ibes_latest.py
WRDS may send a Duo prompt.
"""
from pathlib import Path

import pandas as pd
import wrds

DATA = Path(__file__).resolve().parents[2] / "wctq_banks" / "raw" / "restricted" / "wrds"

user = [l.split(":")[3] for l in open(Path.home() / ".pgpass") if "wrds" in l][0]
tickers = sorted(pd.read_parquet(DATA / "ibes_consensus.parquet")["ticker"].dropna().unique())
t = "(" + ",".join("'" + x + "'" for x in tickers) + ")"
db = wrds.Connection(wrds_username=user)
for table in ["ibes.statsumu_epsus", "ibes.statsumu_xepsus"]:
    q = db.raw_sql(f"""select statpers, count(*) n, count(distinct ticker) banks
                       from {table} where ticker in {t} and statpers >= '2026-07-01'
                       group by statpers order by statpers""")
    print(table, "| our tickers:", len(tickers))
    print(q.to_string(index=False))
print(db.raw_sql("select max(statpers) latest_any_company from ibes.statsumu_epsus "
                 "where statpers >= '2026-07-01'").to_string(index=False))
print(db.raw_sql(f"""select max(actdats) latest_estimate from ibes.detu_epsus
                     where ticker in {t} and actdats >= '2026-07-01'""").to_string(index=False))
print(db.raw_sql(f"""select max(anndats) latest_actual from ibes.actu_epsus
                     where ticker in {t} and anndats >= '2026-07-01'""").to_string(index=False))
db.close()
