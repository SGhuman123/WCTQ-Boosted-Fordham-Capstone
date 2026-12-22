"""
Tests for Boosted / Stuart deck ingestion: plain-text chunking, find_documents
source selection, and coverage counts. Synthetic files only; no real decks
and no LLM calls.

    python -m unittest discover -s wctq_pipeline/tests -t .
"""
import csv
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("WCTQ_DATA_ROOT", tempfile.gettempdir())

from wctq_pipeline.pipeline import docs  # noqa: E402
from wctq_pipeline.pipeline.docs import chunk_plain_text, find_documents, save_doc_list  # noqa: E402


EXHIBIT_FIELDS = ["doc_id", "ticker", "filing_date", "quarter", "accession", "items",
                  "doc_type", "filename", "role", "rule", "snippet"]
MANIFEST_FIELDS = ["doc_id", "ticker", "cik", "form", "doc_type", "filing_date",
                   "report_date", "acceptance_time", "accession", "items", "path",
                   "url", "sha256", "bytes"]
BOOSTED_FIELDS = ["file", "doc_id", "ticker", "quarter", "fiscal_year", "kind", "set",
                  "sealed", "sha256", "bytes", "text_path", "text_chars", "pages",
                  "action", "note"]


def _write_csv(path: Path, fields, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in fields})


def _exhibit(doc_id, ticker, quarter, role, date, items="2.02,9.01"):
    return {"doc_id": doc_id, "ticker": ticker, "filing_date": date, "quarter": quarter,
            "accession": "000", "items": items, "doc_type": "EX-99.1", "filename": "x.htm",
            "role": role, "rule": "", "snippet": ""}


def _doc(doc_id, ticker, path, date="2024-10-16"):
    return {"doc_id": doc_id, "ticker": ticker, "cik": "1", "form": "8-K", "doc_type": "EX-99.1",
            "filing_date": date, "report_date": "", "acceptance_time": "", "accession": "000",
            "items": "2.02", "path": path, "url": "", "sha256": "", "bytes": "1"}


class TestBoostedDecks(unittest.TestCase):
    def test_chunk_plain_text_pages(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "deck.txt"
            path.write_text("slide one\n\nmore of one\fslide two", encoding="utf-8")
            chunks = chunk_plain_text(path, "T_deck", "TST", "2024Q3", "deck")
            self.assertEqual([c.page for c in chunks], ["1", "2"])
            self.assertIn("slide one", chunks[0].text)
            self.assertEqual(chunks[1].text, "slide two")
            self.assertEqual(chunks[0].doc_type, "deck")
            self.assertTrue(chunks[0].chunk_id.startswith("T_deck#"))

    def _tree(self, tmp: Path, exhibits, docs_rows, boosted_rows):
        banks = tmp / "wctq_banks"
        inv = banks / "inventory"
        ref = banks / "reference"
        _write_csv(ref / "exhibit_map.csv", EXHIBIT_FIELDS, exhibits)
        _write_csv(inv / "doc_manifest.csv", MANIFEST_FIELDS, docs_rows)
        _write_csv(inv / "boosted_decks_manifest.csv", BOOSTED_FIELDS, boosted_rows)
        return banks

    def test_find_documents_uses_boosted_when_no_edgar_deck(self):
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            banks = self._tree(
                tmp,
                exhibits=[_exhibit("COF_rel", "COF", "2024Q3", "release", "2024-10-16")],
                docs_rows=[_doc("COF_rel", "COF", str(tmp / "rel.htm"))],
                boosted_rows=[{
                    "doc_id": "COF_2024Q3_deck_boosted", "ticker": "COF", "quarter": "2024Q3",
                    "kind": "deck", "text_path": str(tmp / "cof_deck.txt"),
                    "action": "converted", "sealed": "false",
                }],
            )
            (tmp / "cof_deck.txt").write_text("synthetic deck", encoding="utf-8")
            with mock.patch.object(docs.settings, "DATA_ROOT", banks), \
                 mock.patch.object(docs.settings, "MANIFEST", banks / "inventory" / "doc_manifest.csv"), \
                 mock.patch.object(docs.settings, "EXHIBIT_MAP", banks / "reference" / "exhibit_map.csv"), \
                 mock.patch.object(docs.settings, "BOOSTED_DECKS_MANIFEST",
                                   banks / "inventory" / "boosted_decks_manifest.csv"), \
                 mock.patch.object(docs.settings, "TRANSCRIPTS", banks / "raw" / "restricted" / "transcripts"):
                found = find_documents("COF", "2024Q3")
            self.assertEqual(found["release"]["source"], "edgar")
            self.assertNotIn("supplement", found)
            self.assertEqual(found["deck"]["source"], "boosted")
            self.assertEqual(found["deck"]["doc_id"], "COF_2024Q3_deck_boosted")
            self.assertTrue(Path(found["deck"]["path"]).exists())

    def test_relative_deck_path_resolves_from_data_root(self):
        """The Boosted manifest stores text_path relative to the data folder;
        it must be found even when run from another directory."""
        import os
        with tempfile.TemporaryDirectory() as d, tempfile.TemporaryDirectory() as elsewhere:
            tmp = Path(d)
            banks = self._tree(
                tmp,
                exhibits=[_exhibit("COF_rel", "COF", "2024Q3", "release", "2024-10-16")],
                docs_rows=[_doc("COF_rel", "COF", str(tmp / "rel.htm"))],
                boosted_rows=[{
                    "doc_id": "COF_2024Q3_deck_boosted", "ticker": "COF", "quarter": "2024Q3",
                    "kind": "deck", "text_path": "raw/restricted/boosted/decks_text/cof_deck.txt",
                    "action": "converted", "sealed": "false",
                }],
            )
            deck = banks / "raw" / "restricted" / "boosted" / "decks_text" / "cof_deck.txt"
            deck.parent.mkdir(parents=True, exist_ok=True)
            deck.write_text("synthetic deck", encoding="utf-8")
            cwd = os.getcwd()
            os.chdir(elsewhere)
            try:
                with mock.patch.object(docs.settings, "DATA_ROOT", banks), \
                     mock.patch.object(docs.settings, "MANIFEST", banks / "inventory" / "doc_manifest.csv"), \
                     mock.patch.object(docs.settings, "EXHIBIT_MAP", banks / "reference" / "exhibit_map.csv"), \
                     mock.patch.object(docs.settings, "BOOSTED_DECKS_MANIFEST",
                                       banks / "inventory" / "boosted_decks_manifest.csv"), \
                     mock.patch.object(docs.settings, "TRANSCRIPTS", banks / "raw" / "restricted" / "transcripts"):
                    found = find_documents("COF", "2024Q3")
            finally:
                os.chdir(cwd)
            self.assertEqual(found["deck"]["source"], "boosted")
            self.assertEqual(Path(found["deck"]["path"]), deck)

    def test_find_documents_prefers_edgar_and_records_alt(self):
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            banks = self._tree(
                tmp,
                exhibits=[
                    _exhibit("USB_rel", "USB", "2024Q3", "release", "2024-10-16"),
                    _exhibit("USB_deck", "USB", "2024Q3", "deck", "2024-10-16"),
                ],
                docs_rows=[
                    _doc("USB_rel", "USB", str(tmp / "rel.htm")),
                    _doc("USB_deck", "USB", str(tmp / "deck.htm")),
                ],
                boosted_rows=[{
                    "doc_id": "USB_2024Q3_deck_boosted", "ticker": "USB", "quarter": "2024Q3",
                    "kind": "deck", "text_path": str(tmp / "usb_deck.txt"),
                    "action": "converted", "sealed": "false",
                }],
            )
            (tmp / "usb_deck.txt").write_text("synthetic", encoding="utf-8")
            with mock.patch.object(docs.settings, "DATA_ROOT", banks), \
                 mock.patch.object(docs.settings, "MANIFEST", banks / "inventory" / "doc_manifest.csv"), \
                 mock.patch.object(docs.settings, "EXHIBIT_MAP", banks / "reference" / "exhibit_map.csv"), \
                 mock.patch.object(docs.settings, "BOOSTED_DECKS_MANIFEST",
                                   banks / "inventory" / "boosted_decks_manifest.csv"), \
                 mock.patch.object(docs.settings, "TRANSCRIPTS", banks / "raw" / "restricted" / "transcripts"):
                found = find_documents("USB", "2024Q3")
                listed = tmp / "docs.json"
                save_doc_list("USB", "2024Q3", listed)
            self.assertEqual(found["deck"]["source"], "edgar")
            self.assertEqual(found["deck"]["doc_id"], "USB_deck")
            self.assertEqual(found["deck"]["alt_source"], "boosted")
            self.assertEqual(found["deck"]["alt_doc_id"], "USB_2024Q3_deck_boosted")
            import json
            saved = json.loads(listed.read_text(encoding="utf-8"))
            self.assertEqual(saved["deck"]["source"], "edgar")
            self.assertEqual(saved["deck"]["alt_doc_id"], "USB_2024Q3_deck_boosted")

    def test_reports_are_not_used_as_deck(self):
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            banks = self._tree(
                tmp,
                exhibits=[_exhibit("SCHW_rel", "SCHW", "2025Q3", "release", "2025-10-15")],
                docs_rows=[_doc("SCHW_rel", "SCHW", str(tmp / "rel.htm"), "2025-10-15")],
                boosted_rows=[{
                    "doc_id": "SCHW_2025Q3_report_boosted", "ticker": "SCHW", "quarter": "2025Q3",
                    "kind": "report", "text_path": str(tmp / "schw_report.txt"),
                    "action": "converted", "sealed": "false",
                }],
            )
            (tmp / "schw_report.txt").write_text("synthetic report", encoding="utf-8")
            with mock.patch.object(docs.settings, "DATA_ROOT", banks), \
                 mock.patch.object(docs.settings, "MANIFEST", banks / "inventory" / "doc_manifest.csv"), \
                 mock.patch.object(docs.settings, "EXHIBIT_MAP", banks / "reference" / "exhibit_map.csv"), \
                 mock.patch.object(docs.settings, "BOOSTED_DECKS_MANIFEST",
                                   banks / "inventory" / "boosted_decks_manifest.csv"), \
                 mock.patch.object(docs.settings, "TRANSCRIPTS", banks / "raw" / "restricted" / "transcripts"):
                found = find_documents("SCHW", "2025Q3")
            self.assertNotIn("deck", found)

    def test_coverage_counts_missing(self):
        import importlib.util
        path = Path(__file__).resolve().parents[2] / "BoostedAI_bloomberg" / "wctq_data_scripts" / "wctq_data" / "18_import_boosted_decks.py"
        spec = importlib.util.spec_from_file_location("import_boosted_decks", path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        edgar = {("JPM", "2024Q3"), ("USB", "2024Q3")}
        boosted = {"deck": {("COF", "2024Q3"): [{}], ("JPM", "2024Q3"): [{}]},
                   "report": {("SCHW", "2025Q3"): [{}]}}
        rows = mod.coverage_rows(edgar, boosted)
        jpm = next(r for r in rows if r["ticker"] == "JPM" and r["quarter"] == "2024Q3")
        cof = next(r for r in rows if r["ticker"] == "COF" and r["quarter"] == "2024Q3")
        schw = next(r for r in rows if r["ticker"] == "SCHW" and r["quarter"] == "2025Q3")
        self.assertEqual(jpm["pipeline_deck_source"], "edgar")
        self.assertEqual(cof["pipeline_deck_source"], "boosted")
        self.assertEqual(schw["missing_deck"], "true")
        self.assertEqual(schw["boosted_report"], "true")
        ms = next(r for r in rows if r["ticker"] == "MS" and r["quarter"] == "2026Q3")
        self.assertEqual(ms["outstanding"], "true")
        self.assertEqual(ms["sealed"], "true")
        self.assertEqual(ms["missing_deck"], "true")


if __name__ == "__main__":
    unittest.main()
