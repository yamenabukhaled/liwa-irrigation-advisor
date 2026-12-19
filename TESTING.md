# Testing the Liwa irrigation advisor

**This is a simulation.** Testers are not on a farm. Each tester plays the owner of one simulated date palm farm, placed at a real location in Liwa. The weather is the real forecast for that spot (Open-Meteo), so the advice is what a farm there would actually get tomorrow. Farm sizes, pump flow and well salinity are realistic example values chosen by the team; they are not data from a real farm.

A test takes about 10 minutes and needs only WhatsApp or Telegram. The chat is the same on both.

## Before the test (team)

**On Telegram:** start the bot (`py bot.py`) and open the `t.me` link it prints. No tunnel and no phone numbers to add.

**On WhatsApp:**

1. Add the tester's phone number in Meta: **WhatsApp → API Setup → To → Manage phone number list**. They receive a code on WhatsApp and read it back to you.
2. Start the bot (`py bot.py`) and the tunnel (`ngrok http 5000 --url=...`) and keep both running.
3. Give the tester one of the two farms below.

## The two test farms

Send the answers in this order. Tap a button whenever one appears.

| | Farm 1: very salty well | Farm 2: flood irrigation |
|---|---|---|
| Tested by | Mathematics professor | Civil engineer |
| Location | Central Liwa, `23.12, 53.65` | Near Mezaira'a, Liwa, `23.14, 53.79` |
| Palm trees | 200 | 120 |
| Watering method | Bubbler | Flood |
| Bucket test (seconds) | 45 | 30 |
| Usual pump minutes a day | 50 | 30 |
| Salt meter (EC, dS/m) | 16 | 4.5 |
| What it shows | Salt warning and a long weekly salt flush | Water saved by not over-watering |

**What the bot advises for these farms** (forecast of 15 December 2026):

| | Farm 1 | Farm 2 |
|---|---|---|
| Pump time tomorrow | 11 min (usual: 50) | 17 min (usual: 30) |
| Salt flush on Saturday | 68 min | Not needed at EC 4.5; 39 min if the well rises to EC 9 |
| Water saved this week | 58% | 32% |

Testers who read Arabic or Urdu should pick that language at the start; the farm values stay the same.

## The test (tester)

1. Send **hi** to **+1 555 634 3458** on WhatsApp, or open our Telegram bot and tap **Start**. Choose a language.
2. Answer the setup questions with your farm's values. To send the location: 📎 → Location, move the map to the coordinates (or type them).
3. Look at the picture, read the message and play the voice note. Tap **👍**.
4. Try a few commands: **SAVED** (water saved this week), **EC 9** (a new salt reading: on Farm 2 this adds a salt flush), **PLAN** (tomorrow again).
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
| Farm | Farm 1 (very salty well) | Farm 2 (flood irrigation) |
| What they tried | The first WhatsApp version, then the improved version on Telegram (15 December 2026) | The improved version on Telegram, including the Arabic voice note (15 December 2026) |
| What they said | First version: the chat felt clumsy and the picture card looked rough. A farmer who can't take a reading should be able to say "don't know" and use a typical value. Improved version: nice, intuitive and very accessible, with no further changes to suggest. | Also found it intuitive and accessible. The Arabic voice note is not good enough yet: the pronunciation needs work. The Urdu voice should be reviewed too, as it may have the same problem. |
| What we changed or will change | Done: simpler questions, a "Don't know" button that uses a typical value, and a redrawn picture card. | Next: improve the Arabic pronunciation, and have native speakers review the Arabic and Urdu voice notes. |

The test farms are simulated. The [test and simulation video](https://youtu.be/E2bFT_H_Jn0) shows a full run in English and in Arabic. The [final demo video](https://youtu.be/mqYQrvOfFAE) also shows CHECK and the dashboard.

`py manage.py report` prints the full record of each test (setup answers, plans sent and 👍 replies).
