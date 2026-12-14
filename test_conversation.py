"""Setup chat and commands (no network). Run with:  py -m unittest -v"""

from unittest import mock

import conversation as c
import db
from _testenv import FORECAST, EnvTestCase, text_of


def txt(*args, **kw):
    return text_of(c.handle(*args, **kw))

PHONE = "whatsapp:+971500000001"


@mock.patch("irrigation.fetch_et0", return_value=FORECAST)
class SetupFlow(EnvTestCase):
    def say(self, text, **kw):
        return txt(PHONE, text, **kw)

    def setup_farm(self, lang="1", ec="8"):
        self.say("hi")
        self.say(lang)
        self.say("", lat=23.13, lon=53.77)
        self.say("200")
        self.say("2")
        self.say("30")      # 30 s for 10 L -> 20 L/min
        self.say("20")
        return self.say(ec)

    def test_full_setup_english(self, _):
        self.assertIn("Choose your language", self.say("hello"))
        self.assertIn("Where is your farm", self.say("1"))
        self.assertIn("How many palm", self.say("", lat=23.13, lon=53.77))
        self.assertIn("How do you water", self.say("200"))
        self.assertIn("bucket test", self.say("2"))
        self.assertIn("usually run", self.say("30"))
        self.assertIn("EC (salt) meter", self.say("20"))
        reply = self.say("8")
        self.assertIn("Setup complete", reply)
        self.assertIn("Salt reading saved: 8.0", reply)
        self.assertIn("Tomorrow (Sun 13/12)", reply)

        farm = db.get_farm(PHONE)
        self.assertEqual(farm["step"], "done")
        self.assertEqual((farm["palms"], farm["method"]), (200, "bubbler"))
        self.assertAlmostEqual(farm["pump_l_per_min"], 20.0)

    def test_arabic_with_arabic_digits(self, _):
        reply = self.setup_farm(lang="2", ec="٨")
        self.assertIn("تم التسجيل", reply)
        self.assertIn("غداً (الأحد 13/12)", reply)
        self.assertEqual(db.get_farm(PHONE)["palms"], 200)

    def test_urdu(self, _):
        self.assertIn("کل (اتوار 13/12)", self.setup_farm(lang="3"))

    def test_location_typed(self, _):
        self.say("hi"); self.say("1")
        self.assertIn("How many palm", self.say("23.13, 53.77"))
        self.assertAlmostEqual(db.get_farm(PHONE)["lon"], 53.77)

    def test_bad_inputs_repeat_question(self, _):
        self.say("hi")
        self.assertIn("Choose your language", self.say("x"))
        self.say("1")
        self.assertIn("didn't get a location", self.say("my farm"))
        self.say("", lat=23.1, lon=53.7)
        self.assertIn("just a number", self.say("many"))
        self.say("200")
        self.assertIn("How do you water", self.say("sprinkler"))

    def test_skip_ec_uses_default(self, _):
        reply = self.setup_farm(ec="skip")
        self.assertIn("typical Liwa value of 8.0", reply)
        self.assertEqual(db.get_farm(PHONE)["ec_is_default"], 1)

    def test_microsiemens_converted(self, _):
        self.setup_farm(ec="7500")
        self.assertEqual(db.get_farm(PHONE)["well_ec"], 7.5)


@mock.patch("irrigation.fetch_et0", return_value=FORECAST)
class Commands(EnvTestCase):
    def setUp(self):
        super().setUp()
        with mock.patch("irrigation.fetch_et0", return_value=FORECAST):
            for text, kw in [("hi", {}), ("1", {}), ("", {"lat": 23.13, "lon": 53.77}),
                             ("200", {}), ("2", {}), ("30", {}), ("20", {}), ("8", {})]:
                txt(PHONE, text, **kw)

    def test_plan(self, _):
        reply = txt(PHONE, "PLAN")
        self.assertIn("Tomorrow (Sun 13/12)", reply)
        self.assertIn("Next salt flush: Sat 19/12", reply)
        self.assertIn("Send 👍", reply)

    def test_new_ec_reading(self, _):
        self.assertIn("Salt reading saved: 4.0", txt(PHONE, "EC 4"))
        self.assertEqual(db.get_farm(PHONE)["well_ec"], 4.0)

    def test_saved(self, _):
        self.assertIn("liters", txt(PHONE, "saved"))

    def test_done_and_help_and_unknown(self, _):
        self.assertIn("Thank you", txt(PHONE, "done"))
        self.assertIn("PLAN", txt(PHONE, "help"))
        self.assertIn("didn't understand", txt(PHONE, "what?"))

    def test_reset(self, _):
        self.assertIn("Choose your language", txt(PHONE, "reset"))
        self.assertIsNone(db.get_farm(PHONE)["palms"])

    def test_language_change_keeps_farm(self, _):
        txt(PHONE, "language")
        self.assertIn("خطة", txt(PHONE, "2"))
        self.assertIn("غداً", txt(PHONE, "خطة"))

    def test_weather_down(self, fetch):
        c.advice._forecast_cache.clear()
        fetch.side_effect = OSError("offline")
        self.assertIn("not reachable", txt(PHONE, "plan"))

    def test_messages_logged(self, _):
        txt(PHONE, "plan")
        log = db.report()["messages"]
        self.assertEqual(log[-2]["direction"], "in")
        self.assertEqual(log[-1]["direction"], "out")


@mock.patch("irrigation.fetch_et0", return_value=FORECAST)
class PlanMedia(EnvTestCase):
    def test_plan_has_picture_and_voice(self, _):
        for text, kw in [("hi", {}), ("1", {}), ("", {"lat": 23.13, "lon": 53.77}),
                         ("200", {}), ("2", {}), ("30", {}), ("20", {}), ("8", {})]:
            c.handle(PHONE, text, **kw)
        parts = c.handle(PHONE, "plan")
        self.assertEqual(len(parts), 2)
        self.assertTrue(parts[0].text and parts[0].media.suffix == ".png")
        self.assertEqual(parts[1].media.suffix, ".mp3")
        spoken = self.synthesize.call_args[0][0]
        self.assertIn("Tomorrow, Sunday, run the pump for", spoken)
        self.assertIn("thumbs up", spoken)

    def test_voice_down_falls_back_to_text(self, _):
        self.synthesize.side_effect = OSError("no internet")
        for text, kw in [("hi", {}), ("1", {}), ("", {"lat": 23.13, "lon": 53.77}),
                         ("200", {}), ("2", {}), ("30", {}), ("20", {}), ("8", {})]:
            c.handle(PHONE, text, **kw)
        parts = c.handle(PHONE, "plan")
        self.assertFalse(any(p.media and p.media.suffix == ".mp3" for p in parts))   # no voice...
        self.assertIn("Tomorrow", parts[0].text)                                      # ...but the plan is there
