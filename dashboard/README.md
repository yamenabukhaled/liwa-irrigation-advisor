# Spoffee

A local authority dashboard for simulated date palm farms in Liwa. All four views run on the same dataset. No credentials, bot database, npm build or Python dependencies are required for the dashboard.

## Deploy Spoffee on Vercel

1. Merge the dashboard files into the existing repository. Keep the shared irrigation.py at the repository root.
2. Import the repository as a separate Vercel project. Choose **Other** for Framework Preset and leave **Root Directory** at the repository root. Leave build and output overrides off. No environment variables are required.
3. Deploy. Check the homepage, satellite imagery, one farm and the forecast date. Check the production URL in a signed-out browser before sharing it.

The root vercel.json routes / to the read-only Python function at /api/outlook. Only the two map images go into the static output. The deployment allowlist excludes the messaging stack, bot dependencies, local caches and credentials. Keep this project separate from any bot deployment. The function uses the shared calculator and simulated profiles. Vercel can reuse a response for up to an hour, capped at UAE midnight. On a forecast failure visitors see the dated snapshot and a new request can retry after one minute. Reload to pick up changes.

The hosted site requests Satoshi from Fontshare. Keep the font binaries and the offline export out of Git. Confirm imagery publication permissions before sharing publicly.

Run python -m unittest dashboard.test_dashboard dashboard.test_hosted and node dashboard/build.cjs from the repository root for local checks.


## Run locally

Open **Spoffee.html** directly for the fixed, offline demo. The portable export embeds the imagery, interface and evaluated data. The file is generated and ignored by Git.

To recalculate against current weather, double-click **Start-Spoffee.cmd** on Windows, or run these commands from the repository root with Python 3.10+.

```sh
python -m dashboard --open
python -m dashboard --offline --open
python -m dashboard --offline --export
```

Choose one command. The first uses Open-Meteo and the last two use the reference week. The server binds to 127.0.0.1:8765 by default. Use --port to change this. Stop it with Ctrl+C. Refresh the page to pick up revised model output. The server checks every 15 minutes and caches complete same-day forecasts for an hour. The page shows a dated snapshot on network failure when no usable same-day cache exists. The forecast is regional for this compact survey area. The snapshot is from [Open-Meteo](https://api.open-meteo.com/v1/forecast?latitude=23.1583&longitude=53.759&daily=et0_fao_evapotranspiration,temperature_2m_max&timezone=Asia%2FDubai&forecast_days=8) on 18 December 2026, UAE time.

## Demo path

1. Open Overview and inspect the net weekly volume in View breakdown.
2. Select LW-024 to see why a well below 16 dS/m can still be critical. Inspect the Saturday schedule and the 30-day change in History.
3. In Farms, compare Attention with Opportunities. Click a legend category to isolate a priority. Scroll, pinch, double-click or use +/− on the map. Escape dismisses a panel or exits the expanded map.
4. Use Insights to filter by irrigation method. Select a count to open matching farms. Inspect the chart with a pointer or left and right arrow keys.
5. In Impact, vary reach and adherence. The isometric plots illustrate reach only. The projection uses the sample mean net change and assumes proportional adoption.

## Implementation and limits

- model.py builds 42 reproducible profiles, 56 days of simulated delivery and confirmation history and nine well measurements per farm. Dates are relative to the forecast issue day. A new forecast creates a corresponding demonstration window, not a real longitudinal database.
- Simulated habits were calibrated against the reference weather. They stay fixed when the forecast changes. Keep this in mind if comparing other seasons. A negative net value means additional regional water is required.
- irrigation.plan_week provides both volumes. Whole-litre usual minus recommended gives each net change. This can differ by a litre from subtracting before rounding. The single weekly flush is shown on Saturday. The bot can revise its shorter-range Saturday estimate.
- Red at EC ≥16 dS/m or ≥3 dS/m increase in 30 days. Amber at ≥7 and <16, a week without confirmation, or a baseline below weekly advice. Confirmation is a simulated reply, not verified consumption. These review rules are illustrative.
- plots.json contains approximate visible plot outlines, not surveyed parcels. The map has bounded coverage around the simulated group. The coordinates use EPSG:3857 with the extent in model.py. The context frame adds 720 units horizontally and 500 vertically on each side.
- Imagery from [Esri World Imagery](https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer), Esri, Maxar, Earthstar Geographics and GIS User Community. Satoshi by Indian Type Foundry, loaded from the local Windows user installation when available. The standalone build includes this local font. Review asset terms before public redistribution.
- Edit the templates in public/. Run --export again to rebuild the portable version. The HTML template itself requires substitution by the Python renderer.

## Tests

Run `python -m unittest dashboard.test_dashboard`. For optional browser checks, build the offline export, then run `node dashboard/ui.test.cjs` with Playwright and its Chromium browser available. SPOFFEE_CHROMIUM optionally specifies the executable path.
