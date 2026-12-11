"""
Team tools:
  py manage.py chat [phone]   chat with the bot in this terminal (no Twilio needed)
                              /loc 23.13 53.77 sends a location pin, /voice sends a voice note,
                              /as <phone> switches to another number (e.g. a worker), /quit stops.
                              Pictures and voice notes are saved in media/ and their paths printed.
  py manage.py send-now       send the evening message to every farm right now (--force: even if sent today)
  py manage.py report         farms, salt readings, evening sends and replies: evidence for the judges
"""

import sys

import config  # noqa: F401  (loads .env, UTF-8 console)
import conversation
import db
import scheduler


def chat(phone: str = "whatsapp:+971500000000") -> None:
    print(f"Chatting as {phone}. /loc LAT LON, /voice, /as PHONE, /quit\n")
    while True:
        try:
            line = input(f"{phone[-4:]}> ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if line == "/quit":
            break
        if line.startswith("/as"):
            phone = conversation.phone_from_text(line) or phone
            print(f"now chatting as {phone}\n")
            continue
        lat = lon = media_type = None
        if line.startswith("/loc"):
            nums = conversation.numbers(line)
            if len(nums) == 2:
                lat, lon = nums
                line = ""
        elif line == "/voice":
            media_type, line = "audio/ogg", ""
        for part in conversation.handle(phone, line, lat, lon, media_type):
            if part.text:
                print("bot> " + part.text.replace("\n", "\n     "))
            if part.media:
                kind = "voice" if part.media.suffix == ".mp3" else "picture"
                print(f"bot> [{kind}: {part.media}]")
        print()


def report() -> None:
    r = db.report()
    print(f"FARMS ({len(r['farms'])})")
    for f in r["farms"]:
        print(f"  {f['phone']}  lang={f['lang']} step={f['step']} palms={f['palms']} "
              f"method={f['method']} flow={f['pump_l_per_min'] and round(f['pump_l_per_min'], 1)} L/min "
              f"usual={f['usual_minutes_per_day']} min EC={f['well_ec']}{' (default)' if f['ec_is_default'] else ''}")
    print(f"\nWORKERS ({len(r['workers'])})")
    for w in r["workers"]:
        print(f"  {w['phone']}  farm={w['farm_phone']}  lang={w['lang'] or 'not chosen yet'}")
    print(f"\nSALT READINGS ({len(r['ec_readings'])})")
    for e in r["ec_readings"]:
        print(f"  {e['at']}  {e['phone']}  {e['ec']} dS/m")
    print(f"\nEVENING SENDS ({len(r['sends'])})")
    for s in r["sends"]:
        print(f"  {s['day']}  {s['phone']}  {s['status']}")
    done = [m for m in r["messages"] if m["direction"] == "in" and conversation.is_done(m["body"].lower())]
    print(f"\nWATERING CONFIRMATIONS (👍 / DONE replies): {len(done)}")
    for m in done:
        print(f"  {m['at']}  {m['phone']}")
    print(f"\nTOTAL MESSAGES LOGGED: {len(r['messages'])}")


if __name__ == "__main__":
    args = sys.argv[1:]
    if not args or args[0] in {"-h", "--help", "help"}:
        print(__doc__)
    elif args[0] == "chat":
        chat(*args[1:2])
    elif args[0] == "send-now":
        for phone, status in scheduler.send_daily(force="--force" in args):
            print(f"{phone}: {status}")
    elif args[0] == "report":
        report()
    else:
        print(__doc__)
