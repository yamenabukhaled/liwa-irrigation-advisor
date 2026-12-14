"""Turns a stored farm + weather forecast into the advice text farmers receive."""

import time
from datetime import date
from typing import Optional

import irrigation as ir
import media
from messaging import Part
from texts import day_label, minutes, say, spoken_minutes, t, weekday_name

FLUSH_WEEKDAY = 5          # Saturday (Monday = 0)
DEFAULT_EC = 8.0           # ASSUMPTION: typical Liwa well, used until a real reading arrives
CACHE_SECONDS = 3600
_forecast_cache = {}       # (lat, lon) rounded -> (fetched_at, forecast)


def get_forecast(lat: float, lon: float) -> list:
    """8-day forecast (today + 7) as (date, et0, tmax), cached for an hour per area."""
    key = (round(lat, 2), round(lon, 2))
    hit = _forecast_cache.get(key)
    if hit and time.time() - hit[0] < CACHE_SECONDS:
        return hit[1]
    forecast = ir.fetch_et0(lat, lon, days=8)
    _forecast_cache[key] = (time.time(), forecast)
    return forecast


def farm_from_row(row: dict) -> ir.Farm:
    return ir.Farm(lat=row["lat"], lon=row["lon"], palms=row["palms"],
                   well_ec=row["well_ec"], method=row["method"],
                   pump_l_per_min=row["pump_l_per_min"],
                   usual_minutes_per_day=row["usual_minutes_per_day"])


def tomorrow_advice(farm: ir.Farm, forecast: list,
                    flush_weekday: int = FLUSH_WEEKDAY) -> Optional[dict]:
    """
    Tomorrow's minutes plus the weekly salt flush, which always falls on flush_weekday.
    The flush covers a full week of leaching, estimated from the forecast up to flush day.
    Returns None if tomorrow has no forecast. Raises ir.TooSaltyError.
    """
    lr, yield_pct = ir.salinity_settings(farm)
    upcoming = forecast[1:8]
    if not upcoming or upcoming[0][1] is None:
        return None

    daily = {d: ir.daily_plan(farm, et0) for d, et0, _ in upcoming if et0 is not None}
    tomorrow = upcoming[0][0]
    flush_date = next((d for d, _, _ in upcoming
                       if date.fromisoformat(d).weekday() == flush_weekday), None)

    result = {"date": tomorrow, "minutes": daily[tomorrow]["minutes_per_palm"],
              "flush_date": flush_date, "is_flush_day": tomorrow == flush_date,
              "yield_pct": yield_pct, "leaching_fraction": lr}
    if flush_date:
        etc = [p["etc_mm"] for d, p in daily.items() if d <= flush_date]
        flush_l = ir.flush_liters_per_palm(farm, sum(etc) / len(etc) * 7, lr)
        extra = flush_l / farm.pump_l_per_min
        base = daily.get(flush_date, daily[tomorrow])["minutes_per_palm"]
        result.update(flush_extra_min=extra, flush_total_min=base + extra)

    # Day-by-day minutes for the picture card, up to and including flush day
    result["week"] = []
    for d, p in daily.items():
        is_flush = d == flush_date and result.get("flush_extra_min", 0) >= 0.5
        mins = p["minutes_per_palm"] + (result["flush_extra_min"] if is_flush else 0)
        result["week"].append({"date": d, "minutes": mins, "is_flush": is_flush})
    return result


def _mins(x: float) -> int:
    return max(1, round(x))


def _flush_info(a: dict) -> bool:
    return bool(a["flush_date"]) and round(a["flush_extra_min"]) >= 1


def advice_text(row: dict, forecast: list, lang: str = None) -> str:
    """Evening / PLAN message in the reader's language (defaults to the farm owner's)."""
    lang, farm = lang or row["lang"], farm_from_row(row)
    try:
        a = tomorrow_advice(farm, forecast)
    except ir.TooSaltyError:
        return t(lang, "too_salty", ec=farm.well_ec)
    if a is None:
        return t(lang, "no_forecast")

    day = day_label(a["date"], lang)
    if a["is_flush_day"] and _flush_info(a):
        lines = [t(lang, "tomorrow_flush", day=day, total=minutes(_mins(a["flush_total_min"]), lang),
                   extra=minutes(round(a["flush_extra_min"]), lang))]
    else:
        lines = [t(lang, "tomorrow", day=day, min=minutes(_mins(a["minutes"]), lang))]
        if _flush_info(a):
            lines.append(t(lang, "next_flush", day=day_label(a["flush_date"], lang),
                           total=minutes(_mins(a["flush_total_min"]), lang)))
    if a["yield_pct"] < farm.target_yield_pct:
        lines.append(t(lang, "salty", ec=farm.well_ec, y=round(a["yield_pct"])))
    if row.get("flow_is_default"):
        lines.append(t(lang, "flow_estimate"))
    lines.append(t(lang, "ask_done"))
    return "\n".join(lines)


def spoken_script(a: dict, lang: str) -> str:
    """What the voice note says: tomorrow's minutes, flush day, then 'send a thumbs up'."""
    if a["is_flush_day"] and _flush_info(a):
        lines = [say(lang, "plan_flush", weekday=weekday_name(a["date"], lang),
                     total=spoken_minutes(_mins(a["flush_total_min"]), lang))]
    else:
        lines = [say(lang, "plan", weekday=weekday_name(a["date"], lang),
                     min=spoken_minutes(_mins(a["minutes"]), lang))]
        if _flush_info(a):
            lines.append(say(lang, "next_flush", weekday=weekday_name(a["flush_date"], lang),
                             total=spoken_minutes(_mins(a["flush_total_min"]), lang)))
    lines.append(say(lang, "thumbs"))
    return " ".join(lines)


def plan_parts(row: dict, forecast: list, lang: str = None) -> list:
    """
    The full plan as WhatsApp messages: picture card with the text as caption, then a voice note.
    Falls back to text (plus a spoken apology) if there is no advice to draw.
    """
    lang, farm = lang or row["lang"], farm_from_row(row)
    text = advice_text(row, forecast, lang)
    try:
        a = tomorrow_advice(farm, forecast)
    except ir.TooSaltyError:
        return [Part(text), Part(media=media.speak(say(lang, "too_salty"), lang))]
    if a is None:
        return [Part(text), Part(media=media.speak(say(lang, "no_forecast"), lang))]
    # The 👍 button sits under the picture (Meta); tapping it sends '👍' back
    return [Part(text, media.card(a), buttons=[("done", "👍")]),
            Part(media=media.speak(spoken_script(a, lang), lang))]


def savings_text(row: dict, forecast: list) -> str:
    """Next 7 days: recommended water (incl. flush) vs the farmer's usual pump time."""
    lang, farm = row["lang"], farm_from_row(row)
    if not farm.usual_minutes_per_day:
        return t(lang, "no_usual")
    try:
        week = ir.plan_week(farm, forecast[1:8])
    except ir.TooSaltyError:
        return t(lang, "too_salty", ec=farm.well_ec)
    except ValueError:
        return t(lang, "no_forecast")
    saved = week["saved_liters_whole_farm_period"]
    if saved >= 0:
        return t(lang, "saved", saved=f"{saved:,}", pct=round(week["saved_pct"]),
                 usual=minutes(round(farm.usual_minutes_per_day), lang))
    return t(lang, "needs_more", more=f"{-saved:,}")
