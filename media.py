"""
Voice notes (edge-tts) and picture cards (Pillow) for farm workers who can't read.

Cards use only numbers, colours and icons, so they work in every language.
Files go to MEDIA_DIR and are served by bot.py at /media/<name>.
edge-tts is a free, unofficial Microsoft voice service: fine for the hackathon,
swap for Azure Speech (same voices) before a real launch.
"""

import asyncio
import hashlib
import math
from datetime import date
from pathlib import Path
from typing import Optional

from PIL import Image, ImageDraw, ImageFont

import config

VOICES = {"en": "en-GB-RyanNeural", "ar": "ar-AE-HamdanNeural", "ur": "ur-PK-AsadNeural"}

GREEN, BLUE, SAND = (46, 125, 50), (21, 101, 192), (250, 246, 238)
DARK, WHITE, GREY = (40, 40, 40), (255, 255, 255), (200, 196, 186)
MUTED = (130, 124, 112)


def media_dir() -> Path:
    d = Path(config.get("MEDIA_DIR", str(config.ROOT / "media")))
    d.mkdir(parents=True, exist_ok=True)
    return d


def public_url(path: Optional[Path]) -> Optional[str]:
    """URL Twilio can fetch, from MEDIA_BASE_URL or PUBLIC_URL (minus /whatsapp)."""
    if path is None:
        return None
    base = config.get("MEDIA_BASE_URL")
    if not base:
        webhook = config.get("PUBLIC_URL")
        if not webhook:
            return None
        base = webhook.rsplit("/whatsapp", 1)[0]
    return f"{base.rstrip('/')}/media/{path.name}"


# --- Voice --------------------------------------------------------------------

def _synthesize(text: str, voice: str, out: Path) -> None:
    import edge_tts
    asyncio.run(edge_tts.Communicate(text, voice).save(str(out)))


def speak(text: str, lang: str) -> Optional[Path]:
    """MP3 of text in the language's voice (cached). None if the voice service fails."""
    voice = VOICES.get(lang, VOICES["en"])
    out = media_dir() / f"voice-{hashlib.sha1(f'{voice}|{text}'.encode()).hexdigest()[:16]}.mp3"
    if out.exists():
        return out
    try:
        _synthesize(text, voice, out)
        return out
    except Exception as e:
        print(f"voice generation failed: {e}")
        out.unlink(missing_ok=True)
        return None


def warm_up() -> None:
    """
    Pre-generate the voice notes that never change (language prompt, welcome, thank you...),
    in the background at start-up, so replies stay well inside Twilio's 15-second limit.
    """
    import threading
    from texts import SPOKEN, say

    def run():
        for lang in SPOKEN:
            for key in ("lang_prompt", "welcome_worker", "thanks", "thumbs", "weather_down",
                        "no_forecast", "too_salty"):
                speak(say(lang, key), lang)
        print("voice notes ready")

    threading.Thread(target=run, daemon=True, name="voice-warm-up").start()


# --- Picture card ---------------------------------------------------------------

S = 2  # drawn at 2x then shrunk, for smooth edges


def _font(size: int):
    for name in ("arialbd.ttf", "DejaVuSans-Bold.ttf", "Arial Bold.ttf"):
        try:
            return ImageFont.truetype(name, size * S)
        except OSError:
            continue
    return ImageFont.load_default(size * S)


def _xy(*v):
    return [x * S for x in v]


def _centered(d: ImageDraw.ImageDraw, xy, text, size, fill):
    d.text(_xy(*xy), text, font=_font(size), fill=fill, anchor="mm")


def _drop(d, cx, cy, r, fill):
    """Teardrop: a circle with a pointed top. (cx, cy) is the circle's centre."""
    h = 2.1 * r                       # centre -> tip
    phi = math.acos(r / h)
    pts = [(cx, cy - h)]
    for i in range(41):
        a = phi + (2 * math.pi - 2 * phi) * i / 40
        pts.append((cx + r * math.sin(a), cy - r * math.cos(a)))
    d.polygon([(x * S, y * S) for x, y in pts], fill=fill)


def _line(d, a, b, color, w):
    d.line(_xy(*a, *b), fill=color, width=w * S)
    for x, y in (a, b):                # rounded ends
        d.ellipse(_xy(x - w / 2, y - w / 2, x + w / 2, y + w / 2), fill=color)


def _clock(d, cx, cy, r, color):
    w = max(3, round(r / 6))
    d.ellipse(_xy(cx - r, cy - r, cx + r, cy + r), outline=color, width=w * S)
    _line(d, (cx, cy), (cx, cy - r * 0.55), color, w)
    _line(d, (cx, cy), (cx + r * 0.4, cy), color, w)


def _salt(d, cx, cy, s, color):
    """Three small salt crystals in a pyramid."""
    k = s * 0.42
    for dx, dy in ((-s * 0.5, s * 0.45), (s * 0.5, s * 0.45), (0, -s * 0.45)):
        x, y = cx + dx, cy + dy
        d.polygon([(x * S, (y - k) * S), ((x + k) * S, y * S), (x * S, (y + k) * S), ((x - k) * S, y * S)],
                  fill=color)


def card(advice: dict) -> Optional[Path]:
    """
    1000x1000 PNG. Top: tomorrow's pump minutes, big, with a drop and a clock
    (blue with salt on flush day). Bottom: the next days, flush day in blue.
    Numbers and icons only, so it works for people who can't read.
    """
    key = repr(sorted((k, str(v)) for k, v in advice.items()))
    out = media_dir() / f"card-{hashlib.sha1(key.encode()).hexdigest()[:16]}-v2.png"
    if out.exists():
        return out
    try:
        img = Image.new("RGB", (1000 * S, 1000 * S), SAND)
        d = ImageDraw.Draw(img)
        flush = advice["is_flush_day"] and advice.get("flush_total_min")
        minutes = max(1, round(advice["flush_total_min"] if flush else advice["minutes"]))
        color = BLUE if flush else GREEN

        # Tomorrow panel
        d.rounded_rectangle(_xy(40, 40, 960, 600), radius=56 * S, fill=color)
        d.rounded_rectangle(_xy(380, 82, 620, 146), radius=32 * S, fill=WHITE)
        _centered(d, (500, 115), _date_label(advice["date"]), 42, color)
        _drop(d, 165, 360, 62, WHITE)
        _centered(d, (500, 350), str(minutes), 300 if minutes < 100 else 230, WHITE)
        _clock(d, 835, 350, 72, WHITE)
        if flush:
            _salt(d, 500, 535, 34, WHITE)

        # Next days
        week = advice.get("week", [])
        if week:
            gap, x = 14, 40
            w = (920 - gap * (len(week) - 1)) / len(week)
            for i, day in enumerate(week):
                x0, x1 = x + i * (w + gap), x + i * (w + gap) + w
                cx = (x0 + x1) / 2
                is_flush = day["is_flush"]
                fill = BLUE if is_flush else (232, 242, 233) if i == 0 else WHITE
                border = BLUE if is_flush else GREEN if i == 0 else (226, 220, 208)
                d.rounded_rectangle(_xy(x0, 650, x1, 950), radius=28 * S, fill=fill,
                                    outline=border, width=(6 if i == 0 else 2) * S)
                text_color = WHITE if is_flush else DARK
                _centered(d, (cx, 700), _date_label(day["date"]), 30, WHITE if is_flush else MUTED)
                _centered(d, (cx, 800), str(max(1, round(day["minutes"]))), 72, text_color)
                if is_flush:
                    _salt(d, cx, 895, 22, WHITE)
                else:
                    _drop(d, cx, 900, 15, BLUE if i else GREEN)
        img.resize((1000, 1000), Image.LANCZOS).save(out, optimize=True)
        return out
    except Exception as e:
        print(f"card generation failed: {e}")
        return None


def _date_label(iso: str) -> str:
    dt = date.fromisoformat(iso)
    return f"{dt.day}/{dt.month}"
