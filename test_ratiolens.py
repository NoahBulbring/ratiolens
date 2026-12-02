"""RatioLens engine tests — run with: python -m unittest"""
import math
import unittest

from ratiolens import CATEGORIES, SAMPLE, analyze, fmt_days, fmt_pct, fmt_x, grade, status


def get(a, name):
    return next(r for r in a["results"] if r["name"] == name)


class SampleCompany(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a = analyze(SAMPLE)

    def test_current_ratio(self):
        self.assertAlmostEqual(get(self.a, "Current ratio")["value"], 355000 / 165000)

    def test_gross_margin(self):
        self.assertAlmostEqual(get(self.a, "Gross margin")["value"], (1450000 - 940000) / 1450000)

    def test_debt_to_equity(self):
        self.assertAlmostEqual(get(self.a, "Debt-to-equity")["value"], 330000 / 390000)

    def test_days_sales_outstanding(self):
        self.assertAlmostEqual(get(self.a, "Days sales outstanding")["value"], 120000 / 1450000 * 365)

    def test_healthy_sample_scores_above_50(self):
        self.assertTrue(0.5 < self.a["health"] <= 1)

    def test_fourteen_ratios_in_four_categories(self):
        self.assertEqual(len(self.a["results"]), 14)
        self.assertTrue(all(len(self.a["by_cat"][c]["results"]) >= 3 for c in CATEGORIES))


class EdgeCases(unittest.TestCase):
    def test_zero_interest_means_infinite_coverage(self):
        r = get(analyze({**SAMPLE, "interest": 0}), "Interest coverage")
        self.assertEqual(r["value"], math.inf)
        self.assertEqual(r["score"], 1)
        self.assertEqual(r["display"], "∞")

    def test_zero_inventory(self):
        self.assertEqual(get(analyze({**SAMPLE, "inventory": 0}), "Inventory turnover")["value"], math.inf)

    def test_distressed_company_scores_lower(self):
        distressed = analyze({**SAMPLE, "net_income": -50000, "op_income": 10000,
                              "total_liabilities": 650000, "equity": 70000, "cash": 5000})
        self.assertLess(distressed["health"], analyze(SAMPLE)["health"])
        self.assertTrue(all(0 <= r["score"] <= 1 for r in distressed["results"]))

    def test_uncomputable_ratios_are_flagged_not_crashed(self):
        a = analyze({"revenue": 100000})  # no balance sheet at all
        current = get(a, "Current ratio")  # 0 / 0
        self.assertTrue(math.isnan(current["value"]))
        self.assertEqual(current["score"], 0)
        self.assertEqual(current["display"], "—")
        self.assertEqual(current["text"], "Not computable from the inputs given.")


class Formatting(unittest.TestCase):
    def test_formats(self):
        self.assertEqual(fmt_x(2.151515), "2.15×")
        self.assertEqual(fmt_pct(0.351724), "35.2%")
        self.assertEqual(fmt_days(30.2), "30 days")

    def test_grade_and_status(self):
        self.assertEqual([grade(s) for s in (0.9, 0.75, 0.55, 0.35, 0.1)], list("ABCDF"))
        self.assertEqual([status(s) for s in (0.7, 0.5, 0.2)], ["good", "watch", "poor"])


if __name__ == "__main__":
    unittest.main()
