"""
WhatsApp bot: setup chat, commands, workers, and the 6 pm evening message.
Replies can be several messages: a picture card with a caption, then a voice note.

Run:   py bot.py          (listens on http://localhost:5000)
Meta (WHATSAPP_PROVIDER=meta):  webhook callback URL  https://<public-url>/meta
Twilio sandbox:                 "When a message comes in" -> https://<public-url>/whatsapp  (POST)

Settings come from .env (see .env.example):
  WHATSAPP_PROVIDER  meta | twilio
  META_*             see meta.py
  TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, TWILIO_WHATSAPP_FROM   needed to send the evening message
  PUBLIC_URL        full webhook URL; with the auth token set, requests not signed by Twilio get 403.
                    Also used to build /media links for pictures and voice notes.
  TELEGRAM_BOT_TOKEN  also answer on Telegram (see telegram.py); needs no public URL
  DAILY_SEND_HOUR   default 18 (UAE time)
  PORT              default 5000
"""

import base64
import hashlib
import hmac
import queue
import threading
from collections import deque
from xml.sax.saxutils import escape

from flask import Flask, Response, abort, request, send_from_directory

import config
import conversation
import media
import messaging
import meta
import scheduler
import telegram

app = Flask(__name__)


def twiml(parts) -> Response:
    """One <Message> per part; media needs a public URL, otherwise only the text is sent."""
    if isinstance(parts, str):
        parts = [conversation.Part(parts)]
    messages = []
    for part in parts:
        url = media.public_url(part.media)
        if not (part.text or url):
            continue
        inner = (f"<Body>{escape(part.text)}</Body>" if part.text else "") + \
                (f"<Media>{escape(url)}</Media>" if url else "")
        messages.append(f"<Message>{inner}</Message>")
    xml = '<?xml version="1.0" encoding="UTF-8"?><Response>' + "".join(messages) + "</Response>"
    return Response(xml, mimetype="application/xml")


def valid_twilio_signature() -> bool:
    """Twilio signs url + sorted POST params with HMAC-SHA1. Skipped if no token is set."""
    token = config.get("TWILIO_AUTH_TOKEN")
    if not token:
        return True
    url = config.get("PUBLIC_URL", request.url)
    data = url + "".join(k + request.form[k] for k in sorted(request.form))
    digest = hmac.new(token.encode(), data.encode(), hashlib.sha1).digest()
    expected = base64.b64encode(digest).decode()
    return hmac.compare_digest(expected, request.headers.get("X-Twilio-Signature", ""))


def _float(name: str):
    try:
        return float(request.form[name])
    except (KeyError, ValueError):
        return None


@app.get("/")
def health():
    return "ok"


@app.get("/media/<path:name>")
def media_file(name):
    """Pictures and voice notes, fetched by Twilio when it delivers a message."""
    return send_from_directory(media.media_dir(), name)


@app.post("/whatsapp")
def whatsapp():
    if not valid_twilio_signature():
        abort(403)
    phone = request.form.get("From", "")
    if not phone:
        abort(400)
    # A shared location pin arrives as Latitude / Longitude; voice notes and photos as MediaContentType0
    media_type = request.form.get("MediaContentType0") if request.form.get("NumMedia", "0") != "0" else None
    reply = conversation.handle(phone, request.form.get("Body", ""),
                                lat=_float("Latitude"), lon=_float("Longitude"), media_type=media_type)
    return twiml(reply)


# --- Meta WhatsApp Cloud API ------------------------------------------------------
# Meta wants a fast 200; replies are sent afterwards through the API, one message at a time
# (in order, so quick setup answers from the same person aren't mixed up).

_inbox = queue.Queue()
_seen_ids = deque(maxlen=500)     # Meta may deliver the same message twice


def process_meta_message(item: dict) -> str:
    parts = conversation.handle(item["phone"], item["body"], lat=item["lat"], lon=item["lon"],
                                media_type=item["media_type"])
    return messaging.send_parts(item["phone"], parts)


def _meta_worker() -> None:
    while True:
        item = _inbox.get()
        try:
            status = process_meta_message(item)
            if status.startswith("error"):
                print(f"reply to {item['phone']} failed: {status}")
        except Exception as e:
            print(f"processing message from {item['phone']} failed: {e}")


def start_meta_worker() -> threading.Thread:
    thread = threading.Thread(target=_meta_worker, daemon=True, name="meta-replies")
    thread.start()
    return thread


@app.get("/meta")
def meta_verify():
    """Meta calls this once when you save the webhook, to check the verify token."""
    token = config.get("META_VERIFY_TOKEN")
    if (request.args.get("hub.mode") == "subscribe" and token
            and request.args.get("hub.verify_token") == token):
        return request.args.get("hub.challenge", "")
    abort(403)


@app.post("/meta")
def meta_webhook():
    raw = request.get_data()
    if not meta.valid_signature(raw, request.headers.get("X-Hub-Signature-256")):
        abort(403)
    payload = request.get_json(silent=True) or {}
    for line in meta.delivery_statuses(payload):
        print(line)
    for item in meta.parse_webhook(payload):
        if item["id"] in _seen_ids:
            continue
        _seen_ids.append(item["id"])
        _inbox.put(item)
    return "ok"


if __name__ == "__main__":
    start_meta_worker()
    print(f"WhatsApp provider: {messaging.provider()}")
    telegram.start(conversation.handle)
    scheduler.start()
    media.warm_up()
    print(f"Evening messages go out from {scheduler.send_hour()}:00 UAE time.")
    app.run(port=int(config.get("PORT", 5000)))
