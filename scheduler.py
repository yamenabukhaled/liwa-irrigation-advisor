"""
Evening message: every registered farm owner, and each of their workers who picked a language,
gets tomorrow's plan once a day from DAILY_SEND_HOUR (UAE time): a picture card + a voice note.
Runs as a background thread inside bot.py; `py manage.py send-now` triggers it by hand.
"""

import threading
import time
from datetime import datetime, timedelta, timezone

import advice
import config
import db
import messaging
from messaging import Part
from texts import t

UAE = timezone(timedelta(hours=4))   # no daylight saving in the UAE
LAST_SEND_HOUR = 22                  # don't start sending after 10 pm


def send_hour() -> int:
    return int(config.get("DAILY_SEND_HOUR", 18))


def recipients(farm: dict) -> list:
    """(phone, lang) for the owner and every worker who has picked a language."""
    people = [(farm["phone"], farm["lang"])]
    people += [(w["phone"], w["lang"]) for w in db.workers_of(farm["phone"]) if w["lang"]]
    return people


def send_daily(now: datetime = None, send=messaging.send_parts, force: bool = False) -> list:
    """Send tonight's message to everyone not yet messaged today. Returns (phone, status)."""
    now = now or datetime.now(UAE)
    today = now.date().isoformat()
    results = []
    for farm in db.ready_farms():
        try:
            forecast = advice.get_forecast(farm["lat"], farm["lon"])
        except Exception as e:  # weather down: tell people rather than stay silent
            print(f"forecast failed for {farm['phone']}: {e}")
            forecast = None
        for phone, lang in recipients(farm):
            if db.sent_on(phone, today) and not force:
                continue
            if forecast is None:
                parts = [Part(t(lang, "weather_down"))]
            else:
                parts = advice.plan_parts(farm, forecast, lang)
            status = send(phone, parts)
            db.record_send(phone, today, status)
            db.log_message(phone, "out", " | ".join(p.text or f"[{p.media.name}]" for p in parts if p.text or p.media))
            results.append((phone, status))
    return results


def _loop() -> None:
    while True:
        now = datetime.now(UAE)
        if send_hour() <= now.hour < LAST_SEND_HOUR:
            try:
                for phone, status in send_daily(now):
                    print(f"evening message to {phone}: {status}")
            except Exception as e:
                print(f"evening send failed: {e}")
        time.sleep(60)


def start() -> threading.Thread:
    thread = threading.Thread(target=_loop, daemon=True, name="evening-sender")
    thread.start()
    return thread
