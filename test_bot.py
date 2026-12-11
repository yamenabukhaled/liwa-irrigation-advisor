"""Tests for bot.py (no network). Run with:  python -m unittest -v"""

import base64
import hashlib
import hmac
import os
import unittest
from unittest import mock

import bot

bot.app.logger.disabled = True   # keep expected error logs out of test output
# Today + 7 days, ET0 in mm
FORECAST = [(f"2026-12-{d:02d}", 4.0, 25) for d in range(12, 20)]


class BotTest(unittest.TestCase):
    def setUp(self):
        bot._forecast_cache.clear()
        self.client = bot.app.test_client()

    def send(self, text, headers=None):
        return self.client.post("/whatsapp", data={"Body": text, "From": "whatsapp:+971500000000"},
                                headers=headers or {})

    @mock.patch("irrigation.fetch_et0", return_value=FORECAST)
    def test_plan_reply(self, _):
        r = self.send("PLAN")
        self.assertEqual(r.status_code, 200)
        text = r.get_data(as_text=True)
        self.assertIn("<Response><Message>", text)
        self.assertIn("Tomorrow (Sun 13 Dec)", text)
        self.assertIn("Salt flush on Sat 19 Dec", text)

    @mock.patch("irrigation.fetch_et0", return_value=FORECAST)
    def test_help(self, fetch):
        text = self.send("hi").get_data(as_text=True)
        self.assertIn("Send PLAN", text)
        fetch.assert_not_called()

    @mock.patch("irrigation.fetch_et0", side_effect=OSError("offline"))
    def test_weather_down(self, _):
        r = self.send("plan")
        self.assertEqual(r.status_code, 200)
        self.assertIn("not reachable", r.get_data(as_text=True))

    @mock.patch("irrigation.fetch_et0", return_value=FORECAST)
    def test_forecast_cached(self, fetch):
        self.send("plan")
        self.send("plan")
        self.assertEqual(fetch.call_count, 1)

    def test_missing_tomorrow(self):
        forecast = [FORECAST[0], ("2026-12-13", None, None)] + FORECAST[2:]
        self.assertIn("no weather forecast for tomorrow", bot.plan_message(bot.DEMO_FARM, forecast))

    def test_too_salty(self):
        farm = bot.ir.Farm(lat=0, lon=0, palms=1, well_ec=80.0)
        self.assertIn("too salty", bot.plan_message(farm, FORECAST))


class SignatureTest(unittest.TestCase):
    URL = "https://example.test/whatsapp"

    def sign(self, params, token="secret"):
        data = self.URL + "".join(k + params[k] for k in sorted(params))
        return base64.b64encode(hmac.new(token.encode(), data.encode(), hashlib.sha1).digest()).decode()

    @mock.patch("irrigation.fetch_et0", return_value=FORECAST)
    def test_signature_checked_when_token_set(self, _):
        client = bot.app.test_client()
        params = {"Body": "plan", "From": "whatsapp:+971500000000"}
        with mock.patch.dict(os.environ, {"TWILIO_AUTH_TOKEN": "secret", "PUBLIC_URL": self.URL}):
            good = client.post("/whatsapp", data=params, headers={"X-Twilio-Signature": self.sign(params)})
            bad = client.post("/whatsapp", data=params, headers={"X-Twilio-Signature": "wrong"})
        self.assertEqual(good.status_code, 200)
        self.assertEqual(bad.status_code, 403)


if __name__ == "__main__":
    unittest.main()
