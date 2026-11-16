"""Live store: one SQLite file (data/live.db) written by the poller and read by the app.

Everything a feed returns is kept raw (for replay and tests) next to the parsed rows, so a recorded day can be played
back through the same page. Times are stored in UTC (ISO 8601); the app shows Central Time.
"""

from __future__ import annotations

import json
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone

from stormdesk import config

LIVE_DB = config.REPO_ROOT / "data" / "live.db"

SCHEMA = """
create table if not exists polls (id integer primary key, t text, source text, ok integer, n integer,
    latency_ms integer, error text, meta text);
create table if not exists raw (poll_id integer, body text);
create table if not exists aircraft (t text, hex text, callsign text, reg text, type text, lat real, lon real,
    alt_ft real, agl_ft real, gs_kt real, track real, vrate_fpm real, on_ground integer, dist_nm real, phase text,
    airline integer, carrier text, southwest integer, seats integer, est_people integer, source text);
create index if not exists aircraft_t on aircraft(t);
create index if not exists aircraft_hex on aircraft(hex, t);
create table if not exists movements (t text, hex text, callsign text, kind text, runway text, type text,
    carrier text, est_people integer);
create index if not exists movements_t on movements(t);
create table if not exists status (t text, source text, payload text);
create index if not exists status_src on status(source, t);
create table if not exists events (t text, kind text, severity text, summary text, payload text, source text);
create table if not exists notes (t text, kind text, model text, payload text, cost_usd real);
"""


def path() -> str:
    return os.environ.get("STORMDESK_LIVE_DB", str(LIVE_DB))


@contextmanager
def connect():
    c = sqlite3.connect(path(), timeout=30)
    c.row_factory = sqlite3.Row
    c.execute("pragma journal_mode=wal")
    c.executescript(SCHEMA)
    try:
        yield c
        c.commit()
    finally:
        c.close()


def now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def log_poll(c, t: str, result, n: int | None = None, keep_raw: bool = True) -> int:
    cur = c.execute("insert into polls (t, source, ok, n, latency_ms, error, meta) values (?,?,?,?,?,?,?)",
                    (t, result.source, int(result.ok), n, result.latency_ms, result.error, json.dumps(result.meta)))
    if keep_raw and result.raw:
        c.execute("insert into raw (poll_id, body) values (?,?)", (cur.lastrowid, result.raw))
    return cur.lastrowid


COLS = ("hex", "callsign", "reg", "type", "lat", "lon", "alt_ft", "agl_ft", "gs_kt", "track", "vrate_fpm", "on_ground",
        "dist_nm", "phase", "airline", "carrier", "southwest", "seats", "est_people", "source")


def save_aircraft(c, t: str, rows: list[dict]) -> None:
    c.executemany(f"insert into aircraft (t, {', '.join(COLS)}) values (?{', ?' * len(COLS)})",
                  [(t, *[r.get(k) for k in COLS]) for r in rows])


def save_status(c, t: str, source: str, payload) -> None:
    c.execute("insert into status (t, source, payload) values (?,?,?)", (t, source, json.dumps(payload, default=str)))


def latest_status(c, source: str, at: str | None = None):
    q = "select t, payload from status where source=?" + (" and t<=?" if at else "") + " order by t desc limit 1"
    r = c.execute(q, (source, at) if at else (source,)).fetchone()
    return (r["t"], json.loads(r["payload"])) if r else (None, None)


def picture_at(c, at: str | None = None, window_s: int = 180) -> tuple[str | None, list[dict]]:
    """Latest position of every aircraft seen in the `window_s` seconds before `at` (default: now in the data)."""
    at = at or (c.execute("select max(t) m from aircraft").fetchone()["m"])
    if not at:
        return None, []
    start = (datetime.fromisoformat(at) - timedelta(seconds=window_s)).isoformat()
    rows = c.execute("""select a.* from aircraft a join (select hex, max(t) mt from aircraft where t>? and t<=? group by hex) l
                        on a.hex=l.hex and a.t=l.mt""", (start, at)).fetchall()
    return at, [dict(r) for r in rows]


def trails(c, at: str, minutes: int = 6) -> dict[str, list[dict]]:
    start = (datetime.fromisoformat(at) - timedelta(minutes=minutes)).isoformat()
    out: dict[str, list[dict]] = {}
    for r in c.execute("select hex, t, lat, lon, alt_ft from aircraft where t>? and t<=? order by t", (start, at)):
        out.setdefault(r["hex"], []).append(dict(r))
    return out


def movements_since(c, since: str, until: str | None = None) -> list[dict]:
    q = "select * from movements where t>?" + (" and t<=?" if until else "") + " order by t desc"
    return [dict(r) for r in c.execute(q, (since, until) if until else (since,))]


def last_movement(c, hex_: str) -> dict | None:
    r = c.execute("select * from movements where hex=? order by t desc limit 1", (hex_,)).fetchone()
    return dict(r) if r else None


def add_event(c, t: str, kind: str, severity: str, summary: str, payload: dict, source: str) -> None:
    c.execute("insert into events (t, kind, severity, summary, payload, source) values (?,?,?,?,?,?)",
              (t, kind, severity, summary, json.dumps(payload, default=str), source))


def add_note(c, t: str, kind: str, model: str, payload: dict, cost: float) -> None:
    c.execute("insert into notes (t, kind, model, payload, cost_usd) values (?,?,?,?,?)",
              (t, kind, model, json.dumps(payload, default=str), cost))


def times(c, limit: int = 2000) -> list[str]:
    """Distinct recorded aircraft times, oldest first (for the replay slider)."""
    return [r["t"] for r in c.execute("select distinct t from aircraft order by t desc limit ?", (limit,))][::-1]
