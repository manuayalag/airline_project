"""The live poller: one process that reads every feed on its own schedule and writes data/live.db.

    python -m stormdesk.live.poller                 # run until stopped (Ctrl+C)
    python -m stormdesk.live.poller --minutes 180   # record three hours
    python -m stormdesk.live.poller --once          # one pass of every source (smoke test)
    python -m stormdesk.live.poller --no-llm        # never call Claude, even with a key

Intervals respect the free tiers: OpenSky anonymous allows 400 credits a day (one poll every 4 minutes); with a free
account (4,000 a day) it polls every 30 s. FlightAware pages are capped per day (AEROAPI_MAX_PAGES_PER_DAY, $0.005 each).
"""

from __future__ import annotations

import argparse
import json
import os
import time
from datetime import datetime, timedelta, timezone

from stormdesk.live import events as ev
from stormdesk.live import feeds, picture, store
from stormdesk.llm.provider import load_env

INTERVALS = {"adsblol": 60, "opensky": 240, "opensky_auth": 30, "faa_nas": 120, "metar": 600, "taf": 1800, "nws": 300,
             "aeroapi": 900, "analyst_heartbeat": 1800}
DEDUP_MIN = 45
RETRY_S = 60                 # retry a failed source after one minute instead of waiting its full interval


class Poller:
    def __init__(self, use_llm: bool = True):
        load_env()
        self.token = feeds.OpenSkyToken()
        self.next_at: dict[str, float] = {}
        self.last_rows: dict[str, tuple[float, list]] = {}
        self.prev_state: dict[str, dict] = {}
        self.prev_payload: dict[str, object] = {}
        self.aero_pages_today, self.aero_day = 0, None
        self.aero_cap = int(os.environ.get("AEROAPI_MAX_PAGES_PER_DAY", "200"))
        self.use_llm = use_llm
        self.last_analyst = 0.0
        self.pending_events: list[dict] = []
        self.regulatory_retry_at = 0.0

    def due(self, key: str, every: int) -> bool:
        t = time.time()
        if t >= self.next_at.get(key, 0):
            self.next_at[key] = t + every
            return True
        return False

    # -------------------------------------------------------------------------------------------- aircraft
    def aircraft(self, c, t: str, force: bool = False) -> None:
        updated = False
        if force or self.due("adsblol", INTERVALS["adsblol"]):
            r = feeds.adsblol()
            store.log_poll(c, t, r, len(r.data) if r.ok else None)
            if r.ok:
                self.last_rows["adsblol"] = (time.time(), r.data)
                updated = True
            else:
                self.next_at["adsblol"] = time.time() + 180          # slow or failing: back off, OpenSky covers
        every = INTERVALS["opensky_auth"] if self.token.configured else INTERVALS["opensky"]
        if force or self.due("opensky", every):
            r = feeds.opensky(self.token)
            store.log_poll(c, t, r, len(r.data) if r.ok else None)
            if r.ok:
                self.last_rows["opensky"] = (time.time(), r.data)
                updated = True
        if not updated:
            return
        fresh = lambda k: self.last_rows[k][1] if k in self.last_rows and time.time() - self.last_rows[k][0] < 300 else []
        rows = [picture.enrich(x) for x in picture.merge(fresh("adsblol"), fresh("opensky"))]
        rows = [x for x in rows if x["dist_nm"] <= picture.RADIUS_FOR_COUNT]
        store.save_aircraft(c, t, rows)
        for x in rows:
            kind = picture.movement(self.prev_state.get(x["hex"]), x)
            self.prev_state[x["hex"]] = x
            if not kind:
                continue
            last = store.last_movement(c, x["hex"])
            if last and datetime.fromisoformat(t) - datetime.fromisoformat(last["t"]) < timedelta(minutes=DEDUP_MIN):
                continue
            c.execute("insert into movements (t, hex, callsign, kind, runway, type, carrier, est_people) values (?,?,?,?,?,?,?,?)",
                      (t, x["hex"], x["callsign"], kind, picture.runway_for(x.get("track")), x.get("type"), x.get("carrier"),
                       x.get("est_people")))

    # -------------------------------------------------------------------------------------------- status feeds
    def status(self, c, t: str, name: str, fetch, detect=None, force: bool = False, every: int | None = None) -> None:
        if not (force or self.due(name, every or INTERVALS[name])):
            return
        r = fetch()
        store.log_poll(c, t, r, len(r.data) if r.ok and isinstance(r.data, list) else None, keep_raw=(name != "faa_nas"))
        if not r.ok:
            self.next_at[name] = time.time() + RETRY_S          # a network blip should not cost a whole interval
            return
        store.save_status(c, t, name, r.data)
        if detect:
            prev = self.prev_payload.get(name)
            if prev is None:
                _, prev = store.latest_status(c, name, at=(datetime.fromisoformat(t) - timedelta(seconds=1)).isoformat())
            for e in detect(prev, r.data):
                store.add_event(c, t, e["kind"], e["severity"], e["summary"], e["payload"], name)
                self.pending_events.append(e)
        self.prev_payload[name] = r.data

    def aeroapi(self, c, t: str, force: bool = False) -> None:
        if not feeds.aeroapi_configured() or not (force or self.due("aeroapi", INTERVALS["aeroapi"])):
            return
        day = t[:10]
        if day != self.aero_day:
            self.aero_day, self.aero_pages_today = day, 0
        now = datetime.fromisoformat(t)
        start, end = (now - timedelta(hours=1)).isoformat(), (now + timedelta(hours=6)).isoformat()
        for kind in ("scheduled_arrivals", "scheduled_departures"):
            if self.aero_pages_today + 2 > self.aero_cap:
                return
            r = feeds.aeroapi_airport(kind, start, end, max_pages=2)
            pages = 0
            try:
                pages = int(json.loads(r.raw).get("num_pages", 1)) if r.raw else 0
            except Exception:
                pages = 1
            self.aero_pages_today += pages
            r.meta["pages"] = pages
            store.log_poll(c, t, r, len(r.data) if r.ok else None)
            if r.ok:
                store.save_status(c, t, f"aeroapi_{kind}", r.data)
            else:
                self.next_at["aeroapi"] = time.time() + RETRY_S
                return

    # -------------------------------------------------------------------------------------------- Claude
    def claude(self, c, t: str) -> None:
        if not self.use_llm:
            return
        from stormdesk.live import analyst
        material = [e for e in self.pending_events if e["severity"] in ("high", "medium")]
        heartbeat = time.time() - self.last_analyst > INTERVALS["analyst_heartbeat"]
        if (material or heartbeat) and analyst.enabled():
            try:
                analyst.run(c, t, reason=[e["summary"] for e in material] or ["scheduled update"])
                self.last_analyst = time.time()
            except Exception as e:                                    # never stop recording because of the LLM
                store.add_event(c, t, "system", "info", f"Live analyst skipped: {type(e).__name__}: {e}"[:300], {}, "analyst")
        self.pending_events.clear()
        from stormdesk.live import regulatory
        if regulatory.enabled() and time.time() >= self.regulatory_retry_at and regulatory.due(c, t):
            try:
                regulatory.run(c, t)
            except Exception as e:
                self.regulatory_retry_at = time.time() + 3600            # do not retry every tick
                store.add_event(c, t, "system", "info", f"Regulatory watch skipped: {type(e).__name__}: {e}"[:300], {}, "regulatory")

    # -------------------------------------------------------------------------------------------- loop
    def tick(self, force: bool = False) -> None:
        t = store.now()
        with store.connect() as c:
            self.aircraft(c, t, force)
            self.status(c, t, "faa_nas", feeds.faa_nas, ev.nas, force)
            self.status(c, t, "metar", feeds.metar, ev.metar, force)
            self.status(c, t, "taf", feeds.taf, None, force)
            self.status(c, t, "nws", feeds.nws_alerts, ev.nws, force)
            self.aeroapi(c, t, force)
            self.claude(c, t)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--minutes", type=float, default=0, help="stop after this many minutes (0 = run until stopped)")
    ap.add_argument("--once", action="store_true")
    ap.add_argument("--no-llm", action="store_true")
    a = ap.parse_args()
    p = Poller(use_llm=not a.no_llm)
    print(f"live poller -> {store.path()}  OpenSky account: {p.token.configured}  FlightAware: {feeds.aeroapi_configured()}",
          flush=True)
    if a.once:
        p.tick(force=True)
        with store.connect() as c:
            for r in c.execute("select source, ok, n, latency_ms, error from polls order by id desc limit 8"):
                print(dict(r), flush=True)
        return
    end = time.time() + a.minutes * 60 if a.minutes else None
    while end is None or time.time() < end:
        try:
            p.tick()
        except Exception as e:                                        # keep recording through transient errors
            print(f"{store.now()} tick error: {type(e).__name__}: {e}", flush=True)
        time.sleep(5)


if __name__ == "__main__":
    main()
