"""
Meta WhatsApp Cloud API: send messages and read the webhook.

Settings (.env):
  META_ACCESS_TOKEN      token from WhatsApp -> API Setup (temporary: 24 h; use a system-user token to keep it)
  META_PHONE_NUMBER_ID   'Phone Number ID' of the bot's number
  META_VERIFY_TOKEN      any secret string; the same one goes in Meta's webhook settings
  META_APP_SECRET        App settings -> Basic -> App secret; rejects webhook calls not from Meta
  META_API_VERSION       default v25.0

Phones are stored as 'whatsapp:+9715...'; Meta uses bare digits '9715...'.
Pictures and voice notes are uploaded to Meta (no public URL needed).
"""

import hashlib
import hmac
import json
import mimetypes
import uuid
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

import config

_media_ids = {}   # file name -> Meta media id (ids stay valid for 30 days)


def to_meta(phone: str) -> str:
    return phone.replace("whatsapp:", "").lstrip("+")


def from_meta(wa_id: str) -> str:
    return f"whatsapp:+{wa_id}"


def _settings():
    token = config.get("META_ACCESS_TOKEN")
    number_id = config.get("META_PHONE_NUMBER_ID")
    version = config.get("META_API_VERSION", "v25.0")
    return token, number_id, version


def _call(req: Request) -> dict:
    try:
        with urlopen(req, timeout=30) as r:
            return json.load(r)
    except HTTPError as e:
        raw = e.read().decode(errors="replace")
        try:
            err = json.loads(raw)["error"]
            message = f"{err.get('code')}: {err.get('message')}"
        except (ValueError, KeyError):
            message = raw[:200]
        raise RuntimeError(f"error {e.code} {message}") from None
    except URLError as e:
        raise RuntimeError(f"error: {e.reason}") from None


def upload(path: Path) -> str:
    """Upload a picture or voice note; returns its media id (cached)."""
    if path.name in _media_ids:
        return _media_ids[path.name]
    token, number_id, version = _settings()
    mime = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
    boundary = uuid.uuid4().hex
    body = b"".join([
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"messaging_product\"\r\n\r\nwhatsapp\r\n".encode(),
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"type\"\r\n\r\n{mime}\r\n".encode(),
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"{path.name}\"\r\n"
        f"Content-Type: {mime}\r\n\r\n".encode(), path.read_bytes(), f"\r\n--{boundary}--\r\n".encode(),
    ])
    req = Request(f"https://graph.facebook.com/{version}/{number_id}/media", data=body)
    req.add_header("Authorization", f"Bearer {token}")
    req.add_header("Content-Type", f"multipart/form-data; boundary={boundary}")
    media_id = _call(req)["id"]
    _media_ids[path.name] = media_id
    return media_id


def message_payload(to: str, part) -> dict:
    """JSON for one Part: text, picture (+caption), voice, or tap buttons (with the picture on top)."""
    base = {"messaging_product": "whatsapp", "to": to_meta(to)}
    is_audio = part.media is not None and part.media.suffix == ".mp3"
    if part.buttons and not is_audio:
        interactive = {
            "type": "button",
            "body": {"text": part.text or "👇"},
            "action": {"buttons": [{"type": "reply", "reply": {"id": bid, "title": title[:20]}}
                                   for bid, title in part.buttons[:3]]},
        }
        if part.media is not None:
            interactive["header"] = {"type": "image", "image": {"id": upload(part.media)}}
        return {**base, "type": "interactive", "interactive": interactive}
    if part.media is not None:
        media_id = upload(part.media)
        if is_audio:
            return {**base, "type": "audio", "audio": {"id": media_id}}
        image = {"id": media_id}
        if part.text:
            image["caption"] = part.text[:1024]
        return {**base, "type": "image", "image": image}
    return {**base, "type": "text", "text": {"body": part.text}}


def send(to: str, part) -> str:
    token, number_id, version = _settings()
    if not (token and number_id):
        print(f"[dry-run meta] to {to}: {part.text}"
              + (f" [media {part.media.name}]" if part.media else "")
              + (f" [buttons {[t for _, t in part.buttons]}]" if part.buttons else ""))
        return "dry-run"
    try:
        payload = message_payload(to, part)
        req = Request(f"https://graph.facebook.com/{version}/{number_id}/messages",
                      data=json.dumps(payload).encode())
        req.add_header("Authorization", f"Bearer {token}")
        req.add_header("Content-Type", "application/json")
        return "sent " + _call(req)["messages"][0]["id"]
    except RuntimeError as e:
        return str(e)
    except (KeyError, IndexError):
        return "error: unexpected response from Meta"


def send_parts(to: str, parts: list) -> str:
    statuses = [send(to, p) for p in parts if p.text or p.media]
    errors = [s for s in statuses if s.startswith("error")]
    return errors[0] if errors else (statuses[0] if statuses else "nothing to send")


# --- Webhook --------------------------------------------------------------------

def valid_signature(raw_body: bytes, header: str) -> bool:
    """Meta signs the raw body with the app secret (X-Hub-Signature-256). Skipped if no secret set."""
    secret = config.get("META_APP_SECRET")
    if not secret:
        return True
    expected = "sha256=" + hmac.new(secret.encode(), raw_body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, header or "")


def parse_webhook(payload: dict) -> list:
    """
    Incoming messages as dicts: id, phone, body, lat, lon, media_type.
    Delivery/read status updates are ignored. A tapped button arrives as its title,
    a 👍 reaction on one of our messages as the emoji.
    """
    out = []
    for entry in payload.get("entry", []):
        for change in entry.get("changes", []):
            for msg in change.get("value", {}).get("messages", []):
                kind = msg.get("type")
                item = {"id": msg.get("id"), "phone": from_meta(msg.get("from", "")),
                        "body": "", "lat": None, "lon": None, "media_type": None}
                if kind == "text":
                    item["body"] = msg.get("text", {}).get("body", "")
                elif kind == "location":
                    item["lat"] = msg["location"].get("latitude")
                    item["lon"] = msg["location"].get("longitude")
                elif kind == "interactive":
                    reply = msg["interactive"].get("button_reply") or msg["interactive"].get("list_reply") or {}
                    item["body"] = reply.get("title", "")
                elif kind == "button":
                    item["body"] = msg.get("button", {}).get("text", "")
                elif kind == "reaction":
                    item["body"] = msg.get("reaction", {}).get("emoji", "")
                    if not item["body"]:   # a reaction was removed: nothing to answer
                        continue
                elif kind in ("audio", "voice", "image", "video", "document", "sticker"):
                    item["media_type"] = msg.get(kind, {}).get("mime_type", kind)
                    item["body"] = msg.get(kind, {}).get("caption", "")
                out.append(item)
    return out


def delivery_statuses(payload: dict) -> list:
    """Readable lines for Meta's delivery updates (sent, delivered, read, failed + reason). No phone numbers."""
    lines = []
    for entry in payload.get("entry", []):
        for change in entry.get("changes", []):
            for st in change.get("value", {}).get("statuses", []):
                line = f"delivery: {st.get('status')}"
                for err in st.get("errors", []):
                    detail = (err.get("error_data") or {}).get("details") or err.get("message") or ""
                    line += f" | {err.get('code')} {err.get('title', '')}: {detail}"
                lines.append(line)
    return lines
