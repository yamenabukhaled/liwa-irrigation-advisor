# Testing the Liwa irrigation advisor

**This is a simulation.** Testers are not on a farm. Each tester plays the owner of one simulated date palm farm, placed at a real location in Liwa. The weather is the real forecast for that spot (Open-Meteo), so the advice is what a farm there would actually get tomorrow. Farm sizes, pump flow and well salinity are realistic example values chosen by the team; they are not data from a real farm.

A test takes about 10 minutes and needs only WhatsApp or Telegram. The chat is the same on both.

## Before the test (team)

**On Telegram:** start the bot (`py bot.py`) and open the `t.me` link it prints. No tunnel and no phone numbers to add.

**On WhatsApp:**

1. Add the tester's phone number in Meta: **WhatsApp → API Setup → To → Manage phone number list**. They receive a code on WhatsApp and read it back to you.
2. Start the bot (`py bot.py`) and the tunnel (`ngrok http 5000 --url=...`) and keep both running.
3. Give the tester one farm card below.

## Farm cards

Send the answers in this order. Tap a button whenever one appears.

| | Farm A | Farm B | Farm C | Farm D |
|---|---|---|---|---|
| Story | Small family farm, flood irrigation | Bubbler farm with brackish well | Large drip farm, bucket test not done yet | Farm with a very salty well |
| Location (move the map pin there) | Mezaira'a, 23.14, 53.79 | West Liwa, 23.07, 53.45 | East Liwa, 23.02, 54.12 | Central Liwa, 23.12, 53.65 |
| Palm trees | 120 | 300 | 500 | 200 |
| Watering method | Flood | Bubbler | Drip | Bubbler |
| Bucket test (seconds) | 30 | 60 | tap **Don't know** | 45 |
| Usual pump minutes a day | 30 | 40 | 180 | 50 |
| Salt meter (EC) | 4.5 | 9 | tap **Skip** | 16 |
| What it shows | Water saved by not over-watering | Weekly salt flush | Advice still works without the bucket test | Salt warning and a longer flush |

Testers who read Arabic or Urdu should pick that language at the start; the farm values stay the same.

## The test (tester)

1. Send **hi** to **+1 555 634 3458** on WhatsApp, or open our Telegram bot and tap **Start**. Choose a language.
2. Answer the setup questions with your farm card. To send the location: 📎 → Location, move the map to the coordinates (or type them, e.g. `23.14, 53.79`).
3. Look at the picture, read the message and play the voice note. Tap **👍**.
4. Try a few commands: **SAVED** (water saved this week), **EC 12** (a new salt reading), **PLAN** (tomorrow again). For Farm C, also send **BUCKET 40** and see the "estimate" note disappear.
5. **Worker side** (WhatsApp only, optional, best with a second person): the owner sends `WORKER` and the second person's number. That person sends 👋, taps the 🇵🇰 or 🇦🇪 button, and listens to the voice notes without reading anything.

## Questions to ask afterwards

1. Was any step confusing or slow? Where did you hesitate?
2. Would a farm worker who can't read understand the picture and the voice note?
3. Do the pump times and the weekly salt flush look believable for this kind of farm?
4. (Arabic/Urdu testers) Is the wording and the voice natural? What would you change?
5. What is missing that would make a farmer trust and keep using it?

## Results

| | Tester 1 | Tester 2 |
|---|---|---|
| Role (no names) | Mathematics professor | Civil engineer |
| What they tried | The first WhatsApp version, then the improved version on Telegram (15 December 2026) | The improved version on Telegram, including the Arabic voice note (15 December 2026) |
| What they said | First version: the chat felt clumsy and the picture card looked rough. A farmer who can't take a reading should be able to say "don't know" and use a typical value. Improved version: nice, intuitive and very accessible, with no further changes to suggest. | Also found it intuitive and accessible. The Arabic voice note is not good enough yet: the pronunciation needs work. The Urdu voice should be reviewed too, as it may have the same problem. |
| What we changed or will change | Done: simpler questions, a "Don't know" button that uses a typical value, and a redrawn picture card. | Next: improve the Arabic pronunciation, and have native speakers review the Arabic and Urdu voice notes. |

The test farms are simulated. The [demo video](https://youtu.be/E2bFT_H_Jn0) shows a full run in English and in Arabic.

`py manage.py report` prints the full record of each test (setup answers, plans sent and 👍 replies).
