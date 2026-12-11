"""Evening sender and Twilio sending (no network)."""

import json
import os
from datetime import datetime
from unittest import mock

import conversation as c
import db
import messaging
import scheduler
from _testenv import FORECAST, EnvTestCase, text_of

EVENING = datetime(2026, 12, 12, 18, 5, tzinfo=scheduler.UAE)


def register(phone):
    for text, kw in [("hi", {}), ("1", {}), ("", {"lat": 23.13, "lon": 53.77}),
                     ("200", {}), ("2", {}), ("30", {}), ("20", {}), ("8", {})]:
        c.handle(phone, text, **kw)


@mock.patch("irrigation.fetch_et0", return_value=FORECAST)
class EveningSend(EnvTestCase):
    def test_sends_once_per_day_to_complete_farms(self, _):
        register("whatsapp:+971500000001")
        register("whatsapp:+971500000002")
        c.handle("whatsapp:+971500000003", "hi")          # setup not finished
        sent = []
        fake = lambda to, parts: sent.append((to, text_of(parts))) or "sent SM1"

        self.assertEqual(len(scheduler.send_daily(EVENING, send=fake)), 2)
        self.assertEqual(scheduler.send_daily(EVENING, send=fake), [])     # already sent today
        self.assertIn("Tomorrow (Sun 13/12)", sent[0][1])
        self.assertEqual(len(db.report()["sends"]), 2)

    def test_force_resends(self, _):
        register("whatsapp:+971500000001")
        fake = lambda to, parts: "sent"
        scheduler.send_daily(EVENING, send=fake)
        self.assertEqual(len(scheduler.send_daily(EVENING, send=fake, force=True)), 1)

    def test_weather_down_still_tells_farmer(self, fetch):
        register("whatsapp:+971500000001")
        scheduler.advice._forecast_cache.clear()
        fetch.side_effect = OSError("offline")
        sent = []
        scheduler.send_daily(EVENING, send=lambda to, parts: sent.append(text_of(parts)) or "sent")
        self.assertIn("not reachable", sent[0])


class Messaging(EnvTestCase):
    def test_dry_run_without_settings(self):
        with mock.patch("builtins.print"):
            self.assertEqual(messaging.send_whatsapp("whatsapp:+971500000001", "hi"), "dry-run")

    def test_twilio_request(self):
        os.environ.update(TWILIO_ACCOUNT_SID="AC123", TWILIO_AUTH_TOKEN="tok",
                          TWILIO_WHATSAPP_FROM="+14155238886")
        response = mock.MagicMock()
        response.__enter__.return_value.read.return_value = json.dumps({"sid": "SM9"}).encode()
        with mock.patch("messaging.urlopen", return_value=response) as urlopen:
            self.assertEqual(messaging.send_whatsapp("whatsapp:+971500000001", "hi"), "sent SM9")
        req = urlopen.call_args[0][0]
        self.assertIn("/Accounts/AC123/Messages.json", req.full_url)
        self.assertIn(b"From=whatsapp%3A%2B14155238886", req.data)


    def test_media_url_sent(self):
        os.environ.update(TWILIO_ACCOUNT_SID="AC123", TWILIO_AUTH_TOKEN="tok",
                          TWILIO_WHATSAPP_FROM="whatsapp:+14155238886")
        response = mock.MagicMock()
        response.__enter__.return_value.read.return_value = json.dumps({"sid": "SM9"}).encode()
        with mock.patch("messaging.urlopen", return_value=response) as urlopen:
            messaging.send_whatsapp("whatsapp:+971500000001", "", "https://x.test/media/v.mp3")
        self.assertIn(b"MediaUrl=https%3A%2F%2Fx.test%2Fmedia%2Fv.mp3", urlopen.call_args[0][0].data)
