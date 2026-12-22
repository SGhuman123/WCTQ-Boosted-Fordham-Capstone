"""
Step 5: pull structured data from WRDS.

Run 01_wrds_inventory.py first. Library and table names differ between
subscriptions, so each block below tries the usual names in order and prints
which one worked. A block that fails does not stop the others; the summary at
the end lists what was saved and what failed.

Run:   python 05_wrds_pull.py
Output (all in raw/restricted/wrds/, never share outside the team):
  id_crosswalk.csv          ticker, CIK, GVKEY, PERMNO, I/B/E/S ticker
  compustat_fundq.parquet   quarterly fundamentals, with rdq (report date)
  compustat_segments.parquet
  crsp_daily.parquet        daily returns and prices
  market_daily.parquet      market return (CRSP index or Fama-French)
  ibes_actuals.parquet      actual EPS with announcement date AND time
  ibes_consensus.parquet    monthly consensus snapshots (EPS)
  ibes_consensus_other.parquet  revenue and other measures, if available
  ibes_detail.parquet       individual analyst estimates (for revisions)
  ibes_guidance.parquet     management guidance, if subscribed
  ciq_transcripts_*.parquet transcript list and text, if subscribed
"""
import csv
import pandas as pd
import wrds
from config import WRDS_USERNAME, RESTRICTED, REFERENCE, STRUCTURED_START, DOCS_START
from config import IBES_TICKER_OVERRIDES

OUT = RESTRICTED / "wrds"
OUT.mkdir(parents=True, exist_ok=True)
REPORT = []


def sql_list(values):
    return "(" + ",".join("'" + str(v) + "'" for v in values) + ")"


def first_working(db, label, queries):
    """Try each (name, sql) in turn; return the first DataFrame that works."""
    for name, sql in queries:
        try:
            df = db.raw_sql(sql)
            print(f"[ok]   {label}: {name} -> {len(df):,} rows")
            REPORT.append([label, name, len(df)])
            return df
        except Exception as error:
            print(f"[skip] {label}: {name} ({str(error).splitlines()[0][:90]})")
    REPORT.append([label, "FAILED - none of the table names worked", 0])
    return None


def save(df, name):
    if df is not None and len(df) > 0:
        df.to_parquet(OUT / name, index=False)


def main():
    db = wrds.Connection(wrds_username=WRDS_USERNAME)
    with open(REFERENCE / "watchlist_ids.csv") as f:
        ids = list(csv.DictReader(f))
    ciks = [str(int(row["cik"])) for row in ids]
    ticker_by_cik = {}
    for row in ids:
        ticker_by_cik[str(int(row["cik"]))] = row["ticker"]

    # 1. Compustat company header -> GVKEY, matched on CIK (more reliable than tickers)
    company = first_working(db, "compustat company", [
        ("comp.company", f"""
            select gvkey, conm, cik, sic, gsector, gind, fyrc
            from comp.company
            where ltrim(cik, '0') in {sql_list(ciks)}"""),
    ])
    if company is None:
        print("Cannot continue without Compustat; send the 01 output to Claude.")
        return
    company["cik_int"] = company["cik"].astype(str).str.lstrip("0")
    company["ticker"] = company["cik_int"].map(ticker_by_cik)
    gvkeys = list(company["gvkey"])

    # 2. Quarterly fundamentals. datacqtr = calendar quarter, datafqtr = fiscal
    #    quarter, rdq = date the quarter was reported.
    fundq = first_working(db, "compustat fundq", [
        ("comp.fundq", f"""
            select gvkey, datadate, fyearq, fqtr, fyr, datacqtr, datafqtr, rdq,
                   saleq, revtq, cogsq, xsgaq, oiadpq, oibdpq, xintq, txtq, niq,
                   epspxq, epsfxq, epspiq, cshoq, cshprq, dvpsxq,
                   atq, ltq, ceqq, cheq, dlttq, dlcq, invtq, rectq,
                   oancfy, capxy, dvy, prstkcy
            from comp.fundq
            where gvkey in {sql_list(gvkeys)} and datadate >= '{STRUCTURED_START}'
              and indfmt = 'INDL' and datafmt = 'STD' and popsrc = 'D' and consol = 'C'"""),
    ])
    save(fundq, "compustat_fundq.parquet")

    # 2b. Compustat bank fundamentals (bank-specific items; industrial format fits banks poorly)
    bank_fundq = first_working(db, "compustat bank_fundq", [
        ("comp.bank_fundq", f"""
            select * from comp.bank_fundq
            where gvkey in {sql_list(gvkeys)} and datadate >= '{STRUCTURED_START}'"""),
    ])
    save(bank_fundq, "compustat_bank_fundq.parquet")

    # 3. Segments (mostly annual in Compustat - "coarse", as noted)
    segments = first_working(db, "compustat segments", [
        ("comp_segments_hist_daily.wrds_segmerged", f"""
            select * from comp_segments_hist_daily.wrds_segmerged
            where gvkey in {sql_list(gvkeys)} and datadate >= '{STRUCTURED_START}'"""),
        ("comp_segments_hist.wrds_segmerged", f"""
            select * from comp_segments_hist.wrds_segmerged
            where gvkey in {sql_list(gvkeys)} and datadate >= '{STRUCTURED_START}'"""),
        ("comp.wrds_segmerged", f"""
            select * from comp.wrds_segmerged
            where gvkey in {sql_list(gvkeys)} and datadate >= '{STRUCTURED_START}'"""),
    ])
    save(segments, "compustat_segments.parquet")

    # 4. GVKEY -> PERMNO (CRSP) via the CCM link table
    link = first_working(db, "ccm link", [
        ("crsp.ccmxpf_lnkhist", f"""
            select gvkey, lpermno as permno, linktype, linkprim, linkdt, linkenddt
            from crsp.ccmxpf_lnkhist
            where gvkey in {sql_list(gvkeys)}
              and linktype in ('LU', 'LC') and linkprim in ('P', 'C')"""),
        ("crsp_a_ccm.ccmxpf_lnkhist", f"""
            select gvkey, lpermno as permno, linktype, linkprim, linkdt, linkenddt
            from crsp_a_ccm.ccmxpf_lnkhist
            where gvkey in {sql_list(gvkeys)}
              and linktype in ('LU', 'LC') and linkprim in ('P', 'C')"""),
    ])
    permnos = []
    if link is not None:
        current = link[link["linkenddt"].isna() | (pd.to_datetime(link["linkenddt"]) >= pd.Timestamp(STRUCTURED_START))]
        permnos = [str(int(p)) for p in current["permno"].dropna().unique()]

    # 5. CRSP daily stock file (new CIZ format first, legacy format second)
    if permnos:
        crsp = first_working(db, "crsp daily", [
            ("crsp.dsf_v2", f"""
                select permno, dlycaldt as date, dlyret as ret, dlyprc as prc,
                       dlycap as mktcap, dlyvol as vol
                from crsp.dsf_v2
                where permno in {sql_list(permnos)} and dlycaldt >= '{STRUCTURED_START}'"""),
            ("crsp.dsf", f"""
                select permno, date, ret, prc, shrout, vol
                from crsp.dsf
                where permno in {sql_list(permnos)} and date >= '{STRUCTURED_START}'"""),
        ])
        save(crsp, "crsp_daily.parquet")

    # 6. Market and factor returns, for abnormal returns around earnings
    market = first_working(db, "market / factors", [
        ("ff.factors_daily", f"""
            select date, mktrf, smb, hml, rf, umd from ff.factors_daily
            where date >= '{STRUCTURED_START}'"""),
        ("crsp.dsi", f"""
            select date, vwretd, ewretd, sprtrn from crsp.dsi
            where date >= '{STRUCTURED_START}'"""),
    ])
    save(market, "market_daily.parquet")

    # 7. PERMNO -> I/B/E/S ticker
    ibes_link = None
    if permnos:
        ibes_link = first_working(db, "ibes-crsp link", [
            ("wrdsapps_link_crsp_ibes.ibcrsphist", f"""
                select ticker, permno, sdate, edate, score
                from wrdsapps_link_crsp_ibes.ibcrsphist
                where permno in {sql_list(permnos)}"""),
            ("wrdsapps.ibcrsphist", f"""
                select ticker, permno, sdate, edate, score
                from wrdsapps.ibcrsphist
                where permno in {sql_list(permnos)}"""),
        ])
    ibes_tickers = []
    if ibes_link is not None:
        best = ibes_link.sort_values("score").drop_duplicates("permno", keep="first")
        ibes_tickers = list(best["ticker"].dropna().unique())
        ibes_link = best

    # 8. Crosswalk file used by every later step
    cross = company[["ticker", "cik", "gvkey", "conm", "gsector", "fyrc"]].copy()
    if link is not None:
        perm = link.drop_duplicates("gvkey")[["gvkey", "permno"]]
        cross = cross.merge(perm, on="gvkey", how="left")
        if ibes_link is not None:
            cross = cross.merge(ibes_link[["permno", "ticker"]].rename(columns={"ticker": "ibes_ticker"}),
                                on="permno", how="left")
    # Hand-checked I/B/E/S codes (see config.py) replace missing or wrong links
    if "ibes_ticker" not in cross.columns:
        cross["ibes_ticker"] = None
    cross["ibes_note"] = ""
    for i in cross.index:
        t = cross.at[i, "ticker"]
        if t in IBES_TICKER_OVERRIDES:
            old = cross.at[i, "ibes_ticker"]
            cross.at[i, "ibes_ticker"] = IBES_TICKER_OVERRIDES[t]
            cross.at[i, "ibes_note"] = f"override in config.py (link table gave {old})"
            print(f"I/B/E/S override: {t} {old} -> {IBES_TICKER_OVERRIDES[t]}")
    ibes_tickers = list(cross["ibes_ticker"].dropna().unique())
    cross.to_csv(REFERENCE / "id_crosswalk.csv", index=False)
    print(f"Crosswalk: {len(cross)} companies -> reference/id_crosswalk.csv")

    if ibes_tickers:
        t = sql_list(ibes_tickers)
        # Actuals: anndats + anntims tell us exactly when results came out
        save(first_working(db, "ibes actuals", [
            ("ibes.actu_epsus", f"""
                select * from ibes.actu_epsus
                where ticker in {t} and anndats >= '{STRUCTURED_START}'"""),
            ("tr_ibes.actu_epsus", f"""
                select * from tr_ibes.actu_epsus
                where ticker in {t} and anndats >= '{STRUCTURED_START}'"""),
        ]), "ibes_actuals.parquet")
        # Consensus snapshots (unadjusted, so they compare with reported EPS)
        save(first_working(db, "ibes consensus eps", [
            ("ibes.statsumu_epsus", f"""
                select * from ibes.statsumu_epsus
                where ticker in {t} and statpers >= '{STRUCTURED_START}'"""),
            ("tr_ibes.statsumu_epsus", f"""
                select * from tr_ibes.statsumu_epsus
                where ticker in {t} and statpers >= '{STRUCTURED_START}'"""),
        ]), "ibes_consensus.parquet")
        # Revenue (SAL) and other measures
        save(first_working(db, "ibes consensus other", [
            ("ibes.statsumu_xepsus", f"""
                select * from ibes.statsumu_xepsus
                where ticker in {t} and statpers >= '{STRUCTURED_START}'"""),
            ("tr_ibes.statsumu_xepsus", f"""
                select * from tr_ibes.statsumu_xepsus
                where ticker in {t} and statpers >= '{STRUCTURED_START}'"""),
        ]), "ibes_consensus_other.parquet")
        # The adjusted summary table also carries SAL (revenue), NET, PRE, ROE, ROA
        # for banks; split adjustment does not change totals such as revenue.
        save(first_working(db, "ibes consensus other (adjusted table)", [
            ("ibes.statsum_xepsus", f"""
                select * from ibes.statsum_xepsus
                where ticker in {t} and statpers >= '{STRUCTURED_START}'"""),
        ]), "ibes_consensus_other_adj.parquet")
        # Individual estimates since DOCS_START: revisions after each release
        # show which changes analysts treated as material.
        save(first_working(db, "ibes detail", [
            ("ibes.detu_epsus", f"""
                select * from ibes.detu_epsus
                where ticker in {t} and anndats >= '{DOCS_START}'"""),
            ("tr_ibes.detu_epsus", f"""
                select * from tr_ibes.detu_epsus
                where ticker in {t} and anndats >= '{DOCS_START}'"""),
        ]), "ibes_detail.parquet")
        # Management guidance (separate subscription)
        save(first_working(db, "ibes guidance", [
            ("ibes_guidance.det_guidance", f"""
                select * from ibes_guidance.det_guidance
                where ticker in {t} and anndats >= '{STRUCTURED_START}'"""),
            ("tr_ibes_guidance.det_guidance", f"""
                select * from tr_ibes_guidance.det_guidance
                where ticker in {t} and anndats >= '{STRUCTURED_START}'"""),
            ("ibes.det_guidance", f"""
                select * from ibes.det_guidance
                where ticker in {t} and anndats >= '{STRUCTURED_START}'"""),
        ]), "ibes_guidance.parquet")

    # 9. Capital IQ transcripts (the main gap). GVKEY -> CIQ companyid first.
    ciq_ids = first_working(db, "ciq gvkey link", [
        ("ciq_common.wrds_gvkey", f"""
            select gvkey, companyid from ciq_common.wrds_gvkey
            where gvkey in {sql_list(gvkeys)}"""),
        ("ciq.wrds_gvkey", f"""
            select gvkey, companyid from ciq.wrds_gvkey
            where gvkey in {sql_list(gvkeys)}"""),
    ])
    if ciq_ids is not None and len(ciq_ids) > 0:
        companyids = [str(int(c)) for c in ciq_ids["companyid"].dropna().unique()]
        headers = first_working(db, "ciq transcript list", [
            ("ciq_transcripts.wrds_transcript_detail", f"""
                select * from ciq_transcripts.wrds_transcript_detail
                where companyid in {sql_list(companyids)}
                  and mostimportantdateutc >= '{DOCS_START}'"""),
            ("ciq.wrds_transcript_detail", f"""
                select * from ciq.wrds_transcript_detail
                where companyid in {sql_list(companyids)}
                  and mostimportantdateutc >= '{DOCS_START}'"""),
        ])
        if headers is not None and len(headers) > 0:
            save(headers, "ciq_transcripts_list.parquet")
            # Keep earnings calls, latest version of each call
            calls = headers[headers["keydeveventtypename"].str.contains("Earnings Call", na=False)]
            calls = calls.sort_values("transcriptid").drop_duplicates("keydevid", keep="last")
            tids = [str(int(x)) for x in calls["transcriptid"]]
            print(f"Pulling text for {len(tids)} earnings-call transcripts...")
            parts = []
            for start in range(0, len(tids), 200):
                chunk = sql_list(tids[start:start + 200])
                df = first_working(db, f"ciq transcript text {start}", [
                    ("ciq_transcripts.ciqtranscriptcomponent", f"""
                        select * from ciq_transcripts.ciqtranscriptcomponent
                        where transcriptid in {chunk}"""),
                    ("ciq.ciqtranscriptcomponent", f"""
                        select * from ciq.ciqtranscriptcomponent
                        where transcriptid in {chunk}"""),
                ])
                if df is not None:
                    parts.append(df)
            if parts:
                save(pd.concat(parts), "ciq_transcripts_text.parquet")

    db.close()
    print("\n=== Summary ===")
    for label, source, rows in REPORT:
        print(f"{label:28s} {rows:>9,}  {source}")
    with open(OUT / "pull_report.csv", "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["dataset", "source_table", "rows"])
        writer.writerows(REPORT)


if __name__ == "__main__":
    main()
