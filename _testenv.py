"""Shared test setup: temporary database, no Twilio settings, no cached weather."""

import os
import tempfile
import unittest
from datetime import date, timedelta
from unittest import mock

import advice
import media


def forecast_from(start: str, days: int = 8, et0: float = 4.0) -> list:
    d0 = date.fromisoformat(start)
    return [((d0 + timedelta(i)).isoformat(), et0, 25) for i in range(days)]


FORECAST = forecast_from("2026-12-12")   # Sat 12 Dec ... Sat 19 Dec


class EnvTestCase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(tmp.cleanup)
        env = {k: v for k, v in os.environ.items()
               if not k.startswith("TWILIO_") and k not in {"PUBLIC_URL", "MEDIA_BASE_URL", "DAILY_SEND_HOUR", "WHATSAPP_PROVIDER"} and not k.startswith(("META_", "TELEGRAM_"))}
        env["DB_PATH"] = os.path.join(tmp.name, "test.db")
        env["MEDIA_DIR"] = os.path.join(tmp.name, "media")
        patcher = mock.patch.dict(os.environ, env, clear=True)
        patcher.start()
        self.addCleanup(patcher.stop)
        advice._forecast_cache.clear()
        # Fake voice service: writes a tiny file instead of calling edge-tts
        voice = mock.patch("media._synthesize", side_effect=lambda text, v, out: out.write_bytes(b"mp3"))
        self.synthesize = voice.start()
        self.addCleanup(voice.stop)


def text_of(parts) -> str:
    """All text in a reply (list of messaging.Part), joined."""
    return "\n".join(p.text for p in parts if p.text)
