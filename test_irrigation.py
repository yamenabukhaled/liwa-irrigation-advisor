"""Tests for irrigation.py. Run with:  python -m unittest -v"""

import unittest

import irrigation as ir


def farm(**kw):
    base = dict(lat=23.13, lon=53.77, palms=200, well_ec=8.0, method="bubbler")
    base.update(kw)
    return ir.Farm(**base)


class LeachingRequirement(unittest.TestCase):
    def test_fao29_surface_formula(self):
        # ECw 2, ECe 4 -> 2 / (20 - 2)
        self.assertAlmostEqual(ir.leaching_requirement(2.0, 100), 2 / 18)

    def test_fresh_water_needs_no_leaching(self):
        self.assertEqual(ir.leaching_requirement(0.0, 100), 0.0)

    def test_drip_formula_uses_max_ece(self):
        self.assertAlmostEqual(ir.leaching_requirement(8.0, 100, "drip"), 8 / (2 * ir.ECE_MAX))
        self.assertAlmostEqual(ir.ECE_MAX, 4.0 + 100 / 3.6)

    def test_impossible_returns_none(self):
        self.assertIsNone(ir.leaching_requirement(25.0, 100))   # 5 * 4 - 25 < 0


class YieldCap(unittest.TestCase):
    def test_known_values(self):
        self.assertEqual(ir.best_reachable_yield(4.0), 100.0)
        self.assertEqual(ir.best_reachable_yield(8.0), 97.0)
        self.assertEqual(ir.best_reachable_yield(12.0), 88.0)

    def test_cap_respected(self):
        for ec in (8, 12, 20):
            y = ir.best_reachable_yield(ec)
            self.assertLessEqual(ir.leaching_requirement(ec, y), ir.MAX_LR)

    def test_drip_keeps_full_yield_at_8(self):
        self.assertEqual(ir.best_reachable_yield(8.0, "drip"), 100.0)

    def test_too_salty_raises(self):
        with self.assertRaises(ir.TooSaltyError):
            ir.best_reachable_yield(80.0)
        with self.assertRaises(ir.TooSaltyError):
            ir.best_reachable_yield(40.0, "drip")


class GroundCover(unittest.TestCase):
    def test_flood_is_full_area(self):
        self.assertEqual(ir.ground_cover_factor(farm(method="flood")), 1.0)

    def test_bubbler_reduced(self):
        self.assertAlmostEqual(ir.ground_cover_factor(farm(canopy_cover=0.5)), 0.5 / 0.85)

    def test_capped_at_one(self):
        self.assertEqual(ir.ground_cover_factor(farm(canopy_cover=1.0)), 1.0)


class WaterBalance(unittest.TestCase):
    def test_no_flush_when_losses_already_leach(self):
        # flood efficiency 0.6 drains 40 % > LR 0.11
        f = farm(method="flood", well_ec=2.0)
        self.assertEqual(ir.flush_liters_per_palm(f, 10.0, ir.leaching_requirement(2.0, 100)), 0.0)

    def test_drained_fraction_equals_lr(self):
        f = farm()
        days = [(f"d{i}", 4.0, 30) for i in range(7)]
        w = ir.plan_week(f, days)
        etc_l = sum(p["etc_mm"] for p in w["days"]) * f.area_per_palm_m2
        drained = (w["liters_per_palm_period"] - etc_l) / w["liters_per_palm_period"]
        self.assertAlmostEqual(drained, w["leaching_fraction"], places=2)

    def test_daily_liters(self):
        f = farm()
        p = ir.daily_plan(f, 3.4)
        expected = 0.95 * (0.5 / 0.85) * 3.4 / 0.8 * 64
        self.assertAlmostEqual(p["liters_per_palm"], expected, places=0)
        self.assertAlmostEqual(p["minutes_per_palm"], expected / 20, places=0)


class PlanWeek(unittest.TestCase):
    def test_missing_et0_skipped(self):
        w = ir.plan_week(farm(), [("a", 4.0, 30), ("b", None, None), ("c", 4.0, 30)])
        self.assertEqual(w["skipped_days"], ["b"])
        self.assertEqual(len(w["days"]), 2)
        self.assertEqual(w["flush_day"], "c")

    def test_no_usable_days_raises(self):
        with self.assertRaises(ValueError):
            ir.plan_week(farm(), [("a", None, None)])
        with self.assertRaises(ValueError):
            ir.plan_week(farm(), [])

    def test_savings(self):
        f = farm(usual_minutes_per_day=30)
        w = ir.plan_week(f, [("a", 4.0, 30)] * 7)
        usual = 30 * 20 * 7 * 200
        self.assertEqual(w["usual_liters_whole_farm_period"], usual)
        self.assertAlmostEqual(w["saved_liters_whole_farm_period"],
                               usual - w["liters_whole_farm_period"], delta=1)


class FarmValidation(unittest.TestCase):
    def test_bad_method(self):
        with self.assertRaises(ValueError):
            farm(method="sprinkler")

    def test_bad_numbers(self):
        with self.assertRaises(ValueError):
            farm(pump_l_per_min=0)
        with self.assertRaises(ValueError):
            farm(canopy_cover=0)


if __name__ == "__main__":
    unittest.main()
