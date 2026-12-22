"""
Unit tests for the comparison maths, validation rules, brief number check and
scorer. All values below are SYNTHETIC test inputs, not bank data.

    python -m unittest discover -s wctq_pipeline/tests -t .
"""
import os
import tempfile
import unittest
from pathlib import Path
from datetime import datetime

os.environ.setdefault("WCTQ_DATA_ROOT", tempfile.gettempdir())

from wctq_pipeline.evaluation import score  # noqa: E402
from wctq_pipeline.pipeline import brief, compare, validate  # noqa: E402
from wctq_pipeline.pipeline.periods import prev_quarter, quarter_end, year_ago  # noqa: E402
from wctq_pipeline.schemas.change_record import (Basis, ChangeRecord, Citation, Direction,  # noqa: E402
                                                 read_changes, write_changes)

CITE = [Citation(doc_id="TEST_DOC", location="p1")]


def rec(cid, kpi, topic, basis, direction, category=4, current=None, unit="", source="human:test"):
    return ChangeRecord(change_id=cid, ticker="TST", quarter="2024Q3", source=source, category=category,
                        metric_or_topic=topic, kpi=kpi, basis=basis, direction=direction,
                        current_value=current, value_unit=unit, citations=CITE)


class TestPeriods(unittest.TestCase):
    def test_quarters(self):
        self.assertEqual(quarter_end("2024Q3"), "2024-09-30")
        self.assertEqual(prev_quarter("2024Q1"), "2023Q4")
        self.assertEqual(year_ago("2024Q3"), "2023Q3")


class TestCompare(unittest.TestCase):
    def test_change_size(self):
        size, unit = compare.change_size(110.0, 100.0, "usd")
        self.assertAlmostEqual(size, 10.0)
        self.assertEqual(unit, "pct")
        size, unit = compare.change_size(2.60, 2.50, "pct")       # ratio in percent -> bp
        self.assertAlmostEqual(size, 10.0)
        self.assertEqual(unit, "bp")
        self.assertEqual(compare.change_size(5.0, 0.0, "usd"), (None, ""))

    def test_materiality(self):
        self.assertTrue(compare.is_material(2.0, "nii_qoq_pct", 0, 0)[0])
        self.assertFalse(compare.is_material(1.9, "nii_qoq_pct", 0, 0)[0])
        self.assertFalse(compare.is_material(50.0, "", 0, 0)[0])            # no rule, never material
        self.assertTrue(compare.is_material(None, "any_change", 1.1, 1.0)[0])

    def test_eps_surprise_rule(self):
        # 3% or $0.05, whichever is larger. Consensus 1.00: bar is 0.05.
        self.assertEqual(compare.surprise(1.06, 1.00, "EPS")[3], Direction.BEAT)
        self.assertEqual(compare.surprise(1.04, 1.00, "EPS")[3], Direction.IN_LINE)
        # Consensus 4.00: 3% = 0.12 is larger than 0.05.
        self.assertEqual(compare.surprise(4.10, 4.00, "EPS")[3], Direction.IN_LINE)
        self.assertEqual(compare.surprise(3.85, 4.00, "EPS")[3], Direction.MISS)

    def test_parse_guided_number(self):
        self.assertEqual(compare.parse_guided_number("~$92.5"), 92.5)
        self.assertEqual(compare.parse_guided_number("approximately 1,000"), 1000.0)
        self.assertIsNone(compare.parse_guided_number("low single digits"))
        self.assertIsNone(compare.parse_guided_number(""))

    def test_guidance_pairing(self):
        def g(kpi, period, point="", low="", high="", cid="c1"):
            return {"kpi": kpi, "period_covered": period, "point_text": point, "low_text": low,
                    "high_text": high, "unit": "usd", "scale": "billions", "chunk_id": cid,
                    "label_as_written": kpi, "statement": ""}
        prior = [g("nii", "FY2024", point="10"), g("noninterest_expense", "FY2024", low="5", high="7"),
                 g("provision", "FY2024", point="")]
        current = [g("nii", "FY 2024", point="11"), g("noninterest_expense", "FY2024", low="5.5", high="6.5"),
                   g("provision", "FY2024"), g("cet1_ratio", "FY2024", point="13")]
        res = compare.compare_guidance(prior, current)
        got = {}
        for r in res:
            got[r["current"]["kpi"]] = r["direction"]
        self.assertEqual(got["nii"], Direction.RAISED)
        self.assertEqual(got["noninterest_expense"], Direction.NARROWED)
        self.assertEqual(got["provision"], Direction.SHIFT)          # no numbers: qualitative
        self.assertEqual(got["cet1_ratio"], Direction.INITIATED)

    def test_notable_items_judged_ex_items(self):
        # JPM 2024Q2: $7.9bn Visa gain, $1.0bn donation, $546mm securities losses.
        from wctq_pipeline.schemas.extraction import ExtractionResult

        def m(label, text, value, scale, note, period="2024-06-30", seg="Corporate", kpi="notable_item"):
            return {"kpi": kpi, "label_as_written": label, "segment": seg, "value_text": text, "value": value,
                    "unit": "usd", "scale": scale, "period_end": period, "period_type": "quarter",
                    "basis_note": note, "quote": label, "chunk_id": "R#1"}
        q2 = ExtractionResult.model_validate({"metrics": [
            m("net gain related to Visa shares", "7.9", 7.9, "billions", "significant item"),
            m("Net gain related to Visa shares", "7,857", 7857, "millions", "pretax significant item"),
            m("donation of Visa shares to the Foundation", "1.0", 1.0, "billions", "significant item"),
            m("net investment securities losses", "(546)", -546, "millions", "significant item"),
            m("Firmwide legal expense", "259", 259, "millions", "included in other expense",
              period="2024-09-30", seg=""),
        ]})

        def v(val, unit="usd"):
            return {"value": val, "unit": unit, "source": "source_only", "note": "",
                    "citation": Citation(doc_id="R", location="p1")}
        values = {
            ("net_income", ""): {"2024Q2": v(18.149e9), "2024Q3": v(12.898e9)},
            ("noninterest_income", ""): {"2024Q2": v(27.454e9), "2024Q3": v(19.249e9)},
            ("segment_revenue", "Corporate"): {"2024Q2": v(10.122e9), "2024Q3": v(3.065e9)},
            ("segment_revenue", "CIB"): {"2024Q2": v(17.917e9), "2024Q3": v(17.015e9)},
        }
        notable = compare.collect_notable_items([q2], values)
        self.assertEqual(len(notable["2024Q2"]), 3)                  # Visa gain once, not twice
        self.assertNotIn("2024Q3", notable)                         # routine legal expense is not one-off
        recs = compare.numeric_candidates("JPM", "2024Q3", values, {}, "system", compare._Ids("JPM", "2024Q3", "system"),
                                          notable)
        by = {(r.kpi, r.metric_or_topic.split(" - ")[-1], r.basis): r for r in recs}
        nonint = by[("noninterest_income", "Noninterest income", Basis.QOQ)]
        self.assertIn("Visa", nonint.comparability_flag)
        self.assertFalse(nonint.material)                           # about -4.9% ex items, under the 5% rule
        self.assertEqual(nonint.prior_value, 27.454e9)              # reported figures are kept
        self.assertIn("Visa", by[("segment_revenue", "Corporate", Basis.QOQ)].comparability_flag)
        self.assertEqual(by[("segment_revenue", "CIB", Basis.QOQ)].comparability_flag, "")

    def test_stale_consensus_flagged(self):
        # Q3 2026: WRDS stops on 20 Aug 2026; JPM reports 13 Oct. The pilot (19 Sep -> 11 Oct) is fresh.
        from wctq_pipeline.schemas.change_record import Confidence
        values = {("eps_diluted", ""): {"2026Q3": {"value": 5.0, "unit": "usd_per_share", "source": "source_only",
                                                   "note": "", "citation": Citation(doc_id="R", location="p1")}}}

        def run(statpers, cutoff):
            card = {"information_cutoff": cutoff,
                    "consensus": {"EPS": {"mean": 4.8, "num_estimates": 18, "statpers": statpers, "ibes_ticker": "CHL", "source": "synthetic_ibes"}}}
            return compare.consensus_candidates("JPM", "2026Q3", values, card, "system",
                                                compare._Ids("JPM", "2026Q3", "system"))[0]
        stale = run("2026-08-20", "2026-10-13T11:00:00.000Z")
        self.assertTrue(stale.comparability_flag.startswith("stale consensus (as of 2026-08-20, 54 days"))
        self.assertEqual(stale.confidence, Confidence.LOW)
        fresh = run("2024-09-19", "2024-10-11T14:46:16.000Z")
        self.assertNotIn("stale", fresh.comparability_flag)

    def test_guidance_deck_and_call_merged(self):
        # JPM 2024Q3: the same FY2024 NII update is in the deck and on the call.
        def g(kpi, period, point="", cid="c1"):
            return {"kpi": kpi, "period_covered": period, "point_text": point, "low_text": "",
                    "high_text": "", "unit": "usd", "scale": "billions", "chunk_id": cid,
                    "label_as_written": kpi, "statement": ""}
        prior = [g("nii", "FY2024", "91", "deck_q2"), g("nii", "FY2024", "91", "call_q2")]
        current = [g("nii", "FY2024", "92.5", "deck_q3"), g("nii", "FY 2024", "92.5", "call_q3"),
                   g("nii_ex_markets", "FY2024", "91.5", "deck_q3"), g("provision", "FY2024", "", "deck_q3"),
                   g("provision", "FY2024", "", "call_q3")]
        res = compare.compare_guidance(prior, current)
        kpis = [r["current"]["kpi"] for r in res]
        self.assertEqual(kpis.count("nii"), 1)
        self.assertEqual(kpis.count("provision"), 2)               # qualitative: never merged
        nii = [r for r in res if r["current"]["kpi"] == "nii"][0]
        self.assertEqual(nii["current"]["chunk_id"], "deck_q3")
        self.assertEqual(nii["also"][0]["current"]["chunk_id"], "call_q3")


class TestSegmentRule(unittest.TestCase):
    """Labeling guide 4.2, segment rule as agreed 31 October."""

    @staticmethod
    def v(val, unit="usd"):
        return {"value": val, "unit": unit, "source": "source_only", "note": "",
                "citation": Citation(doc_id="R", location="p1")}

    def candidates(self, values):
        recs = compare.numeric_candidates("TST", "2024Q3", values, {}, "system", compare._Ids("TST", "2024Q3", "system"))
        return {(r.metric_or_topic, r.basis): r for r in recs}

    def test_large_segment_moving_10pct(self):
        v = self.v
        values = {("total_net_revenue", ""): {"2024Q3": v(100.0)},
                  ("segment_revenue", "Big"): {"2024Q3": v(40.0), "2024Q2": v(39.0), "2023Q3": v(39.5)},
                  ("segment_net_income", "Big"): {"2024Q3": v(12.0), "2024Q2": v(11.5), "2023Q3": v(10.0)},
                  ("segment_revenue", "Small"): {"2024Q3": v(8.0), "2024Q2": v(7.0), "2023Q3": v(7.0)}}
        by = self.candidates(values)
        self.assertTrue(by[("segment_net_income - Big", Basis.YOY)].material)     # 40% of revenue, +20%
        self.assertFalse(by[("segment_net_income - Big", Basis.QOQ)].material)    # +4.3%
        self.assertFalse(by[("Segment revenue - Small", Basis.QOQ)].material)     # +14%, but 8% of revenue
        self.assertEqual(by[("segment_net_income - Big", Basis.YOY)].category, 3)

    def test_yoy_growth_flip_and_change(self):
        v = self.v
        values = {("total_net_revenue", ""): {"2024Q3": v(100.0)},
                  # under 10% of revenue: only the growth tests apply
                  ("segment_revenue", "Small"): {"2024Q3": v(8.0), "2024Q2": v(8.0), "2023Q3": v(8.2),
                                                 "2023Q2": v(7.8)},     # -2.4% YoY after +2.6%: flip
                  ("segment_net_income", "Small"): {"2024Q3": v(2.2), "2024Q2": v(2.1), "2023Q3": v(2.0),
                                                    "2023Q2": v(2.0)},  # +10% YoY after +5%: 5 pp, no flip
                  ("segment_net_income", "Fast"): {"2024Q3": v(1.3), "2024Q2": v(1.0), "2023Q3": v(1.0),
                                                   "2023Q2": v(1.0)}}   # +30% YoY after 0%: 30 pp
        by = self.candidates(values)
        flip = by[("Segment revenue - Small", Basis.YOY)]
        self.assertTrue(flip.material)
        self.assertIn("sign flip", flip.notes)
        self.assertFalse(by[("segment_net_income - Small", Basis.YOY)].material)
        self.assertTrue(by[("segment_net_income - Fast", Basis.YOY)].material)

    def test_lines_inside_a_segment_never_material(self):
        v = self.v
        values = {("nii", "Big"): {"2024Q3": v(50.0), "2024Q2": v(40.0)},                 # +25%
                  ("ib_fees", "Big"): {"2024Q3": v(13.0), "2024Q2": v(10.0), "2023Q3": v(10.0)},
                  ("segment_revenue", "Big - Lending"): {"2024Q3": v(13.0), "2024Q2": v(10.0)}}
        by = self.candidates(values)
        for key in [("Net interest income - Big", Basis.QOQ), ("Investment banking fees - Big", Basis.YOY),
                    ("Segment revenue - Big - Lending", Basis.QOQ)]:
            self.assertFalse(by[key].material, key)
        self.assertIn("inside a segment", by[("Net interest income - Big", Basis.QOQ)].notes)

    def test_segment_kpi_at_firm_wide_threshold(self):
        v = self.v
        values = {("card_nco_rate", "Card"): {"2024Q3": v(3.24, "pct"), "2024Q2": v(3.50, "pct")},    # -26 bp
                  ("avg_loans", "Wealth"): {"2024Q3": v(101.0), "2024Q2": v(100.0)},                  # +1%
                  ("nii_ex_markets", ""): {"2024Q3": v(102.2), "2024Q2": v(100.0)}}                  # NII rule
        by = self.candidates(values)
        self.assertTrue(by[("card_nco_rate - Card", Basis.QOQ)].material)        # NCO-ratio rule, 10 bp
        self.assertFalse(by[("Average loans - Wealth", Basis.QOQ)].material)     # under the 2% rule
        self.assertTrue(by[("nii_ex_markets", Basis.QOQ)].material)              # 2.2% >= 2%

    def test_segment_names_and_duplicate_series(self):
        canon = compare.segment_names(["AWM", "Asset & Wealth Management", "CCB - Home Lending", "Card Services"])
        self.assertEqual(canon["AWM"], "Asset & Wealth Management")
        self.assertEqual(canon["CCB - Home Lending"], "CCB - Home Lending")
        v = self.v
        values = {("card_nco_rate", "Card Services"): {"2024Q3": v(3.24, "pct"), "2024Q2": v(3.5, "pct")},
                  ("card_nco_rate", "Consumer Banking"): {"2024Q3": v(3.24, "pct"), "2024Q2": v(3.5, "pct")},
                  ("avg_loans", "Consumer Banking"): {"2024Q3": v(5.0), "2024Q2": v(4.0)}}
        out = compare.drop_duplicate_segment_series(values)
        self.assertIn(("card_nco_rate", "Card Services"), out)
        self.assertNotIn(("card_nco_rate", "Consumer Banking"), out)
        self.assertIn(("avg_loans", "Consumer Banking"), out)


class TestReleaseBasis(unittest.TestCase):
    """Concept map v1.1: buybacks as each quarter's release states them."""

    def test_both_sides_from_the_releases(self):
        from wctq_pipeline.schemas.extraction import ExtractionResult

        def item(value, scale, label, chunk, period="2024-09-30"):
            return {"kpi": "buybacks", "segment": "", "status": "source_only", "period_type": "quarter",
                    "period_end": period, "value": value, "scale": scale, "unit": "usd",
                    "label_as_written": label, "chunk_id": chunk}
        validated = [item(6361, "millions", "Aggregate repurchases", "SUPP_Q3#1"),
                     item(6.0, "billions", "net repurchases", "REL_Q3#1")]
        prior = ExtractionResult.model_validate({"metrics": [
            {"kpi": "buybacks", "label_as_written": "net repurchases", "segment": "", "value_text": "4.9",
             "value": 4.9, "unit": "usd", "scale": "billions", "period_end": "2024-06-30",
             "period_type": "quarter", "basis_note": "", "quote": "", "chunk_id": "REL_Q2#3"}]})
        releases = {"2024Q3": "REL_Q3", "2024Q2": "REL_Q2"}
        c, p = compare._release_basis("buybacks", "2024Q3", validated, prior, releases)
        self.assertEqual((c["value"], p.value), (6.0, 4.9))
        # Without the prior release's figure the general path applies.
        self.assertIsNone(compare._release_basis("buybacks", "2024Q3", validated, prior, {"2024Q3": "REL_Q3"}))


class TestTranscriptSources(unittest.TestCase):
    def test_earlier_source_wins(self):
        # A new source must not replace a quarter the old one covers (chunk_ids and labels cite it).
        from wctq_pipeline.pipeline import docs
        paths = [Path("t/boosted/JPM/JPM_2024Q3_2024-10-11.txt"), Path("t/hf_kurry/JPM/JPM_2024Q3_2024-10-11.txt"),
                 Path("t/other/JPM/JPM_2024Q3_x.txt")]
        ranked = sorted(paths, key=docs._source_rank)
        self.assertEqual([docs._source_of(p) for p in ranked], ["hf_kurry", "boosted", "other"])


class TestDiagnose(unittest.TestCase):
    def test_four_outcomes_and_numeric_split(self):
        from wctq_pipeline.evaluation.diagnose import diagnose
        from wctq_pipeline.schemas.change_record import Confidence
        cite = [Citation(doc_id="R", location="p1")]

        def rec(cid, source, cat, topic, kpi, basis, direction, material=True, cur=None, unit="", conf=Confidence.MEDIUM):
            return ChangeRecord(change_id=cid, ticker="JPM", quarter="2024Q1", source=source, category=cat,
                                metric_or_topic=topic, kpi=kpi, basis=basis, direction=direction, current_value=cur,
                                value_unit=unit, citations=cite, material=material, confidence=conf)
        gold = [rec("g1", "human:x", 1, "Diluted EPS vs consensus", "eps_diluted", Basis.CONSENSUS, Direction.BEAT, cur=4.44, unit="usd_per_share"),
                rec("g2", "human:x", 4, "Provision for credit losses", "provision", Basis.QOQ, Direction.DOWN, cur=1884, unit="usd_mn"),
                rec("g3", "human:x", 4, "Net interest income", "nii", Basis.QOQ, Direction.DOWN),
                rec("g4", "human:x", 7, "Deposit margin compression", "", Basis.NONE, Direction.EMERGED)]
        system = [rec("s_eps", "system", 1, "Diluted EPS vs consensus", "eps_diluted", Basis.CONSENSUS, Direction.BEAT,
                      cur=4.44, unit="usd_per_share", conf=Confidence.HIGH),
                  rec("s_prov", "system", 4, "Provision for credit losses", "provision", Basis.QOQ, Direction.DOWN,
                      cur=1.0e9, unit="usd"),
                  rec("s_nii", "system", 4, "Net interest income", "nii", Basis.QOQ, Direction.DOWN, material=False)]
        system += [rec("s_c" + str(i).zfill(2), "system", 7, "Call topic " + str(i), "", Basis.NONE, Direction.EMERGED)
                   for i in range(12)]                     # fill the brief so provision ranks out (guidance is capped)
        rows, summary = diagnose(gold, system)
        status = {r["gold_id"]: r["status"] for r in rows}
        self.assertEqual(status, {"g1": "in_brief", "g2": "ranked_out", "g3": "not_material", "g4": "not_found"})
        self.assertEqual(summary["credit"]["ranked_out"], 1)
        self.assertEqual(summary["call commentary (6-9)"]["not_found"], 1)
        self.assertEqual(summary["numeric"]["xbrl_verified"], {"checked": 1, "correct": 1, "accuracy": 1.0})
        self.assertEqual(summary["numeric"]["source_only"]["correct"], 0)   # 1.0bn vs 1,884mn: wrong


class TestValidate(unittest.TestCase):
    def test_precision_tolerance(self):
        self.assertEqual(validate.printed_decimals("12.9"), 1)
        self.assertEqual(validate.printed_decimals("(1,234)"), 0)
        tol = validate.tolerance("12.9", "billions")
        self.assertAlmostEqual(tol, 0.05e9)
        self.assertTrue(validate.numbers_match(12.9e9, 12.94e9, tol))
        self.assertFalse(validate.numbers_match(12.9e9, 12.96e9, tol))

    def test_normalize_quotes(self):
        self.assertEqual(validate.normalize("Net\xa0interest  income – up"), "Net interest income - up")


class TestBriefNumberCheck(unittest.TestCase):
    def test_rejects_foreign_number(self):
        r = rec("x1", "nii", "Net interest income", Basis.QOQ, Direction.UP, current=110e9, unit="usd")
        r.prior_value = 100e9
        r.size = "+10.0%"
        good = brief.sentence(r)
        self.assertTrue(brief.check_numbers(good, r))
        self.assertFalse(brief.check_numbers(good + " Guidance is 97.", r))


class TestRepeats(unittest.TestCase):
    """Repeats of the frozen run must not replay run 1's cached answers."""

    def test_repeat_changes_cache_key_only_for_repeats(self):
        from wctq_pipeline.pipeline import llm
        args = ("claude-sonnet-5-5", "extract_v1.md", "system prompt", "Out", "document text")
        try:
            llm.set_repeat(1)
            k1 = llm.cache_key(*args)
            llm.set_repeat(2)
            k2 = llm.cache_key(*args)
            llm.set_repeat(3)
            k3 = llm.cache_key(*args)
            llm.set_repeat(1)
            self.assertEqual(llm.cache_key(*args), k1)      # run 1's key is unchanged
            self.assertEqual(len({k1, k2, k3}), 3)          # each repeat has its own cache
            with self.assertRaises(ValueError):
                llm.set_repeat(0)
        finally:
            llm.set_repeat(1)


class TestBriefGuidance(unittest.TestCase):
    """Repeated guidance must not fill the brief (16 Nov)."""

    def g(self, cid, kpi, direction, topic, current=None, prior=None):
        r = rec(cid, kpi, topic, Basis.GUIDANCE, direction, category=2, current=current, source="system")
        r.prior_value = prior
        r.material = True
        return r

    def test_one_slot_per_kpi_and_cap(self):
        records = [self.g("g1", "buybacks", Direction.INITIATED, "share repurchase program (early 2025)"),
                   self.g("g2", "buybacks", Direction.INITIATED, "resume share buybacks (near term)"),
                   self.g("g3", "buybacks", Direction.INITIATED, "modest buybacks (near term)"),
                   self.g("g4", "nii", Direction.RAISED, "FY NII", 92.5, 91.0),
                   self.g("g5", "nii", Direction.INITIATED, "4Q NII"),
                   self.g("g6", "noninterest_expense", Direction.LOWERED, "FY expense", 91.5, 92.0),
                   self.g("g7", "noninterest_income", Direction.SHIFT, "FY fees"),
                   self.g("g8", "cet1_ratio", Direction.INITIATED, "capital accretion"),
                   self.g("g9", "other", Direction.INITIATED, "operating leverage")]
        segment = rec("s1", "segment_net_income", "Net income - Big", Basis.YOY, Direction.UP, category=3,
                      source="system")
        segment.material = True
        segment.notes = "score=1.5"
        top, appendix, _ = brief.rank(records + [segment])
        guidance = [r for r in top if r.basis == Basis.GUIDANCE]
        self.assertEqual(len(guidance), brief.MAX_GUIDANCE_IN_BRIEF)
        kpis = [r.kpi for r in guidance if r.kpi != "other"]
        self.assertEqual(len(kpis), len(set(kpis)))                          # one slot per KPI
        self.assertIn("g4", [r.change_id for r in top])                       # changed figure first
        self.assertIn("s1", [r.change_id for r in top])                       # other changes get in
        self.assertEqual(len(top) + len(appendix), len(records) + 1)          # nothing dropped
        self.assertIn("g6", [r.change_id for r in top])                       # core KPI (expense) kept
        self.assertNotIn("g9", [r.change_id for r in top])                    # 'other' guidance gives way


    def test_csv_round_trip(self):
        r = rec("a1", "nii", "Net interest income", Basis.QOQ, Direction.UP, current=1.5, unit="usd_bn")
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "x.csv"
            write_changes(p, [r])
            back = read_changes(p)
        self.assertEqual(back[0].model_dump(), r.model_dump())

    def test_citation_required(self):
        with self.assertRaises(Exception):
            ChangeRecord(change_id="n", ticker="TST", quarter="2024Q3", source="system", category=4,
                         metric_or_topic="x", basis=Basis.QOQ, direction=Direction.UP, citations=[])

    def test_recall_and_numbers(self):
        gold = [rec("g1", "nii", "Net interest income", Basis.QOQ, Direction.UP, current=12.9, unit="usd_bn"),
                rec("g2", "", "Office CRE commentary", Basis.NONE, Direction.EMERGED, category=7),
                rec("g3", "provision", "Provision for credit losses", Basis.YOY, Direction.UP)]
        pred = [rec("p1", "nii", "Net interest income", Basis.QOQ, Direction.UP, current=12.93e9, unit="usd",
                    source="system"),
                rec("p2", "", "Office CRE exposure commentary", Basis.NONE, Direction.EMERGED, category=7,
                    source="system"),
                rec("p3", "nii", "Net interest income", Basis.YOY, Direction.UP, source="system")]
        summary, rows = score.score_one(gold, pred)
        self.assertEqual(summary["n_matched"], 2)
        self.assertAlmostEqual(summary["recall"], 2 / 3)
        self.assertEqual(summary["numeric_checked"], 1)
        self.assertEqual(summary["numeric_correct"], 1)
        self.assertEqual(summary["matches_needing_review"], 1)     # topic-word match

    def test_spelled_out_units(self):
        g = rec("g1", "nii", "FY2024 NII guidance", Basis.GUIDANCE, Direction.RAISED, category=2,
                current=92.5, unit="usd_bn")
        p = rec("p1", "nii", "FY2024 NII guidance", Basis.GUIDANCE, Direction.RAISED, category=2,
                current=92.5, unit="usd billions", source="system")
        self.assertTrue(score.numbers_agree(g, p))

    def test_priority_and_driver(self):
        g1 = rec("g1", "nii", "Net interest income", Basis.QOQ, Direction.UP)
        g1.priority = "high"
        g1.driver = "external"
        g2 = rec("g2", "provision", "Provision for credit losses", Basis.YOY, Direction.UP)
        g2.priority = "high"
        g3 = rec("g3", "cet1_ratio", "CET1", Basis.QOQ, Direction.DOWN, category=10)
        g3.priority = "normal"
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "x.csv"
            write_changes(p, [g1])
            back = read_changes(p)
        self.assertEqual((back[0].priority, back[0].driver), ("high", "external"))
        pred = [rec("p1", "nii", "Net interest income", Basis.QOQ, Direction.UP, source="system")]
        summary, _ = score.score_one([g1, g2, g3], pred)
        self.assertEqual(summary["n_gold_high"], 2)
        self.assertAlmostEqual(summary["recall_high_priority"], 1 / 2)
        with self.assertRaises(Exception):
            ChangeRecord(change_id="n", ticker="TST", quarter="2024Q3", source="human:test", category=4,
                         metric_or_topic="x", basis=Basis.QOQ, direction=Direction.UP, citations=CITE,
                         priority="top")

    def test_segment_must_agree(self):
        g = rec("g1", "segment_net_income", "Net income - CIB", Basis.YOY, Direction.UP, category=3)
        other = rec("p1", "segment_net_income", "segment_net_income - Corporate", Basis.YOY, Direction.UP,
                    category=3, source="system")
        same = rec("p2", "segment_net_income", "segment_net_income - Commercial & Investment Bank", Basis.YOY,
                   Direction.UP, category=3, source="system")
        self.assertIsNone(score.match_score(g, other))
        self.assertIsNotNone(score.match_score(g, same))
        # a bracketed qualifier is not a segment name
        a = rec("a", "card_nco_rate", "Net charge-off rate - Card Services", Basis.YOY, Direction.UP, category=3)
        b = rec("b", "card_nco_rate", "Net charge-off rate - Card Services (YoY)", Basis.YOY, Direction.UP, category=3)
        self.assertIsNotNone(score.match_score(a, b))
        # a qualifier after the segment name, and a basis in brackets outside segment rows (USB, 12 Nov)
        c = rec("c", "segment_net_income", "Net income - Payment Services", Basis.YOY, Direction.UP, category=3)
        d = rec("d", "segment_net_income", "Net income - Payment Services, YoY growth", Basis.YOY, Direction.UP,
                category=3)
        self.assertIsNotNone(score.match_score(c, d))
        e = rec("e", "nii", "FY2024 NII guidance (taxable-equivalent)", Basis.GUIDANCE, Direction.NARROWED, category=2)
        f = rec("f", "nii", "FY2024 NII guidance (FTE)", Basis.GUIDANCE, Direction.NARROWED, category=2)
        self.assertIsNotNone(score.match_score(e, f))

    def test_reviewed_matches(self):
        gold = [rec("g1", "", "Repo spike and reserve levels", Basis.NONE, Direction.EMERGED, category=8),
                rec("g2", "", "Private-label card portfolios", Basis.NONE, Direction.EMERGED, category=8),
                rec("g3", "segment_revenue", "Wealth revenue - Big", Basis.YOY, Direction.DOWN, category=3)]
        for g in gold:
            g.priority = "high"
        pred = [rec("p1", "", "Year-end liquidity", Basis.NONE, Direction.EMERGED, category=8, source="system"),
                rec("p2", "", "Card question", Basis.NONE, Direction.EMERGED, category=8, source="system"),
                rec("p3", "segment_revenue", "Segment revenue - Big", Basis.YOY, Direction.DOWN, category=3,
                    source="system")]
        reviewed = [  # p1 found by topic even though its id changed in a rerun
            {"gold_id": "g1", "output_change_id": "old_id", "output_topic": "Year-end liquidity", "final": ""},
            {"gold_id": "g2", "output_change_id": "p2", "output_topic": "", "final": "clear"},
            {"gold_id": "g3", "output_change_id": "", "output_topic": "Segment revenue - Big", "final": "rejected"}]
        summary, _ = score.score_one(gold, pred, reviewed)
        self.assertEqual(summary["n_matched"], 1)                     # automatic: only g3-p3
        self.assertAlmostEqual(summary["recall_reviewed"], 1 / 3)     # g2 clear; g3 rejected; g1 pending
        self.assertAlmostEqual(summary["recall_reviewed_upper"], 2 / 3)
        self.assertIn("g1=pending", summary["reviewed_applied"])
        # On another run the same id is a different change: a named topic that is absent is not found.
        other = [rec("old_id", "", "Something else", Basis.NONE, Direction.EMERGED, category=8, source="system")]
        summary, _ = score.score_one(gold[:1], other, reviewed[:1])
        self.assertEqual(summary["recall_reviewed_upper"], 0.0)
        self.assertIn("not found", summary["reviewed_applied"])

    def test_agreement(self):
        a = [rec("a1", "nii", "NII", Basis.QOQ, Direction.UP, category=4),
             rec("a2", "cet1_ratio", "CET1", Basis.QOQ, Direction.DOWN, category=10)]
        b = [rec("b1", "nii", "NII", Basis.QOQ, Direction.UP, category=4),
             rec("b2", "cet1_ratio", "CET1", Basis.QOQ, Direction.DOWN, category=10)]
        res = score.agreement(a, b)
        self.assertAlmostEqual(res["f1"], 1.0)
        self.assertAlmostEqual(res["kappa_category"], 1.0)



class TestNarrativeCitationRecovery(unittest.TestCase):
    """Synthetic only: empty model chunk_ids are filled from extracted items."""

    def test_recovers_from_topic_match(self):
        from types import SimpleNamespace
        from wctq_pipeline.schemas.extraction import AnalystQuestion, NarrativeChange, Statement

        current = SimpleNamespace(
            statements=[Statement(topic="consumer deposit balances", stance="near trough",
                                  part="qa", quote="deposits are near a trough",
                                  chunk_id="DOC_CUR#0001")],
            questions=[AnalystQuestion(topic="private label credit card", analyst="A", firm="F",
                                       quote="what about private label cards?",
                                       chunk_id="DOC_CUR#0002")],
        )
        prior = SimpleNamespace(
            statements=[Statement(topic="consumer deposit balances", stance="still outflows",
                                  part="qa", quote="we still see deposit outflows",
                                  chunk_id="DOC_PRI#0001")],
            questions=[],
        )
        chunks = {
            "DOC_CUR#0001": SimpleNamespace(text="deposits are near a trough this quarter", chunk_id="DOC_CUR#0001"),
            "DOC_CUR#0002": SimpleNamespace(text="what about private label cards?", chunk_id="DOC_CUR#0002"),
            "DOC_PRI#0001": SimpleNamespace(text="we still see deposit outflows", chunk_id="DOC_PRI#0001"),
        }
        # Shift with empty quotes/ids (the retrieval failure mode).
        ch = NarrativeChange(category=6, topic="Consumer deposit balances", direction="shift",
                             explanation="Stance moved from outflows to trough.",
                             current_quote="", current_chunk_id="",
                             prior_quote="", prior_chunk_id="", confidence="high")
        got = compare.recover_narrative_citations(ch, prior, current, chunks)
        self.assertIsNotNone(got)
        cur_q, cur_cid, pri_q, pri_cid, cites = got
        self.assertEqual(cur_cid, "DOC_CUR#0001")
        self.assertEqual(pri_cid, "DOC_PRI#0001")
        self.assertEqual(len(cites), 2)

        # New analyst question: current only.
        ch8 = NarrativeChange(category=8, topic="Private label credit card", direction="emerged",
                              explanation="New analyst question on private label cards.",
                              current_quote="", current_chunk_id="",
                              prior_quote="", prior_chunk_id="", confidence="high")
        got8 = compare.recover_narrative_citations(ch8, prior, current, chunks)
        self.assertIsNotNone(got8)
        self.assertEqual(got8[1], "DOC_CUR#0002")
        self.assertEqual(got8[3], "")  # prior empty
        self.assertEqual(len(got8[4]), 1)


class TestBloombergConsensusLoader(unittest.TestCase):
    """Synthetic workbook only; never opens the restricted Bloomberg pull."""

    def setUp(self):
        from openpyxl import Workbook
        from wctq_pipeline.pipeline import bloomberg
        bloomberg.reset_bloomberg_cache()
        self._tmpdir = tempfile.TemporaryDirectory()
        path = Path(self._tmpdir.name) / bloomberg.BLOOMBERG_DEV_FILE
        wb = Workbook()
        ws = wb.active
        ws.title = "CONFIG"
        ws["A1"] = "synthetic"
        eps = wb.create_sheet("EPS")
        eps.append(["JPM US Equity", "JPM", "BK US Equity", "BK"])
        eps.append([datetime(2026, 9, 2), 4.10, datetime(2026, 9, 2), 1.20])
        eps.append([datetime(2026, 10, 8), 4.25, datetime(2026, 10, 7), "#N/A N/A"])
        eps.append([datetime(2026, 10, 12), 4.30, datetime(2026, 10, 10), 1.25])
        sales = wb.create_sheet("SALES")
        sales.append(["JPM US Equity", "JPM", "BK US Equity", "BK"])
        sales.append([datetime(2026, 10, 8), 42000.0, datetime(2026, 10, 7), 4500.0])
        num = wb.create_sheet("EPS_NUMEST")
        num.append(["JPM US Equity", "JPM", "BK US Equity", "BK"])
        num.append([datetime(2026, 10, 8), 23, datetime(2026, 10, 10), 16])
        for name in ("EPS_GAAP", "NET_INCOME", "PTP"):
            s = wb.create_sheet(name)
            s.append(["JPM US Equity", "JPM"])
            s.append([datetime(2026, 10, 1), "#N/A N/A"])
        wb.save(path)
        self.path = path



    def test_long_format_and_as_of(self):
        from wctq_pipeline.pipeline import bloomberg
        df = bloomberg.load_bloomberg_long(self.path)
        self.assertEqual(list(df.columns), ["ticker", "field", "date", "value"])
        jpm_eps = df[(df.ticker == "JPM") & (df.field == "EPS")]
        self.assertEqual(len(jpm_eps), 3)
        bk_eps = df[(df.ticker == "BK") & (df.field == "EPS")]
        self.assertEqual(len(bk_eps), 2)
        hit = bloomberg.as_of("JPM", "EPS", "2026-10-09", table=df)
        self.assertEqual(hit["date"], "2026-10-08")
        self.assertAlmostEqual(hit["value"], 4.25)
        hit_bny = bloomberg.as_of("BNY", "EPS", "2026-10-11", table=df)
        self.assertEqual(hit_bny["date"], "2026-10-10")
        self.assertAlmostEqual(hit_bny["value"], 1.25)
        with self.assertRaises(ValueError):
            bloomberg.load_bloomberg_long(self.path.with_name(
                "bbg_q3_2026_consensus_TEST_2026-11-02.xlsx"))

    def test_bloomberg_consensus_dict_shape(self):
        from wctq_pipeline.pipeline import bloomberg
        df = bloomberg.load_bloomberg_long(self.path)
        bloomberg._long = df
        cons = bloomberg.bloomberg_consensus("JPM", "2026Q3", "EPS", "2026-10-13")
        self.assertIsNotNone(cons)
        self.assertEqual(cons["measure"], "EPS")
        self.assertEqual(cons["statpers"], "2026-10-12")
        self.assertEqual(cons["num_estimates"], 23)
        self.assertTrue(str(cons["source"]).startswith("bloomberg:"))
        self.assertIsNone(bloomberg.bloomberg_consensus("JPM", "2026Q3", "EPS", "2026-09-01"))

    def _write_test_fixture(self, name="bbg_q3_2026_consensus_TEST_2026-11-02.xlsx"):
        """Synthetic TEST workbook with made-up numbers. Never the real file."""
        from openpyxl import Workbook
        path = Path(self._tmpdir.name) / name
        wb = Workbook()
        ws = wb.active
        ws.title = "CONFIG"
        ws["A1"] = "synthetic-test"
        eps = wb.create_sheet("EPS")
        # C is a test bank. A decoy JPM row with 99.99 would be used if the
        # loader wrongly read this file for a development bank.
        eps.append(["C US Equity", "C", "JPM US Equity", "JPM"])
        eps.append([datetime(2026, 10, 8), 1.11, datetime(2026, 10, 8), 99.99])
        sales = wb.create_sheet("SALES")
        sales.append(["C US Equity", "C", "JPM US Equity", "JPM"])
        sales.append([datetime(2026, 10, 8), 111.0, datetime(2026, 10, 8), 99999.0])
        num = wb.create_sheet("EPS_NUMEST")
        num.append(["C US Equity", "C", "JPM US Equity", "JPM"])
        num.append([datetime(2026, 10, 8), 7, datetime(2026, 10, 8), 1])
        for sheet_name in ("EPS_GAAP", "NET_INCOME", "PTP"):
            s = wb.create_sheet(sheet_name)
            s.append(["C US Equity", "C"])
            s.append([datetime(2026, 10, 1), "#N/A N/A"])
        wb.save(path)
        self.test_path = path
        return path

    def tearDown(self):
        from wctq_pipeline.pipeline import bloomberg
        bloomberg.set_frozen_heldout_run(False)
        bloomberg.reset_bloomberg_cache()
        self._tmpdir.cleanup()

    def test_dev_jpm_unchanged_when_frozen_flag_on(self):
        """With the flag on, JPM still comes from the DEV file, not the TEST file."""
        import io
        import os
        from contextlib import redirect_stdout
        from unittest.mock import patch
        from wctq_pipeline.pipeline import bloomberg
        test_path = self._write_test_fixture()
        with patch.dict(os.environ, {"WCTQ_BLOOMBERG_TEST_PATH": str(test_path)}):
            bloomberg.set_frozen_heldout_run(True)
            df = bloomberg.load_bloomberg_long(self.path)
            bloomberg._long = df
            buf = io.StringIO()
            with redirect_stdout(buf):
                cons = bloomberg.bloomberg_consensus("JPM", "2026Q3", "EPS", "2026-10-13")
            self.assertIsNotNone(cons)
            self.assertAlmostEqual(cons["mean"], 4.30)
            self.assertEqual(cons["num_estimates"], 23)
            self.assertEqual(cons["statpers"], "2026-10-12")
            self.assertEqual(cons["source"], "bloomberg:" + bloomberg.BLOOMBERG_DEV_FILE)
            self.assertNotIn("99.99", buf.getvalue())
            hit = bloomberg.as_of("JPM", "EPS", "2026-10-09", table=df)
            self.assertAlmostEqual(hit["value"], 4.25)

    def test_test_bank_ignored_without_flag(self):
        """Without the flag, a test bank does not read the TEST workbook."""
        import os
        from unittest.mock import patch
        from wctq_pipeline.pipeline import bloomberg
        test_path = self._write_test_fixture()
        with patch.dict(os.environ, {"WCTQ_BLOOMBERG_TEST_PATH": str(test_path)}):
            bloomberg.set_frozen_heldout_run(False)
            self.assertIsNone(bloomberg.bloomberg_consensus("C", "2026Q3", "EPS", "2026-10-13"))
            with self.assertRaises(ValueError):
                bloomberg.load_bloomberg_long(test_path)

    def test_test_bank_uses_test_file_when_frozen(self):
        """With the flag, a test bank uses the synthetic TEST fixture; logs have no values."""
        import io
        import os
        from contextlib import redirect_stdout
        from unittest.mock import patch
        from wctq_pipeline.pipeline import bloomberg
        test_path = self._write_test_fixture()
        with patch.dict(os.environ, {"WCTQ_BLOOMBERG_TEST_PATH": str(test_path)}):
            bloomberg.set_frozen_heldout_run(True)
            buf = io.StringIO()
            with redirect_stdout(buf):
                cons = bloomberg.bloomberg_consensus("C", "2026Q3", "EPS", "2026-10-13")
            self.assertIsNotNone(cons)
            self.assertAlmostEqual(cons["mean"], 1.11)
            self.assertEqual(cons["num_estimates"], 7)
            self.assertTrue(cons["source"].startswith("bloomberg:"))
            self.assertIn("TEST", cons["source"])
            log = buf.getvalue()
            self.assertIn("source=" + test_path.name, log)
            self.assertIn("kind=test", log)
            self.assertIn("rows=", log)
            self.assertIn("tickers=", log)
            self.assertIn("C", log)
            for value in ("1.11", "99.99", "111", "99999"):
                self.assertNotIn(value, log)

    def test_test_path_comes_from_env(self):
        """WCTQ_BLOOMBERG_TEST_PATH points at a synthetic file, not a personal path."""
        import os
        from unittest.mock import patch
        from wctq_pipeline.pipeline import bloomberg
        test_path = self._write_test_fixture(name="synthetic_bbg_test.xlsx")
        with patch.dict(os.environ, {"WCTQ_BLOOMBERG_TEST_PATH": str(test_path)}):
            bloomberg.set_frozen_heldout_run(True)
            self.assertEqual(bloomberg.bloomberg_test_path().resolve(), test_path.resolve())
            cons = bloomberg.bloomberg_consensus("C", "2026Q3", "EPS", "2026-10-13")
            self.assertIsNotNone(cons)
            self.assertAlmostEqual(cons["mean"], 1.11)
            self.assertIn("synthetic_bbg_test.xlsx", cons["source"])




class TestStrictRecoveryAndConsensus(unittest.TestCase):
    """Synthetic sources only; no restricted bank data or API calls."""

    def test_recovery_never_replaces_invalid_model_fields(self):
        from types import SimpleNamespace as NS
        from wctq_pipeline.schemas.extraction import NarrativeChange
        ex = NS(statements=[NS(topic="deposit outlook", quote="deposits stabilize", chunk_id="D#1")], questions=[])
        prior = NS(statements=[], questions=[])
        chunks = {"D#1": NS(text="Management says deposits stabilize this quarter.")}
        def run(quote="", cid="", source=chunks):
            ch = NarrativeChange(category=6, topic="deposit outlook", direction="emerged",
                                 explanation="The outlook emerged.", current_quote=quote,
                                 current_chunk_id=cid, prior_quote="", prior_chunk_id="", confidence="high")
            return compare.recover_narrative_citations(ch, prior, ex, source)
        self.assertIsNotNone(run())
        self.assertIsNotNone(run("deposits stabilize", ""))
        self.assertIsNotNone(run("", "D#1"))
        self.assertIsNone(run("invented quote", "D#1"))
        self.assertIsNone(run("invented quote", ""))
        self.assertIsNone(run("", "UNKNOWN"))
        self.assertIsNone(run("deposits stabilize", "UNKNOWN"))
        self.assertIsNone(run(source={}))
        self.assertIsNone(run(source={"D#1": NS(text="unrelated text")}))
        original = ex.statements[0].quote
        ex.statements[0].quote = "invented extraction quote"
        self.assertIsNone(run())
        ex.statements[0].quote = original
        # A valid nonblank model quote/id remains exactly as supplied.
        got = run("Management says deposits stabilize", "D#1")
        self.assertEqual(got[:2], ("Management says deposits stabilize", "D#1"))

    def test_shift_needs_both_source_sides(self):
        from types import SimpleNamespace as NS
        from wctq_pipeline.schemas.extraction import NarrativeChange
        ex = NS(statements=[NS(topic="deposit outlook", quote="deposits stabilize", chunk_id="D#1")], questions=[])
        ch = NarrativeChange(category=6, topic="deposit outlook", direction="shift",
                             explanation="The outlook shifted.", current_quote="", current_chunk_id="",
                             prior_quote="", prior_chunk_id="", confidence="high")
        self.assertIsNone(compare.recover_narrative_citations(
            ch, NS(statements=[], questions=[]), ex, {"D#1": NS(text="deposits stabilize")}))

    def test_bloomberg_wrong_quarter_does_not_load(self):
        from unittest.mock import patch
        from wctq_pipeline.pipeline import bloomberg, structured
        with patch.object(bloomberg, "as_of", side_effect=AssertionError("must not read workbook")):
            for q in ("2026Q4", "2025Q3", "2024Q3"):
                self.assertIsNone(bloomberg.bloomberg_consensus("JPM", q, "EPS", "2026-10-13"))
        with patch.object(bloomberg, "bloomberg_consensus", return_value=None) as bbg, \
             patch.object(structured, "_ibes_consensus_before", return_value=None):
            self.assertIsNone(structured.consensus_before("JPM", "2026Q4", "EPS", "2027-01-01"))
            bbg.assert_called_once_with("JPM", "2026Q4", "EPS", "2027-01-01")

    def test_consensus_provenance_in_citation_and_flags(self):
        values = {("eps_diluted", ""): {"2026Q3": {"value": 5.0, "unit": "usd_per_share",
                    "source": "synthetic", "note": "", "citation": Citation(doc_id="D", location="p1")}}}
        for source in ("bloomberg:synthetic.xlsx", "synthetic_ibes.parquet"):
            card = {"information_cutoff": "2026-10-13", "consensus": {"EPS": {
                "mean": 4.8, "num_estimates": 18, "statpers": "2026-10-01", "source": source,
                "ibes_ticker": "JPM" if source.startswith("bloomberg") else "CHL"}}}
            row = compare.consensus_candidates("JPM", "2026Q3", values, card, "system",
                                              compare._Ids("JPM", "2026Q3", "system"))[0]
            self.assertEqual(row.citations[1].doc_id,
                             "Bloomberg: JPM" if source.startswith("bloomberg") else "IBES:CHL")
            self.assertIn("Bloomberg" if source.startswith("bloomberg") else "I/B/E/S",
                          row.comparability_flag)
            self.assertNotIn(".parquet", row.citations[1].doc_id)
            self.assertNotIn(".xlsx", row.comparability_flag)


    def test_revenue_source_flag(self):
        source = "bloomberg:synthetic.xlsx"
        values = {("total_net_revenue", ""): {"2026Q3": {
            "value": 5e6, "unit": "usd", "source": "synthetic", "note": "",
            "citation": Citation(doc_id="D", location="p1")}}}
        card = {"information_cutoff": "2026-10-13", "consensus": {"SAL": {
            "mean": 4.8, "num_estimates": "", "statpers": "2026-10-01",
            "source": source, "ibes_ticker": "JPM"}}}
        row = compare.consensus_candidates("JPM", "2026Q3", values, card, "system",
                                          compare._Ids("JPM", "2026Q3", "system"))[0]
        self.assertEqual(row.citations[1].doc_id, "Bloomberg: JPM")
        self.assertIn("Bloomberg SAL", row.comparability_flag)
        self.assertNotIn("I/B/E/S", row.comparability_flag)
        self.assertNotIn(".xlsx", row.comparability_flag)


class TestReadableConsensusOutput(unittest.TestCase):
    """Synthetic card-to-comparison-to-brief presentation checks."""

    def test_card_and_brief_preserve_vendor_and_ticker(self):
        from unittest.mock import patch
        from wctq_pipeline.pipeline import card as card_stage
        for raw_source, vendor_ticker, label, citation in (
            ("ibes_consensus.parquet", "CHL", "I/B/E/S", "IBES:CHL"),
            ("bloomberg:bbg_synthetic.xlsx", "JPM", "Bloomberg", "Bloomberg: JPM"),
        ):
            with self.subTest(source=raw_source), tempfile.TemporaryDirectory() as tmp:
                cons = {"mean": 4.8, "num_estimates": 18, "statpers": "2026-10-01",
                        "source": raw_source, "ibes_ticker": vendor_ticker}
                docs = {"release": {"acceptance_time": "2026-10-13T12:00:00Z",
                                    "filing_date": "2026-10-13", "doc_id": "SYNTHETIC_RELEASE"}}
                def consensus(ticker, quarter, measure, cutoff):
                    return cons if measure == "EPS" else None
                with patch.object(card_stage, "load_concept_map", return_value=([], "synthetic_map")), \
                     patch.object(card_stage, "consensus_before", side_effect=consensus), \
                     patch.object(card_stage, "load_extraction", return_value=None):
                    card = card_stage.build_card("JPM", "2026Q3", docs, Path(tmp))
                displayed = card["consensus"]["EPS"]
                self.assertEqual(displayed["source_label"], label)
                self.assertEqual(displayed["citation_doc_id"], citation)
                self.assertEqual(displayed["source"], raw_source)  # retain machine provenance
                self.assertNotIn("source_label", cons)  # do not mutate upstream source
                values = {("eps_diluted", ""): {"2026Q3": {"value": 5.0, "unit": "usd_per_share",
                    "source": "synthetic", "note": "", "citation": Citation(doc_id="D", location="p1")}}}
                records = compare.consensus_candidates("JPM", "2026Q3", values, card, "system",
                                                      compare._Ids("JPM", "2026Q3", "system"))
                path = Path(tmp) / "brief.md"
                brief.write_brief(path, "JPM", "2026Q3", records, [])
                text = path.read_text()
                self.assertIn(label + " EPS basis", text)
                self.assertIn(citation, text)
                self.assertNotIn(raw_source, text)
                self.assertNotIn(".parquet", text)
                self.assertNotIn(".xlsx", text)

    def test_bloomberg_bny_retains_vendor_ticker_bk(self):
        from wctq_pipeline.pipeline.consensus import consensus_labels
        self.assertEqual(consensus_labels({"source": "bloomberg:dev.xlsx", "ibes_ticker": "BK"}, "BNY"),
                         ("Bloomberg", "Bloomberg: BK"))


if __name__ == "__main__":
    unittest.main()
