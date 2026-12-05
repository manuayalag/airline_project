"""From raw ADS-B rows to the live picture of MCI: merge sources, classify each aircraft, estimate people on board,
and detect landings and take-offs.

Thresholds are ASSUMPTIONS for a prototype, kept here in one place and covered by tests:
- "near MCI" = within 6 NM of the airport reference point; "low" = below 2,500 ft above the field.
- Arrival: near, low and descending (or reported on the ground after being airborne). Departure: near, low and climbing.
- People on board = seats for the aircraft type x LOAD_FACTOR. Southwest types use the carrier pack's seats.
"""

from __future__ import annotations

import math
import re

from stormdesk import config
from stormdesk.live.feeds import MCI

NEAR_NM, LOW_AGL_FT = 6.0, 2500
MCI_GROUND_NM = 3.0          # on the ground within 3 NM = at MCI; farther = another airfield (Olathe, Lee's Summit...)
DESCENT_FPM, CLIMB_FPM = -300, 300
LOAD_FACTOR = 0.77           # ASSUMPTION applied to every airline: Southwest company load factor was 77.4% in 2025, 77.2% in Q4 (Southwest EX-99.1, 2026-01-28)
SEATS = {                    # ASSUMPTION for non-Southwest types: typical single-class or two-class counts
    "A319": 128, "A320": 150, "A20N": 150, "A321": 190, "A21N": 190, "B739": 178, "B39M": 178, "B752": 190,
    "BCS1": 110, "BCS3": 130, "E75L": 76, "E75S": 76, "E170": 70, "E145": 50, "CRJ7": 65, "CRJ9": 76, "CRJ2": 50,
}
_SW = config.PACK.fleet_seats                                    # carrier pack (sourced): 737-700, 737-800, 737 MAX 8
SEATS.update({"B737": _SW.get("737-700", 143), "B738": _SW.get("737-800", 175), "B38M": _SW.get("737 MAX 8", 175)})
AIRLINE_CALLSIGN = re.compile(r"^[A-Z]{3}\d{1,4}[A-Z]?$")
CARRIERS = {"SWA": "Southwest", "AAL": "American", "DAL": "Delta", "UAL": "United", "ASA": "Alaska", "FFT": "Frontier",
            "NKS": "Spirit", "JBU": "JetBlue", "SKW": "SkyWest", "RPA": "Republic", "ENY": "Envoy", "EDV": "Endeavor",
            "FDX": "FedEx", "UPS": "UPS", "ACA": "Air Canada", "AAY": "Allegiant", "SCX": "Sun Country"}


def nm_between(lat1, lon1, lat2, lon2) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    a = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lon2 - lon1) / 2) ** 2
    return 2 * 3440.065 * math.asin(math.sqrt(a))


def bearing(lat1, lon1, lat2, lon2) -> float:
    p1, p2, dl = math.radians(lat1), math.radians(lat2), math.radians(lon2 - lon1)
    x = math.sin(dl) * math.cos(p2)
    y = math.cos(p1) * math.sin(p2) - math.sin(p1) * math.cos(p2) * math.cos(dl)
    return (math.degrees(math.atan2(x, y)) + 360) % 360


def merge(adsb: list[dict], opensky: list[dict]) -> list[dict]:
    """One row per aircraft. adsb.lol wins when both have it (registration and type); OpenSky fills the gaps."""
    out = {r["hex"]: {**r, "source": "adsblol"} for r in adsb if r.get("hex")}
    for r in opensky:
        if r.get("hex") and r["hex"] not in out:
            out[r["hex"]] = {**r, "source": "opensky"}
    return list(out.values())


def enrich(row: dict) -> dict:
    """Distance, height above the field, phase, operator and the estimated people on board."""
    r = dict(row)
    r["dist_nm"] = round(nm_between(MCI["lat"], MCI["lon"], r["lat"], r["lon"]), 1)
    alt = r.get("alt_ft")
    r["agl_ft"] = None if alt is None else max(0, alt - MCI["elev_ft"])
    cs = r.get("callsign") or ""
    r["airline"] = bool(AIRLINE_CALLSIGN.match(cs))
    r["carrier"] = CARRIERS.get(cs[:3]) if r["airline"] else None
    r["southwest"] = cs.startswith("SWA")
    r["phase"] = phase(r)
    seats = SEATS.get(r.get("type") or "")
    r["seats"] = seats
    r["est_people"] = round(seats * LOAD_FACTOR) if (seats and r["airline"]) else None
    if not r["airline"]:
        r["reg"] = None                               # privacy: private aircraft shown without registration
    return r


def phase(r: dict) -> str:
    """on_ground | arriving | departing | overflight, from distance, height and vertical rate."""
    if r.get("on_ground") or (r.get("agl_ft") is not None and r["agl_ft"] < 150):
        return "on_ground" if r["dist_nm"] <= MCI_GROUND_NM else "other_airfield"
    agl, vr, d = r.get("agl_ft"), r.get("vrate_fpm") or 0, r["dist_nm"]
    if agl is None:
        return "overflight"
    toward = None
    if r.get("track") is not None:
        brg = bearing(r["lat"], r["lon"], MCI["lat"], MCI["lon"])
        toward = abs((r["track"] - brg + 180) % 360 - 180) < 60
    if agl < 12000 and vr <= DESCENT_FPM and (toward is not False or d < NEAR_NM):
        return "arriving"
    if agl < 12000 and vr >= CLIMB_FPM and (toward is False or d < NEAR_NM):
        return "departing"
    return "overflight"


INFER_NM, CROSS_NM = 25.0, 4.0     # inferred movements: within 25 NM and a track that lines up with MCI within 4 NM
DEPART_MAX_AGL, ARRIVE_MAX_AGL = 18000, 10000


def track_alignment(r: dict) -> tuple[float, float] | None:
    """(along, cross) in NM of MCI relative to the aircraft's track: along > 0 means flying toward MCI."""
    if r.get("track") is None:
        return None
    brg = bearing(r["lat"], r["lon"], MCI["lat"], MCI["lon"])
    d = math.radians((r["track"] - brg + 180) % 360 - 180)
    return r["dist_nm"] * math.cos(d), abs(r["dist_nm"] * math.sin(d))


def movement(prev: dict | None, cur: dict) -> str | None:
    """'arrival' or 'departure' for an airline-type aircraft. Two rules:
    1. low pass: near MCI, low and descending or climbing, or reported on the ground after being airborne;
    2. track: ADS-B updates every 30-60 s and a jet leaves the low box in about a minute, so an aircraft first seen
       higher up still counts when its track lines up with MCI and it climbs away or descends toward it.
    The caller de-duplicates per aircraft (one movement per aircraft per 45 minutes)."""
    agl, vr = cur.get("agl_ft"), cur.get("vrate_fpm") or 0
    if cur["dist_nm"] > INFER_NM or agl is None:
        return None
    if cur["phase"] == "on_ground" and prev is not None and prev.get("phase") in ("arriving", "overflight")             and (prev.get("agl_ft") or 0) > 150:
        return "arrival"
    if cur["dist_nm"] <= NEAR_NM and agl < LOW_AGL_FT:
        if vr <= DESCENT_FPM:
            return "arrival"
        if vr >= CLIMB_FPM:
            return "departure"
    if not cur.get("airline") or cur["phase"] in ("on_ground", "other_airfield"):
        return None
    al = track_alignment(cur)
    if al is None or al[1] > CROSS_NM:
        return None
    along, _ = al
    if along < 0 and vr >= 500 and agl < DEPART_MAX_AGL:
        return "departure"
    if along > 0 and vr <= -500 and agl < ARRIVE_MAX_AGL:
        return "arrival"
    return None


RUNWAY_ENDS = {"01": 10, "19": 190, "09": 90, "27": 270}   # MCI: parallels 01L/19R and 01R/19L, crosswind 09/27 (OSM)


def runway_for(track: float | None) -> str | None:
    """Runway direction in use from the track (the parallels 01L/01R are not told apart)."""
    if track is None:
        return None
    end, err = min(((k, abs((track - h + 180) % 360 - 180)) for k, h in RUNWAY_ENDS.items()), key=lambda x: x[1])
    return end if err < 35 else None


def summary(rows: list[dict]) -> dict:
    """Counters for the page and for Claude: only numbers that exist in the rows."""
    near = [r for r in rows if r["dist_nm"] <= RADIUS_FOR_COUNT]
    def n(p): return sum(1 for r in near if r["phase"] == p)
    return {"aircraft_within_30nm": len(near), "arriving": n("arriving"), "departing": n("departing"),
            "on_ground": n("on_ground"), "overflight": n("overflight"),
            "other_airfield": n("other_airfield"), "southwest": sum(1 for r in near if r["southwest"]),
            "airline": sum(1 for r in near if r["airline"]),
            "est_people_airborne": sum(r["est_people"] or 0 for r in near if r["phase"] not in ("on_ground", "other_airfield"))}


RADIUS_FOR_COUNT = 30
