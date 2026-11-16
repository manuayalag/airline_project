"""Live feeds around Kansas City International (MCI). Read-only, free or keyed by Manu, one function per source.

Every fetch returns a FeedResult with the parsed payload, the raw text (recorded for replay and tests) and timing.
Verified working on 2026-11-16 (LIVE_DATA_PLAN.md section 1). Keys, when present, are read from stormdesk/.env:
OPENSKY_CLIENT_ID / OPENSKY_CLIENT_SECRET (free account, OAuth2 client credentials) and AEROAPI_KEY (FlightAware).
"""

from __future__ import annotations

import json
import math
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field

from stormdesk.llm.provider import load_env

USER_AGENT = "STORMDESK-ID701-class-project (educational prototype; Wichita State University)"
MCI = {"icao": "KMCI", "iata": "MCI", "lat": 39.29747, "lon": -94.73087, "elev_ft": 1010}   # aviationweather.gov station
RADIUS_NM = 30
OPENSKY_TOKEN_URL = "https://auth.opensky-network.org/auth/realms/opensky-network/protocol/openid-connect/token"
AEROAPI = "https://aeroapi.flightaware.com/aeroapi"


@dataclass
class FeedResult:
    source: str
    ok: bool
    data: object = None
    raw: str = ""
    latency_ms: int = 0
    error: str = ""
    meta: dict = field(default_factory=dict)


def _get(url: str, headers: dict | None = None, timeout: float = 30.0, data: bytes | None = None) -> tuple[int, str]:
    h = {"User-Agent": USER_AGENT, "Accept": "application/json"}
    h.update(headers or {})
    req = urllib.request.Request(url, headers=h, data=data)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")[:500]


def _fetch(source: str, url: str, parse, headers: dict | None = None, timeout: float = 30.0) -> FeedResult:
    t0 = time.time()
    try:
        status, text = _get(url, headers, timeout)
    except Exception as e:                                   # network down, DNS, timeout: never crash the poller
        return FeedResult(source, False, error=f"{type(e).__name__}: {e}"[:300], latency_ms=int((time.time() - t0) * 1000))
    ms = int((time.time() - t0) * 1000)
    if status != 200:
        return FeedResult(source, False, raw=text, latency_ms=ms, error=f"HTTP {status}: {text[:200]}", meta={"status": status})
    try:
        return FeedResult(source, True, parse(text), text, ms, meta={"status": status})
    except Exception as e:
        return FeedResult(source, False, raw=text, latency_ms=ms, error=f"parse error: {e}"[:300])


def _box(lat: float, lon: float, nm: float) -> tuple[float, float, float, float]:
    dlat = nm / 60.0
    dlon = nm / (60.0 * math.cos(math.radians(lat)))
    return lat - dlat, lon - dlon, lat + dlat, lon + dlon


# ------------------------------------------------------------------------------------------------ aircraft (ADS-B)
M_TO_FT, MS_TO_KT, MS_TO_FPM = 3.28084, 1.94384, 196.850


def _opensky_rows(text: str) -> list[dict]:
    d = json.loads(text)
    out = []
    for s in d.get("states") or []:
        if s[5] is None or s[6] is None:
            continue
        alt_m = s[7] if s[7] is not None else s[13]
        out.append({"hex": s[0], "callsign": (s[1] or "").strip(), "reg": None, "type": None,
                    "lat": s[6], "lon": s[5], "alt_ft": round(alt_m * M_TO_FT) if alt_m is not None else None,
                    "gs_kt": round(s[9] * MS_TO_KT) if s[9] is not None else None, "track": s[10],
                    "vrate_fpm": round(s[11] * MS_TO_FPM) if s[11] is not None else None,
                    "on_ground": bool(s[8]), "squawk": s[14], "seen_s": max(0, d["time"] - (s[4] or d["time"]))})
    return out


class OpenSkyToken:
    """OAuth2 client-credentials token for a free OpenSky account (tokens last about 30 minutes)."""

    def __init__(self):
        load_env()
        self.cid, self.secret = os.environ.get("OPENSKY_CLIENT_ID"), os.environ.get("OPENSKY_CLIENT_SECRET")
        self.token, self.expires = None, 0.0

    @property
    def configured(self) -> bool:
        return bool(self.cid and self.secret)

    def header(self) -> dict:
        if not self.configured:
            return {}
        if not self.token or time.time() > self.expires - 60:
            body = urllib.parse.urlencode({"grant_type": "client_credentials", "client_id": self.cid,
                                           "client_secret": self.secret}).encode()
            status, text = _get(OPENSKY_TOKEN_URL, {"Content-Type": "application/x-www-form-urlencoded"}, 30, body)
            if status != 200:
                raise RuntimeError(f"OpenSky token HTTP {status}")
            j = json.loads(text)
            self.token, self.expires = j["access_token"], time.time() + int(j.get("expires_in", 1800))
        return {"Authorization": f"Bearer {self.token}"}


def opensky(token: OpenSkyToken | None = None) -> FeedResult:
    lamin, lomin, lamax, lomax = _box(MCI["lat"], MCI["lon"], RADIUS_NM)
    url = (f"https://opensky-network.org/api/states/all?lamin={lamin:.3f}&lomin={lomin:.3f}"
           f"&lamax={lamax:.3f}&lomax={lomax:.3f}")
    try:
        headers = token.header() if token else {}
    except Exception as e:
        return FeedResult("opensky", False, error=f"auth: {e}"[:300])
    r = _fetch("opensky", url, _opensky_rows, headers)
    r.meta["authenticated"] = bool(headers)
    return r


def _adsblol_rows(text: str) -> list[dict]:
    d = json.loads(text)
    out = []
    for a in d.get("ac", []):
        if a.get("lat") is None or a.get("lon") is None:
            continue
        ground = a.get("alt_baro") == "ground"
        alt = MCI["elev_ft"] if ground else a.get("alt_baro") if isinstance(a.get("alt_baro"), (int, float)) else a.get("alt_geom")
        out.append({"hex": a.get("hex"), "callsign": (a.get("flight") or "").strip(), "reg": a.get("r"), "type": a.get("t"),
                    "lat": a["lat"], "lon": a["lon"], "alt_ft": alt, "gs_kt": a.get("gs"), "track": a.get("track"),
                    "vrate_fpm": a.get("baro_rate", a.get("geom_rate")), "on_ground": ground, "squawk": a.get("squawk"),
                    "seen_s": a.get("seen_pos", a.get("seen", 0)), "db_flags": a.get("dbFlags", 0)})
    return out


def adsblol() -> FeedResult:
    url = f"https://api.adsb.lol/v2/point/{MCI['lat']}/{MCI['lon']}/{RADIUS_NM}"
    return _fetch("adsblol", url, _adsblol_rows, timeout=25)


# ------------------------------------------------------------------------------------------------ FAA and weather
def faa_nas() -> FeedResult:
    return _fetch("faa_nas", "https://nasstatus.faa.gov/api/airport-events", json.loads)


def metar() -> FeedResult:
    return _fetch("metar", f"https://aviationweather.gov/api/data/metar?ids={MCI['icao']}&format=json&hours=2", json.loads)


def taf() -> FeedResult:
    return _fetch("taf", f"https://aviationweather.gov/api/data/taf?ids={MCI['icao']}&format=json", json.loads)


def nws_alerts() -> FeedResult:
    url = f"https://api.weather.gov/alerts/active?point={MCI['lat']},{MCI['lon']}"
    return _fetch("nws", url, lambda t: [f["properties"] for f in json.loads(t).get("features", [])],
                  headers={"Accept": "application/geo+json"})


RADAR_BOUNDS = (-96.2, 38.3, -93.2, 40.3)     # west, south, east, north (about 80 nm around MCI)


def radar_url(bounds=RADAR_BOUNDS, width: int = 900, height: int = 600) -> str:
    """NEXRAD base reflectivity composite as one transparent PNG (Iowa Environmental Mesonet WMS, free)."""
    w, s, e, n = bounds
    return ("https://mesonet.agron.iastate.edu/cgi-bin/wms/nexrad/n0q.cgi?SERVICE=WMS&VERSION=1.1.1&REQUEST=GetMap"
            f"&LAYERS=nexrad-n0q-900913&STYLES=&SRS=EPSG:4326&BBOX={w},{s},{e},{n}&WIDTH={width}&HEIGHT={height}"
            "&FORMAT=image/png&TRANSPARENT=true")


# ------------------------------------------------------------------------------------------------ FlightAware AeroAPI
def aeroapi_configured() -> bool:
    load_env()
    return bool(os.environ.get("AEROAPI_KEY"))


def aeroapi_airport(kind: str, start_iso: str, end_iso: str, max_pages: int = 2) -> FeedResult:
    """kind: scheduled_arrivals | scheduled_departures | arrivals | departures. $0.005 per page of 15 flights."""
    load_env()
    key = os.environ.get("AEROAPI_KEY")
    if not key:
        return FeedResult(f"aeroapi_{kind}", False, error="AEROAPI_KEY not set")
    q = urllib.parse.urlencode({"start": start_iso, "end": end_iso, "max_pages": max_pages})
    url = f"{AEROAPI}/airports/{MCI['icao']}/flights/{kind}?{q}"
    r = _fetch(f"aeroapi_{kind}", url, lambda t: json.loads(t).get(kind, []), headers={"x-apikey": key})
    r.meta["pages_max"] = max_pages
    return r
