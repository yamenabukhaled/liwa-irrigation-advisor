"""
Telegram Bot API, with no extra packages. Turned on by TELEGRAM_BOT_TOKEN (from @BotFather).

The bot asks Telegram for new messages (long polling), so it needs no webhook, public address or tunnel.
People are stored as 'telegram:<chat id>' in the same database as WhatsApp numbers.
"""

import json
import mimetypes
import threading
import time
import uuid
from typing import Optional
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

import config

PREFIX = "telegram:"
POLL_SECONDS = 30


class TelegramError(RuntimeError):
    def __init__(self, code, message):
        super().__init__(f"error {code}: {message}")
        self.code = code


def is_telegram(address: str) -> bool:
    return address.startswith(PREFIX)


# --- API calls ------------------------------------------------------------------

def _call(method: str, fields: dict, file: Optional[tuple] = None, timeout: int = 30):
    """Call a Bot API method. file = (field name, path). The token is never put in an error message."""
    url = f"https://api.telegram.org/bot{config.get('TELEGRAM_BOT_TOKEN')}/{method}"
    if file:
        name, path = file
        boundary = uuid.uuid4().hex
        mime = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        chunks = []
        for key, value in fields.items():
            value = value if isinstance(value, str) else json.dumps(value)
            chunks.append(f"--{boundary}\r\nContent-Disposition: form-data; name=\"{key}\"\r\n\r\n{value}\r\n".encode())
        chunks += [f"--{boundary}\r\nContent-Disposition: form-data; name=\"{name}\"; filename=\"{path.name}\"\r\n"
                   f"Content-Type: {mime}\r\n\r\n".encode(), path.read_bytes(), f"\r\n--{boundary}--\r\n".encode()]
        req = Request(url, data=b"".join(chunks))
        req.add_header("Content-Type", f"multipart/form-data; boundary={boundary}")
    else:
        req = Request(url, data=json.dumps(fields).encode())
        req.add_header("Content-Type", "application/json")
    try:
        with urlopen(req, timeout=timeout) as r:
            return json.load(r)["result"]
    except HTTPError as e:
        raw = e.read().decode(errors="replace")
        try:
            message = json.loads(raw).get("description", "")
        except ValueError:
            message = raw[:200]
        raise TelegramError(e.code, message) from None
    except (URLError, OSError) as e:
        raise TelegramError("network", getattr(e, "reason", None) or e) from None


# --- Sending --------------------------------------------------------------------

def _keyboard(buttons: list) -> dict:
    """Big tap buttons under the chat. A tap arrives as a normal message with the button's title."""
    return {"keyboard": [[{"text": title} for _, title in buttons]],
            "resize_keyboard": True, "one_time_keyboard": True}


def send(to: str, part, markup: Optional[dict] = None) -> str:
    fields = {"chat_id": to[len(PREFIX):]}
    if markup:
        fields["reply_markup"] = markup
    try:
        if part.media is None:
            result = _call("sendMessage", {**fields, "text": part.text})
        else:
            if part.text:
                fields["caption"] = part.text[:1024]
            if part.media.suffix == ".mp3":
                try:
                    result = _call("sendVoice", fields, ("voice", part.media))
                except TelegramError as e:
                    if e.code != 400:
                        raise
                    result = _call("sendAudio", fields, ("audio", part.media))   # voice notes blocked by the user
            else:
                result = _call("sendPhoto", fields, ("photo", part.media))
        return f"sent {result['message_id']}"
    except TelegramError as e:
        return str(e)


def send_parts(to: str, parts: list) -> str:
    """Send each part as its own message. Old buttons are cleared when this reply has none."""
    parts = [p for p in parts if p.text or p.media]
    any_buttons = any(p.buttons for p in parts)
    statuses = []
    for i, part in enumerate(parts):
        markup = None
        if part.buttons:
            markup = _keyboard(part.buttons)
        elif not any_buttons and i == 0:
            markup = {"remove_keyboard": True}
        statuses.append(send(to, part, markup))
    errors = [s for s in statuses if s.startswith("error")]
    return errors[0] if errors else (statuses[0] if statuses else "nothing to send")


# --- Receiving ------------------------------------------------------------------

def parse_update(update: dict) -> Optional[dict]:
    """One incoming private message as a dict (phone, body, lat, lon, media_type), or None to ignore it."""
    msg = update.get("message")
    if not msg or msg.get("chat", {}).get("type") != "private":
        return None
    body = msg.get("text") or msg.get("caption") or ""
    if body.startswith("/"):                      # Telegram commands: /start, /reset, /plan ...
        body = body[1:]
        if body.split(" ")[0] == "start":
            body = "hi"
    item = {"phone": f"{PREFIX}{msg['chat']['id']}", "body": body, "lat": None, "lon": None, "media_type": None}
    if "location" in msg:
        item["lat"], item["lon"] = msg["location"]["latitude"], msg["location"]["longitude"]
    for kind in ("voice", "audio", "photo", "video", "document", "sticker"):
        if kind in msg:
            item["media_type"] = kind
    return item


def poll_once(handle, offset: int) -> int:
    """Fetch and answer new messages; returns the offset for the next call."""
    updates = _call("getUpdates", {"offset": offset, "timeout": POLL_SECONDS, "allowed_updates": ["message"]},
                    timeout=POLL_SECONDS + 15)
    for update in updates:
        offset = update["update_id"] + 1          # never retry a message that crashes us
        try:
            item = parse_update(update)
            if item:
                status = send_parts(item["phone"], handle(**item))
                if status.startswith("error"):
                    print(f"Telegram reply failed: {status}")
        except Exception as e:
            print(f"Telegram message failed: {type(e).__name__}: {e}")
    return offset


def _loop(handle) -> None:
    offset = 0
    while True:
        try:
            offset = poll_once(handle, offset)
        except TelegramError as e:
            if e.code in (401, 404):
                print(f"Telegram is off: the bot token was refused ({e}). Check TELEGRAM_BOT_TOKEN in .env.")
                return
            print(f"Telegram: {e}; trying again" + (" (is the bot running twice?)" if e.code == 409 else ""))
            time.sleep(5)
        except Exception as e:
            print(f"Telegram: {type(e).__name__}; trying again")
            time.sleep(5)


def start(handle) -> Optional[threading.Thread]:
    """Start answering Telegram in the background. Does nothing without a token."""
    if not config.get("TELEGRAM_BOT_TOKEN"):
        return None
    try:
        print(f"Telegram: open https://t.me/{_call('getMe', {})['username']}")
    except TelegramError as e:
        print(f"Telegram: {e}")
    thread = threading.Thread(target=_loop, args=(handle,), daemon=True, name="telegram")
    thread.start()
    return thread
