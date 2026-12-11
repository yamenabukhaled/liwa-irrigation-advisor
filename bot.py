"""
WhatsApp bot (Twilio webhook): setup chat, commands, workers, and the 6 pm evening message.
Replies can be several messages: a picture card with a caption, then a voice note.

Run:   py bot.py          (listens on http://localhost:5000)
Twilio sandbox "When a message comes in" -> https://<public-url>/whatsapp  (POST)

Settings come from .env (see .env.example):
  TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, TWILIO_WHATSAPP_FROM   needed to send the evening message
  PUBLIC_URL        full webhook URL; with the auth token set, requests not signed by Twilio get 403.
                    Also used to build /media links for pictures and voice notes.
  DAILY_SEND_HOUR   default 18 (UAE time)
  PORT              default 5000
"""

import base64
import hashlib
import hmac
from xml.sax.saxutils import escape

from flask import Flask, Response, abort, request, send_from_directory

import config
import conversation
import media
import scheduler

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


if __name__ == "__main__":
    scheduler.start()
    media.warm_up()
    print(f"Evening messages go out from {scheduler.send_hour()}:00 UAE time.")
    app.run(port=int(config.get("PORT", 5000)))
