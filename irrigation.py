"""
Liwa date palm irrigation calculator (salinity-aware).

  1. ET0 (mm/day) from the Open-Meteo forecast (FAO-56)
  2. ETc = Kc * Kr * ET0               palm water need
  3. LR from well salinity (FAO-29)    share of water that must drain to wash salt out
  4. Daily water = ETc / efficiency
  5. Weekly flush tops up drainage to LR
  6. Liters = mm * m2 per palm, minutes = liters / flow per palm

Values marked ASSUMPTION should be replaced with real farm data.
"""

import json
import sys
import urllib.request
from dataclasses import dataclass
from typing import Optional

# --- Constants --------------------------------------------------------------

KC_DATE_PALM = 0.95     # FAO-56 Table 12

# Date palm salt tolerance (FAO-29): no loss up to soil ECe 4.0 dS/m, then 3.6 % per dS/m
ECE_THRESHOLD = 4.0
YIELD_SLOPE = 3.6
ECE_MAX = ECE_THRESHOLD + 100.0 / YIELD_SLOPE   # zero yield, ~31.8 dS/m

MAX_LR = 0.5            # ASSUMPTION: drain at most half the applied water

EFFICIENCY = {          # ASSUMPTION: share of pumped water the palm can use
    "flood": 0.60,
    "bubbler": 0.80,
    "drip": 0.90,
}

LOCALIZED_METHODS = {"bubbler", "drip"}   # wet only part of the ground


class TooSaltyError(ValueError):
    """Well water too salty for palms within MAX_LR."""


@dataclass
class Farm:
    lat: float
    lon: float
    palms: int
    well_ec: float                   # well salinity, dS/m (EC meter)
    method: str = "bubbler"          # flood | bubbler | drip
    area_per_palm_m2: float = 64.0   # ASSUMPTION: 8 m x 8 m spacing
    canopy_cover: float = 0.5        # ASSUMPTION: share of ground shaded at noon
    pump_l_per_min: float = 20.0     # flow reaching one palm (bucket test)
    target_yield_pct: float = 100.0
    usual_minutes_per_day: Optional[float] = None   # farmer's habit, for water saved

    def __post_init__(self):
        if self.method not in EFFICIENCY:
            raise ValueError(f"Unknown irrigation method {self.method!r}; "
                             f"use one of {sorted(EFFICIENCY)}")
        if self.palms <= 0 or self.area_per_palm_m2 <= 0 or self.pump_l_per_min <= 0:
            raise ValueError("palms, area_per_palm_m2 and pump_l_per_min must be positive")
        if self.well_ec < 0:
            raise ValueError("well_ec cannot be negative")
        if not 0 < self.canopy_cover <= 1:
            raise ValueError("canopy_cover must be between 0 and 1")


# --- Core maths -------------------------------------------------------------

def target_ece(target_yield_pct: float) -> float:
    """Soil salinity (dS/m) the palm tolerates at this yield target."""
    return ECE_THRESHOLD + (100.0 - target_yield_pct) / YIELD_SLOPE


def leaching_requirement(well_ec: float, target_yield_pct: float,
                         method: str = "bubbler") -> Optional[float]:
    """
    FAO-29 leaching fraction, or None if the target can't be reached.
      flood/bubbler: ECw / (5 * ECe - ECw)
      drip:          ECw / (2 * ECe_max)   (soil stays moist, needs less)
    """
    if method == "drip":
        lr = well_ec / (2 * ECE_MAX)
    else:
        denom = 5 * target_ece(target_yield_pct) - well_ec
        if denom <= 0:
            return None
        lr = well_ec / denom
    return lr if lr < 1 else None


def best_reachable_yield(well_ec: float, method: str = "bubbler",
                         wanted_pct: float = 100.0) -> float:
    """Highest yield (1 % steps, up to wanted_pct) with LR <= MAX_LR."""
    for y in range(int(wanted_pct), 0, -1):
        lr = leaching_requirement(well_ec, y, method)
        if lr is not None and lr <= MAX_LR:
            return float(y)
    raise TooSaltyError(
        f"Well water at {well_ec} dS/m is too salty for date palms "
        f"even with {MAX_LR:.0%} leaching. Look for a less salty water source or blend.")


def ground_cover_factor(farm: Farm) -> float:
    """Kr = min(1, cover / 0.85) for bubbler/drip (Keller & Karmeli); 1 for flood."""
    if farm.method not in LOCALIZED_METHODS:
        return 1.0
    return min(1.0, farm.canopy_cover / 0.85)


def salinity_settings(farm: Farm) -> tuple:
    """(leaching fraction, yield target actually protected)."""
    yield_used = best_reachable_yield(farm.well_ec, farm.method, farm.target_yield_pct)
    return leaching_requirement(farm.well_ec, yield_used, farm.method), yield_used


def daily_plan(farm: Farm, et0_mm: float) -> dict:
    """Normal-day water for one ET0 value (no flush)."""
    etc = KC_DATE_PALM * ground_cover_factor(farm) * et0_mm
    liters = etc / EFFICIENCY[farm.method] * farm.area_per_palm_m2
    return {
        "et0_mm": round(et0_mm, 2),
        "etc_mm": round(etc, 2),
        "liters_per_palm": round(liters, 1),
        "minutes_per_palm": round(liters / farm.pump_l_per_min, 1),
    }


def flush_liters_per_palm(farm: Farm, etc_mm_total: float, lr: float) -> float:
    """
    Extra liters per palm so drainage over the period reaches LR.
    Water lost to inefficiency already drains, so it counts towards LR:
    total = ETc / min(efficiency, 1 - LR). Zero if losses already cover it.
    """
    eff = EFFICIENCY[farm.method]
    needed_mm = etc_mm_total / min(eff, 1 - lr)
    daily_mm = etc_mm_total / eff
    return max(0.0, needed_mm - daily_mm) * farm.area_per_palm_m2


def plan_week(farm: Farm, days: list) -> dict:
    """
    Daily water for each (date, et0, tmax), plus a salt flush on the last day.
    Days with missing ET0 are skipped and listed.
    """
    lr, yield_used = salinity_settings(farm)
    plans, skipped = [], []
    for date, et0, tmax in days:
        if et0 is None:
            skipped.append(date)
            continue
        p = daily_plan(farm, et0)
        p.update(date=date, tmax_c=tmax)
        plans.append(p)
    if not plans:
        raise ValueError("No usable weather days to plan with.")

    etc_total = sum(p["etc_mm"] for p in plans)
    flush_l = flush_liters_per_palm(farm, etc_total, lr)
    week_l = sum(p["liters_per_palm"] for p in plans) + flush_l

    result = {
        "leaching_fraction": round(lr, 3),
        "yield_target_pct": yield_used,
        "days": plans,
        "skipped_days": skipped,
        "flush_day": plans[-1]["date"],
        "flush_liters_per_palm": round(flush_l, 1),
        "flush_minutes_per_palm": round(flush_l / farm.pump_l_per_min, 1),
        "liters_per_palm_period": round(week_l, 1),
        "liters_whole_farm_period": round(week_l * farm.palms),
    }

    # Water saved vs the farmer's usual pump time
    if farm.usual_minutes_per_day is not None:
        usual_l = farm.usual_minutes_per_day * farm.pump_l_per_min * len(plans)
        saved_per_palm = usual_l - week_l
        result["usual_liters_whole_farm_period"] = round(usual_l * farm.palms)
        result["saved_liters_whole_farm_period"] = round(saved_per_palm * farm.palms)
        result["saved_pct"] = round(100 * saved_per_palm / usual_l, 1)
    return result


# --- Weather ----------------------------------------------------------------

def fetch_et0(lat: float, lon: float, days: int = 7) -> list:
    """Open-Meteo daily forecast as (date, et0, tmax). Values may be None."""
    url = (
        "https://api.open-meteo.com/v1/forecast"
        f"?latitude={lat}&longitude={lon}"
        "&daily=et0_fao_evapotranspiration,temperature_2m_max"
        f"&timezone=Asia%2FDubai&forecast_days={days}"
    )
    with urllib.request.urlopen(url, timeout=20) as r:
        data = json.load(r)
    d = data["daily"]
    return list(zip(d["time"], d["et0_fao_evapotranspiration"], d["temperature_2m_max"]))


# --- Demo -------------------------------------------------------------------

def print_week(farm: Farm, days: list) -> None:
    print(f"Farm at ({farm.lat}, {farm.lon}), {farm.palms} palms, "
          f"well EC {farm.well_ec} dS/m, {farm.method} irrigation\n")
    try:
        w = plan_week(farm, days)
    except TooSaltyError as e:
        print(e)
        return

    print(f"{'date':<12}{'ET0':>6}{'Tmax':>7}{'L/palm':>9}{'min/palm':>10}")
    for p in w["days"]:
        tmax = "-" if p["tmax_c"] is None else p["tmax_c"]
        print(f"{p['date']:<12}{p['et0_mm']:>6}{tmax:>7}"
              f"{p['liters_per_palm']:>9}{p['minutes_per_palm']:>10}")

    print(f"\nSalt flush on {w['flush_day']}: +{w['flush_liters_per_palm']} L per palm "
          f"(+{w['flush_minutes_per_palm']} min), leaching fraction {w['leaching_fraction']}.")
    print(f"Total for the period: {w['liters_whole_farm_period']:,} L for the whole farm.")
    if w["yield_target_pct"] < farm.target_yield_pct:
        print(f"Note: water at {farm.well_ec} dS/m is too salty for "
              f"{farm.target_yield_pct:.0f}% yield. Plan protects "
              f"{w['yield_target_pct']:.0f}% instead.")
    if w["skipped_days"]:
        print(f"Skipped days with no forecast: {', '.join(w['skipped_days'])}")
    if "saved_liters_whole_farm_period" in w:
        print(f"Versus the usual {farm.usual_minutes_per_day:.0f} min/day: "
              f"{w['saved_liters_whole_farm_period']:,} L saved ({w['saved_pct']}%).")


if __name__ == "__main__":
    liwa = Farm(lat=23.13, lon=53.77, palms=200, well_ec=8.0, method="bubbler",
                usual_minutes_per_day=20)   # ASSUMPTION: placeholder habit

    if "--offline" in sys.argv:
        days = [("day 1", 3.4, 26), ("day 2", 3.8, 28), ("day 3", 4.5, 31)]   # winter-like sample
    else:
        days = fetch_et0(liwa.lat, liwa.lon)

    print_week(liwa, days)
