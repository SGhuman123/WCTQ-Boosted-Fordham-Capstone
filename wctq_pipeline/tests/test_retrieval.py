"""
Unit tests for the retrieval layer (retrieval/chunker.py, retrieval/search.py).
All documents below are SYNTHETIC test inputs, not bank data. No network and
no embedding model are needed: embedding tests use a small fake encoder.

    python -m unittest discover -s wctq_pipeline/tests -t .
"""
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

os.environ.setdefault("WCTQ_DATA_ROOT", tempfile.gettempdir())

from wctq_pipeline.retrieval import chunker  # noqa: E402
from wctq_pipeline.retrieval import search as S  # noqa: E402
from wctq_pipeline.schemas.chunk import Chunk  # noqa: E402

PARA = "Net interest income was higher, driven by deposit balances and card loans. "


def _html(n_rows=10, big_para=False):
    rows = "".join("<tr><td>Line item %d</td><td>$</td><td>1,%03d</td><td>(%d</td><td>)%%</td></tr>" % (i, i, i)
                   for i in range(n_rows))
    para = (PARA * 60) if big_para else PARA
    return ("<html><head><title>x</title></head><body>"
            "<div style='display:none'><ix:header>0000 hidden xbrl context</ix:header></div>"
            "<p>TESTBANK CORP</p><p>CAPITAL DISTRIBUTIONS</p><p>Common dividend of $1.00 per share.</p>"
            "<p>Repurchased $2.0 billion of common stock.</p>"
            "<div style='page-break-after:always'></div>"
            "<p>TESTBANK CORP</p>"
            "<table><tr><td>TESTBANK CORP</td></tr><tr><td>CONSOLIDATED BALANCE SHEETS</td></tr>"
            "<tr><td>(in millions)</td><td>3Q24</td><td>2Q24</td></tr>" + rows + "</table>"
            "<div style='page-break-after:always'></div>"
            "<p>TESTBANK CORP</p><p>CREDIT QUALITY</p><p>" + para + "</p>"
            "<p>Card net charge-off rate rose to 3.5 percent.</p>"
            "</body></html>")


TRANSCRIPT = """Operator: Good morning and welcome to the call.
Jane Doe: Thank you. Net interest income came in as expected. We expect full-year NII of about 90 billion.
Operator: We will now take questions. Our first question comes from Sam Analyst.
Sam Analyst: Can you talk about deposit pricing?
Jane Doe: Deposit pricing is stable and competition has eased.
"""


class TestChunkerHelpers(unittest.TestCase):
    def test_split_table_keeps_rows_whole_and_repeats_header(self):
        header = ["(in millions) | 3Q24 | 2Q24"]
        body = ["Row %02d | %d | %d" % (i, i * 1000, i * 900) + " x" * 30 for i in range(80)]
        parts = chunker.split_table(header + body, max_chars=600)
        self.assertGreater(len(parts), 1)
        seen = []
        for p in parts:
            self.assertEqual(p[0], header[0])                       # header repeated
            self.assertLessEqual(len("\n".join(p)), 600)
            seen.extend(p[1:])
        self.assertEqual(seen, body)                                # every row once, whole, in order

    def test_long_row_never_split(self):
        rows = ["h | 1Q | 2Q", "x" * 900 + " | 1 | 2"]
        parts = chunker.split_table(rows, max_chars=300)
        self.assertIn(rows[1], parts[0])

    def test_header_row_count(self):
        rows = ["TITLE", "(in millions) | 3Q24 | 2Q24", "Revenue | 1,234 | (56)", "Expense | 7 | 8"]
        self.assertEqual(chunker.header_row_count(rows), 2)

    def test_split_long_text_sentence_and_hard(self):
        text = "First sentence here. " * 200
        pieces = chunker.split_long_text(text, max_chars=500)
        self.assertTrue(all(len(p) <= 500 for p in pieces))
        self.assertTrue(all(p.endswith(".") for p in pieces))      # cut at sentence ends
        nopunct = "word " * 1000
        self.assertTrue(all(len(p) <= 500 for p in chunker.split_long_text(nopunct, max_chars=500)))

    def test_deck_slide_title(self):
        self.assertEqual(chunker.deck_slide_title("Outlook1 1 See notes 1, 2"), "Outlook")
        self.assertEqual(chunker.deck_slide_title("3Q24 Financial highlights 1 ROTCE1 19%"),
                         "3Q24 Financial highlights")
        self.assertEqual(chunker.deck_slide_title("15.3% 15.3% (55 bps)"), "")


class TestChunkHtml(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "doc.htm"
        self.path.write_text(_html(n_rows=200, big_para=True), encoding="utf-8")
        self.chunks = chunker.chunk_html(self.path, "TST_DOC", "TST", "2024Q3", "supplement")

    def tearDown(self):
        self.tmp.cleanup()

    def test_valid_shared_format(self):
        problems = [p for p in S.validate_chunks(self.chunks, schema_check=True) if not p.startswith("note:")]
        self.assertEqual(problems, [])
        ids = [c.chunk_id for c in self.chunks]
        self.assertEqual(ids, ["TST_DOC#" + str(i).zfill(4) for i in range(len(ids))])

    def test_sections_pages_and_hidden_content(self):
        all_text = "\n".join(c.text for c in self.chunks)
        self.assertNotIn("hidden xbrl", all_text)
        div = [c for c in self.chunks if "dividend" in c.text][0]
        self.assertEqual((div.section, div.page, div.is_table), ("CAPITAL DISTRIBUTIONS", "1", False))
        tables = [c for c in self.chunks if c.is_table]
        self.assertGreater(len(tables), 1)                          # 200 rows -> split
        for t in tables:
            self.assertEqual(t.section, "CONSOLIDATED BALANCE SHEETS")  # running header skipped
            self.assertEqual(t.page, "2")
            self.assertTrue(t.text.startswith("TESTBANK CORP\nCONSOLIDATED BALANCE SHEETS\n(in millions)"))
            self.assertLessEqual(len(t.text), chunker.TABLE_MAX_CHARS)
        rows = [line for t in tables for line in t.text.split("\n")[3:]]
        self.assertEqual(len(rows), 200)
        self.assertIn("Line item 7 | 1,007 | (7)%", rows)              # '$' dropped, ')%' glued
        credit = [c for c in self.chunks if "charge-off" in c.text][0]
        self.assertEqual((credit.section, credit.page), ("CREDIT QUALITY", "3"))
        for c in self.chunks:
            if not c.is_table:
                self.assertLessEqual(len(c.text), chunker.TEXT_MAX_CHARS)
        self.assertFalse(any(c.text == "TESTBANK CORP" for c in self.chunks))  # running header line

    def test_transcript(self):
        p = Path(self.tmp.name) / "TST_2024Q3_2024-10-11.txt"
        p.write_text(TRANSCRIPT, encoding="utf-8")
        cs = chunker.chunk_transcript(p, "TST_2024Q3_2024-10-11_test", "TST", "2024Q3")
        self.assertEqual([c.section for c in cs],
                         ["prepared_remarks - Operator", "prepared_remarks - Jane Doe", "qa - Operator",
                          "qa - Sam Analyst", "qa - Jane Doe"])
        self.assertTrue(all(c.page is None and c.doc_type == "transcript" for c in cs))
        self.assertEqual([p for p in S.validate_chunks(cs) if not p.startswith("note:")], [])


class _FakeModel:
    """Bag-of-words 'embedding' over a fixed vocabulary: deterministic, offline."""
    VOCAB = ["dividend", "repurchased", "stock", "charge", "card", "deposit", "pricing", "nii", "interest",
             "balance", "sheets", "income", "guidance", "expect"]

    def encode(self, texts, batch_size=32, normalize_embeddings=True, show_progress_bar=False):
        out = []
        for t in texts:
            toks = S.tokenize(t)
            v = np.array([toks.count(w) for w in self.VOCAB], dtype="float32") + 1e-3
            out.append(v / np.linalg.norm(v))
        return np.vstack(out)


class TestSearch(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        html = root / "rel.htm"
        html.write_text(_html(), encoding="utf-8")
        tr = root / "TST_2024Q3_2024-10-11.txt"
        tr.write_text(TRANSCRIPT, encoding="utf-8")
        self.docs = {"release": {"doc_id": "TST_REL", "path": html, "filing_date": "", "acceptance_time": ""},
                     "transcript": {"doc_id": "TST_2024Q3_2024-10-11_test", "path": tr, "filing_date": "",
                                    "acceptance_time": ""}}
        self.patches = [mock.patch.object(S, "find_documents", lambda t, q: self.docs),
                        mock.patch.object(S, "INDEX_DIR", root / "index"),
                        mock.patch.object(S._Embedder, "_instance", _FakeModel()),
                        mock.patch.object(S._Embedder, "_failed", False)]
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in self.patches:
            p.stop()
        self.tmp.cleanup()

    def test_signature_and_types(self):
        res = S.search("share repurchases and dividend", "tst", "2024q3", k=3)
        self.assertLessEqual(len(res), 3)
        self.assertTrue(all(isinstance(c, Chunk) for c in res))
        self.assertIn("dividend", res[0].text.lower())

    def test_methods_rank_relevant_first(self):
        for method in S.METHODS:
            res = S.search("deposit pricing", "TST", "2024Q3", k=2, method=method)
            self.assertIn("deposit pricing", res[0].text.lower(), method)

    def test_filters(self):
        res = S.search("deposit pricing", "TST", "2024Q3", doc_types=["release"], k=8)
        self.assertTrue(all(c.doc_type == "release" for c in res))
        res = S.search("anything", "TST", "2024Q3", k=8, section="qa - ")
        self.assertTrue(res and all(c.section.startswith("qa - ") for c in res))
        res = S.search("balance sheets", "TST", "2024Q3", k=8, is_table=True)
        self.assertTrue(res and all(c.is_table for c in res))
        self.assertEqual(S.search("x", "TST", "2024Q3", doc_types=["10q"]), [])

    def test_deterministic_and_cached(self):
        a = [c.chunk_id for c in S.search("card charge", "TST", "2024Q3", k=5, method="hybrid")]
        b = [c.chunk_id for c in S.search("card charge", "TST", "2024Q3", k=5, method="hybrid")]
        self.assertEqual(a, b)
        self.assertTrue((S.INDEX_DIR / "TST" / "TST_REL" / "chunks.jsonl").exists())
        self.assertTrue(list((S.INDEX_DIR / "TST" / "TST_REL").glob("emb_*.npy")))

    def test_bm25_fallback_when_no_model(self):
        with mock.patch.object(S._Embedder, "_instance", None), mock.patch.object(S._Embedder, "_failed", True):
            res = S.search("deposit pricing", "TST", "2024Q3", k=2)
        self.assertIn("deposit pricing", res[0].text.lower())

    def test_test_banks_sealed(self):
        with self.assertRaises(PermissionError):
            S.search("nii", "WFC", "2024Q3")

    def test_bm25_scores(self):
        s = S.bm25_scores("card charge", ["card charge offs", "deposits", ""])
        self.assertGreater(s[0], s[1])
        self.assertEqual(s[2], 0)

    def test_pipeline_find_chunks_uses_search(self):
        from wctq_pipeline.pipeline import docs
        res = docs.find_chunks("deposit pricing", "TST", "2024Q3", ["transcript"], k=1)
        self.assertEqual(res[0].doc_id, "TST_2024Q3_2024-10-11_test")


if __name__ == "__main__":
    unittest.main()
