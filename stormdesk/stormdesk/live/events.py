"""Live event monitor: code decides what counts as an event. Each function compares the previous and current payload
of one source and returns new events (kind, severity, summary, payload). Claude only explains them afterwards.
"""

from __future__ import annotations

import re

from stormdesk import config

SW_STATIONS = set(config.PACK.stations)          # Southwest stations in the carrier pack (MCI's network)
NAS_KEYS = ("groundStop", "groundDelay", "airportClosure", "arrivalDelay", "departureDelay", "deicing", "freeForm")
SEVERE_NWS = ("Tornado", "Severe Thunderstorm", "Flash Flood", "Winter Storm", "Blizzard", "Ice Storm", "High Wind")


def _nas_programs(item: dict | None) -> dict:
    return {k: item[k] for k in NAS_KEYS if item and item.get(k)} if item else {}


def _describe(code: str, programs: dict) -> str:
    names = {"groundStop": "ground stop", "groundDelay": "ground delay program", "airportClosure": "closure",
             "arrivalDelay": "arrival delays", "departureDelay": "departure delays", "deicing": "de-icing",
             "freeForm": "FAA notice"}
    parts = []
    for k, v in programs.items():
        reason = ""
        if isinstance(v, dict):
            reason = v.get("impactingCondition") or v.get("reason") or v.get("text") or ""
        elif isinstance(v, list) and v and isinstance(v[0], dict):
            reason = v[0].get("reason") or v[0].get("impactingCondition") or ""
        parts.append(names.get(k, k) + (f" ({reason})" if reason else ""))
    return f"{code}: " + ", ".join(parts)


def nas(prev: list | None, cur: list) -> list[dict]:
    """FAA NAS status: anything at MCI (high), and new ground stops or closures at other Southwest stations (medium)."""
    before = {x["airportId"]: _nas_programs(x) for x in (prev or [])}
    out = []
    for item in cur:
        code = item.get("airportId")
        progs = _nas_programs(item)
        old = before.get(code, {})
        if code == "MCI" and set(progs) != set(old):
            out.append(dict(kind="faa_mci", severity="info" if set(progs) <= {"freeForm"} else "high", summary="FAA status at MCI: " + _describe(code, progs),
                            payload={"airport": code, "programs": list(progs)}))
        elif code in SW_STATIONS and code != "MCI":       # free-form notices at other stations are noise
            new = {k for k in progs if k in ("groundStop", "airportClosure", "groundDelay")} - set(old)
            if new:
                out.append(dict(kind="faa_network", severity="medium",
                                summary="FAA at a Southwest station " + _describe(code, {k: progs[k] for k in new}),
                                payload={"airport": code, "programs": sorted(new)}))
    if prev is not None and "MCI" in before and not any(x.get("airportId") == "MCI" for x in cur) and before["MCI"]:
        out.append(dict(kind="faa_mci", severity="info", summary="FAA status at MCI back to normal", payload={"airport": "MCI"}))
    return out


def metar_flags(m: dict | None) -> dict:
    if not m:
        return {}
    raw = m.get("rawOb", "")
    wx = m.get("wxString") or ""
    flags = {"thunder": bool(re.search(r"\b(\+|-)?(VC)?TS", raw)) or "TS" in wx,
             "gust_kt": m.get("wgst") or 0, "wind_kt": m.get("wspd") or 0, "visibility": m.get("visib"),
             "raw": raw}
    flags["strong_gusts"] = flags["gust_kt"] >= 35
    return flags


def metar(prev: list | None, cur: list) -> list[dict]:
    p = metar_flags(prev[0] if prev else None)
    c = metar_flags(cur[0] if cur else None)
    out = []
    if c.get("thunder") and not p.get("thunder"):
        out.append(dict(kind="weather", severity="high", summary="Thunder reported at or near MCI (METAR): lightning "
                        "rules may close the ramp", payload={"metar": c["raw"]}))
    if p.get("thunder") and not c.get("thunder"):
        out.append(dict(kind="weather", severity="info", summary="No thunder in the latest MCI METAR", payload={"metar": c.get("raw")}))
    if c.get("strong_gusts") and not p.get("strong_gusts"):
        out.append(dict(kind="weather", severity="medium", summary=f"Gusts of {c['gust_kt']} kt at MCI",
                        payload={"metar": c["raw"]}))
    return out


def nws(prev: list | None, cur: list) -> list[dict]:
    seen = {a.get("id") for a in (prev or [])}
    out = []
    for a in cur:
        if a.get("id") in seen:
            continue
        sev = "high" if any(s in (a.get("event") or "") for s in SEVERE_NWS) else "medium"
        out.append(dict(kind="nws", severity=sev, summary=f"NWS {a.get('event')}: {a.get('headline') or ''}"[:300],
                        payload={"event": a.get("event"), "expires": a.get("expires"), "id": a.get("id")}))
    return out
