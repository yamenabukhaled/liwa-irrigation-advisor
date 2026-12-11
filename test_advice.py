"""Tomorrow's advice and the fixed weekly flush day."""

import unittest

import advice
import irrigation as ir
from _testenv import FORECAST, forecast_from

FARM = ir.Farm(lat=23.13, lon=53.77, palms=200, well_ec=8.0, method="bubbler",
               usual_minutes_per_day=20)
ROW = dict(lang="en", lat=23.13, lon=53.77, palms=200, well_ec=8.0, method="bubbler",
           pump_l_per_min=20.0, usual_minutes_per_day=20)


class TomorrowAdvice(unittest.TestCase):
    def test_flush_is_next_saturday(self):
        a = advice.tomorrow_advice(FARM, FORECAST)
        self.assertEqual(a["date"], "2026-12-13")
        self.assertEqual(a["flush_date"], "2026-12-19")
        self.assertFalse(a["is_flush_day"])

    def test_flush_day_does_not_slide(self):
        # Asked again on Friday, the flush is still Saturday 19 Dec, now tomorrow
        a = advice.tomorrow_advice(FARM, forecast_from("2026-12-18"))
        self.assertTrue(a["is_flush_day"])
        self.assertAlmostEqual(a["flush_total_min"], a["minutes"] + a["flush_extra_min"])

    def test_flush_covers_a_week(self):
        a = advice.tomorrow_advice(FARM, FORECAST)
        etc = ir.daily_plan(FARM, 4.0)["etc_mm"]
        expected = ir.flush_liters_per_palm(FARM, etc * 7, a["leaching_fraction"]) / 20
        self.assertAlmostEqual(a["flush_extra_min"], expected)

    def test_missing_tomorrow(self):
        fc = list(FORECAST)
        fc[1] = (fc[1][0], None, None)
        self.assertIsNone(advice.tomorrow_advice(FARM, fc))
        self.assertIn("no weather forecast", advice.advice_text(ROW, fc))

    def test_flush_day_message(self):
        text = advice.advice_text(ROW, forecast_from("2026-12-18"))
        self.assertIn("salt-flush day", text)

    def test_no_flush_when_fresh_water(self):
        text = advice.advice_text(dict(ROW, well_ec=0.5, method="flood"), FORECAST)
        self.assertNotIn("flush", text)
        self.assertNotIn("salty", text)

    def test_too_salty(self):
        self.assertIn("too salty", advice.advice_text(dict(ROW, well_ec=80.0), FORECAST))

    def test_savings(self):
        self.assertIn("saved", advice.savings_text(ROW, FORECAST))
        self.assertIn("more than your usual", advice.savings_text(dict(ROW, usual_minutes_per_day=1), FORECAST))


if __name__ == "__main__":
    unittest.main()
