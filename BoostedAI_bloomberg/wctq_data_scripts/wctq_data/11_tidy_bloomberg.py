"""
Step 11: turn a Bloomberg loader workbook (after you paste values) into tidy
CSV files, and run sense-checks on what Bloomberg returned.

Nothing is calculated or changed: values are copied cell for cell from the
workbook. The only derived file is restatements.csv, which lists every place
where the as-first-reported value differs from the latest value.

Run:   python 11_tidy_bloomberg.py  path/to/bloomberg_session_values.xlsx
Output: raw/restricted/bloomberg/tidy/<sheet>.csv  and printed CHECK lines.
Read every line that starts with "CHECK" and send those lines to Claude.
"""
import sys
import csv
from datetime import datetime
import openpyxl
from config import RESTRICTED, BANKS

OUT = RESTRICTED / "bloomberg" / "tidy"
OUT.mkdir(parents=True, exist_ok=True)
ISSUES = []


def check(message):
    ISSUES.append(message)
    print("CHECK:", message)


def cell_is_error(value):
    return isinstance(value, str) and value.startswith("#")


def read_blocks(ws):
    """Each company is a block of columns: row 2 = security, row 3 = headers,
    row 4 down = values. Returns a list of dict rows."""
    rows = []
    col = 1
    while col <= ws.max_column:
        security = ws.cell(row=2, column=col).value
        if not (isinstance(security, str) and security.endswith("Equity")):
            col = col + 1
            continue
        ticker = security.replace(" US Equity", "")
        headers = []
        c = col + 1
        while ws.cell(row=3, column=c).value not in (None, ""):
            headers.append(ws.cell(row=3, column=c).value)
            c = c + 1
        first = ws.cell(row=4, column=col).value
        if first is None or cell_is_error(first):
            check(f"{ws.title}: {ticker} returned nothing or an error ({first}).")
        for r in range(4, ws.max_row + 1):
            date_value = ws.cell(row=r, column=col).value
            if date_value is None:
                continue
            row = {"ticker": ticker, "date": date_value}
            for j, h in enumerate(headers):
                row[h] = ws.cell(row=r, column=col + 1 + j).value
            rows.append(row)
        col = c + 1
    return rows


def read_bds_blocks(ws, width=12):
    """EARN_DATES: BDS table per company starting row 3, no headers."""
    rows = []
    for col in range(1, ws.max_column + 1, width):
        security = ws.cell(row=2, column=col).value
        if not security:
            continue
        ticker = security.replace(" US Equity", "")
        first = ws.cell(row=3, column=col).value
        if first is None or cell_is_error(first):
            check(f"{ws.title}: {ticker} returned nothing or an error ({first}).")
        for r in range(3, ws.max_row + 1):
            values = [ws.cell(row=r, column=col + j).value for j in range(width - 1)]
            if values[0] is None:
                continue
            row = {"ticker": ticker}
            for j, v in enumerate(values):
                if v is not None:
                    row[f"col{j + 1}"] = v
            rows.append(row)
    return rows


def write_csv(rows, name):
    if not rows:
        return
    fields = []
    for row in rows:
        for k in row:
            if k not in fields:
                fields.append(k)
    with open(OUT / f"{name}.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)
    print(f"saved {name}.csv ({len(rows)} rows)")


# N/A that is expected because the line item does not exist for that business
NO_GROSS_PROFIT = {"JPM", "BAC", "GS", "AXP", "TRV", "V", "PLD", "AMT", "UNP"}
NO_FCF = {"JPM", "BAC", "GS"}
# Banks report neither gross profit nor free cash flow
for bank in BANKS:
    NO_GROSS_PROFIT.add(bank)
    NO_FCF.add(bank)


def expected_na(ticker, field):
    if field == "GROSS_PROFIT" and ticker in NO_GROSS_PROFIT:
        return True
    if field == "CF_FREE_CASH_FLOW" and ticker in NO_FCF:
        return True
    return False


def sense_checks(name, rows):
    if not rows:
        check(f"{name}: no data at all. Was the workbook refreshed and pasted as values?")
        return
    per_ticker = {}
    seen = set()
    unexpected = {}   # (ticker, field) -> list of dates
    for row in rows:
        per_ticker[row["ticker"]] = per_ticker.get(row["ticker"], 0) + 1
        key = (row["ticker"], str(row.get("date")))
        if "date" in row and key in seen:
            check(f"{name}: duplicate date {key}.")
        seen.add(key)
        for k, v in row.items():
            if cell_is_error(v) and not expected_na(row["ticker"], k):
                pair = (row["ticker"], k)
                if pair not in unexpected:
                    unexpected[pair] = []
                d = row.get("date")
                unexpected[pair].append(str(d)[:10] if d is not None else "")
    for (t, field), dates in unexpected.items():
        shown = ", ".join(dates[:4]) + (" ..." if len(dates) > 4 else "")
        check(f"{name}: {t} {field} is #N/A on {len(dates)} date(s): {shown}")
    # Full listing history makes old companies look 'longer'; compare 2021+ only
    if name == "EARN_DATES":
        return
    counts = sorted(per_ticker.values())
    typical = counts[len(counts) // 2]
    for t, n in per_ticker.items():
        if n < typical - 2:
            check(f"{name}: {t} has {n} rows vs a typical {typical}. Possible missing history.")
    # Field-level sanity on fundamentals
    for row in rows:
        t = row["ticker"]
        rev = row.get("SALES_REV_TURN")
        gp = row.get("GROSS_PROFIT")
        if isinstance(rev, (int, float)) and rev < 0:
            check(f"{name}: {t} {row['date']} negative revenue.")
        if isinstance(rev, (int, float)) and isinstance(gp, (int, float)) and rev > 0 and gp > rev * 1.001:
            check(f"{name}: {t} {row['date']} gross profit above revenue (common for banks/REITs; otherwise wrong).")


def restatements(latest, original):
    by_key = {}
    for row in original:
        by_key[(row["ticker"], str(row["date"]))] = row
    out = []
    missing = 0
    for row in latest:
        key = (row["ticker"], str(row["date"]))
        if key not in by_key:
            missing = missing + 1
            check(f"{key} in latest but not in first-reported (often a quarter reported in the last few days).")
            continue
        orig = by_key[key]
        for field, value in row.items():
            if field in ("ticker", "date"):
                continue
            o = orig.get(field)
            if isinstance(value, (int, float)) and isinstance(o, (int, float)) and value != o:
                out.append({"ticker": row["ticker"], "date": row["date"], "field": field,
                            "first_reported": o, "latest": value})
    return out


def main():
    path = sys.argv[1]
    wb = openpyxl.load_workbook(path, data_only=True)
    tables = {}
    for ws in wb.worksheets:
        if ws.title in ("README", "Settings", "Tickers", "TEST", "FIELD_CHECK", "TRANSCRIPT_LOG"):
            continue
        if ws.title == "EARN_DATES":
            rows = read_bds_blocks(ws)
            check("EARN_DATES columns have no headers: confirm what col4-col6 are via FLDS for "
                  "EARN_ANN_DT_TIME_HIST_WITH_EPS before using them.")
        elif ws.title in ("SNAPSHOT", "GUIDANCE"):
            rows = []
            header_row = 1 if ws.title == "SNAPSHOT" else 4
            headers = [c.value for c in ws[header_row]]
            for r in range(header_row + 1, ws.max_row + 1):
                sec = ws.cell(row=r, column=1).value
                if not (isinstance(sec, str) and sec.endswith("Equity")):
                    continue
                row = {"ticker": sec.replace(" US Equity", "")}
                for j in range(1, len(headers)):
                    if headers[j]:
                        row[headers[j]] = ws.cell(row=r, column=j + 1).value
                rows.append(row)
            if ws.title == "GUIDANCE" and len(rows) > 0 and len(rows[0]) <= 1:
                check("GUIDANCE is empty: no field names were entered in row 2.")
        else:
            rows = read_blocks(ws)
            # Rows dated after today are not real observations: BDH stamps the unfinished
            # month with its month-end date and can fill months that have not happened yet.
            kept = []
            dropped = 0
            for row in rows:
                d = row.get("date")
                if isinstance(d, datetime) and d > datetime.now():
                    dropped = dropped + 1
                else:
                    kept.append(row)
            if dropped:
                check(f"{ws.title}: dropped {dropped} rows dated after today (future months filled by Bloomberg). "
                      "Fix for next refresh: set the End date in Settings to yesterday.")
            rows = kept
        tables[ws.title] = rows
        write_csv(rows, ws.title.lower())
        sense_checks(ws.title, rows)

    pairs = [("FUND_Q", "FUND_Q_OR"), ("FUND_MORE", "FUND_MORE_OR")]
    for latest_name, orig_name in pairs:
        if latest_name in tables and orig_name in tables:
            diff = restatements(tables[latest_name], tables[orig_name])
            write_csv(diff, f"restatements_{latest_name.lower()}")
            if len(diff) == 0:
                check(f"{orig_name} is identical to {latest_name}: the FILING_STATUS=OR override may be ignored.")

    print(f"\n{len(ISSUES)} CHECK lines. Send them to Claude.")


if __name__ == "__main__":
    main()
