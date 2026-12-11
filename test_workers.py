"""Farm workers who can't read: voice notes, picture cards, flags and 👍 (no network)."""

import os
from datetime import datetime
from unittest import mock

import bot
import conversation as c
import db
import media
import scheduler
import texts
from _testenv import FORECAST, EnvTestCase, text_of

OWNER = "whatsapp:+971500000001"
WORKER = "whatsapp:+971501234567"
EVENING = datetime(2026, 12, 12, 18, 5, tzinfo=scheduler.UAE)


def register_owner(lang="1"):
    for text, kw in [("hi", {}), (lang, {}), ("", {"lat": 23.13, "lon": 53.77}),
                     ("200", {}), ("2", {}), ("30", {}), ("20", {}), ("8", {})]:
        c.handle(OWNER, text, **kw)


@mock.patch("irrigation.fetch_et0", return_value=FORECAST)
class Workers(EnvTestCase):
    def setUp(self):
        super().setUp()
        with mock.patch("irrigation.fetch_et0", return_value=FORECAST):
            register_owner()

    def spoken(self):
        return [call[0][0] for call in self.synthesize.call_args_list]

    def test_owner_adds_worker_local_number(self, _):
        self.assertIn("Added +971501234567", text_of(c.handle(OWNER, "WORKER 050 123 4567")))
        self.assertEqual(db.get_worker(WORKER)["farm_phone"], OWNER)
        self.assertIn("+971501234567", text_of(c.handle(OWNER, "workers")))

    def test_worker_picks_language_with_flag(self, _):
        c.handle(OWNER, "worker 0501234567")
        prompt = c.handle(WORKER, "👋")
        self.assertIn("🇵🇰", prompt[0].text)
        self.assertEqual([p.media.suffix for p in prompt[1:]], [".mp3", ".mp3"])   # Urdu + Arabic voice
        self.assertIn("پاکستان کا جھنڈا", " ".join(self.spoken()))

        reply = c.handle(WORKER, "🇵🇰")
        self.assertEqual(db.get_worker(WORKER)["lang"], "ur")
        kinds = [p.media.suffix for p in reply if p.media]
        self.assertEqual(kinds, [".mp3", ".png", ".mp3"])   # welcome voice, card, plan voice
        self.assertIn("کل، اتوار کو", self.spoken()[-1])

    def test_owner_can_set_worker_language(self, _):
        c.handle(OWNER, "worker 0501234567 arabic")
        reply = c.handle(WORKER, "hello")
        self.assertTrue(any(p.media and p.media.suffix == ".png" for p in reply))
        self.assertIn("غداً، يوم الأحد", self.spoken()[-1])

    def test_thumbs_up_and_anything_else(self, _):
        c.handle(OWNER, "worker 0501234567 🇵🇰")
        thanks = c.handle(WORKER, "👍🏽")
        self.assertEqual(len(thanks), 1)
        self.assertIn("شکریہ", self.spoken()[-1])
        voice_note = c.handle(WORKER, "", media_type="audio/ogg")   # they send a voice note
        self.assertTrue(any(p.media and p.media.suffix == ".png" for p in voice_note))

    def test_evening_goes_to_owner_and_ready_workers(self, _):
        c.handle(OWNER, "worker 0501234567 urdu")
        c.handle(OWNER, "worker 0509999999")            # hasn't picked a language yet
        sent = {}
        scheduler.send_daily(EVENING, send=lambda to, parts: sent.update({to: parts}) or "sent")
        self.assertEqual(set(sent), {OWNER, WORKER})
        self.assertIn("کل (اتوار 13/12)", text_of(sent[WORKER]))
        self.assertEqual(sent[WORKER][-1].media.suffix, ".mp3")

    def test_remove_worker(self, _):
        c.handle(OWNER, "worker 0501234567")
        self.assertIn("Removed", text_of(c.handle(OWNER, "remove 0501234567")))
        self.assertIsNone(db.get_worker(WORKER))

    def test_worker_who_messaged_first(self, _):
        c.handle(WORKER, "hi")                          # starts owner setup by mistake
        self.assertIn("Added", text_of(c.handle(OWNER, "worker 0501234567")))
        self.assertIsNone(db.get_farm(WORKER))

    def test_cannot_add_real_owner_or_self(self, _):
        self.assertIn("doesn't look like", text_of(c.handle(OWNER, "worker 0500000001")))
        self.assertIn("doesn't look like", text_of(c.handle(OWNER, "worker abc")))


class Helpers(EnvTestCase):
    def test_phone_numbers(self):
        self.assertEqual(c.phone_from_text("050 123 4567"), WORKER)
        self.assertEqual(c.phone_from_text("+971501234567"), WORKER)
        self.assertEqual(c.phone_from_text("00971501234567"), WORKER)
        self.assertIsNone(c.phone_from_text("123"))

    def test_arabic_minutes_grammar(self):
        self.assertEqual(texts.minutes(1, "ar"), "دقيقة واحدة")
        self.assertEqual(texts.minutes(2, "ar"), "دقيقتان")
        self.assertEqual(texts.minutes(8, "ar"), "8 دقائق")
        self.assertEqual(texts.minutes(41, "ar"), "41 دقيقة")

    def test_card_is_png(self):
        a = {"date": "2026-12-13", "minutes": 8.2, "is_flush_day": False, "flush_date": "2026-12-19",
             "flush_total_min": 41, "week": [{"date": "2026-12-13", "minutes": 8.2, "is_flush": False},
                                              {"date": "2026-12-19", "minutes": 41, "is_flush": True}]}
        path = media.card(a)
        self.assertEqual(path.read_bytes()[:4], b"\x89PNG")
        self.assertEqual(media.card(a), path)            # cached

    def test_public_url_from_webhook(self):
        os.environ["PUBLIC_URL"] = "https://x.ngrok-free.dev/whatsapp"
        self.assertEqual(media.public_url(media.media_dir() / "a.mp3"), "https://x.ngrok-free.dev/media/a.mp3")

    def test_twiml_with_media(self):
        os.environ["PUBLIC_URL"] = "https://x.test/whatsapp"
        xml = bot.twiml([c.Part("hi", media.media_dir() / "c.png"),
                         c.Part(media=media.media_dir() / "v.mp3")]).get_data(as_text=True)
        self.assertEqual(xml.count("<Message>"), 2)
        self.assertIn("<Body>hi</Body><Media>https://x.test/media/c.png</Media>", xml)

    def test_media_dropped_without_public_url(self):
        xml = bot.twiml([c.Part(media=media.media_dir() / "v.mp3")]).get_data(as_text=True)
        self.assertNotIn("<Message>", xml)
