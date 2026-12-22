"""Synthetic, offline scope and preservation tests for data script 02."""
import csv
import runpy
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

SCRIPT = (Path(__file__).resolve().parents[2] / "BoostedAI_bloomberg" /
          "wctq_data_scripts" / "wctq_data" / "02_edgar_index.py")


class TestEdgarIndexScope(unittest.TestCase):
    def test_hban_args_limit_requests_and_preserve_other_index_rows(self):
        with tempfile.TemporaryDirectory() as tmp:
            ref = Path(tmp)
            (ref / "watchlist_ids.csv").write_text("ticker,cik,sec_name\nPNC,0000000001,Synthetic bank\n")
            header = "ticker,cik,form,filing_date,report_date,acceptance_time,accession,items,primary_doc\n"
            (ref / "filings_index.csv").write_text(header + "PNC,0000000001,10-Q,2020-01-01,2019-12-31,,old,,old.htm\n")
            calls = []
            def get(url):
                calls.append(url)
                if url.endswith("company_tickers.json"):
                    return {"0": {"ticker": "HBAN", "cik_str": 49196},
                            "1": {"ticker": "PNC", "cik_str": 1}}
                self.assertEqual(url, "https://data.sec.gov/submissions/CIK0000049196.json")
                return {"name": "Synthetic HBAN", "filings": {"files": [], "recent": {
                    "accessionNumber": ["synthetic"], "filingDate": ["2020-02-01"],
                    "reportDate": ["2019-12-31"], "acceptanceDateTime": ["2020-02-01T12:00:00Z"],
                    "form": ["10-Q"], "items": [""], "primaryDocument": ["synthetic.htm"]}}}
            cfg = SimpleNamespace(WATCHLIST=["HBAN", "PNC"], DOCS_START="2019-01-01",
                                  END_DATE="2020-12-31", REFERENCE=ref, EXTRA_ACCESSIONS={})
            sec = SimpleNamespace(get=get, cik10=lambda v: str(v).zfill(10))
            with patch.dict(sys.modules, {"config": cfg, "sec": sec}), patch.object(sys, "argv", [str(SCRIPT), "HBAN"]):
                module = runpy.run_path(str(SCRIPT))
                module["main"]()
            self.assertEqual(len(calls), 2)
            for name in ("filings_index.csv", "watchlist_ids.csv"):
                with (ref / name).open() as f:
                    rows = list(csv.DictReader(f))
                self.assertEqual({r["ticker"] for r in rows}, {"PNC", "HBAN"})
                self.assertEqual(sum(r["ticker"] == "PNC" for r in rows), 1)

    def test_unknown_ticker_stops_before_network(self):
        def forbidden(*args):
            raise AssertionError("Network call before validating scope")
        cfg = SimpleNamespace(WATCHLIST=["HBAN"], DOCS_START="2019-01-01", END_DATE="2020-12-31",
                              REFERENCE=Path("/unused"), EXTRA_ACCESSIONS={})
        with patch.dict(sys.modules, {"config": cfg, "sec": SimpleNamespace(get=forbidden, cik10=str)}), \
             patch.object(sys, "argv", [str(SCRIPT), "TYPO"]):
            module = runpy.run_path(str(SCRIPT))
            with self.assertRaises(SystemExit):
                module["main"]()
