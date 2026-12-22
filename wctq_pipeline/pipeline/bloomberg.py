"""
Bloomberg BEst consensus loader (Q3 2026).

The development-bank workbook under raw/restricted/bloomberg/ is the default
source. The sealed TEST-bank workbook is read only when
`--frozen-heldout-run` is set (see set_frozen_heldout_run). Without that
flag, behaviour is unchanged: test banks are not read from Bloomberg and
fall back to the WRDS I/B/E/S snapshot.

The TEST path is defined in settings (WCTQ_BLOOMBERG_TEST_PATH /
WCTQ_BLOOMBERG_TEST_FILE). No personal path is hardcoded here. Callers may
log row counts, tickers and the source filename; they must never print
estimate figures. Values stay in the restricted tree.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta
from pathlib import Path

import pandas as pd

from wctq_pipeline import settings

# Fixed development-bank pull (James, 2 Nov 2026). Do not point this at the
# sealed TEST workbook.
BLOOMBERG_DEV_FILE = settings.BLOOMBERG_DEV_FILE

# Sheet name -> pipeline field / I/B/E/S measure code.
FIELD_SHEETS = {
    "EPS": "EPS",
    "EPS_GAAP": "EPS_GAAP",
    "SALES": "SAL",
    "NET_INCOME": "NET",
    "PTP": "PRE",
    "EPS_NUMEST": "EPS_NUMEST",
}

# Our universe ticker -> Bloomberg short ticker on the sheet header row.
BLOOMBERG_TICKER = {
    "BNY": "BK",
}

_NA_STRINGS = {"#N/A N/A", "#N/A", "N/A", "#NA", ""}

_long: pd.DataFrame | None = None
_long_test: pd.DataFrame | None = None
_frozen_heldout_run = False
_logged_test_load = False


def set_frozen_heldout_run(flag: bool) -> None:
    """Enable or disable reading the sealed TEST workbook (default off)."""
    global _frozen_heldout_run
    _frozen_heldout_run = bool(flag)
    reset_bloomberg_cache()


def frozen_heldout_run() -> bool:
    return _frozen_heldout_run


def bloomberg_path() -> Path:
    return settings.bloomberg_dev_path()


def bloomberg_test_path() -> Path:
    return settings.bloomberg_test_path()


def _to_date(v) -> date | None:
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return None
    if isinstance(v, datetime):
        return v.date()
    if isinstance(v, date):
        return v
    if isinstance(v, pd.Timestamp):
        return v.date()
    s = str(v).strip()
    if not s or s in _NA_STRINGS:
        return None
    # "2026-09-02 00:00:00" or ISO date
    try:
        return date.fromisoformat(s[:10])
    except ValueError:
        return None


def _to_float(v):
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return None
    if isinstance(v, str):
        s = v.strip()
        if s in _NA_STRINGS:
            return None
        try:
            return float(s)
        except ValueError:
            return None
    if isinstance(v, (int, float)):
        return float(v)
    return None


def bbg_ticker(ticker: str) -> str:
    return BLOOMBERG_TICKER.get(ticker, ticker)


def _empty() -> pd.DataFrame:
    return pd.DataFrame(columns=["ticker", "field", "date", "value"])


def _is_dev_workbook(path: Path) -> bool:
    return path.name == BLOOMBERG_DEV_FILE or path.resolve() == bloomberg_path().resolve()


def _is_test_workbook(path: Path) -> bool:
    return (path.name == settings.bloomberg_test_filename()
            or path.resolve() == bloomberg_test_path().resolve())


def _allowed_bloomberg_path(path: Path) -> None:
    if _is_dev_workbook(path):
        return
    if _frozen_heldout_run and _is_test_workbook(path):
        return
    raise ValueError("bloomberg loader only reads " + BLOOMBERG_DEV_FILE
                     + (" or the configured TEST workbook when --frozen-heldout-run is set"
                        if _frozen_heldout_run else "")
                     + ", not " + path.name)


def _log_load(source_name: str, kind: str, table: pd.DataFrame, missing: bool = False) -> None:
    """Row counts, tickers and source filename only. Never values."""
    tickers = sorted({str(t) for t in table["ticker"].tolist()}) if len(table) else []
    ticker_s = ",".join(tickers) if tickers else ("(missing file)" if missing else "(none)")
    print("[bloomberg] source=" + source_name + " kind=" + kind
          + " rows=" + str(len(table)) + " tickers=" + ticker_s, flush=True)


def load_bloomberg_long(path: Path | None = None) -> pd.DataFrame:
    """Read a Bloomberg workbook into long form (ticker, field, date, value).

    Missing cells (#N/A N/A) are dropped. Without --frozen-heldout-run this
    accepts only the development-bank file. With the flag, the configured
    TEST workbook is also accepted. The default path is the development file.
    """
    path = path or bloomberg_path()
    _allowed_bloomberg_path(path)
    # openpyxl so we do not need a system Excel install; pandas uses it as engine.
    xl = pd.ExcelFile(path, engine="openpyxl")
    frames = []
    for sheet, field in FIELD_SHEETS.items():
        if sheet not in xl.sheet_names:
            continue
        raw = pd.read_excel(xl, sheet_name=sheet, header=None, engine="openpyxl")
        if raw.shape[0] < 2 or raw.shape[1] < 2:
            continue
        header = raw.iloc[0]
        # Columns come in (Bloomberg name, short ticker) pairs.
        for col in range(0, raw.shape[1] - 1, 2):
            short = header.iloc[col + 1]
            if not isinstance(short, str) or not short.strip():
                continue
            ticker = short.strip()
            for i in range(1, len(raw)):
                d = _to_date(raw.iat[i, col])
                v = _to_float(raw.iat[i, col + 1])
                if d is None or v is None:
                    continue
                frames.append({"ticker": ticker, "field": field, "date": d, "value": v})
    xl.close()
    if not frames:
        return _empty()
    out = pd.DataFrame(frames)
    out = out.sort_values(["ticker", "field", "date"]).reset_index(drop=True)
    return out


def bloomberg_table() -> pd.DataFrame:
    """Development-bank table only. Unchanged when the frozen flag is off."""
    global _long
    if _long is None:
        path = bloomberg_path()
        if not path.exists():
            _long = _empty()
        else:
            _long = load_bloomberg_long(path)
    return _long


def _test_table() -> pd.DataFrame:
    """Load the configured TEST workbook. Only called when the frozen flag is on."""
    global _long_test, _logged_test_load
    if not _frozen_heldout_run:
        return _empty()
    if _long_test is None:
        path = bloomberg_test_path()
        if not path.exists():
            _long_test = _empty()
            if not _logged_test_load:
                _log_load(path.name, "test", _long_test, missing=True)
                _logged_test_load = True
        else:
            _long_test = load_bloomberg_long(path)
            if not _logged_test_load:
                _log_load(path.name, "test", _long_test)
                _logged_test_load = True
    return _long_test


def reset_bloomberg_cache() -> None:
    global _long, _long_test, _logged_test_load
    _long = None
    _long_test = None
    _logged_test_load = False


def _table_for(ticker: str) -> tuple[pd.DataFrame, str]:
    if ticker in settings.TEST:
        if not _frozen_heldout_run:
            return _empty(), settings.bloomberg_test_filename()
        return _test_table(), bloomberg_test_path().name
    return bloomberg_table(), BLOOMBERG_DEV_FILE


def as_of(ticker: str, field: str, as_of_date: str | date, table: pd.DataFrame | None = None):
    """Latest Bloomberg value for ticker/field on or before as_of_date.

    Returns {"ticker", "field", "date", "value", "source"} or None.
    as_of_date is inclusive (last snapshot on or before the cutoff day).
    When table is omitted, development banks use the DEV workbook; test
    banks use the TEST workbook only if the frozen flag is on.
    """
    if isinstance(as_of_date, str):
        as_of_date = date.fromisoformat(as_of_date[:10])
    bt = bbg_ticker(ticker)
    if table is None:
        df, source = _table_for(ticker)
    else:
        df = table
        source = (bloomberg_test_path().name
                  if (_frozen_heldout_run and ticker in settings.TEST)
                  else BLOOMBERG_DEV_FILE)
    rows = df[(df["ticker"] == bt) & (df["field"] == field) & (df["date"] <= as_of_date)]
    if len(rows) == 0:
        return None
    r = rows.sort_values("date").iloc[-1]
    return {"ticker": ticker, "field": field, "date": r["date"].isoformat()
            if hasattr(r["date"], "isoformat") else str(r["date"])[:10],
            "value": float(r["value"]), "source": source}


def bloomberg_consensus(ticker: str, quarter: str, measure: str, cutoff_date: str):
    """BEst for the fixed 2026Q3 pull.

    Development banks always use the DEV workbook. Test banks use the
    configured TEST workbook only when --frozen-heldout-run is set;
    otherwise this returns None (WRDS fallback) without opening the TEST
    file. Other quarters return None without loading a workbook.
    Select strictly before the release calendar day, matching I/B/E/S.
    """
    if quarter != "2026Q3":
        return None
    if ticker in settings.TEST and not _frozen_heldout_run:
        return None
    # Strictly before the release calendar day, matching IBES consensus_before.
    cut = date.fromisoformat(str(cutoff_date)[:10])
    before = (cut - timedelta(days=1)).isoformat()
    row = as_of(ticker, measure, before)
    if row is None:
        return None
    num = None
    if measure == "EPS":
        n = as_of(ticker, "EPS_NUMEST", before)
        if n is not None:
            num = int(n["value"])
    return {
        "measure": measure,
        "mean": row["value"],
        "median": row["value"],  # BEst history is a single consensus level
        "num_estimates": num if num is not None else "",
        "statpers": row["date"],
        "ibes_ticker": bbg_ticker(ticker),
        "source": "bloomberg:" + row["source"],
    }
