# Liwa salinity irrigation advisor

Tatweer Hackathon Edition 2, Track 1: Environment.

A chat-based irrigation advisor for date palm farms in Liwa, Al Dhafra. It runs on Telegram, and we also built a WhatsApp version. Each evening, the farmer gets a picture card and a voice note in English, Arabic or Urdu that say how long to run the pump tomorrow and which day to run it longer to flush salt below the roots.

**[Open the live dashboard](https://liwa-irrigation-dashboard.vercel.app)**: an overview of 42 simulated farms for local authorities, using the live weather forecast and the same calculation as the bot.

**[Watch the demo video](https://youtu.be/mqYQrvOfFAE)**

**[For the judges](JUDGES.md)**: proof it works, how it works, what is new and what is real, in one place.

## The problem

Liwa farms water their palms with salty groundwater, and many run their pumps the same amount every day whatever the weather or the salinity of the well. Using too much water drains the aquifer and pulls up saltier water. Using too little lets salt build up around the roots. Across Abu Dhabi, around 8,000 farms have been abandoned because of salinity, and date palms face yield losses of up to 50%.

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

## First piece of work: the salinity-aware calculation

[`irrigation.py`](irrigation.py) turns a weather forecast and one salinity reading from the well into pump minutes for each palm:

1. **Water demand:** daily reference evapotranspiration (ET0) from the [Open-Meteo](https://open-meteo.com/) forecast (FAO-56 Penman-Monteith).
2. **Crop need:** ETc = Kc × Kr × ET0, where Kc = 0.95 for date palms (FAO-56 Table 12) and Kr reduces the need for bubbler and drip, which wet only part of the ground.
3. **Salt:** the leaching requirement from FAO-29 (Ayers & Westcot), based on the well's salinity and the date palm's salt tolerance (no yield loss up to 4.0 dS/m in the soil, then 3.6% loss per extra dS/m).
4. **Advice:** daily water = crop need ÷ irrigation efficiency, plus one **weekly salt flush** that brings the drained fraction up to the leaching requirement. Water already lost to inefficiency counts towards leaching, so it isn't added twice.
5. **Impact:** liters saved compared with the farmer's usual pump time.

If the water is too salty for a full yield, the tool lowers the yield target and tells the farmer. It doesn't recommend more leaching than half of the applied water.

### Sample run (live December forecast, well at 8 dS/m, bubbler, 200 palms)

```
date           ET0   Tmax   L/palm  min/palm
2026-12-10    4.87   24.9    217.7      10.9
2026-12-11     4.2   23.4    187.8       9.4
2026-12-12    3.74   23.7    167.2       8.4
2026-12-13     3.4   25.4    152.0       7.6
2026-12-14    2.87   24.8    128.3       6.4
2026-12-15    3.65   26.9    163.2       8.2
2026-12-16    3.68   28.4    164.5       8.2

Salt flush on 2026-12-16: +689.2 L per palm (+34.5 min), leaching fraction 0.495.
Note: water at 8.0 dS/m is too salty for 100% yield. Plan protects 97% instead.
```

### Run it

Needs Python 3.10 or later and no extra packages.

```
python irrigation.py             # live 7-day forecast for a sample Liwa farm
python irrigation.py --offline   # sample weather, no internet needed
python -m unittest -v            # all tests
```

The values marked `ASSUMPTION` in the code (efficiencies, palm spacing, canopy cover, usual pump time) will be replaced with real values from the farmers we test with.

## The chat bot

The bot is built so that **a farm worker never has to read or type**. Many workers on Liwa farms are migrants, and some can't read, so there are two roles:

- **Farm owner or supervisor (can read):** sets the farm up once by text chat and adds workers by phone number.
- **Farm worker:** only ever receives **voice notes** and a **picture card**, and replies with 👍.

### Farm owner setup

The first time the owner messages the bot, it asks a few questions in **English, Arabic or Urdu**:

1. Language
2. Farm location (a location pin)
3. Number of palms
4. Irrigation method (flood, bubbler or drip)
5. Bucket test: seconds to fill a 10-liter bucket at one palm, which gives the pump flow
6. Usual pump minutes per day, which is the baseline for water saved
7. Well salinity from an EC meter (or SKIP to use a typical Liwa value until they have one)

Then the owner adds each worker, optionally with their language: `WORKER 050 123 4567 urdu`.

### What a worker gets

1. The worker sends anything (a 👋 is enough).
2. If the owner didn't set their language, they get two short voice notes, *"for Urdu send the Pakistani flag"* and *"for Arabic send the UAE flag"*, and tap the 🇵🇰 or 🇦🇪 button (or send the flag).
3. **Every evening at 6 pm** (UAE time) they get:
   - a **picture card** with only numbers and icons, so it works in any language: tomorrow's pump minutes in large type, and the week ahead with the Saturday salt flush in blue
   - a **voice note** (Pakistani Urdu or Emirati Arabic voice): *"Tomorrow, Sunday, run the pump for 8 minutes for each palm. On Saturday, wash out the salt: run the pump for 41 minutes. After watering, send a thumbs up."*
4. They tap 👍 after watering and hear "thank you". Any other message, including a voice note, gets tomorrow's plan again.

The owner gets the same picture and voice note, plus the plan as text:

```
Tomorrow (Sun 13/12): run the pump 8 min per palm.
Next salt flush: Sat 19/12, 41 min.
Your well water is salty (8.0 dS/m): this plan protects about 97% of the harvest.
Send 👍 after watering.
```

Owner commands:

| Command | What it does |
|---|---|
| `PLAN` / `خطة` / `پلان` | Tomorrow's pump time |
| `EC 7.5` | Save a new salinity reading |
| `SAVED` / `توفير` / `بچت` | Water saved this week compared with the usual pump time |
| `CHECK` / `فحص` / `چیک` | Satellite check: is part of the farm losing its green? |
| `WORKER 0501234567 [urdu/arabic]` | Add a worker |
| `WORKERS`, `REMOVE 0501234567` | List or remove workers |
| 👍 / `DONE` | Confirm watering (logged as evidence) |
| `HELP`, `LANGUAGE`, `RESET` | Options, change language, start setup again |

Arabic and Urdu digits are understood, and EC readings in µS/cm are converted automatically. Voice notes use [edge-tts](https://github.com/rany2/edge-tts), a free, unofficial interface to Microsoft's neural voices. It's fine for a prototype; a real launch would switch to Azure Speech, which offers the same voices.

### CHECK: a look at the farm from space

Farmers who are told to water less want to know their palms are coping. `CHECK` answers that, and says where to look first:

1. The bot sends the latest satellite picture with a square around the farm (sized from the palm count) and asks *"Is this your farm?"*. A new location pin moves it.
2. It compares each part of the farm with the same part in the same weeks last year, using free Sentinel-2 images (10 m pixels, no key needed).
3. The answer is **look here first** (with a before and after picture, a map pin and a checklist), **whole farm paler**, **nothing stands out**, or **I can't tell**.

Comparing each part with itself means roads, buildings and gaps between palms cancel out. We tried the method on about 2,000 farm-size squares across Liwa: about 10% were flagged, and a second set of images confirmed 87% of those. That shows the change is real, not what caused it. **A satellite can't tell dry palms from salt or from palms the farmer removed**, so the bot asks the farmer to go and look. The limits in `satellite.py` are our own, and farms under about 60 palms are too small to check.

### Code

| File | Role |
|---|---|
| [`irrigation.py`](irrigation.py) | The salinity-aware calculation |
| [`advice.py`](advice.py) | Turns a farm + forecast into tomorrow's advice, with a fixed weekly flush day |
| [`satellite.py`](satellite.py) | `CHECK`: compares the farm with the same weeks last year |
| [`conversation.py`](conversation.py) | Setup questions and commands |
| [`texts.py`](texts.py) | Every message and voice script in English, Arabic and Urdu |
| [`media.py`](media.py) | Voice notes (edge-tts) and number-only picture cards (Pillow) |
| [`db.py`](db.py) | SQLite: farms, workers, salinity readings, message log, evening sends |
| [`scheduler.py`](scheduler.py) + [`messaging.py`](messaging.py) | The 6 pm message, sent through Meta, Twilio or Telegram |
| [`bot.py`](bot.py) | Flask webhooks for Meta (`/meta`) and Twilio (`/whatsapp`) |
| [`meta.py`](meta.py) | Meta WhatsApp Cloud API: send text, pictures, voice notes and buttons; read incoming messages |
| [`telegram.py`](telegram.py) | The same chat on Telegram: buttons, pictures and voice notes, with no tunnel needed |
| [`dashboard/`](dashboard/README.md) | Authority dashboard with simulated farms, hosted at [liwa-irrigation-dashboard.vercel.app](https://liwa-irrigation-dashboard.vercel.app) |
| [`manage.py`](manage.py) | Team tools: chat in the terminal, send now, report |

### Try it without WhatsApp

```
pip install -r requirements.txt
python manage.py chat        # chat in the terminal: /loc 23.13 53.77 sends a pin, /as 0501234567 switches to a worker
python manage.py send-now    # print tonight's message for every farm (dry run without Twilio settings)
python manage.py report      # farms, workers, salinity readings, sends and 👍 replies
python -m unittest -v        # all tests, no internet needed
```

### Testing

[TESTING.md](TESTING.md) is the guide for testers: two simulated farms at real Liwa locations, the steps, the questions we ask afterwards, and a results table.

### Connect it to WhatsApp

The bot works with **Meta's WhatsApp Cloud API** (free test number, tap buttons) or the **Twilio** sandbox. `WHATSAPP_PROVIDER` in `.env` chooses which.

**Meta (default)**

1. In [Meta for Developers](https://developers.facebook.com/apps), create an app with the **"Connect with customers through WhatsApp"** use case. Under **WhatsApp → API Setup**, generate an access token and add each tester's phone number as a recipient (the test number allows up to 5).
2. Copy `.env.example` to `.env` and fill in `META_ACCESS_TOKEN`, `META_PHONE_NUMBER_ID`, a random `META_VERIFY_TOKEN`, and (recommended) `META_APP_SECRET`.
3. Run `python bot.py` (port 5000) and make it public with a tunnel such as [ngrok](https://ngrok.com/): `ngrok http 5000`.
4. Under **WhatsApp → Configuration**, set the callback URL to `https://<your-tunnel>/meta`, paste the same verify token, click **Verify and save**, then subscribe to the **messages** field.
5. Send **hi** to the test number from WhatsApp.

With Meta, people tap buttons instead of typing: language, irrigation method, "skip", and a **👍** under every plan. Pictures and voice notes are uploaded to Meta, so no public media address is needed.

**Twilio**

Set `WHATSAPP_PROVIDER=twilio` and the `TWILIO_*` and `PUBLIC_URL` values. In the sandbox settings, set **When a message comes in** to `https://<your-tunnel>/whatsapp` (POST), then send the sandbox's `join <code>` message from your phone.

**Telegram (optional, works next to WhatsApp)**

Message [@BotFather](https://t.me/BotFather), send `/newbot`, and put the token in `.env` as `TELEGRAM_BOT_TOKEN`. Run `python bot.py` and open the `t.me` link it prints. No tunnel, webhook or business account is needed. Adding workers by phone number only works on WhatsApp.

On either WhatsApp service, WhatsApp only delivers the evening message if the person has messaged the bot in the last 24 hours, which is one reason every message asks for a 👍.

## Plan

1. Salinity-aware calculation with tests **(done)**
2. WhatsApp and Telegram chat **(done)**
3. Setup chat, with farm profiles and salinity readings stored in SQLite **(done)**
4. Evening message for each farm **(done)**
5. Arabic and Urdu messages, voice notes and picture cards for workers who can't read **(done, native-speaker review pending)**; understanding workers' voice notes and reading the EC meter from a photo next
6. Testing with two people on simulated Liwa farms **(done, see [TESTING.md](TESTING.md))**; a trial with real Liwa farmers next
7. Impact numbers: groundwater saved per farm per season, and the salinity trend, measured in that trial
8. `CHECK`: Sentinel-2 comparison with the same weeks last year **(done)**
9. Final submission by 19 December

## Sources

- FAO Irrigation and Drainage Paper 56 (Allen et al., 1998): crop evapotranspiration.
- FAO Irrigation and Drainage Paper 29 (Ayers & Westcot, 1985): water quality for agriculture.
- Open-Meteo weather API.
