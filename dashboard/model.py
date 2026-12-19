"""Read-only demo. All amounts come from irrigation.plan_week, never the bot DB."""
from datetime import date, timedelta
from math import atan, degrees, sinh, isfinite
import json
from pathlib import Path
from random import Random

import irrigation

HERE = Path(__file__).resolve().parent
PLOTS = json.loads((HERE / 'plots.json').read_text())
SAMPLE = json.loads((HERE / 'forecast.json').read_text())
# World Imagery export, Web Mercator; outlines traced in a 1200 x 1100 frame.
WEST, NORTH, SCALE = 5981530.198794969, 2653826.810426621, 5788.61352125 / 1200


def coords(x, y):
    return [round(degrees(atan(sinh((NORTH - SCALE*y)/6378137))), 6),
            round(degrees((WEST + SCALE*x)/6378137), 6)]


def days(start, count):
    return [(start + timedelta(days=i)).isoformat() for i in range(count)]


def forecast(data, today=None):
    dates = data['time']
    if dates != days(today or date.fromisoformat(dates[0]), 8):
        raise ValueError('Incomplete or stale forecast')
    rows = list(zip(dates, data['et0_fao_evapotranspiration'], data['temperature_2m_max'], strict=True))
    if any(type(e) not in (float, int) or not isfinite(e) or not 0 < e < 40 for _, e, _ in rows):
        raise ValueError('Missing or invalid ET0')
    return rows[1:]


def assess(readings, confirmed, today, usual, needed):
    """Apply thresholds independently. Latest comparison is nearest to 30 days (±4)."""
    recent = sorted((date.fromisoformat(t), v) for t, v in readings if t <= today.isoformat())
    diff = ec = None
    if recent:
        t, ec = recent[-1]
        prior = [(abs((t-d).days-30), d, v) for d, v in recent if 26 <= (t-d).days <= 34]
        if prior:
            diff = round(ec - min(prior)[2], 2)
    replies = [date.fromisoformat(d) for d in confirmed if d <= today.isoformat()]
    gap = (today-max(replies)).days if replies else None
    alerts = []
    if diff is not None and diff >= 3:
        alerts.append(['rise', f'Well salinity up {diff:g} dS/m in a month', 'Retest the well and investigate the increase.'])
    if ec is not None and ec >= 16:
        alerts.append(['high', f'Well salinity at {ec:g} dS/m', 'Arrange a specialist water quality assessment.'])
    critical = bool(alerts)
    if ec is not None and 7 <= ec < 16:
        alerts.append(['salt', f'Well salinity at {ec:g} dS/m', 'Review the salt flush and drainage plan.'])
    if needed is not None and usual is not None and usual < needed:
        alerts.append(['short', f'Usual watering {100*(needed-usual)/needed:.1f}% below advice',
                       'Review the pump schedule with the supervisor.'])
    if gap is None or gap >= 7:
        reason = f'No confirmation for {gap} days' if gap is not None else 'No confirmations on record'
        alerts.append(['silent', reason, 'Check message delivery and contact the farm.'])
    missing = ec is None or diff is None or needed is None or usual is None
    risk = 'critical' if critical else 'warning' if alerts else 'unknown' if missing else 'clear'
    return dict(risk=risk, alerts=alerts, gap=gap, delta=diff, ec=ec)


def plan(farm, weather):
    if len(weather) != 7 or any(r[1] is None for r in weather):
        raise ValueError('Seven complete days required')
    w = irrigation.plan_week(farm, weather)
    # Allocate the calculator's single seven-day flush to the bot's Saturday.
    schedule = []
    for p in w['days']:
        sat = date.fromisoformat(p['date']).weekday() == 5
        extra = w['flush_liters_per_palm'] if sat else 0
        schedule.append(dict(date=p['date'], minutes=p['minutes_per_palm'],
                             flush=round(extra/farm.pump_l_per_min, 1),
                             litres=round(farm.palms*(p['liters_per_palm']+extra))))
    # Reconcile the calculator's per-palm rounding with the exact reported total.
    correction = w['liters_whole_farm_period'] - sum(p['litres'] for p in schedule)
    max(schedule, key=lambda p:p['litres'])['litres'] += correction
    return dict(schedule=schedule, usual=w['usual_liters_whole_farm_period'],
                need=w['liters_whole_farm_period'],
                # Subtract the displayed whole-litre volumes to avoid rounding drift.
                net=w['usual_liters_whole_farm_period'] - w['liters_whole_farm_period'],
                lr=w['leaching_fraction'])


def centroid(polygon):
    """Area-weighted centre in image coordinates, independent of vertex density."""
    area2 = cx = cy = 0
    for (x,y),(u,v) in zip(polygon, polygon[1:]+polygon[:1]):
        cross = x*v-u*y
        area2 += cross
        cx += (x+u)*cross
        cy += (y+v)*cross
    if not area2:
        raise ValueError('Empty plot')
    return round(cx/(3*area2), 3), round(cy/(3*area2), 3)


def simulate(i, polygon, today, weather):
    rng = Random(409+i)
    x,y = centroid(polygon)
    lat,lon = coords(x,y)
    # Deterministic cases exercise both threshold types, overlaps and deficits.
    severity = {3:17.6, 10:16, 16:9.4, 24:13.8, 34:18.2, 40:6.8}
    rises = {16:3.2, 24:4.1, 40:3.0}
    elevated = {6, 9, 11, 14, 21, 27, 29, 35, 38, 42}
    ec = severity.get(i, round(rng.uniform(7, 14.6) if i in elevated else rng.uniform(3.7,6.8), 1))
    drift = rises.get(i, round(rng.uniform(-1.1,1.25),1))
    history = []
    for ago in (55,48,41,34,30,23,16,9,0):
        shift = drift * min(ago, 35) / 30
        noise = 0 if ago in (0,30) else rng.uniform(-.38,.38)
        history.append([(today-timedelta(days=ago)).isoformat(),round(ec-shift+noise,1)])
    silence = {6:9, 19:7, 24:11, 31:13, 39:8}.get(i, rng.randint(0,2))
    replies, failed = [], []
    for ago in range(55,-1,-1):
        stamp = (today-timedelta(days=ago)).isoformat()
        if ago != silence and (rng.random() < .015 or (i==31 and ago<5)):
            failed.append(stamp)
        elif ago==silence or (ago>silence and rng.random()<.86):
            replies.append(stamp)
    method = ('bubbler','drip','bubbler','flood','drip','bubbler','flood')[i%7]
    flow = rng.randint(*{'drip':(2,5),'bubbler':(9,19),'flood':(18,32)}[method])
    palms = rng.randint(145,385)
    farm = irrigation.Farm(lat,lon,palms,ec,method,pump_l_per_min=flow)
    # Choose a fixed, synthetic habit once against the reference week. Never
    # refit these baseline minutes when the live forecast changes.
    baseline = irrigation.plan_week(farm, forecast(SAMPLE))['liters_whole_farm_period']
    ratio = rng.uniform(1.23,1.73)
    if i in (4,9,14,18,27,37):
        ratio = rng.uniform(.68,.9)
    elif i in (2,8,13,17,20,26,32,36):
        ratio = rng.uniform(1.01,1.05)
    minutes = round(baseline*ratio/(palms*flow*7),1)
    farm.usual_minutes_per_day = minutes
    values = plan(farm, weather)
    rating = assess(history,replies,today,values['usual'],values['need'])
    return dict(id=f'LW-{i:03}', polygon=polygon, x=x, y=y, lat=lat, lon=lon,
                palms=palms, method=method, flow=flow, minutes=minutes, history=history,
                replies=replies, failed=failed, **rating, **values)


def build(data=SAMPLE, source='snapshot'):
    weather = forecast(data)
    today = date.fromisoformat(data['time'][0])
    farms = [simulate(i, p, today, weather) for i,p in enumerate(PLOTS,1)]
    totals = {k:sum(f[k] for f in farms) for k in ('net','palms','usual','need')}
    totals.update(gross=sum(max(0,f['net']) for f in farms),
                  deficit=sum(max(0,-f['net']) for f in farms),
                  pct=round(100*totals['net']/totals['usual'],1))
    return dict(today=today.isoformat(), source=source, weather=weather,
                past=days(today-timedelta(days=55),56), farms=farms, totals=totals)
