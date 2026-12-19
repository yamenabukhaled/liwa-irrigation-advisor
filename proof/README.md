# Proof

Everything here came from the running project on 19 December 2026. The farms are simulated or found by satellite; none belongs to a tester. [What is real](../README.md#what-is-real) lists which parts are live and which are simulated.

| Proof | Where |
|---|---|
| Video: test and simulation, in English and Arabic | [youtu.be/E2bFT_H_Jn0](https://youtu.be/E2bFT_H_Jn0) |
| Dashboard you can use now | [liwa-irrigation-dashboard.vercel.app](https://liwa-irrigation-dashboard.vercel.app) |
| What our two testers said, and what we changed | [TESTING.md](../TESTING.md#results) |
| How the data flows | [Diagram](../README.md#how-it-works) |
| Automated tests: 130 passed | [test-results.txt](test-results.txt) |

## 1. The evening plan

A simulated farm in central Liwa: 200 palms, bubbler irrigation, a very salty well (16 dS/m) and a usual pump time of 50 minutes a day. The weather is the live forecast.

> Tomorrow (Sun 20/12): run the pump 15 min per palm.<br>
> Next salt flush: Sat 26/12, 63 min.<br>
> Your well water is salty (16.0 dS/m): this plan protects about 79% of the harvest.<br>
> Send 👍 after watering.

The farmer gets this picture card and a [voice note](evening-voice-note.mp3):

<img src="evening-card.png" width="420" alt="Picture card with tomorrow's pump minutes and the week ahead">

`SAVED` then answers:

> This week: about 568,792 liters saved for the whole farm (61% less than your usual 50 min a day).

This is an estimate against the pump time we assumed, not a measurement.

## 2. CHECK: where to look first

A real farm near Mezaira'a that we found by satellite. The palm count (600) is our estimate. The bot first asks if it has the right place:

<img src="check-is-this-your-farm.png" width="420" alt="Satellite picture with a square around the farm">

Then it compares the farm with the same weeks last year:

> ⚠️ Look here first: the south-west corner of your farm.<br>
> It is about 55% less green than at this time last year. The rest of the farm changed less.

<img src="check-before-after.png" width="640" alt="Satellite pictures of the farm last year and this year, with the changed corner marked">

We don't know why this corner changed. The bot says so too: *"A satellite can see that something changed, not why."*

## 3. The dashboard

42 simulated farms, with the live forecast and the same calculation as the bot.

<img src="dashboard.png" width="760" alt="Dashboard overview with a map of 42 simulated farms">
