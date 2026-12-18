"""CHECK: the year-to-year comparison and the chat around it (no network)."""

import random
import struct
from datetime import date
from io import BytesIO
from pathlib import Path
from unittest import mock

from PIL import Image

import conversation as c
import db
import satellite as sat
import telegram
from _testenv import FORECAST, EnvTestCase, text_of

N = sat.GRID
OWNER = "telegram:42"


def grids(value, n=8, noise=0.02, seed=1):
    """n images; value(x, y) gives the greenness at a point."""
    rnd = random.Random(seed)
    return [[value(i % N, i // N) + rnd.uniform(-noise, noise) for i in range(N * N)] for _ in range(n)]


def faded_corner(x, y):
    return 0.15 if x < 9 and y > 20 else 0.40


def palms(x, y):
    return 0.08 if 12 <= x <= 13 else 0.42      # a road runs through the farm


class Compare(EnvTestCase):
    def test_faded_corner_is_found(self):
        result, (x, y, _) = sat.compare(grids(faded_corner), grids(lambda x, y: 0.4, seed=2))
        self.assertEqual((result.kind, result.zone), ("look", "sw"))
        self.assertAlmostEqual(result.drop_pct, 51, delta=3)      # the patch covers 81 of the zone's 100 points
        self.assertLess(abs(x - 4.5 / N) + abs(y - 25.5 / N), 0.06)

    def test_road_that_was_always_there_is_ignored(self):
        self.assertEqual(sat.compare(grids(palms), grids(palms, seed=2))[0].kind, "steady")

    def test_whole_farm_paler(self):
        result, spot = sat.compare(grids(lambda x, y: 0.3), grids(lambda x, y: 0.4, seed=2))
        self.assertEqual((result.kind, result.drop_pct, spot), ("paler", 25, None))

    def test_a_few_odd_images_do_not_warn(self):
        new = grids(lambda x, y: 0.4)
        for i in (0, 2, 4):                     # cloud shadow in three of eight images
            new[i] = grids(faded_corner, n=1)[0]
        self.assertEqual(sat.compare(new, grids(lambda x, y: 0.4, seed=2))[0].kind, "steady")

    def test_bare_sand_is_not_judged(self):
        self.assertEqual(sat.compare(grids(lambda x, y: 0.05), grids(lambda x, y: 0.05))[0].kind, "not_green")

    def test_missing_pixels(self):
        new = grids(faded_corner)
        new[0] = [None] * (N * N)
        self.assertEqual(sat.compare(new, grids(lambda x, y: 0.4, seed=2))[0].kind, "look")


def npy(values, descr="<f4"):
    header = f"{{'descr': '{descr}', 'fortran_order': False, 'shape': (1, {N}, {N}), }}".encode()
    return (b"\x93NUMPY\x01\x00" + struct.pack("<H", len(header)) + header
            + struct.pack(f"<{len(values)}{'f' if descr == '<f4' else 'd'}", *values))


class Service(EnvTestCase):
    """The whole check against a fake satellite service."""

    def fetch(self, url, body=None):
        if body:
            end = body["datetime"].split("/")[1][:10]
            year, month = end[:4], end[5:7]
            features = [{"id": f"S-{year}-{d}", "properties": {"datetime": f"{year}-{month}-{d:02}T06:00:00Z",
                                                              "s2:processing_baseline": "05.11"}} for d in range(1, 12)]
            return sat.json.dumps({"features": features}).encode()
        self.urls.append(url)
        if ".npy" in url:
            return npy(grids(faded_corner if "S-2026" in url else (lambda x, y: 0.4), n=1)[0])
        out = BytesIO()
        Image.new("RGB", (20, 20), (90, 120, 60)).save(out, "PNG")
        return out.getvalue()

    def setUp(self):
        super().setUp()
        self.urls = []
        p = mock.patch("satellite._fetch", side_effect=self.fetch)
        p.start()
        self.addCleanup(p.stop)

    def test_check_gives_spot_and_picture(self):
        r = sat.check(23.1, 53.7, 400, date(2026, 12, 18))
        self.assertEqual((r.kind, r.zone, r.newest), ("look", "sw", "2026-12-11"))
        self.assertTrue(r.lat < 23.1 and r.lon < 53.7)          # south-west of the pin
        self.assertTrue(r.picture.exists())
        # Newer images need the brightness correction, or everything looks faded
        self.assertTrue(all("-2000" in u for u in self.urls if ".npy" in u))

    def test_small_farm(self):
        self.assertEqual(sat.check(23.1, 53.7, 30, date(2026, 12, 18)).kind, "small")

    def test_too_few_images(self):
        with mock.patch("satellite.scenes", return_value=[]):
            with self.assertRaises(sat.NoImages):
                sat.check(23.1, 53.7, 400, date(2026, 12, 18))
            with self.assertRaises(sat.NoImages):
                sat.preview(23.1, 53.7, 400, date(2026, 12, 18))

    def test_npy_formats(self):
        values = [0.25] * (N * N)
        self.assertEqual(sat.parse_npy(npy(values))[:2], [0.25, 0.25])
        self.assertEqual(sat.parse_npy(npy(values, "<f8"))[:2], [0.25, 0.25])
        self.assertIsNone(sat.parse_npy(npy([0.0] + values[1:]))[0])


@mock.patch("irrigation.fetch_et0", return_value=FORECAST)
class Chat(EnvTestCase):
    def setUp(self):
        super().setUp()
        db.create_farm(OWNER)
        db.update_farm(OWNER, lang="en", step="done", lat=23.1, lon=53.7, palms=400, method="bubbler",
                       pump_l_per_min=10, usual_minutes_per_day=30, well_ec=8)
        self.preview = mock.patch("satellite.preview", return_value=Path("p.png")).start()
        self.check = mock.patch("satellite.check").start()
        self.addCleanup(mock.patch.stopall)

    def test_check_asks_first_then_answers(self, _):
        [part] = c.handle(OWNER, "CHECK")
        self.assertIn("Is this your farm?", part.text)
        self.assertEqual([b[1] for b in part.buttons], ["Yes, check it", "No, move it"])
        self.check.assert_not_called()
        self.check.return_value = sat.Result("look", 54, "sw", 23.0991, 53.6989, 30, "2026-12-16", Path("r.png"))
        [part] = c.handle(OWNER, "Yes, check it")
        self.assertIn("south-west corner", part.text)
        self.assertIn("about 55% less green", part.text)
        self.assertIn("q=23.0991,53.6989", part.text)
        self.assertEqual(part.media, Path("r.png"))

    def test_every_answer_fits_every_language(self, _):
        for lang, buttons in c.CHECK_BUTTONS.items():
            db.update_farm(OWNER, lang=lang)
            self.assertIn(c.normalize(buttons[0][1]).lower(), c.CHECK_YES)
            self.assertIn(c.normalize(buttons[1][1]).lower(), c.CHECK_NO)
            self.assertTrue(all(len(title) <= 20 for _, title in buttons))       # WhatsApp's limit
            for kind in ("look", "paler", "steady", "small", "not_green"):
                for zone in sat.ZONES:
                    self.check.return_value = sat.Result(kind, 30, zone, 23.12345, 53.12345)
                    reply = text_of(c.handle(OWNER, buttons[0][1]))
                    self.assertTrue(reply and "{" not in reply)
                    self.assertLess(len(reply), 1000)                             # Telegram caption limit

    def test_moving_the_farm(self, _):
        self.assertIn("middle of your palms", text_of(c.handle(OWNER, "No, move it")))
        c.handle(OWNER, "", lat=23.15, lon=53.76)
        self.assertEqual((db.get_farm(OWNER)["lat"], db.get_farm(OWNER)["lon"]), (23.15, 53.76))
        c.handle(OWNER, "23.16, 53.77")
        self.assertEqual(db.get_farm(OWNER)["lat"], 23.16)
        self.assertEqual(db.get_farm(OWNER)["palms"], 400)
        self.assertEqual(self.preview.call_count, 2)

    def test_satellite_down(self, _):
        self.preview.side_effect = self.check.side_effect = sat.NoImages("x")
        self.assertIn("clear satellite pictures", text_of(c.handle(OWNER, "check")))
        self.assertIn("clear satellite pictures", text_of(c.handle(OWNER, "yes")))

    def test_telegram_command(self, _):
        item = telegram.parse_update({"message": {"chat": {"id": 42, "type": "private"}, "text": "/check"}})
        self.assertIn("Is this your farm?", text_of(c.handle(**item)))
