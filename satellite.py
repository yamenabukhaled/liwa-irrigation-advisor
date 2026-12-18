"""
CHECK: has any part of the farm lost its green since last year?

Uses free Sentinel-2 images (10 m pixels) from Microsoft's Planetary Computer; no key needed.
The farm is a square around its pin, sized from the palm count. It is split into 3 x 3 zones, and
each zone's greenness (NDVI) is compared with the same weeks last year. Comparing a zone with
itself means roads, buildings and gaps between palms, which look the same every year, cancel out.

It can say where something changed, never why: cleared palms, dry palms and salt all look alike.
"""

import ast
import hashlib
import json
import math
import sys
import time
from array import array
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import date, timedelta
from io import BytesIO
from pathlib import Path
from statistics import fmean, median
from typing import Optional
from urllib.request import Request, urlopen

from PIL import Image, ImageDraw

import irrigation as ir
import media

API = "https://planetarycomputer.microsoft.com/api"
M_PER_DEG_LAT = 110_700

WINDOW_DAYS = 60       # compare the clear images of the last 60 days with the same 60 days last year
MAX_IMAGES = 8
MIN_IMAGES = 4
MAX_CLOUD_PCT = 3
GRID = 30              # the farm is read as 30 x 30 points, 10 x 10 per zone
MIN_SIDE_M = 60        # smaller farms have too few 10 m pixels

# Our own limits, set by testing about 2,000 farm-size squares in Liwa (about 10% get a warning)
ZONE_DROP = 0.25       # zone fell 25% more than the rest of the farm...
ZONE_DROP_HALF = 0.20  # ...and at least 20% in each half of the images, so one odd image can't trigger it
MIN_GREEN = 0.15       # average NDVI last year; bare sand is below 0.1
WHOLE_DROP = 0.12      # the typical zone fell 12%

ZONES = ("nw", "n", "ne", "w", "middle", "e", "sw", "s", "se")


class NoImages(RuntimeError):
    """Not enough clear images, or the satellite service can't be reached."""


@dataclass
class Result:
    kind: str                            # look | paler | steady | small | not_green
    drop_pct: int = 0                    # green lost since last year (zone for 'look', farm otherwise)
    zone: str = ""
    lat: Optional[float] = None          # the spot to visit
    lon: Optional[float] = None
    radius_m: float = 0
    newest: str = ""                     # date of the latest image
    picture: Optional[Path] = None


# --- Satellite service ----------------------------------------------------------

def _fetch(url: str, body: dict = None) -> bytes:
    data = json.dumps(body).encode() if body else None
    for attempt in range(3):
        try:
            req = Request(url, data=data, headers={"Content-Type": "application/json", "User-Agent": "python"})
            with urlopen(req, timeout=30) as r:
                return r.read()
        except OSError as e:
            error = e
            time.sleep(attempt)
    raise NoImages(f"satellite service: {error}")


def scenes(lat: float, lon: float, end: date) -> list:
    """Clear images over this point in the WINDOW_DAYS before end, oldest first, one per day."""
    found = json.loads(_fetch(f"{API}/stac/v1/search", {
        "collections": ["sentinel-2-l2a"],
        "intersects": {"type": "Point", "coordinates": [lon, lat]},
        "datetime": f"{end - timedelta(days=WINDOW_DAYS)}T00:00:00Z/{end}T23:59:59Z",
        "query": {"eo:cloud_cover": {"lt": MAX_CLOUD_PCT}}, "limit": 100}))["features"]
    by_day = {}
    for f in found:
        by_day.setdefault(f["properties"]["datetime"][:10], f)
    return [by_day[d] for d in sorted(by_day)][-MAX_IMAGES:]


def _bbox(lat: float, lon: float, side: float) -> str:
    dy = side / 2 / M_PER_DEG_LAT
    dx = dy / math.cos(math.radians(lat))
    return ",".join(f"{v:.6f}" for v in (lon - dx, lat - dy, lon + dx, lat + dy))


def parse_npy(raw: bytes) -> list:
    """First band of a (bands, GRID, GRID) .npy file as a flat list; pixels without data become None."""
    size = int.from_bytes(raw[8:10], "little")
    header = ast.literal_eval(raw[10:10 + size].decode("latin1"))
    values = array({"<f4": "f", "<f8": "d"}[header["descr"]], raw[10 + size:])
    if sys.byteorder == "big":
        values.byteswap()
    n = GRID * GRID
    return [v if -1 < v < 1 and v != 0 else None for v in values[:n]]


def greenness(scene: dict, lat: float, lon: float, side: float) -> list:
    """NDVI on the GRID x GRID points, north-west first."""
    # Images processed since 2022 (baseline 04.00+) have 1000 added to every band
    shifted = scene["properties"].get("s2:processing_baseline", "0") >= "04.00"
    ndvi = "(B08-B04)/(B08%2BB04-2000)" if shifted else "(B08-B04)/(B08%2BB04)"
    return parse_npy(_fetch(f"{API}/data/v1/item/bbox/{_bbox(lat, lon, side)}.npy?collection=sentinel-2-l2a"
                            f"&item={scene['id']}&expression={ndvi}&asset_as_band=true&width={GRID}&height={GRID}"))


def photo(scene: dict, lat: float, lon: float, side: float, size: int) -> Image.Image:
    raw = _fetch(f"{API}/data/v1/item/bbox/{_bbox(lat, lon, side)}.png?collection=sentinel-2-l2a"
                 f"&item={scene['id']}&assets=visual&width={size}&height={size}")
    return Image.open(BytesIO(raw)).convert("RGB")


# --- The comparison -------------------------------------------------------------

def farm_side(palms: int) -> float:
    """Side of the square (m) that holds this many palms at the calculator's usual spacing."""
    return math.sqrt(palms * ir.Farm.area_per_palm_m2)


def _typical(images: list) -> list:
    """Middle value of each point over several images."""
    out = []
    for values in zip(*images):
        seen = [v for v in values if v is not None]
        out.append(median(seen) if seen else 0.0)
    return out


def _zone_means(grid: list) -> list:
    step = GRID // 3
    return [fmean(grid[y * GRID + x] for y in range(r * step, (r + 1) * step)
                  for x in range(c * step, (c + 1) * step)) for r in range(3) for c in range(3)]


def _ratios(new: list, old: list) -> list:
    return [n / max(o, 0.01) for n, o in zip(_zone_means(new), _zone_means(old))]


def compare(new: list, old: list) -> tuple:
    """
    new, old: lists of NDVI grids (this year, last year). Returns (Result, spot), where spot is the
    centre and radius of the faded patch as shares of the farm's side (0,0 = north-west corner).
    """
    now, then = _typical(new), _typical(old)
    before = _zone_means(then)
    if fmean(before) < MIN_GREEN:
        return Result("not_green"), None

    ratios = _ratios(now, then)
    rest = median(ratios)
    k = min(range(9), key=lambda i: ratios[i])

    def extra_drop(r):
        return 1 - r[k] / max(median(r), 0.01)

    halves = [extra_drop(_ratios(_typical(new[s::2]), _typical(old[s::2]))) for s in (0, 1)]
    if extra_drop(ratios) >= ZONE_DROP and min(halves) >= ZONE_DROP_HALF and before[k] >= MIN_GREEN:
        x, y, radius = _patch(now, then, rest, k)
        zone = ZONES[min(2, int(y * 3)) * 3 + min(2, int(x * 3))]
        return Result("look", drop_pct=round(100 * (1 - ratios[k])), zone=zone), (x, y, radius)
    drop = round(100 * (1 - rest))
    return Result("paler" if 1 - rest >= WHOLE_DROP else "steady", drop_pct=drop), None


def _patch(now: list, then: list, rest: float, k: int) -> tuple:
    """Centre and radius of the green lost in and around zone k, weighted by how much was lost."""
    step = GRID // 3
    r, c = divmod(k, 3)
    points = []
    for y in range(max(0, r * step - step // 2), min(GRID, (r + 1) * step + step // 2)):
        for x in range(max(0, c * step - step // 2), min(GRID, (c + 1) * step + step // 2)):
            i = y * GRID + x
            lost = then[i] * rest - now[i]
            if then[i] >= MIN_GREEN and lost > 0.3 * then[i] * rest:
                points.append((x + 0.5, y + 0.5, lost))
    if not points:
        return (c + 0.5) / 3, (r + 0.5) / 3, 1 / 6
    total = sum(p[2] for p in points)
    cx, cy = (sum(p[i] * p[2] for p in points) / total for i in (0, 1))
    spread = math.sqrt(sum(p[2] * ((p[0] - cx) ** 2 + (p[1] - cy) ** 2) for p in points) / total)
    return cx / GRID, cy / GRID, min(0.3, max(0.1, 1.6 * spread / GRID))


# --- Pictures (only dates and shapes, so they work in every language) ------------

PX = 560
VIEW = 1.5             # the picture shows 1.5 times the farm's side


def _label(iso: str) -> str:
    d = date.fromisoformat(iso)
    return f"{d.day}/{d.month}/{d.year}"


def _panel(scene: dict, lat: float, lon: float, side: float, spot=None) -> Image.Image:
    native = max(12, round(side * VIEW / 10))
    img = photo(scene, lat, lon, side * VIEW, native).resize((PX, PX), Image.Resampling.BICUBIC)
    d = ImageDraw.Draw(img)
    farm = PX / VIEW
    edge = (PX - farm) / 2
    d.rectangle([edge, edge, edge + farm, edge + farm], outline="white", width=4)
    if spot:
        x, y, r = edge + spot[0] * farm, edge + spot[1] * farm, spot[2] * farm
        d.ellipse([x - r, y - r, x + r, y + r], outline=(225, 30, 30), width=7)
    return img


def _picture(panels: list, key: str) -> Path:
    """panels: [(date, image)], side by side with their dates on top."""
    gap, top, bottom = 20, 64, 44
    img = Image.new("RGB", (gap + len(panels) * (PX + gap), top + PX + bottom), media.SAND)
    d = ImageDraw.Draw(img)
    for i, (day, panel) in enumerate(panels):
        x = gap + i * (PX + gap)
        d.text((x, 14), _label(day), font=media._font(34 // media.S), fill=media.DARK)
        img.paste(panel, (x, top))
    d.text((gap, top + PX + 10), "Contains modified Copernicus Sentinel-2 data", font=media._font(18 // media.S), fill=media.MUTED)
    path = media.media_dir() / f"satellite-{hashlib.sha1(key.encode()).hexdigest()[:16]}.png"
    img.save(path)
    return path


def _day(scene: dict) -> str:
    return scene["properties"]["datetime"][:10]


# --- What the chat uses ----------------------------------------------------------

def preview(lat: float, lon: float, palms: int, today: date = None) -> Path:
    """Latest picture with the farm's square, so the farmer can confirm it. Raises NoImages."""
    found = scenes(lat, lon, today or date.today())
    if not found:
        raise NoImages("no clear image")
    panel = _panel(found[-1], lat, lon, farm_side(palms))
    return _picture([(_day(found[-1]), panel)], f"preview|{lat}|{lon}|{palms}|{found[-1]['id']}")


def check(lat: float, lon: float, palms: int, today: date = None) -> Result:
    """Compare the farm with last year. Raises NoImages."""
    today = today or date.today()
    side = farm_side(palms)
    if side < MIN_SIDE_M:
        return Result("small")
    with ThreadPoolExecutor(8) as pool:
        new, old = pool.map(lambda end: scenes(lat, lon, end), (today, today - timedelta(days=365)))
        if min(len(new), len(old)) < MIN_IMAGES:
            raise NoImages("too few clear images")
        grids = list(pool.map(lambda s: greenness(s, lat, lon, side), new + old))
        result, spot = compare(grids[:len(new)], grids[len(new):])
        result.newest = _day(new[-1])
        if result.kind in ("small", "not_green"):
            return result
        panels = list(pool.map(lambda s: _panel(s, lat, lon, side, spot), (old[-1], new[-1])))
    if spot:
        dy = (0.5 - spot[1]) * side / M_PER_DEG_LAT
        dx = (spot[0] - 0.5) * side / M_PER_DEG_LAT / math.cos(math.radians(lat))
        result.lat, result.lon, result.radius_m = round(lat + dy, 5), round(lon + dx, 5), spot[2] * side
    result.picture = _picture([(_day(old[-1]), panels[0]), (_day(new[-1]), panels[1])],
                              f"check|{lat}|{lon}|{palms}|{new[-1]['id']}")
    return result


if __name__ == "__main__":     # py satellite.py 23.13 53.77 200
    print(check(float(sys.argv[1]), float(sys.argv[2]), int(sys.argv[3])))
