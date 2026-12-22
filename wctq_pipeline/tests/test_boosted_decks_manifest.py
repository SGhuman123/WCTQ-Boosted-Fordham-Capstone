"""
Tests for 19_check_boosted_decks_manifest.py. Synthetic files only; no
licensed deck text or bank document content.
"""
import csv
import hashlib
import importlib.util
import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("WCTQ_DATA_ROOT", tempfile.gettempdir())

SCRIPT = (
    Path(__file__).resolve().parents[2]
    / "BoostedAI_bloomberg" / "wctq_data_scripts" / "wctq_data"
    / "19_check_boosted_decks_manifest.py"
)


def load_script():
    spec = importlib.util.spec_from_file_location("check_boosted_decks_manifest", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


class TestBoostedDecksManifestCheck(unittest.TestCase):
    def setUp(self):
        self.mod = load_script()
        self._tmpdir = tempfile.TemporaryDirectory()
        self.root = Path(self._tmpdir.name)
        self.data = self.root / "wctq_banks"
        self.inventory = self.data / "inventory"
        self.text_dir = self.data / "raw" / "restricted" / "boosted" / "decks_text" / "AAA"
        self.inventory.mkdir(parents=True)
        self.text_dir.mkdir(parents=True)
        # Distinctive fake text used only to assert it never appears in output.
        self.secret = "SECRET_TEXT_XYZ_NOT_FOR_OUTPUT"
        pdf_hash_a = "a" * 64
        pdf_hash_b = "b" * 64
        text_a = "synthetic-aaa\n"
        text_b = self.secret + "\n"
        (self.text_dir / "AAA_2020Q1_deck_boosted.txt").write_text(text_a, encoding="utf-8")
        (self.text_dir / "AAA_2020Q2_deck_boosted.txt").write_text(text_b, encoding="utf-8")
        self.hash_a = sha256_bytes(text_a.encode("utf-8"))
        self.hash_b = sha256_bytes(text_b.encode("utf-8"))
        self.manifest = self.inventory / "boosted_decks_manifest.csv"
        with self.manifest.open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=[
                "file", "doc_id", "ticker", "quarter", "fiscal_year", "kind", "set",
                "sealed", "sha256", "bytes", "text_path", "text_chars", "pages",
                "action", "note",
            ])
            w.writeheader()
            w.writerow({
                "file": "Bank AAA - Earnings Presentation - FY2020Q1.pdf",
                "doc_id": "AAA_2020Q1_deck_boosted", "ticker": "AAA", "quarter": "2020Q1",
                "fiscal_year": "2020", "kind": "deck", "set": "dev", "sealed": "false",
                "sha256": pdf_hash_a, "bytes": "10",
                "text_path": "raw/restricted/boosted/decks_text/AAA/AAA_2020Q1_deck_boosted.txt",
                "text_chars": str(len(text_a)), "pages": "3", "action": "converted", "note": "",
            })
            w.writerow({
                "file": "Bank AAA - Earnings Presentation - FY2020Q2.pdf",
                "doc_id": "AAA_2020Q2_deck_boosted", "ticker": "AAA", "quarter": "2020Q2",
                "fiscal_year": "2020", "kind": "deck", "set": "dev", "sealed": "false",
                "sha256": pdf_hash_b, "bytes": "11",
                "text_path": "raw/restricted/boosted/decks_text/AAA/AAA_2020Q2_deck_boosted.txt",
                "text_chars": str(len(text_b)), "pages": "5", "action": "converted", "note": "",
            })
        self.reference = self.root / "fingerprint.csv"

    def tearDown(self):
        self._tmpdir.cleanup()

    def test_write_reference_and_full_match(self):
        rc = self.mod.main([
            "--data-root", str(self.data),
            "--write-reference", str(self.reference),
        ])
        self.assertEqual(rc, 0)
        text = self.reference.read_text(encoding="utf-8")
        self.assertTrue(text.startswith("#"))
        self.assertNotIn(self.secret, text)
        self.assertIn("sha256_text", text)
        rc = self.mod.main([
            "--data-root", str(self.data),
            "--reference", str(self.reference),
        ])
        self.assertEqual(rc, 0)

    def test_mismatch_and_missing_summary_has_no_text(self):
        self.assertEqual(self.mod.main([
            "--data-root", str(self.data),
            "--write-reference", str(self.reference),
        ]), 0)
        # Change one manifest row and drop the other file's text hash by editing pages.
        with self.manifest.open(encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        rows[0]["pages"] = "99"
        with self.manifest.open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=rows[0].keys())
            w.writeheader()
            w.writerow(rows[0])  # second row omitted -> missing from manifest
        import io
        from contextlib import redirect_stdout
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = self.mod.main([
                "--data-root", str(self.data),
                "--reference", str(self.reference),
            ])
        out = buf.getvalue()
        self.assertEqual(rc, 1)
        self.assertIn("mismatch: 1", out)
        self.assertIn("missing from manifest: 1", out)
        self.assertIn("pages expected=3 got=99", out)
        self.assertIn("Bank AAA - Earnings Presentation - FY2020Q2.pdf", out)
        self.assertNotIn(self.secret, out)
        self.assertIn("result: FAIL", out)

    def test_skip_text_hash(self):
        self.assertEqual(self.mod.main([
            "--data-root", str(self.data),
            "--write-reference", str(self.reference),
        ]), 0)
        # Change only the text file; metadata still matches.
        (self.text_dir / "AAA_2020Q1_deck_boosted.txt").write_text("changed\n", encoding="utf-8")
        rc_strict = self.mod.main([
            "--data-root", str(self.data),
            "--reference", str(self.reference),
        ])
        self.assertEqual(rc_strict, 1)
        rc_skip = self.mod.main([
            "--data-root", str(self.data),
            "--reference", str(self.reference),
            "--skip-text-hash",
        ])
        self.assertEqual(rc_skip, 0)


if __name__ == "__main__":
    unittest.main()
