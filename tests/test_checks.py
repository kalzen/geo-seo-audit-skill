"""Run: python -m unittest discover -s tests   (from the skill folder)"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from checks import page_checks, page_type, score  # noqa: E402
from parse import parse_page  # noqa: E402

FIX = ROOT / "tests" / "fixtures"
HOME = "https://maixanh.example/"


def run(name):
    p = parse_page((FIX / name).read_text(encoding="utf-8"), HOME)
    res = page_checks(p, 200, {}, page_type(p, HOME))
    return p, {r["id"]: r for r in res}


class GoodPage(unittest.TestCase):
    def setUp(self):
        self.p, self.r = run("good.html")

    def test_core_checks_pass(self):
        for cid in ("C1", "C2", "C3", "C4", "C5", "O1", "O2", "O3", "O4", "O5", "O6", "O7", "G3", "G6", "S1", "S2", "T3", "T4"):
            self.assertEqual(self.r[cid]["status"], "pass", f"{cid}: {self.r[cid]['evidence']}")

    def test_lead_paragraph_goes_to_review(self):
        # the script cannot judge meaning: a person/agent must confirm
        self.assertEqual(self.r["G1"]["status"], "review")
        self.assertIn("Mái Xanh", self.r["G1"]["evidence"])

    def test_decorative_empty_alt_counts_as_present(self):
        self.assertIn("2/2", self.r["O5"]["evidence"])

    def test_graph_items_flattened(self):
        types = {t for it in self.p["ld_items"] for t in ([it["@type"]] if isinstance(it["@type"], str) else it["@type"])}
        self.assertTrue({"Organization", "FAQPage", "Question"} <= types)


class BadPage(unittest.TestCase):
    def setUp(self):
        self.p, self.r = run("bad.html")

    def test_failures(self):
        self.assertEqual(self.r["C2"]["status"], "fail")      # noindex
        self.assertEqual(self.r["O3"]["status"], "warn")      # two H1
        self.assertEqual(self.r["O4"]["status"], "warn")      # H1 -> H3
        self.assertEqual(self.r["O5"]["status"], "fail")      # no alt
        self.assertEqual(self.r["O6"]["status"], "fail")      # no viewport
        self.assertEqual(self.r["S1"]["status"], "fail")      # malformed JSON-LD
        self.assertEqual(self.r["G6"]["status"], "fail")      # no entity schema
        self.assertEqual(self.r["C5"]["status"], "warn")      # no lang

    def test_score_lower_than_good(self):
        _, good = run("good.html")
        self.assertLess(score(list(self.r.values()))["score"], score(list(good.values()))["score"])


class Scoring(unittest.TestCase):
    def test_unmeasured_not_counted(self):
        res = [{"severity": "high", "status": "pass"}, {"severity": "high", "status": "unknown"},
               {"severity": "low", "status": "na"}, {"severity": "medium", "status": "review"}]
        s = score(res)
        self.assertEqual((s["score"], s["counted"], s["total"]), (100, 1, 4))

    def test_severity_weighting(self):
        res = [{"severity": "high", "status": "fail"}, {"severity": "low", "status": "pass"}]
        self.assertEqual(score(res)["score"], 25)


if __name__ == "__main__":
    unittest.main()
