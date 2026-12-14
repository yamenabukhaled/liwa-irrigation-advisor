"""Webhook tests (no network). Run with:  py -m unittest -v"""

import base64
import hashlib
import hmac
import os
from unittest import mock

import bot
from _testenv import FORECAST, EnvTestCase

bot.app.logger.disabled = True
PHONE = "whatsapp:+971500000000"


@mock.patch("irrigation.fetch_et0", return_value=FORECAST)
class Webhook(EnvTestCase):
    def setUp(self):
        super().setUp()
        self.client = bot.app.test_client()

    def send(self, body="", **extra):
        return self.client.post("/whatsapp", data={"Body": body, "From": PHONE, **extra})

    def test_health(self, _):
        self.assertEqual(self.client.get("/").get_data(as_text=True), "ok")

    def test_first_message_asks_language(self, _):
        r = self.send("hi")
        self.assertEqual(r.status_code, 200)
        self.assertIn("<Response><Message><Body>Choose your language", r.get_data(as_text=True))

    def test_location_pin_fields(self, _):
        self.send("hi")
        self.send("1")
        text = self.send("", Latitude="23.13", Longitude="53.77").get_data(as_text=True)
        self.assertIn("How many palm", text)

    def test_missing_sender_rejected(self, _):
        self.assertEqual(self.client.post("/whatsapp", data={"Body": "hi"}).status_code, 400)

    def test_xml_escaped(self, _):
        self.assertNotIn("<b>", bot.twiml("<b>").get_data(as_text=True))


@mock.patch("irrigation.fetch_et0", return_value=FORECAST)
class Signature(EnvTestCase):
    URL = "https://example.test/whatsapp"

    def sign(self, params, token="secret"):
        data = self.URL + "".join(k + params[k] for k in sorted(params))
        return base64.b64encode(hmac.new(token.encode(), data.encode(), hashlib.sha1).digest()).decode()

    def test_signature_checked_when_token_set(self, _):
        os.environ.update(TWILIO_AUTH_TOKEN="secret", PUBLIC_URL=self.URL)
        client = bot.app.test_client()
        params = {"Body": "hi", "From": PHONE}
        good = client.post("/whatsapp", data=params, headers={"X-Twilio-Signature": self.sign(params)})
        bad = client.post("/whatsapp", data=params, headers={"X-Twilio-Signature": "wrong"})
        self.assertEqual(good.status_code, 200)
        self.assertEqual(bad.status_code, 403)
