"""
WhatsApp conversation.

Farm owner (can read): one-time setup questions, then commands, and adds workers by number.
  Setup order: language -> location -> palms -> method -> bucket test -> usual minutes -> EC.
  The bucket test and EC can be skipped; typical values are used until the owner sends them.
Farm worker (may not read): never types. Picks a language by sending a flag, gets a picture
  card + voice note, replies 👍 after watering. Any other message just gets tomorrow's plan.
The current step is stored per phone number, so the chat survives server restarts.
"""

import re
from typing import Optional

import advice
import db
import media
import satellite
from messaging import Part
from texts import CHOOSE_LANG, LANG_FLAGS_TEXT, METHOD_NAMES, WORKER_LANG_PROMPT_LANGS, ZONES, say, t

# Arabic-Indic and Persian/Urdu digits -> 0-9, Arabic decimal comma -> '.'
_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹٫", "01234567890123456789.")
_NUMBER = re.compile(r"-?\d+(?:\.\d+)?")

LANG_CHOICES = {"1": "en", "english": "en", "2": "ar", "عربي": "ar", "العربية": "ar", "arabic": "ar",
                "3": "ur", "اردو": "ur", "urdu": "ur"}
METHOD_CHOICES = {"1": "flood", "flood": "flood", "غمر": "flood", "کیاری": "flood",
                  "2": "bubbler", "bubbler": "bubbler", "نافورات": "bubbler", "ببلر": "bubbler",
                  "3": "drip", "drip": "drip", "تنقيط": "drip", "ڈرپ": "drip"}

HELP = {"help", "hi", "hello", "menu", "?", "مساعدة", "مرحبا", "السلام عليكم", "مدد", "سلام"}
PLAN = {"plan", "خطة", "پلان"}
CHECK = {"check", "فحص", "افحص", "چیک"}
CHECK_YES = {"yes", "yes, check it", "نعم", "نعم، افحص", "ہاں", "ہاں، چیک کریں"}
CHECK_NO = {"no, move it", "لا، غيّر الموقع", "نہیں، جگہ بدلیں"}
SAVED = {"saved", "توفير", "بچت"}
DONE = {"done", "تم", "خلاص", "ہو گیا", "ہوگیا"}
RESET = {"reset"}
LANGUAGE = {"language", "lang", "لغة", "زبان"}
SKIP = {"skip", "no", "تخطي", "لا", "نہیں"}
DONT_KNOW = SKIP | {"don't know", "dont know", "لا أعرف", "لا اعرف", "معلوم نہیں"}
BUCKET_PREFIXES = ("bucket", "دلو", "بالٹی")
EC_PREFIXES = ("ec", "ملوحة", "نمک")
WORKER_ADD = ("worker", "عامل", "ورکر")
WORKER_LIST = {"workers", "العمال", "ورکرز"}
WORKER_REMOVE = ("remove", "حذف", "ہٹائیں")
THUMBS = ("👍", "✅", "👌")

# Flags a worker can send to pick a language (no reading needed)
FLAG_LANGS = {"🇵🇰": "ur", "🇮🇳": "ur", "🇦🇫": "ur", "🇬🇧": "en", "🇺🇸": "en"}
FLAG_LANGS.update({f: "ar" for f in ("🇦🇪", "🇸🇦", "🇪🇬", "🇸🇩", "🇸🇾", "🇯🇴", "🇾🇪", "🇴🇲", "🇶🇦",
                                       "🇰🇼", "🇧🇭", "🇱🇧", "🇲🇦", "🇹🇳", "🇩🇿", "🇮🇶", "🇵🇸")})

BUCKET_LITERS = 10
# ASSUMPTION: flow reaching one palm (L/min) for each method, used until the bucket test is done
TYPICAL_FLOW = {"flood": 20.0, "bubbler": 10.0, "drip": 1.0}
SETUP_FIELDS = ("lat", "lon", "palms", "method", "pump_l_per_min", "usual_minutes_per_day", "well_ec")


def normalize(text: str) -> str:
    return " ".join((text or "").translate(_DIGITS).replace("٬", "").split())


def numbers(text: str) -> list:
    return [float(n) for n in _NUMBER.findall(text.replace(",", " ").replace("،", " "))]


def first_number(text: str) -> Optional[float]:
    """One value, so a comma inside it is a decimal point (4,5) or a thousands mark (1,200)."""
    text = re.sub(r"(?<=\d)[,،](?=\d{3}(?!\d))", "", text)
    text = re.sub(r"(?<=\d)[,،](?=\d)", ".", text)
    found = numbers(text)
    return found[0] if found else None


def parse_ec(text: str) -> Optional[float]:
    """EC in dS/m (= mS/cm). Values above 100 are taken as µS/cm and divided by 1000."""
    ec = first_number(text)
    if ec is None or ec < 0:
        return None
    if ec > 100:
        ec /= 1000
    return round(ec, 2) if ec <= 60 else None


# Tap buttons (Meta and Telegram; Twilio shows the text, which lists the same options).
# A tapped button arrives as its title, so titles must be words this module already understands.
LANG_BUTTONS = [("lang_en", "English"), ("lang_ar", "العربية"), ("lang_ur", "اردو")]
WORKER_LANG_BUTTONS = [("lang_ur", "🇵🇰 اردو"), ("lang_ar", "🇦🇪 العربية")]
METHOD_BUTTONS = {
    "en": [("m_flood", "Flood"), ("m_bubbler", "Bubbler"), ("m_drip", "Drip")],
    "ar": [("m_flood", "غمر"), ("m_bubbler", "نافورات"), ("m_drip", "تنقيط")],
    "ur": [("m_flood", "کیاری"), ("m_bubbler", "ببلر"), ("m_drip", "ڈرپ")],
}
SKIP_BUTTON = {"en": [("skip", "Skip")], "ar": [("skip", "تخطي")], "ur": [("skip", "نہیں")]}
DONT_KNOW_BUTTON = {"en": [("dont_know", "Don't know")], "ar": [("dont_know", "لا أعرف")],
                    "ur": [("dont_know", "معلوم نہیں")]}

CHECK_BUTTONS = {
    "en": [("check_yes", "Yes, check it"), ("check_no", "No, move it")],
    "ar": [("check_yes", "نعم، افحص"), ("check_no", "لا، غيّر الموقع")],
    "ur": [("check_yes", "ہاں، چیک کریں"), ("check_no", "نہیں، جگہ بدلیں")],
}
_COORDINATES = re.compile(r"(-?\d+\.\d+)[,،\s]+(-?\d+\.\d+)")


def choose_lang() -> list:
    return [Part(CHOOSE_LANG, buttons=LANG_BUTTONS)]


def ask_bucket(lang: str) -> list:
    return [Part(t(lang, "ask_bucket"), buttons=DONT_KNOW_BUTTON[lang])]


def bucket_flow(text: str) -> Optional[float]:
    """Seconds to fill the bucket -> liters per minute reaching one palm."""
    seconds = first_number(text)
    if seconds is None or not 1 <= seconds <= 3600:
        return None
    return BUCKET_LITERS * 60 / seconds


def phone_from_text(text: str) -> Optional[str]:
    """'050 123 4567', '+971501234567' or '00971...' -> 'whatsapp:+971501234567' (UAE default)."""
    digits = re.sub(r"\D", "", text)
    if digits.startswith("00"):
        digits = digits[2:]
    elif digits.startswith("0"):
        digits = "971" + digits[1:]
    return f"whatsapp:+{digits}" if 9 <= len(digits) <= 15 else None


def lang_from_text(text: str) -> Optional[str]:
    for flag, lang in FLAG_LANGS.items():
        if flag in text:
            return lang
    for token in text.lower().split():
        if token in LANG_CHOICES and not token.isdigit():
            return LANG_CHOICES[token]
    return None


def is_done(word: str) -> bool:
    return word in DONE or word.startswith(THUMBS)


def voice(script: str, lang: str, fallback: str = "") -> Part:
    """A voice note, or the fallback text if the voice service is down."""
    path = media.speak(script, lang)
    return Part(media=path) if path else Part(fallback or script)


def handle(phone: str, body: str, lat: Optional[float] = None, lon: Optional[float] = None,
           media_type: Optional[str] = None) -> list:
    """Process one incoming message; returns the reply as a list of messaging.Part."""
    text = normalize(body)
    logged = text
    if lat is not None:
        logged = f"[location {lat}, {lon}] {text}".strip()
    elif media_type:
        logged = f"[{media_type}] {text}".strip()
    db.log_message(phone, "in", logged)

    reply = _route(phone, text, lat, lon, media_type)
    if isinstance(reply, str):
        reply = [Part(reply)]
    reply = [p for p in reply if p.text or p.media]
    db.log_message(phone, "out", " | ".join(p.text or f"[{p.media.name}]" for p in reply))
    return reply


def _route(phone, text, lat, lon, media_type):
    worker = db.get_worker(phone)
    if worker:
        return _worker(worker, text)

    farm = db.get_farm(phone)
    if farm is None:
        db.create_farm(phone)
        return choose_lang()

    word = text.lower()
    if word in RESET:
        db.update_farm(phone, step="lang", flow_is_default=0, **{f: None for f in SETUP_FIELDS})
        return choose_lang()
    if word in LANGUAGE:
        db.update_farm(phone, step="lang")
        return choose_lang()
    if farm["step"] != "done":
        return _setup(farm, text, word, lat, lon)
    typed = _COORDINATES.fullmatch(text)
    if lat is None and typed:
        lat, lon = float(typed[1]), float(typed[2])
    if lat is not None:
        return _move_farm(farm, lat, lon)
    return _command(farm, text, word)


def _worker(worker: dict, text: str):
    phone, lang = worker["phone"], worker["lang"]
    if not lang:
        lang = lang_from_text(text)
        if not lang:
            return ([Part(LANG_FLAGS_TEXT, buttons=WORKER_LANG_BUTTONS)]
                    + [voice(say(l, "lang_prompt"), l) for l in WORKER_LANG_PROMPT_LANGS])
        db.set_worker_lang(phone, lang)
        return [voice(say(lang, "welcome_worker"), lang)] + _worker_plan(worker, lang)

    if is_done(text.lower()):
        return [voice(say(lang, "thanks"), lang, fallback="👍🌴")]
    # Anything else (a word, a voice note, a photo): send tomorrow's plan again
    return _worker_plan(worker, lang)


def _worker_plan(worker: dict, lang: str) -> list:
    farm = db.get_farm(worker["farm_phone"])
    if not farm or farm["step"] != "done":
        return [voice(say(lang, "no_forecast"), lang)]
    return _plan(farm, lang)


def _setup(farm: dict, text: str, word: str, lat, lon) -> str:
    phone, lang, step = farm["phone"], farm["lang"], farm["step"]

    if step == "lang":
        chosen = LANG_CHOICES.get(word)
        if not chosen:
            return choose_lang()
        complete = all(farm[f] is not None for f in SETUP_FIELDS)
        db.update_farm(phone, lang=chosen, step="done" if complete else "location")
        return t(chosen, "help") if complete else t(chosen, "ask_location")

    if step == "location":
        if lat is None:
            found = numbers(text)
            if len(found) == 2:
                lat, lon = found
        if lat is None or not (-90 <= lat <= 90 and -180 <= lon <= 180):
            return t(lang, "bad_location")
        db.update_farm(phone, lat=lat, lon=lon, step="palms")
        return t(lang, "ask_palms")

    if step == "palms":
        n = first_number(text)
        if n is None or not 1 <= n <= 100000:
            return t(lang, "bad_number")
        db.update_farm(phone, palms=int(n), step="method")
        return [Part(t(lang, "ask_method"), buttons=METHOD_BUTTONS[lang])]

    if step == "method":
        method = METHOD_CHOICES.get(word)
        if not method:
            return [Part(t(lang, "ask_method"), buttons=METHOD_BUTTONS[lang])]
        db.update_farm(phone, method=method, step="bucket")
        return ask_bucket(lang)

    if step == "bucket":
        if word in DONT_KNOW:
            db.update_farm(phone, pump_l_per_min=TYPICAL_FLOW[farm["method"]], flow_is_default=1,
                           step="usual")
            return t(lang, "flow_default", method=METHOD_NAMES[lang][farm["method"]]) + "\n\n" + t(lang, "ask_usual")
        flow = bucket_flow(text)
        if flow is None:
            return ask_bucket(lang)
        db.update_farm(phone, pump_l_per_min=flow, flow_is_default=0, step="usual")
        return t(lang, "ask_usual")

    if step == "usual":
        minutes = first_number(text)
        if minutes is None or not 1 <= minutes <= 1440:
            return t(lang, "bad_number")
        db.update_farm(phone, usual_minutes_per_day=minutes, step="ec")
        return [Part(t(lang, "ask_ec"), buttons=SKIP_BUTTON[lang])]

    if step == "ec":
        if word in SKIP:
            db.update_farm(phone, well_ec=advice.DEFAULT_EC, ec_is_default=1, step="done")
            ec_line = t(lang, "ec_default", ec=advice.DEFAULT_EC)
        else:
            ec = parse_ec(text)
            if ec is None:
                return [Part(t(lang, "ask_ec"), buttons=SKIP_BUTTON[lang])]
            db.add_ec(phone, ec)
            db.update_farm(phone, step="done")
            ec_line = t(lang, "ec_saved", ec=ec)
        farm = db.get_farm(phone)
        return [Part(t(lang, "setup_done") + "\n\n" + ec_line)] + _plan(farm)

    # Unknown step (e.g. old data): start again
    db.update_farm(phone, step="lang")
    return choose_lang()


def _command(farm: dict, text: str, word: str):
    phone, lang = farm["phone"], farm["lang"]
    if word in PLAN:
        return _plan(farm)
    if word.startswith(EC_PREFIXES):
        ec = parse_ec(text)
        if ec is None:
            return t(lang, "bad_number")
        db.add_ec(phone, ec)
        return [Part(t(lang, "ec_saved", ec=ec))] + _plan(db.get_farm(phone))
    if word.startswith(BUCKET_PREFIXES):
        flow = bucket_flow(text)
        if flow is None:
            return t(lang, "bad_number")
        db.update_farm(phone, pump_l_per_min=flow, flow_is_default=0)
        return [Part(t(lang, "flow_saved", flow=round(flow, 1)))] + _plan(db.get_farm(phone))
    if word.startswith(WORKER_ADD) and not word.startswith(tuple(WORKER_LIST)):
        return _add_worker(farm, text)
    if word in WORKER_LIST:
        workers = db.workers_of(phone)
        if not workers:
            return t(lang, "no_workers")
        return t(lang, "workers_list", list="\n".join(
            f"{w['phone'].replace('whatsapp:', '')} {w['lang'] or '…'}" for w in workers))
    if word.startswith(WORKER_REMOVE):
        worker_phone = phone_from_text(text)
        if not worker_phone:
            return t(lang, "bad_phone")
        key = "worker_removed" if db.remove_worker(worker_phone, phone) else "worker_not_found"
        return t(lang, key, phone=worker_phone.replace("whatsapp:", ""))
    if word in CHECK:
        return _check_preview(farm)
    if word in CHECK_YES:
        return _check(farm)
    if word in CHECK_NO:
        return t(lang, "check_move")
    if word in SAVED:
        return _with_forecast(farm, lambda f, fc: advice.savings_text(f, fc))
    if is_done(word):
        return t(lang, "thanks_done")
    if word in HELP:
        return t(lang, "help")
    return t(lang, "unknown")


def _move_farm(farm: dict, lat: float, lon: float) -> list:
    """A location sent after setup moves the farm there, then asks if the picture is right."""
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        return t(farm["lang"], "bad_location")
    return _check_preview(db.update_farm(farm["phone"], lat=lat, lon=lon))


def _check_preview(farm: dict) -> list:
    """CHECK, step 1: the latest satellite picture, so the farmer can confirm it's their farm."""
    lang = farm["lang"]
    try:
        picture = satellite.preview(farm["lat"], farm["lon"], farm["palms"])
    except Exception as e:
        print(f"satellite picture failed: {e}")
        return t(lang, "check_no_images")
    return [Part(t(lang, "check_confirm", palms=farm["palms"]), picture, buttons=CHECK_BUTTONS[lang])]


def _check(farm: dict) -> list:
    """CHECK, step 2: has any part of the farm lost its green since last year?"""
    lang = farm["lang"]
    try:
        r = satellite.check(farm["lat"], farm["lon"], farm["palms"])
    except Exception as e:
        print(f"satellite check failed: {e}")
        return t(lang, "check_no_images")
    if r.kind == "not_green":
        return t(lang, "check_not_green") + t(lang, "check_move")
    values = {}
    if r.kind == "look":
        values = {"zone": ZONES[lang][r.zone], "link": f"https://maps.google.com/?q={r.lat},{r.lon}"}
    if r.kind in ("look", "paler"):
        values["pct"] = max(5, round(r.drop_pct / 5) * 5)     # nearest 5: it's an estimate
    return [Part(t(lang, f"check_{r.kind}", **values), r.picture)]


def _add_worker(farm: dict, text: str) -> str:
    lang = farm["lang"]
    if farm["phone"].startswith("telegram:"):   # Telegram has no phone numbers to add people by
        return t(lang, "workers_whatsapp_only")
    worker_phone = phone_from_text(text)
    if not worker_phone or worker_phone == farm["phone"]:
        return t(lang, "bad_phone")
    shown = worker_phone.replace("whatsapp:", "")
    existing = db.get_farm(worker_phone)
    if existing and existing["step"] == "done":
        return t(lang, "worker_taken", phone=shown)
    if existing:  # they messaged before being added: drop the unfinished owner setup
        db.delete_farm(worker_phone)
    db.add_worker(worker_phone, farm["phone"], lang_from_text(text))
    return t(lang, "worker_added", phone=shown)


def _plan(farm: dict, lang: str = None) -> list:
    """Picture card with the plan as caption, then a voice note."""
    result = _with_forecast(farm, lambda f, fc: advice.plan_parts(f, fc, lang), lang)
    return result if isinstance(result, list) else [Part(result)]


def _with_forecast(farm: dict, make_reply, lang: str = None):
    lang = lang or farm["lang"]
    try:
        forecast = advice.get_forecast(farm["lat"], farm["lon"])
    except Exception:
        return [Part(t(lang, "weather_down")), voice(say(lang, "weather_down"), lang)]
    return make_reply(farm, forecast)
