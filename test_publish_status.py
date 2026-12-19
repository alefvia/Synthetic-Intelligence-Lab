import copy
import unittest
from publish_status import sanitize, render, SYMBOLS, SOURCE, START, END

def fixture():
    return {"source": SOURCE, "end_utc_epoch": 1797710400, "errors": [],
            "markets": [dict(symbol=s, blocks=8, ticks=14400, missing=0,
                             coverage_24h=16.67, payload="DO NOT PUBLISH") for s in SYMBOLS],
            "secret": "DO NOT PUBLISH"}

class PublishStatusTests(unittest.TestCase):
    def test_aggregate_only(self):
        clean = sanitize(fixture(), 123)
        self.assertNotIn("DO NOT PUBLISH", str(clean))
        self.assertEqual(sum(m["ticks"] for m in clean["markets"]), 72000)
        self.assertEqual(clean["run_id"], "123")
    def test_reject_demo(self):
        d = fixture(); d["source"] = "FICTICIO"
        with self.assertRaises(ValueError): sanitize(d, 123)
    def test_reject_errors(self):
        d = fixture(); d["errors"] = ["failure"]
        with self.assertRaises(ValueError): sanitize(d, 123)
    def test_reject_invalid_market(self):
        d = fixture(); d["markets"][0]["symbol"] = "<script>"
        with self.assertRaises(ValueError): sanitize(d, 123)
    def test_reject_inconsistent_counts(self):
        d = fixture(); d["markets"][0]["ticks"] = 1
        with self.assertRaises(ValueError): sanitize(d, 123)
    def test_reject_invalid_coverage(self):
        for value in (float("nan"), 101, 99, "16.67"):
            d = fixture(); d["markets"][0]["coverage_24h"] = value
            with self.assertRaises(ValueError): sanitize(d, 123)
    def test_reject_run_id(self):
        with self.assertRaises(ValueError): sanitize(fixture(), "<script>")
    def test_render(self):
        page = render("start"+START+"old"+END+"FICTICIO", sanitize(fixture(), 123))
        self.assertIn("72.000", page)
        self.assertIn("16,67%", page)
        self.assertIn("runs/123", page)
        self.assertIn("FICTICIO", page)
        self.assertNotIn("DO NOT PUBLISH", page)
    def test_reject_missing_anchor(self):
        with self.assertRaises(ValueError): render("old", sanitize(fixture(), 123))
