"""SQLite storage: farm profiles, salinity readings, message log, evening sends.
Timestamps are UAE time (UTC+4)."""

import sqlite3
from contextlib import closing

import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS farms (
    phone TEXT PRIMARY KEY,            -- 'whatsapp:+971...'
    lang TEXT NOT NULL DEFAULT 'en',   -- en | ar | ur
    step TEXT NOT NULL DEFAULT 'lang', -- setup step, 'done' when complete
    lat REAL, lon REAL,
    palms INTEGER,
    method TEXT,
    pump_l_per_min REAL,
    usual_minutes_per_day REAL,
    well_ec REAL,
    ec_is_default INTEGER NOT NULL DEFAULT 0,
    flow_is_default INTEGER NOT NULL DEFAULT 0,  -- 1 = no bucket test yet, typical flow used
    created_at TEXT DEFAULT (datetime('now', '+4 hours')),
    updated_at TEXT DEFAULT (datetime('now', '+4 hours'))
);
CREATE TABLE IF NOT EXISTS ec_readings (
    id INTEGER PRIMARY KEY, phone TEXT, ec REAL, at TEXT DEFAULT (datetime('now', '+4 hours'))
);
CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY, phone TEXT, direction TEXT, body TEXT, at TEXT DEFAULT (datetime('now', '+4 hours'))
);
CREATE TABLE IF NOT EXISTS workers (
    phone TEXT PRIMARY KEY,            -- worker's WhatsApp number
    farm_phone TEXT NOT NULL,          -- owner who added them
    lang TEXT,                         -- NULL until they pick a flag
    added_at TEXT DEFAULT (datetime('now', '+4 hours'))
);
CREATE TABLE IF NOT EXISTS daily_sends (
    phone TEXT, day TEXT, status TEXT, at TEXT DEFAULT (datetime('now', '+4 hours')),
    PRIMARY KEY (phone, day)
);
"""

FARM_FIELDS = {"lang", "step", "lat", "lon", "palms", "method", "pump_l_per_min",
               "usual_minutes_per_day", "well_ec", "ec_is_default", "flow_is_default"}


def connect() -> sqlite3.Connection:
    conn = sqlite3.connect(config.get("DB_PATH", str(config.ROOT / "farms.db")))
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    # Databases made before the optional bucket test lack this column
    if "flow_is_default" not in {r[1] for r in conn.execute("PRAGMA table_info(farms)")}:
        conn.execute("ALTER TABLE farms ADD COLUMN flow_is_default INTEGER NOT NULL DEFAULT 0")
    return conn


def _run(sql: str, params=()) -> list:
    with closing(connect()) as conn, conn:
        return [dict(r) for r in conn.execute(sql, params).fetchall()]


def get_farm(phone: str):
    rows = _run("SELECT * FROM farms WHERE phone = ?", (phone,))
    return rows[0] if rows else None


def create_farm(phone: str) -> dict:
    _run("INSERT OR IGNORE INTO farms (phone) VALUES (?)", (phone,))
    return get_farm(phone)


def update_farm(phone: str, **fields) -> dict:
    bad = set(fields) - FARM_FIELDS
    if bad:
        raise ValueError(f"unknown farm fields: {bad}")
    sets = ", ".join(f"{k} = ?" for k in fields)
    _run(f"UPDATE farms SET {sets}, updated_at = datetime('now', '+4 hours') WHERE phone = ?",
         (*fields.values(), phone))
    return get_farm(phone)


def delete_farm(phone: str) -> None:
    _run("DELETE FROM farms WHERE phone = ?", (phone,))


def add_ec(phone: str, ec: float) -> None:
    _run("INSERT INTO ec_readings (phone, ec) VALUES (?, ?)", (phone, ec))
    update_farm(phone, well_ec=ec, ec_is_default=0)


def log_message(phone: str, direction: str, body: str) -> None:
    _run("INSERT INTO messages (phone, direction, body) VALUES (?, ?, ?)", (phone, direction, body))


def ready_farms() -> list:
    return _run("SELECT * FROM farms WHERE step = 'done'")


def sent_on(phone: str, day: str) -> bool:
    return bool(_run("SELECT 1 FROM daily_sends WHERE phone = ? AND day = ?", (phone, day)))


def record_send(phone: str, day: str, status: str) -> None:
    _run("INSERT OR REPLACE INTO daily_sends (phone, day, status) VALUES (?, ?, ?)",
         (phone, day, status))


def add_worker(phone: str, farm_phone: str, lang: str = None) -> None:
    _run("INSERT OR REPLACE INTO workers (phone, farm_phone, lang) VALUES (?, ?, ?)",
         (phone, farm_phone, lang))


def remove_worker(phone: str, farm_phone: str) -> bool:
    found = _run("SELECT 1 FROM workers WHERE phone = ? AND farm_phone = ?", (phone, farm_phone))
    _run("DELETE FROM workers WHERE phone = ? AND farm_phone = ?", (phone, farm_phone))
    return bool(found)


def get_worker(phone: str):
    rows = _run("SELECT * FROM workers WHERE phone = ?", (phone,))
    return rows[0] if rows else None


def set_worker_lang(phone: str, lang: str) -> None:
    _run("UPDATE workers SET lang = ? WHERE phone = ?", (lang, phone))


def workers_of(farm_phone: str) -> list:
    return _run("SELECT * FROM workers WHERE farm_phone = ? ORDER BY added_at", (farm_phone,))


def report() -> dict:
    """Everything needed as test evidence."""
    return {
        "farms": _run("SELECT * FROM farms ORDER BY created_at"),
        "workers": _run("SELECT * FROM workers ORDER BY added_at"),
        "ec_readings": _run("SELECT * FROM ec_readings ORDER BY at"),
        "sends": _run("SELECT * FROM daily_sends ORDER BY day, phone"),
        "messages": _run("SELECT * FROM messages ORDER BY id"),
    }
