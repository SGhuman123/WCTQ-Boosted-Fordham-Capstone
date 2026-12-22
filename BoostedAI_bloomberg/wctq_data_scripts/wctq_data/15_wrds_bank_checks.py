"""
Step 15 (banks): WRDS checks from handoff Section 5.4. Read-only: prints
results and saves the Compustat financial-services pull; changes nothing else.

  1. I/B/E/S codes for banks the crosswalk could not link (USB, KEY):
     candidates from ibes.idsum by official ticker or company name.
  2. Compustat formats: rows per indfmt (INDL vs FS) for our banks, and any
     comp table with "bank" in its name. If FS rows exist, all FS columns are
     saved to raw/restricted/wrds/compustat_fundq_fs.parquet with a fill rate.
  3. Non-EPS I/B/E/S measures for one bank (JPM = CHL) in the detail and
     summary "xeps" tables: is there any revenue / NII / provision consensus?

Run:   python 15_wrds_bank_checks.py      (Duo push on connection)
"""
import pandas as pd
import wrds
from config import WRDS_USERNAME, REFERENCE, RESTRICTED, STRUCTURED_START

LOOKUP_TICKERS = ["USB", "KEY"]
# "%%" is a literal % for the database driver (a single % is read as a parameter)
LOOKUP_NAMES = ["%%BANCORP%%", "%%KEYCORP%%", "%%U S BANC%%", "%%US BANC%%"]


def main():
    db = wrds.Connection(wrds_username=WRDS_USERNAME)
    for check in [check_ibes_links, check_compustat_formats, check_ibes_measures]:
        try:
            check(db)
        except Exception as error:
            print("!! " + check.__name__ + " failed: " + str(error).splitlines()[0][:200])
    db.close()


def check_ibes_links(db):
    print("=== 1. ibes.idsum candidates (US firms) ===")
    tick_list = ", ".join("'" + t + "'" for t in LOOKUP_TICKERS)
    name_clause = " or ".join("upper(cname) like '" + n + "'" for n in LOOKUP_NAMES)
    ids = db.raw_sql(f"""
        select ticker, cusip, oftic, cname, min(sdates) as first_date, max(sdates) as last_date
        from ibes.idsum
        where usfirm = 1 and (oftic in ({tick_list}) or {name_clause})
        group by ticker, cusip, oftic, cname
        order by oftic, last_date desc""")
    print(ids.to_string(index=False))
    # Which of these codes actually have recent EPS actuals?
    codes = list(ids["ticker"].dropna().unique())
    if codes:
        code_list = ", ".join("'" + c + "'" for c in codes)
        recent = db.raw_sql(f"""
            select ticker, count(*) as n_actuals, max(anndats) as latest
            from ibes.actu_epsus
            where ticker in ({code_list}) and anndats >= '{STRUCTURED_START}' and pdicity = 'QTR'
            group by ticker order by n_actuals desc""")
        print("\nCandidates with quarterly EPS actuals since " + STRUCTURED_START + ":")
        print(recent.to_string(index=False))


def check_compustat_formats(db):
    print("\n=== 2. Compustat formats for our banks ===")
    cross = pd.read_csv(REFERENCE / "id_crosswalk.csv", dtype=str)
    gvkey_list = []
    for g in cross["gvkey"].dropna():
        gvkey_list.append("'" + g.zfill(6) + "'")      # GVKEY must be 6 characters
    gvkeys = ", ".join(gvkey_list)
    fmt = db.raw_sql(f"""
        select indfmt, count(*) as n_rows, count(distinct gvkey) as n_banks
        from comp.fundq
        where gvkey in ({gvkeys}) and datadate >= '{STRUCTURED_START}'
          and datafmt = 'STD' and popsrc = 'D' and consol = 'C'
        group by indfmt""")
    print(fmt.to_string(index=False))
    tables = db.list_tables(library="comp")
    bank_tables = []
    for t in tables:
        if "bank" in t:
            bank_tables.append(t)
    print("comp tables with 'bank' in the name:", bank_tables)
    if "FS" in list(fmt["indfmt"]):
        fs = db.raw_sql(f"""
            select * from comp.fundq
            where gvkey in ({gvkeys}) and datadate >= '{STRUCTURED_START}'
              and indfmt = 'FS' and datafmt = 'STD' and popsrc = 'D' and consol = 'C'""")
        fs.to_parquet(RESTRICTED / "wrds" / "compustat_fundq_fs.parquet", index=False)
        print(f"Saved compustat_fundq_fs.parquet: {len(fs)} rows, {len(fs.columns)} columns")
        filled = fs.notna().mean().sort_values(ascending=False)
        n_full = 0
        for col in filled.index:
            if filled[col] >= 0.9:
                n_full = n_full + 1
        print(f"Columns filled for at least 90% of rows: {n_full} of {len(fs.columns)}")


def check_ibes_measures(db):
    print("\n=== 3. Non-EPS measures for CHL (JPM) since 2023 ===")
    for table in ["ibes.statsumu_xepsus", "ibes.detu_xepsus", "ibes.det_xepsus", "ibes.statsum_xepsus"]:
        # Detail tables are dated by anndats, summary tables by statpers
        if "det" in table:
            date_col = "anndats"
        else:
            date_col = "statpers"
        sql = f"""
            select measure, count(*) as n_rows
            from {table}
            where ticker = 'CHL' and {date_col} >= '2023-01-01'
            group by measure order by n_rows desc"""
        try:
            m = db.raw_sql(sql)
            parts = []
            for _, row in m.iterrows():
                parts.append(f"{row['measure']} ({row['n_rows']})")
            print(table + ": " + ", ".join(parts))
        except Exception as error:
            print(table + ": not readable (" + str(error).splitlines()[0][:80] + ")")


if __name__ == "__main__":
    main()
