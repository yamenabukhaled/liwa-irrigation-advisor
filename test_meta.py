"""Meta WhatsApp Cloud API: webhook parsing, signatures, sending (no network)."""

import hashlib
import hmac
import io
import json
import os
from unittest import mock
from urllib.error import HTTPError

import bot
import conversation as c
import media
import messaging
import meta
from _testenv import FORECAST, EnvTestCase
from messaging import Part

bot.app.logger.disabled = True
WA = "971500000001"
PHONE = "whatsapp:+971500000001"


def webhook(*messages, statuses=False):
    value = {"messaging_product": "whatsapp", "messages": list(messages)}
    if statuses:
        value = {"messaging_product": "whatsapp", "statuses": [{"id": "x", "status": "read"}]}
    return {"object": "whatsapp_business_account",
            "entry": [{"id": "1", "changes": [{"field": "messages", "value": value}]}]}


def msg(kind, mid="wamid.1", **content):
    return {"from": WA, "id": mid, "timestamp": "1", "type": kind, **content}


def ok_response(payload):
    r = mock.MagicMock()
    r.__enter__.return_value.read.return_value = json.dumps(payload).encode()
    return r


class Parse(EnvTestCase):
    def test_text(self):
        [m] = meta.parse_webhook(webhook(msg("text", text={"body": "hi"})))
        self.assertEqual((m["phone"], m["body"]), (PHONE, "hi"))

    def test_location(self):
        [m] = meta.parse_webhook(webhook(msg("location", location={"latitude": 23.1, "longitude": 53.7})))
        self.assertEqual((m["lat"], m["lon"]), (23.1, 53.7))

    def test_button_tap_arrives_as_title(self):
        tap = msg("interactive", interactive={"type": "button_reply",
                                              "button_reply": {"id": "done", "title": "👍"}})
        self.assertEqual(meta.parse_webhook(webhook(tap))[0]["body"], "👍")

    def test_reaction(self):
        self.assertEqual(meta.parse_webhook(webhook(msg("reaction", reaction={"emoji": "👍"})))[0]["body"], "👍")
        self.assertEqual(meta.parse_webhook(webhook(msg("reaction", reaction={"emoji": ""}))), [])

    def test_voice_note(self):
        [m] = meta.parse_webhook(webhook(msg("audio", audio={"mime_type": "audio/ogg; codecs=opus", "id": "1"})))
        self.assertTrue(m["media_type"].startswith("audio/ogg"))

    def test_status_updates_ignored(self):
        self.assertEqual(meta.parse_webhook(webhook(statuses=True)), [])


class Webhook(EnvTestCase):
    def setUp(self):
        super().setUp()
        self.client = bot.app.test_client()
        bot._seen_ids.clear()
        while not bot._inbox.empty():
            bot._inbox.get()

    def test_verify(self):
        os.environ["META_VERIFY_TOKEN"] = "abc"
        ok = self.client.get("/meta?hub.mode=subscribe&hub.verify_token=abc&hub.challenge=42")
        bad = self.client.get("/meta?hub.mode=subscribe&hub.verify_token=no&hub.challenge=42")
        self.assertEqual(ok.get_data(as_text=True), "42")
        self.assertEqual(bad.status_code, 403)

    def test_verify_refused_without_token_configured(self):
        self.assertEqual(self.client.get("/meta?hub.mode=subscribe&hub.verify_token=&hub.challenge=1").status_code, 403)

    def test_signature(self):
        os.environ["META_APP_SECRET"] = "s3cret"
        raw = json.dumps(webhook(msg("text", text={"body": "hi"}))).encode()
        good = "sha256=" + hmac.new(b"s3cret", raw, hashlib.sha256).hexdigest()
        headers = {"Content-Type": "application/json"}
        self.assertEqual(self.client.post("/meta", data=raw, headers={**headers, "X-Hub-Signature-256": good}).status_code, 200)
        self.assertEqual(self.client.post("/meta", data=raw, headers={**headers, "X-Hub-Signature-256": "sha256=0"}).status_code, 403)

    def test_queued_once_even_if_delivered_twice(self):
        body = webhook(msg("text", text={"body": "hi"}))
        self.client.post("/meta", json=body)
        self.client.post("/meta", json=body)
        self.assertEqual(bot._inbox.qsize(), 1)

    @mock.patch("irrigation.fetch_et0", return_value=FORECAST)
    def test_reply_goes_out_through_meta(self, _):
        os.environ["WHATSAPP_PROVIDER"] = "meta"
        self.client.post("/meta", json=webhook(msg("text", text={"body": "hi"})))
        with mock.patch("meta.send", return_value="sent wamid.9") as send:
            self.assertEqual(bot.process_meta_message(bot._inbox.get()), "sent wamid.9")
        to, part = send.call_args[0]
        self.assertEqual(to, PHONE)
        self.assertIn("Choose your language", part.text)
        self.assertEqual([t for _, t in part.buttons], ["English", "العربية", "اردو"])


class Sending(EnvTestCase):
    def setUp(self):
        super().setUp()
        os.environ.update(META_ACCESS_TOKEN="tok", META_PHONE_NUMBER_ID="123", META_API_VERSION="v25.0")
        meta._media_ids.clear()
        self.png = media.media_dir() / "card-x.png"
        self.png.write_bytes(b"\x89PNG")
        self.mp3 = media.media_dir() / "voice-x.mp3"
        self.mp3.write_bytes(b"mp3")

    def test_text_payload(self):
        p = meta.message_payload(PHONE, Part("hello"))
        self.assertEqual(p, {"messaging_product": "whatsapp", "to": WA, "type": "text", "text": {"body": "hello"}})

    def test_picture_with_caption_and_voice(self):
        with mock.patch("meta.upload", side_effect=lambda path: "id-" + path.suffix):
            img = meta.message_payload(PHONE, Part("plan", self.png))
            audio = meta.message_payload(PHONE, Part(media=self.mp3))
        self.assertEqual(img["image"], {"id": "id-.png", "caption": "plan"})
        self.assertEqual(audio["audio"], {"id": "id-.mp3"})

    def test_buttons_with_picture_header(self):
        with mock.patch("meta.upload", return_value="IMG"):
            p = meta.message_payload(PHONE, Part("plan", self.png, buttons=[("done", "👍")]))
        self.assertEqual(p["type"], "interactive")
        self.assertEqual(p["interactive"]["header"], {"type": "image", "image": {"id": "IMG"}})
        self.assertEqual(p["interactive"]["action"]["buttons"][0]["reply"], {"id": "done", "title": "👍"})

    def test_send_and_upload(self):
        responses = [ok_response({"id": "MEDIA1"}), ok_response({"messages": [{"id": "wamid.5"}]})]
        with mock.patch("meta.urlopen", side_effect=responses) as urlopen:
            self.assertEqual(meta.send(PHONE, Part(media=self.mp3)), "sent wamid.5")
        upload_req, send_req = [call[0][0] for call in urlopen.call_args_list]
        self.assertTrue(upload_req.full_url.endswith("/v25.0/123/media"))
        self.assertIn(b'name="messaging_product"', upload_req.data)
        self.assertIn(b"audio/mpeg", upload_req.data)
        self.assertEqual(json.loads(send_req.data)["audio"], {"id": "MEDIA1"})
        self.assertEqual(send_req.get_header("Authorization"), "Bearer tok")
        # second send of the same file reuses the upload
        with mock.patch("meta.urlopen", return_value=ok_response({"messages": [{"id": "wamid.6"}]})) as urlopen:
            meta.send(PHONE, Part(media=self.mp3))
        self.assertEqual(urlopen.call_count, 1)

    def test_meta_error_reported(self):
        body = io.BytesIO(json.dumps({"error": {"code": 131047, "message": "Re-engagement message"}}).encode())
        err = HTTPError("u", 400, "Bad Request", {}, body)
        with mock.patch("meta.urlopen", side_effect=err):
            status = meta.send(PHONE, Part("hi"))
        self.assertTrue(status.startswith("error 400 131047"))

    def test_dry_run_without_settings(self):
        os.environ.pop("META_ACCESS_TOKEN")
        with mock.patch("builtins.print"):
            self.assertEqual(meta.send(PHONE, Part("hi")), "dry-run")

    def test_messaging_dispatches_to_meta(self):
        os.environ["WHATSAPP_PROVIDER"] = "meta"
        with mock.patch("meta.send", return_value="sent w") as send:
            messaging.send_parts(PHONE, [Part("a"), Part()])
        self.assertEqual(send.call_count, 1)    # empty parts are skipped


@mock.patch("irrigation.fetch_et0", return_value=FORECAST)
class Buttons(EnvTestCase):
    def test_setup_questions_have_buttons(self, _):
        self.assertEqual(len(c.handle(PHONE, "hi")[0].buttons), 3)
        c.handle(PHONE, "English")                       # tapped button title
        c.handle(PHONE, "", lat=23.13, lon=53.77)
        method_q = c.handle(PHONE, "200")[0]
        self.assertEqual([t for _, t in method_q.buttons], ["Flood", "Bubbler", "Drip"])
        c.handle(PHONE, "Bubbler")
        c.handle(PHONE, "30")
        ec_q = c.handle(PHONE, "20")[0]
        self.assertEqual(ec_q.buttons, [("skip", "Skip")])
        plan = c.handle(PHONE, "Skip")
        self.assertIn(("done", "👍"), plan[1].buttons)

    def test_worker_flag_buttons(self, _):
        for text, kw in [("hi", {}), ("1", {}), ("", {"lat": 23.13, "lon": 53.77}),
                         ("200", {}), ("2", {}), ("30", {}), ("20", {}), ("8", {})]:
            c.handle(PHONE, text, **kw)
        c.handle(PHONE, "worker 0501234567")
        prompt = c.handle("whatsapp:+971501234567", "👋")
        self.assertEqual([t for _, t in prompt[0].buttons], ["🇵🇰 اردو", "🇦🇪 العربية"])
        reply = c.handle("whatsapp:+971501234567", "🇦🇪 العربية")   # tapped
        self.assertTrue(any(p.media and p.media.suffix == ".png" for p in reply))


@mock.patch("irrigation.fetch_et0", return_value=FORECAST)
class OptionalBucketTest(EnvTestCase):
    def setup_until_bucket(self):
        for text, kw in [("hi", {}), ("English", {}), ("", {"lat": 23.13, "lon": 53.77}),
                         ("200", {}), ("Bubbler", {})]:
            reply = c.handle(PHONE, text, **kw)
        return reply[0]

    def test_dont_know_uses_typical_flow_and_says_so(self, _):
        self.assertEqual(self.setup_until_bucket().buttons, [("dont_know", "Don't know")])
        self.assertIn("typical flow for bubblers", c.handle(PHONE, "Don't know")[0].text)
        c.handle(PHONE, "30")
        plan = c.handle(PHONE, "Skip")
        farm = c.db.get_farm(PHONE)
        self.assertEqual((farm["pump_l_per_min"], farm["flow_is_default"]), (c.TYPICAL_FLOW["bubbler"], 1))
        self.assertIn("estimates until you do the bucket test", plan[1].text)

    def test_bucket_command_replaces_estimate(self, _):
        self.setup_until_bucket()
        for text in ("Don't know", "30", "Skip"):
            c.handle(PHONE, text)
        reply = c.handle(PHONE, "bucket 40")
        self.assertIn("15.0 liters per minute", reply[0].text)
        self.assertNotIn("estimates", reply[1].text)
        self.assertEqual(c.db.get_farm(PHONE)["flow_is_default"], 0)

    def test_arabic_bucket_command(self, _):
        self.setup_until_bucket()
        for text in ("Don't know", "30", "Skip", "language", "العربية"):
            c.handle(PHONE, text)
        self.assertIn("تم حفظ اختبار الدلو", c.handle(PHONE, "دلو ٤٠")[0].text)

    def test_old_database_gets_new_column(self, _):
        import sqlite3
        conn = sqlite3.connect(os.environ["DB_PATH"])
        conn.executescript("DROP TABLE IF EXISTS farms; CREATE TABLE farms (phone TEXT PRIMARY KEY, lang TEXT, step TEXT, "
                           "lat REAL, lon REAL, palms INTEGER, method TEXT, pump_l_per_min REAL, "
                           "usual_minutes_per_day REAL, well_ec REAL, ec_is_default INTEGER NOT NULL DEFAULT 0, "
                           "created_at TEXT, updated_at TEXT)")
        conn.close()
        c.db.create_farm(PHONE)
        self.assertEqual(c.db.get_farm(PHONE)["flow_is_default"], 0)


class DeliveryStatusTest(EnvTestCase):
    def test_failure_reason_is_shown(self):
        st = [{"status": "failed", "recipient_id": "971500000001",
               "errors": [{"code": 131031, "title": "Business Account locked"}]}, {"status": "read"}]
        lines = meta.delivery_statuses({"entry": [{"changes": [{"value": {"statuses": st}}]}]})
        self.assertIn("131031", lines[0])
        self.assertNotIn("971500000001", lines[0])
        self.assertEqual(lines[1], "delivery: read")
