"""
Unit tests for baseline B2's offline parts (input rendering, conversion to
change records, CSV columns). SYNTHETIC inputs only; no LLM call is made.

    python -m unittest discover -s wctq_pipeline/tests -t .
"""
import csv
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("WCTQ_DATA_ROOT", tempfile.gettempdir())

from wctq_pipeline.baselines import b2  # noqa: E402
from wctq_pipeline.schemas.change_record import read_changes  # noqa: E402
from wctq_pipeline.schemas.chunk import Chunk  # noqa: E402


def item(cites, kpi="nii"):
    return b2.B2Item(category=2, metric_or_topic="Full-year NII outlook", kpi=kpi, basis="guidance",
                     direction="raised", size="+$1bn", citations=[b2.B2Citation(**c) for c in cites],
                     b2_excerpt="synthetic")


class TestB2(unittest.TestCase):
    def test_render_document_pages(self):
        cs = [Chunk(chunk_id="D#0000", doc_id="D", ticker="TST", quarter="2024Q3", doc_type="release",
                    page="1", text="a"),
              Chunk(chunk_id="D#0001", doc_id="D", ticker="TST", quarter="2024Q3", doc_type="release",
                    page="1", text="b"),
              Chunk(chunk_id="D#0002", doc_id="D", ticker="TST", quarter="2024Q3", doc_type="release",
                    page="2", text="c")]
        text = b2.render_document(cs, {"doc_id": "D"}, "release", "2024Q3")
        self.assertEqual(text.count("[page "), 2)
        self.assertTrue(text.startswith('<document doc_id="D" type="release" quarter="2024Q3">'))

    def test_to_records_and_csv(self):
        conv = b2.B2Conversion(items=[item([{"doc_id": "D1", "location": "page 3"}]),
                                      item([]),
                                      item([{"doc_id": "UNKNOWN", "location": ""}], kpi="made_up")])
        records, uncited = b2.to_records("TST", "2024Q3", conv, ["D1"])
        self.assertEqual(len(records), 2)
        self.assertEqual(len(uncited), 1)
        self.assertEqual(records[0].change_id, "TST_2024Q3_b2_001")
        self.assertEqual(records[0].source, "b2")
        self.assertEqual(records[1].kpi, "other")
        self.assertIn("doc_id not in the input", records[1].notes)
        with tempfile.TemporaryDirectory() as d:
            b2.write_outputs(Path(d), records, uncited)
            with open(Path(d) / "b2_changes.csv", newline="", encoding="utf-8") as f:
                header = next(csv.reader(f))
            self.assertEqual(header, b2.template_columns())
            self.assertEqual(len(read_changes(Path(d) / "b2_changes.csv")), 2)

    def test_missing_credentials_names_only(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertEqual(b2.missing_credentials(), ["ANTHROPIC_API_KEY"])
        with mock.patch.dict(os.environ, {"ANTHROPIC_API_KEY": "x"}, clear=True):
            self.assertEqual(b2.missing_credentials(), [])

    def test_input_periods_include_year_ago(self):
        self.assertEqual([q for q, _ in b2.input_periods("2024Q3")], ["2023Q3", "2024Q2", "2024Q3"])
        self.assertEqual([q for q, _ in b2.input_periods("2024Q1")], ["2023Q1", "2023Q4", "2024Q1"])

    def _fake_load(self, calls):
        def fake(ticker, quarter, doc_types, allow_test_banks=False):
            calls.append((quarter, allow_test_banks))
            if quarter == "2023Q3":   # year-ago: transcript missing
                types = ["release", "supplement", "deck"]
            else:
                types = list(doc_types)
            chunks = [Chunk(chunk_id=ticker + quarter + t + "#0", doc_id=ticker + quarter + t, ticker=ticker,
                            quarter=quarter, doc_type=t, page="1", text="x") for t in types]
            return chunks, {t: {"doc_id": ticker + quarter + t} for t in types}
        return fake

    def test_build_input_year_ago_and_missing(self):
        calls = []
        with mock.patch.object(b2, "load_chunks", self._fake_load(calls)), \
                mock.patch.object(b2.settings, "PROMPTS", Path(b2.settings.PROMPTS)):
            text, m = b2.build_input("JPM", "2024Q3")
        self.assertEqual([q for q, _ in calls], ["2023Q3", "2024Q2", "2024Q3"])
        self.assertEqual(m["year_ago_quarter"], "2023Q3")
        self.assertEqual(m["missing_documents"], ["2023Q3 transcript"])
        self.assertIn('quarter="2023Q3"', text)
        self.assertIn("Year-ago quarter: 2023Q3", text)
        self.assertNotIn("10q", " ".join(d["doc_type"] for d in m["documents"]))
        self.assertEqual(m["run_method"], b2.RUN_METHOD)

    def test_allow_test_banks_passed_through(self):
        calls = []
        with mock.patch.object(b2, "load_chunks", self._fake_load(calls)):
            b2.build_input("JPM", "2024Q3", allow_test_banks=True)
        self.assertTrue(all(a for _, a in calls))

    def test_test_bank_refused_without_flag(self):
        with self.assertRaises(SystemExit):
            b2.main(["--ticker", "C", "--quarter", "2024Q3", "--dry-run"])
        with self.assertRaises(PermissionError):
            b2.build_input("C", "2024Q3")

    def test_est_cost(self):
        u = {"naive": {"input_tokens": 187426, "output_tokens": 12636},
             "convert": {"input_tokens": 4941, "output_tokens": 4516}}
        self.assertAlmostEqual(b2.est_cost(u), 0.56, places=2)


if __name__ == "__main__":
    unittest.main()
