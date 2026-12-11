# Liwa salinity irrigation advisor

Tatweer Hackathon Edition 2, Track 1: Environment.

A WhatsApp-based irrigation advisor for date palm farms in Liwa, Al Dhafra. Each evening, the farmer gets a voice note in Arabic or Urdu that says how long to run the pump tomorrow and which day to run it longer to flush salt below the roots.

## The problem

Liwa farms water their palms with salty groundwater, and many run their pumps the same amount every day whatever the weather or the salinity of the well. Using too much water drains the aquifer and pulls up saltier water. Using too little lets salt build up around the roots. Across Abu Dhabi, around 8,000 farms have been abandoned because of salinity, and date palms face yield losses of up to 50%.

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

## WhatsApp bot

[`bot.py`](bot.py) is a small Flask server for the Twilio WhatsApp sandbox. Send **PLAN** and it replies with tomorrow's pump minutes and the week's salt flush day, for a sample farm for now:

```
Tomorrow (Sun 13 Dec): run the pump 8 min per palm.
Salt flush on Sat 19 Dec: run 41 min that day (32 min extra) to wash salt below the roots.
Your well water (8.0 dS/m) is salty: this plan protects about 97% of the harvest.
```

To run it:

1. `pip install -r requirements.txt`, then `python bot.py` (listens on port 5000).
2. Make port 5000 public with a tunnel such as [ngrok](https://ngrok.com/) (`ngrok http 5000`).
3. In the Twilio Console, open **Messaging → Try it out → Send a WhatsApp message** and set **When a message comes in** to `https://<your-tunnel-url>/whatsapp` (method POST).
4. From your phone, send the sandbox's `join <code>` message, then **PLAN**.

To reject requests that don't come from Twilio, set `TWILIO_AUTH_TOKEN` and `PUBLIC_URL` (the full webhook URL) before starting the server.

## Plan

1. Salinity-aware calculation with tests **(done)**
2. WhatsApp webhook that replies with tomorrow's plan **(done, sample farm)**
3. Setup flow, with farm profiles and salinity readings stored in SQLite
4. Daily scheduled message for each farm
5. Voice notes in and out (Arabic, Urdu) and reading the EC meter from a photo
6. Testing with at least 2 real Liwa farmers by 15 December
7. Impact numbers: groundwater saved per farm per season, and the salinity trend
8. Stretch goal: monthly Sentinel-2 greenness check against neighbouring farms
9. Final submission by 19 December

## Sources

- FAO Irrigation and Drainage Paper 56 (Allen et al., 1998): crop evapotranspiration.
- FAO Irrigation and Drainage Paper 29 (Ayers & Westcot, 1985): water quality for agriculture.
- Open-Meteo weather API.
