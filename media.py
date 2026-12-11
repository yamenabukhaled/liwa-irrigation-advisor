"""
Voice notes (edge-tts) and picture cards (Pillow) for farm workers who can't read.

Cards use only numbers, colours and icons, so they work in every language.
Files go to MEDIA_DIR and are served by bot.py at /media/<name>.
edge-tts is a free, unofficial Microsoft voice service: fine for the hackathon,
swap for Azure Speech (same voices) before a real launch.
"""

import asyncio
import hashlib
from datetime import date
from pathlib import Path
from typing import Optional

from PIL import Image, ImageDraw, ImageFont

import config

VOICES = {"en": "en-GB-RyanNeural", "ar": "ar-AE-HamdanNeural", "ur": "ur-PK-AsadNeural"}

GREEN, BLUE, SAND = (46, 125, 50), (21, 101, 192), (250, 246, 238)
DARK, WHITE, GREY = (40, 40, 40), (255, 255, 255), (200, 196, 186)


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

def _font(size: int):
    for name in ("arialbd.ttf", "DejaVuSans-Bold.ttf", "Arial Bold.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default(size)


def _centered(d: ImageDraw.ImageDraw, xy, text, size, fill):
    d.text(xy, text, font=_font(size), fill=fill, anchor="mm")


def _drop(d, cx, cy, r, fill):
    d.ellipse([cx - r, cy - r // 2, cx + r, cy + 3 * r // 2], fill=fill)
    d.polygon([(cx - r * 0.87, cy + r // 6), (cx + r * 0.87, cy + r // 6), (cx, cy - 3 * r // 2)], fill=fill)


def _clock(d, cx, cy, r, color):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=color, width=max(4, r // 7))
    d.line([cx, cy, cx, cy - r * 0.6], fill=color, width=max(4, r // 7))
    d.line([cx, cy, cx + r * 0.45, cy], fill=color, width=max(4, r // 7))


def _salt(d, cx, cy, s, color):
    for dx, dy in ((-s, 0), (s // 4, -s // 2), (s, s // 3), (-s // 3, s)):
        d.rectangle([cx + dx - s // 3, cy + dy - s // 3, cx + dx + s // 3, cy + dy + s // 3], fill=color)


def card(advice: dict) -> Optional[Path]:
    """
    1000x1000 PNG: big panel with tomorrow's minutes (blue + salt on flush day),
    then a 7-day strip with the flush day in blue. Numbers and icons only.
    """
    key = repr(sorted((k, str(v)) for k, v in advice.items()))
    out = media_dir() / f"card-{hashlib.sha1(key.encode()).hexdigest()[:16]}.png"
    if out.exists():
        return out
    try:
        img = Image.new("RGB", (1000, 1000), SAND)
        d = ImageDraw.Draw(img)
        flush = advice["is_flush_day"] and advice.get("flush_total_min")
        minutes = round(advice["flush_total_min"] if flush else advice["minutes"])
        color = BLUE if flush else GREEN

        # Tomorrow panel: drop + big number + clock (+ salt on flush day)
        d.rounded_rectangle([40, 40, 960, 560], radius=48, fill=color)
        _drop(d, 170, 250, 70, WHITE)
        _centered(d, (500, 300), str(max(1, minutes)), 330, WHITE)
        _clock(d, 830, 300, 85, WHITE)
        if flush:
            _salt(d, 170, 450, 36, WHITE)
        _centered(d, (500, 515), _date_label(advice["date"]), 56, WHITE)

        # 7-day strip
        week = advice.get("week", [])
        if week:
            w = 920 // len(week)
            for i, day in enumerate(week):
                x0, x1 = 40 + i * w + 6, 40 + (i + 1) * w - 6
                is_flush = day["is_flush"]
                fill = BLUE if is_flush else WHITE
                d.rounded_rectangle([x0, 600, x1, 900], radius=22, fill=fill,
                                    outline=GREEN if i == 0 else GREY, width=10 if i == 0 else 3)
                text_color = WHITE if is_flush else DARK
                _drop(d, (x0 + x1) // 2, 655, 22, WHITE if is_flush else BLUE)
                _centered(d, ((x0 + x1) // 2, 760), str(max(1, round(day["minutes"]))), 74, text_color)
                if is_flush:
                    _salt(d, (x0 + x1) // 2, 850, 24, WHITE)
                _centered(d, ((x0 + x1) // 2, 950), _date_label(day["date"]), 34, DARK)
        img.save(out, optimize=True)
        return out
    except Exception as e:
        print(f"card generation failed: {e}")
        return None


def _date_label(iso: str) -> str:
    dt = date.fromisoformat(iso)
    return f"{dt.day}/{dt.month}"
