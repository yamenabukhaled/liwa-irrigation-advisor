"""Send a WhatsApp message through the Twilio REST API (no extra packages)."""

import base64
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Optional
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import config


@dataclass
class Part:
    """One WhatsApp message: text, a media file (picture or voice), or both (picture + caption)."""
    text: str = ""
    media: Optional[Path] = None


def send_whatsapp(to: str, body: str, media_url: Optional[str] = None) -> str:
    """
    Returns a short status for the log: 'sent <sid>', 'dry-run' or 'error ...'.
    Without Twilio settings it only prints the message (dry run), so everything can be tested offline.
    Note: WhatsApp only delivers free-form messages within 24 h of the farmer's last message.
    """
    sid = config.get("TWILIO_ACCOUNT_SID")
    token = config.get("TWILIO_AUTH_TOKEN")
    sender = config.get("TWILIO_WHATSAPP_FROM")
    if not (sid and token and sender):
        print(f"[dry-run] to {to}:\n{body}" + (f"\n[media] {media_url}" if media_url else "") + "\n")
        return "dry-run"
    if not sender.startswith("whatsapp:"):
        sender = "whatsapp:" + sender

    fields = {"From": sender, "To": to, "Body": body}
    if media_url:
        fields["MediaUrl"] = media_url
    req = Request(f"https://api.twilio.com/2010-04-01/Accounts/{sid}/Messages.json",
                  data=urlencode(fields).encode())
    req.add_header("Authorization", "Basic " + base64.b64encode(f"{sid}:{token}".encode()).decode())
    try:
        with urlopen(req, timeout=20) as r:
            return "sent " + json.load(r).get("sid", "")
    except HTTPError as e:
        return f"error {e.code}: {e.read().decode(errors='replace')[:200]}"
    except URLError as e:
        return f"error: {e.reason}"


def send_parts(to: str, parts: list) -> str:
    """Send each part as its own WhatsApp message. Media needs a public URL (PUBLIC_URL)."""
    import media  # local import: media pulls in Pillow
    statuses = []
    for part in parts:
        url = media.public_url(part.media)
        if not url and not part.text:
            continue
        statuses.append(send_whatsapp(to, part.text, url))
    errors = [s for s in statuses if s.startswith("error")]
    return errors[0] if errors else (statuses[0] if statuses else "nothing to send")
