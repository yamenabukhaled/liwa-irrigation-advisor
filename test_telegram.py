import os
import unittest
from unittest import mock

import advice
import conversation
import messaging
import telegram
from _testenv import FORECAST, EnvTestCase


def update(uid, text=None, chat_type="private", **extra):
    msg = {"chat": {"id": 42, "type": chat_type}, **extra}
    if text is not None:
        msg["text"] = text
    return {"update_id": uid, "message": msg}


class TelegramTest(EnvTestCase):
    def setUp(self):
        super().setUp()
        os.environ["TELEGRAM_BOT_TOKEN"] = "123:secret"
        self.calls, self.inbox = [], []
        for target, kw in (("telegram._call", {"side_effect": self.fake_call}),
                           ("advice.get_forecast", {"return_value": FORECAST})):
            p = mock.patch(target, **kw)
            p.start()
            self.addCleanup(p.stop)

    def fake_call(self, method, fields, file=None, timeout=30):
        if method == "getUpdates":
            return self.inbox
        self.calls.append((method, fields, file))
        return {"message_id": len(self.calls)}

    def say(self, *texts):
        self.calls.clear()
        self.inbox = [update(i, x) if isinstance(x, str) else x for i, x in enumerate(texts, 10)]
        return telegram.poll_once(conversation.handle, 0)

    def test_full_setup_sends_card_and_voice(self):
        self.assertEqual(self.say("/start"), 11)
        self.assertEqual([b["text"] for b in self.calls[0][1]["reply_markup"]["keyboard"][0]],
                         ["English", "العربية", "اردو"])
        self.say("English", "23.14, 53.79", "120", "Flood", "30", "30", "4.5")
        self.assertEqual([c[0] for c in self.calls[-3:]], ["sendMessage", "sendPhoto", "sendVoice"])
        photo = self.calls[-2][1]
        self.assertEqual(photo["reply_markup"]["keyboard"][0][0]["text"][0], "👍")
        self.assertNotIn("reply_markup", self.calls[-1][1])   # the voice note must not clear the 👍 button
        self.say("👍")
        self.assertIn("Thank", self.calls[0][1]["text"])
        self.say("/reset")
        self.assertIn("keyboard", self.calls[0][1]["reply_markup"])

    def test_location_pin(self):
        self.say("/start", "English", update(12, location={"latitude": 23.1, "longitude": 53.7}))
        self.assertIn("palm", self.calls[-1][1]["text"])

    def test_old_buttons_are_cleared(self):
        self.say("/start", "English")
        self.assertEqual(self.calls[-1][1]["reply_markup"], {"remove_keyboard": True})

    def test_groups_and_other_updates_ignored(self):
        self.say(update(10, "hi", chat_type="group"), {"update_id": 11, "edited_message": {}})
        self.assertEqual(self.calls, [])

    def test_adding_workers_is_refused_clearly(self):
        self.say("/start", "English", "23.14, 53.79", "120", "Flood", "30", "30", "4.5", "WORKER 0501234567")
        self.assertIn("only works on WhatsApp", self.calls[-1][1]["text"])

    def test_one_crash_does_not_stop_the_rest(self):
        handle = mock.Mock(side_effect=[ValueError("x"), [messaging.Part("ok")]])
        self.inbox = [update(1, "a"), update(2, "b")]
        self.assertEqual(telegram.poll_once(handle, 0), 3)
        self.assertEqual(self.calls[0][1]["text"], "ok")

    def test_routed_by_address(self):
        self.assertEqual(messaging.send_parts("telegram:42", [messaging.Part("hi")]), "sent 1")
        self.assertEqual(messaging.send_parts("whatsapp:+971500000001", [messaging.Part("hi")]), "dry-run")

    def test_off_without_token(self):
        del os.environ["TELEGRAM_BOT_TOKEN"]
        self.assertIsNone(telegram.start(conversation.handle))


class NumberTest(unittest.TestCase):
    def test_arabic_digits_and_commas(self):
        for text, value in (("٤٫٥", 4.5), ("٤,٥", 4.5), ("٤،٥", 4.5), ("4,5", 4.5), ("١٢٠", 120),
                            ("1,200", 1200), ("١٬٢٠٠", 1200), ("EC ٩", 9)):
            self.assertEqual(conversation.first_number(conversation.normalize(text)), value, text)
        self.assertEqual(conversation.numbers(conversation.normalize("٢٣٫١٤، ٥٣٫٧٩")), [23.14, 53.79])


class TelegramErrorTest(EnvTestCase):
    def test_error_never_contains_the_token(self):
        os.environ["TELEGRAM_BOT_TOKEN"] = "123:secret"
        with mock.patch("telegram.urlopen", side_effect=OSError("no internet")):
            status = telegram.send("telegram:42", messaging.Part("hi"))
        self.assertTrue(status.startswith("error"))
        self.assertNotIn("secret", status)


if __name__ == "__main__":
    unittest.main()
