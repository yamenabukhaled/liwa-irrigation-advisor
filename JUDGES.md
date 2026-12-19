# For the judges

**Liwa Irrigation Advisor** (Track 1: Environment) tells date palm farmers in Liwa how many minutes to run the pump, from the live weather forecast and the salinity of their well.

| Proof | Where |
|---|---|
| **Final demo video** | [youtu.be/mqYQrvOfFAE](https://youtu.be/mqYQrvOfFAE) |
| Video: test and simulation, in English and Arabic | [youtu.be/E2bFT_H_Jn0](https://youtu.be/E2bFT_H_Jn0) |
| Dashboard you can use now (simulated farms) | [liwa-irrigation-dashboard.vercel.app](https://liwa-irrigation-dashboard.vercel.app) |
| What our two testers said, and what we changed | [TESTING.md](TESTING.md#results) |
| Automated tests: 130 passed | [test-results.txt](proof/test-results.txt) |

**On this page:** [See it working](#see-it-working) · [How it works](#how-it-works) · [Technical notes](#technical-notes) · [What is new](#what-is-new) · [What is real](#what-is-real)

There is no hardware to show: the farmer needs only a phone.

## See it working

These outputs came from the running project on 19 December 2026.

### The evening plan

A simulated farm in central Liwa: 200 palms, bubbler irrigation, a very salty well (16 dS/m) and a usual pump time of 50 minutes a day. The weather is the live forecast.

> Tomorrow (Sun 20/12): run the pump 15 min per palm.<br>
> Next salt flush: Sat 26/12, 63 min.<br>
> Your well water is salty (16.0 dS/m): this plan protects about 79% of the harvest.<br>
> Send 👍 after watering.

The farmer gets this picture card and a [voice note](proof/evening-voice-note.mp3):

<img src="proof/evening-card.png" width="420" alt="Picture card with tomorrow's pump minutes and the week ahead">

`SAVED` then answers:

> This week: about 568,792 liters saved for the whole farm (61% less than your usual 50 min a day).

This is an estimate against the pump time we assumed, not a measurement.

### CHECK: where to look first

A real farm near Mezaira'a that we found by satellite. The palm count (600) is our estimate. The bot first asks if it has the right place:

<img src="proof/check-is-this-your-farm.png" width="420" alt="Satellite picture with a square around the farm">

Then it compares the farm with the same weeks last year:

> ⚠️ Look here first: the south-west corner of your farm.<br>
> It is about 55% less green than at this time last year. The rest of the farm changed less.

<img src="proof/check-before-after.png" width="640" alt="Satellite pictures of the farm last year and this year, with the changed corner marked">

We don't know why this corner changed. The bot says so too: *"A satellite can see that something changed, not why."*

### The dashboard

42 simulated farms, with the live forecast and the same calculation as the bot.

<img src="proof/dashboard.png" width="760" alt="Dashboard overview with a map of 42 simulated farms">

## How it works

```mermaid
flowchart TD
    F["<b>Farmer on Telegram</b><br/>location, palms, method,<br/>pump flow, well salinity"]
    W["<b>Open-Meteo</b><br/>live weather forecast"]
    S["<b>Sentinel-2</b><br/>satellite images"]

    B["<b>Chat bot</b><br/>conversation.py"]
    D[("<b>SQLite database</b><br/>farms, salinity, replies")]
    C["<b>Irrigation calculator</b><br/>irrigation.py + advice.py<br/>FAO-56 water need<br/>FAO-29 salt flush"]
    K["<b>CHECK</b><br/>satellite.py<br/>this year vs last year"]

    P["<b>Every evening</b><br/>picture card + voice note:<br/>pump minutes for tomorrow"]
    L["<b>Look here first</b><br/>before and after picture,<br/>map pin"]
    A["<b>Dashboard</b><br/>42 simulated farms"]

    F --> B --> D --> C
    W --> C --> P
    D --> K
    S --> K --> L
    C --> A
    P -. "farmer replies 👍" .-> B

    classDef input fill:#E3F1D3,stroke:#7FAE5A,color:#17362A
    classDef process fill:#245A41,stroke:#17362A,color:#FFFFFF
    classDef output fill:#B5DA8C,stroke:#4E8A3A,color:#17362A
    class F,W,S input
    class B,D,C,K process
    class P,L,A output
    linkStyle default stroke:#5E9A4B,stroke-width:2px
```

1. **Setup:** the farmer answers a few questions once. The answers are stored in the database.
2. **Calculate:** the calculator turns the forecast into the water each palm needs, then adds a weekly salt flush if the well is salty.
3. **Deliver:** every evening the bot sends a picture card and a voice note in English, Arabic or Urdu.
4. **Confirm:** the farmer taps 👍 after watering, and the reply is saved.
5. **Check:** when the farmer sends `CHECK`, the bot compares satellite images of the farm with the same weeks last year.

The dashboard uses the same calculator with simulated farms. It isn't connected to the bot's database.

## Technical notes

**The calculation** ([`irrigation.py`](irrigation.py))

- Water need: `ETc = Kc × Kr × ET0`, with Kc = 0.95 for date palms (FAO-56). ET0 comes from the forecast.
- Salt: the leaching requirement from FAO-29, based on the well's salinity and how much salt date palms tolerate.
- Output: daily litres and pump minutes per palm, plus one salt flush a week, on Saturday.

**The satellite check** ([`satellite.py`](satellite.py))

- The farm is split into 3 × 3 zones. Each zone's greenness (NDVI) is compared with the same zone in the same weeks last year.
- A zone is flagged only if it lost at least 25% more green than the farm's typical zone, and the drop shows in both halves of the images.

The [README](README.md#code) lists what every file does.

**Run it** (Python 3.10 or later)

```
pip install -r requirements.txt
python -m unittest            # all tests, no internet needed
python irrigation.py          # live 7-day plan for a sample Liwa farm
python manage.py chat         # chat with the bot in the terminal, no accounts needed
python -m dashboard --open    # the dashboard, on your computer
```

In the terminal chat, send `hi` to start and `/loc 23.14 53.79` when it asks for the location. To run it on Telegram, put a bot token in `.env` as `TELEGRAM_BOT_TOKEN` and run `python bot.py`.

## What is new

| What | Why it matters | Where to see it |
|---|---|---|
| **Salt and water in one number** | Watering less saves the aquifer, but too little lets salt build up. The bot works out the balance and gives the farmer only the minutes. | [`irrigation.py`](irrigation.py), [`advice.py`](advice.py) |
| **CHECK compares the farm with its own past** | Roads, buildings and gaps between palms look the same every year, so they cancel out. The farmer learns where to look first. | [`satellite.py`](satellite.py) |
| **Made for workers who can't read** | The plan is a card of numbers and icons and a voice note. The reply is a 👍. | [`media.py`](media.py), [`texts.py`](texts.py) |
| **No sensors and no new app** | A farm can start with only a phone and a typical salinity value. | [`conversation.py`](conversation.py) |

We tried the CHECK method on about 2,000 farm-size squares across Liwa. It flagged about 10%, and a second set of images confirmed 87% of those. That shows the change is real, not what caused it.

## What is real

| Part | Status |
|---|---|
| Weather forecast | **Live** (Open-Meteo) |
| Satellite images in CHECK | **Live** (Sentinel-2). The limits for a warning are our own. |
| Telegram bot: setup, plans, voice notes, 👍, CHECK | **Working.** It runs on our computer, so it answers only while we have it switched on. |
| WhatsApp version | **Working prototype** on a test number, not a public service |
| Water and salt calculation | **Real FAO methods.** Palm spacing, canopy cover and irrigation efficiency are our assumptions. |
| People who tested it | **Real:** a mathematics professor and a civil engineer |
| Farms they tested with | **Simulated**, at real Liwa locations with live weather |
| Farm shown in the CHECK demo | **Real farm and real images**, found by satellite. The palm count is our estimate, and we don't know why the corner changed. |
| Dashboard | **Simulated:** 42 farms with made-up salinity, pump habits and replies. The forecast and the calculation are real. |
| Water savings (58%, 32% and the dashboard figures) | **Estimates** against assumed pumping habits, not measured on a farm |

**Not done yet:** a trial with real Liwa farmers, and a native-speaker review of the Arabic and Urdu. A tester told us the Arabic pronunciation needs work.
