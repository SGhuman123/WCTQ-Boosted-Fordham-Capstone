"""Retrieved-passage extraction mode: config loads, retrieval dedupes and keeps
locations, and the default (full-document) path is unchanged. Synthetic data."""
import inspect
import os
import tempfile
import unittest

os.environ.setdefault("WCTQ_DATA_ROOT", tempfile.gettempdir())

from wctq_pipeline.pipeline import extract  # noqa: E402
from wctq_pipeline.schemas.chunk import Chunk  # noqa: E402
from wctq_pipeline.schemas.extraction import KPI_KEYS  # noqa: E402


def _c(doc, n, doc_type="release"):
    return Chunk(chunk_id=doc + "#" + str(n).zfill(4), doc_id=doc, ticker="JPM", quarter="2024Q3",
                 doc_type=doc_type, section="s" + str(n), page=str(n), text="t" + str(n))


class TestRetrievalExtraction(unittest.TestCase):
    def test_query_config_covers_every_template_kpi(self):
        rows = extract.load_query_config()
        names = {r["name"] for r in rows if r["item_type"] == "metric"}
        self.assertTrue(set(KPI_KEYS) <= names)
        self.assertEqual(len({r["item_id"] for r in rows}), len(rows))
        for r in rows:
            self.assertTrue(1 <= r["k"] <= 8 and r["doc_types"])
            self.assertTrue(set(r["doc_types"]) <= set(extract.EXTRACT_DOC_TYPES))

    def test_retrieve_chunks_dedupes_and_keeps_locations(self):
        calls = []

        def fake_search(query, ticker, quarter, doc_types=None, k=8, method=None):
            calls.append((query, tuple(doc_types), k))
            pool = [_c("R", 3), _c("T", 1, "transcript"), _c("R", 1)]
            return [c for c in pool if c.doc_type in doc_types][:k]

        queries = [{"item_id": "A", "query": "nii", "doc_types": ["release", "transcript"], "k": 3, "method": ""},
                   {"item_id": "B", "query": "eps", "doc_types": ["release"], "k": 1, "method": "hybrid"},
                   {"item_id": "C", "query": "x", "doc_types": ["10q"], "k": 2, "method": ""}]
        chunks, prov = extract.retrieve_chunks("JPM", "2024Q3", queries, search_fn=fake_search, k_extra=1)
        self.assertEqual([c.chunk_id for c in chunks], ["R#0001", "R#0003", "T#0001"])
        self.assertEqual(len(calls), 2)          # 10q query skipped
        self.assertEqual(calls[1][2], 2)         # k_extra applied
        self.assertEqual((prov[0]["doc_id"], prov[0]["page"], prov[0]["item_id"]), ("R", "3", "A"))

    def test_section_filter_passed_through(self):
        calls = []

        def fake_search(query, ticker, quarter, doc_types=None, k=8, method=None, section=None):
            calls.append(section)
            pool = [Chunk(chunk_id="T#0001", doc_id="T", ticker="JPM", quarter="2024Q3", doc_type="transcript",
                          section="prepared_remarks - CFO", page=None, text="a"),
                    Chunk(chunk_id="T#0002", doc_id="T", ticker="JPM", quarter="2024Q3", doc_type="transcript",
                          section="qa - Analyst", page=None, text="b")]
            return [c for c in pool if section is None or section in c.section][:k]

        queries = [{"item_id": "Q", "query": "nii", "doc_types": ["transcript"], "k": 5, "method": "",
                    "section": "qa - "},
                   {"item_id": "P", "query": "nii", "doc_types": ["transcript"], "k": 5, "method": ""}]
        chunks, prov = extract.retrieve_chunks("JPM", "2024Q3", queries, search_fn=fake_search)
        self.assertEqual(calls, ["qa - ", None])
        self.assertEqual(prov[0]["section"], "qa - Analyst")
        self.assertEqual(len(chunks), 2)

    def test_v2_config_section_queries_target_transcript(self):
        rows = extract.load_query_config(extract.settings.PIPELINE_DIR / "retrieval" / "metric_queries_v2.csv")
        sec = [r for r in rows if r["section"]]
        self.assertTrue(sec)
        for r in sec:
            self.assertEqual(r["doc_types"], ["transcript"])
            self.assertIn(r["section"], ("prepared_remarks -", "qa -"))
        self.assertEqual(len({r["item_id"] for r in rows}), len(rows))

    def test_full_document_mode_is_default(self):
        self.assertIsNone(inspect.signature(extract.extract_quarter).parameters["retrieval_queries"].default)


if __name__ == "__main__":
    unittest.main()
