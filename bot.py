"""
WhatsApp bot (Twilio webhook): replies with tomorrow's irrigation plan.

Run:   python bot.py          (listens on http://localhost:5000)
Twilio sandbox "When a message comes in" -> https://<public-url>/whatsapp

Optional env vars:
  TWILIO_AUTH_TOKEN + PUBLIC_URL   check that requests really come from Twilio
  PORT                             default 5000
"""

import base64
import hashlib
import hmac
import os
import time
from datetime import date
from xml.sax.saxutils import escape

from flask import Flask, Response, abort, request

import irrigation as ir

app = Flask(__name__)

# Hardcoded demo farm until the setup flow + database exist (step 2)
DEMO_FARM = ir.Farm(lat=23.13, lon=53.77, palms=200, well_ec=8.0,
                    method="bubbler", usual_minutes_per_day=20)

HELP_WORDS = {"help", "hi", "hello", "start", "?", "مرحبا", "السلام عليكم"}
HELP_TEXT = ("Liwa irrigation advisor\n"
             "Send PLAN to get tomorrow's pump time and this week's salt flush day.")

CACHE_SECONDS = 3600
_forecast_cache = {}   # (lat, lon) -> (fetched_at, forecast)


def get_forecast(lat: float, lon: float) -> list:
    """8-day forecast (today + 7), cached for an hour."""
    key = (lat, lon)
    hit = _forecast_cache.get(key)
    if hit and time.time() - hit[0] < CACHE_SECONDS:
        return hit[1]
    forecast = ir.fetch_et0(lat, lon, days=8)
    _forecast_cache[key] = (time.time(), forecast)
    return forecast


def day_name(iso: str) -> str:
    return date.fromisoformat(iso).strftime("%a %d %b")


def plan_message(farm: ir.Farm, forecast: list) -> str:
    """Text reply from a forecast that starts today; plans tomorrow + 6 days."""
    week_days = forecast[1:8]
    try:
        week = ir.plan_week(farm, week_days)
    except ir.TooSaltyError as e:
        return str(e)

    first = week["days"][0]
    if first["date"] != week_days[0][0]:
        return "Sorry, there is no weather forecast for tomorrow yet. Try again later."

    lines = [f"Tomorrow ({day_name(first['date'])}): run the pump "
             f"{max(1, round(first['minutes_per_palm']))} min per palm."]

    flush = week["flush_minutes_per_palm"]
    if flush >= 1:
        last = week["days"][-1]
        total = round(last["minutes_per_palm"] + flush)
        lines.append(f"Salt flush on {day_name(week['flush_day'])}: run {total} min "
                     f"that day ({round(flush)} min extra) to wash salt below the roots.")

    if week["yield_target_pct"] < farm.target_yield_pct:
        lines.append(f"Your well water ({farm.well_ec} dS/m) is salty: this plan protects "
                     f"about {week['yield_target_pct']:.0f}% of the harvest.")
    return "\n".join(lines)


def twiml(text: str) -> Response:
    xml = ('<?xml version="1.0" encoding="UTF-8"?>'
           f"<Response><Message>{escape(text)}</Message></Response>")
    return Response(xml, mimetype="application/xml")


def valid_twilio_signature() -> bool:
    """Twilio signs url + sorted POST params with HMAC-SHA1. Skipped if no token is set."""
    token = os.environ.get("TWILIO_AUTH_TOKEN")
    if not token:
        return True
    url = os.environ.get("PUBLIC_URL", request.url)
    data = url + "".join(k + request.form[k] for k in sorted(request.form))
    digest = hmac.new(token.encode(), data.encode(), hashlib.sha1).digest()
    expected = base64.b64encode(digest).decode()
    return hmac.compare_digest(expected, request.headers.get("X-Twilio-Signature", ""))


@app.get("/")
def health():
    return "ok"


@app.post("/whatsapp")
def whatsapp():
    if not valid_twilio_signature():
        abort(403)

    body = request.form.get("Body", "").strip().lower()
    app.logger.info("message from %s: %r", request.form.get("From"), body)

    if body in HELP_WORDS:
        return twiml(HELP_TEXT)

    try:
        forecast = get_forecast(DEMO_FARM.lat, DEMO_FARM.lon)
    except Exception:
        app.logger.exception("weather fetch failed")
        return twiml("Sorry, the weather service is not reachable right now. Try again soon.")
    return twiml(plan_message(DEMO_FARM, forecast))


if __name__ == "__main__":
    app.run(port=int(os.environ.get("PORT", 5000)))
