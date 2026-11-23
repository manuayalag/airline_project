"""MCI Live: real aircraft around Kansas City International in 3D, counted arrivals and departures, FAA status,
weather, alerts, schedules, and Claude explaining what changed. Reads data/live.db written by the live poller
(`python -m stormdesk.live.poller`). Everything here is real public data except the people on board (estimated).
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from html import escape
import json

import pandas as pd
import pydeck as pdk
import streamlit as st

from stormdesk.live import analyst, events, feeds, picture, regulatory, store
from stormdesk.ui import airport
from stormdesk.ui.theme import ACCENT, BAD, INFO, OK, WARN, bz, chip, html, tile, tiles

PLANE = "https://raw.githubusercontent.com/visgl/deck.gl-data/master/examples/scenegraph-layer/airplane.glb"  # MIT
PHASE_COLOR = {"arriving": [96, 165, 250], "departing": [52, 211, 153], "on_ground": [245, 158, 11], "overflight": [148, 163, 184],
               "other_airfield": [100, 110, 128]}
PHASE_NAME = {"arriving": "Arriving", "departing": "Departing", "on_ground": "On the ground at MCI", "overflight": "Overflight",
              "other_airfield": "At another airfield"}
SOURCES = {"adsblol": "adsb.lol", "opensky": "OpenSky", "faa_nas": "FAA NAS", "metar": "METAR", "taf": "TAF", "nws": "NWS",
           "aeroapi_scheduled_arrivals": "FlightAware"}


def _age(t: str | None) -> str:
    if not t:
        return "never"
    s = (datetime.now(timezone.utc) - datetime.fromisoformat(t)).total_seconds()
    return f"{int(s)} s ago" if s < 120 else f"{int(s // 60)} min ago" if s < 7200 else f"{s / 3600:.1f} h ago"


def freshness(c) -> None:
    chips, stale = [], 0
    for src, name in SOURCES.items():
        r = c.execute("select t, ok from polls where source=? order by id desc limit 1", (src,)).fetchone()
        if not r:
            continue
        age_s = (datetime.now(timezone.utc) - datetime.fromisoformat(r["t"])).total_seconds()
        old = age_s >= 600
        stale += old
        color = BAD if not r["ok"] else WARN if old else OK
        state = "error" if not r["ok"] else "stale" if old else "ok"           # the word, not only the colour (WCAG 1.4.1)
        chips.append(chip(f"{name} {state}, {_age(r['t'])}", color, ghost=True))
    html("<div style='display:flex;flex-wrap:wrap;gap:6px;margin:0 0 10px 0'>" + "".join(chips) + "</div>")
    if stale:
        st.caption("Some feeds are more than 10 minutes old: the recorder is not running. Start LIVE.bat (or "
                   "`python -m stormdesk.live.poller`) to bring them back; this page only reads what it records.")


def aircraft_layers(rows: list[dict], trails: dict) -> list:
    data = []
    for r in rows:
        alt_m = max(0.0, (r["alt_ft"] or feeds.MCI["elev_ft"]) / 3.28084)
        col = PHASE_COLOR.get(r["phase"], PHASE_COLOR["overflight"])
        data.append({"position": [r["lon"], r["lat"], alt_m], "ground": [r["lon"], r["lat"], 0], "track": r["track"] or 0,
                     "color": col + [255], "name": r["callsign"] or "Unknown",
                     "detail": f"{PHASE_NAME.get(r['phase'], r['phase'])}. {r['type'] or 'type unknown'}, "
                               f"{int(r['alt_ft'] or 0):,} ft, {int(r['gs_kt'] or 0)} kt, {r['dist_nm']} NM from MCI"
                               + (f". About {r['est_people']} people on board (estimate)" if r['est_people'] else "")
                               + (f". {r['carrier']}" if r["carrier"] else ""),
                     "sw": bool(r["southwest"])})
    pts = [{"position": [p["lon"], p["lat"], max(0.0, (p["alt_ft"] or 0) / 3.28084)],
            "color": PHASE_COLOR.get(next((r["phase"] for r in rows if r["hex"] == h), "overflight"), PHASE_COLOR["overflight"]) + [120]}
           for h, ps in trails.items() for p in ps[:-1]]
    return [
        pdk.Layer("ScatterplotLayer", pts, id="trails", get_position="position", get_fill_color="color", get_radius=60,
                  radius_min_pixels=1.5, radius_max_pixels=3),
        pdk.Layer("ScatterplotLayer", data, id="shadows", get_position="ground", get_fill_color=[0, 0, 0, 90], get_radius=140,
                  radius_min_pixels=2),
        pdk.Layer("ScatterplotLayer", [d for d in data if d["sw"]], id="sw_ring", get_position="position", stroked=True,
                  filled=False, get_line_color=[246, 217, 138, 255], line_width_min_pixels=2, get_radius=900, radius_min_pixels=10),
        pdk.Layer("ScenegraphLayer", data, id="aircraft", scenegraph=PLANE, get_position="position",
                  get_orientation="[0, -track, 90]", get_color="color", size_scale=45, size_min_pixels=0.6,
                  size_max_pixels=2.2, pickable=True, _lighting="pbr", transitions={"getPosition": 1500}),
        pdk.Layer("TextLayer", data, id="callsigns", get_position="position", get_text="name", get_size=11,
                  get_color=[234, 240, 248, 220], get_pixel_offset=[0, -16], outline_width=2, outline_color=[7, 11, 20, 255]),
    ]


def base_layers() -> list:
    g = airport.geo()
    return [
        pdk.Layer("PolygonLayer", [{"polygon": a["polygon"]} for a in g["aprons"]], id="aprons", get_polygon="polygon",
                  get_fill_color=[70, 82, 105, 120], stroked=False),
        pdk.Layer("PolygonLayer", [{"polygon": t["polygon"]} for t in g["taxiways"]], id="taxiways", get_polygon="polygon",
                  get_fill_color=[64, 76, 100, 200], stroked=False),
        pdk.Layer("PolygonLayer", [{"polygon": r["polygon"], "name": f"Runway {r['ref']}", "detail": f"{r['length_m']:.0f} m"}
                                   for r in g["runways"]], id="runways", get_polygon="polygon",
                  get_fill_color=[150, 162, 184, 230], stroked=False, pickable=True),
        pdk.Layer("PolygonLayer", [{"polygon": g["terminal"][0]["polygon"]}], id="terminal", get_polygon="polygon",
                  extruded=True, get_elevation=18, get_fill_color=[96, 165, 250, 70], wireframe=True),
    ]


VIEWS = {"Area, 30 NM": dict(zoom=8.6, pitch=50, bearing=0), "Approach, 10 NM": dict(zoom=10.4, pitch=55, bearing=-15),
         "Airport": dict(zoom=13.6, pitch=55, bearing=-18)}


def agent_layers() -> list:
    """The agents that really work on live data: a code detector and two Claude agents. Positions are schematic."""
    lon, lat = feeds.MCI["lon"], feeds.MCI["lat"]
    nodes = [
        {"key": "det", "name": "Event detector (code)", "p": [lon - 0.03, lat + 0.016, 500], "color": [142, 160, 186, 255]},
        {"key": "ana", "name": "Live analyst (Claude Sonnet 5.5)", "p": [lon, lat + 0.02, 800], "color": [52, 211, 153, 255]},
        {"key": "reg", "name": "Regulatory watch (Claude Haiku 5.5)", "p": [lon + 0.03, lat + 0.016, 500], "color": [52, 211, 153, 255]},
    ]
    by = {n["key"]: n for n in nodes}
    arcs = [{"a": by["det"]["p"], "b": by["ana"]["p"], "name": "Detected events go to the analyst"},
            {"a": by["reg"]["p"], "b": by["ana"]["p"], "name": "Regulatory findings go to the analyst's context"}]
    stems = [{"a": [n["p"][0], n["p"][1], 0], "b": n["p"]} for n in nodes]
    return [
        pdk.Layer("LineLayer", stems, id="live_stems", get_source_position="a", get_target_position="b",
                  get_color=[169, 182, 201, 120], get_width=2),
        pdk.Layer("ArcLayer", arcs, id="live_arcs", get_source_position="a", get_target_position="b", get_height=0.25,
                  get_source_color=[142, 160, 186, 220], get_target_color=[52, 211, 153, 255], get_width=3, pickable=True),
        pdk.Layer("ScatterplotLayer", nodes, id="live_nodes", get_position="p", get_fill_color="color", get_radius=260,
                  radius_min_pixels=8, pickable=True),
        pdk.Layer("TextLayer", nodes, id="live_labels", get_position="p", get_text="name", get_size=13,
                  get_color=[234, 240, 248, 255], get_pixel_offset=[0, -22], outline_width=2, outline_color=[7, 11, 20, 255]),
    ]


def deck(rows, trails, view: str, radar: bool, agents: bool = False) -> pdk.Deck:
    layers = base_layers()
    if radar:
        w, s, e, n = feeds.RADAR_BOUNDS
        stamp = datetime.now(timezone.utc).strftime("%Y%m%d%H") + str(datetime.now(timezone.utc).minute // 5)
        layers.insert(0, pdk.Layer("BitmapLayer", id="radar", image=feeds.radar_url() + f"&_={stamp}", bounds=[w, s, e, n],
                                   opacity=0.55))
    rings = [{"position": [feeds.MCI["lon"], feeds.MCI["lat"]], "r": nm * 1852} for nm in (10, 30)]
    layers.append(pdk.Layer("ScatterplotLayer", rings, id="rings", get_position="position", get_radius="r", stroked=True,
                            filled=False, get_line_color=[169, 182, 201, 70], line_width_min_pixels=1))
    layers += aircraft_layers(rows, trails)
    if agents:
        layers += agent_layers()
    v = VIEWS[view]
    return pdk.Deck(layers=layers, map_provider="carto", map_style=pdk.map_styles.CARTO_DARK, tooltip=airport.TOOLTIP,
                    initial_view_state=pdk.ViewState(longitude=feeds.MCI["lon"], latitude=feeds.MCI["lat"], **v))


def panels(c, at: str) -> None:
    _, nas = store.latest_status(c, "faa_nas", at)
    mci = next((x for x in (nas or []) if x.get("airportId") == "MCI"), None)
    progs = events._nas_programs(mci)
    color = BAD if any(k in progs for k in ("groundStop", "airportClosure")) else WARN if progs else OK
    sw = [x for x in (nas or []) if x.get("airportId") in events.SW_STATIONS and x.get("airportId") != "MCI"
          and set(events._nas_programs(x)) - {"freeForm"}]
    sw_html = "".join(f"<div class='card-d'>{escape(events._describe(x['airportId'], events._nas_programs(x)))}</div>" for x in sw[:5])
    html(bz(f"<div class='card-n'><span class='live' style='background:{color}'></span>FAA status at MCI</div>"
            f"<div class='card-d'><b>{escape(events._describe('MCI', progs) if progs else 'Normal: no FAA program at MCI')}</b></div>"
            + (f"<div class='card-d' style='color:#A9B6C9;margin-top:6px'>Southwest stations with FAA programs:</div>{sw_html}" if sw else
               "<div class='card-d' style='color:#A9B6C9'>No FAA programs at other Southwest stations.</div>"), "rise", "margin-bottom:8px"))
    _, met = store.latest_status(c, "metar", at)
    _, tf = store.latest_status(c, "taf", at)
    _, alerts = store.latest_status(c, "nws", at)
    f = events.metar_flags(met[0] if met else None)
    wcolor = BAD if f.get("thunder") else WARN if f.get("strong_gusts") else OK
    al = "".join(f"<div class='card-d' style='color:#FCA5A5'>{escape(a.get('event') or '')}: {escape((a.get('headline') or '')[:140])}</div>"
                 for a in (alerts or [])[:3]) or "<div class='card-d' style='color:#A9B6C9'>No NWS alerts for the airport.</div>"
    html(bz(f"<div class='card-n'><span class='live' style='background:{wcolor}'></span>Weather</div>"
            f"<div class='card-d mono'>{escape(f.get('raw') or 'No METAR')}</div>"
            f"<div class='card-d mono' style='color:#A9B6C9'>{escape((tf[0].get('rawTAF') if tf else '') or '')}</div>{al}",
            "rise", "--i:1;margin-bottom:8px"))


def schedule(c, at: str) -> None:
    if not feeds.aeroapi_configured():
        st.caption("Scheduled flights (FlightAware) not connected yet: add AEROAPI_KEY to stormdesk/.env.")
        return
    for kind, title in (("scheduled_arrivals", "Next arrivals"), ("scheduled_departures", "Next departures")):
        t, flights = store.latest_status(c, f"aeroapi_{kind}", at)
        if not flights:
            continue
        arr = "arrivals" in kind
        df = pd.DataFrame([{"Flight": f.get("ident_iata") or f.get("ident"),
                            "From" if arr else "To": ((f.get("origin") if arr else f.get("destination")) or {}).get("code_iata"),
                            "Scheduled": (f.get("scheduled_on") if arr else f.get("scheduled_off")) or "",
                            "Estimated": (f.get("estimated_on") if arr else f.get("estimated_off")) or "",
                            "Gate": f.get("gate_destination") if arr else f.get("gate_origin"),
                            "Status": "Cancelled" if f.get("cancelled") else (f.get("status") or ""),
                            "Type": f.get("aircraft_type")} for f in flights])
        for col in ("Scheduled", "Estimated"):
            df[col] = pd.to_datetime(df[col], errors="coerce", utc=True).dt.tz_convert("America/Chicago").dt.strftime("%H:%M")
        st.markdown(f"**{title}** (FlightAware, {_age(t)})")
        st.dataframe(df.head(12), hide_index=True, width="stretch")


def claude_panel(c, at: str, replay: bool) -> None:
    r = c.execute("select t, model, payload, cost_usd from notes where kind='analyst' order by t desc limit 1").fetchone()
    if r:
        n = json.loads(r["payload"])["note"]
        changes = "".join(f"<div class='card-d'>{escape(x)}</div>" for x in n.get("what_changed", []))
        watch = "".join(f"<div class='card-d' style='color:#FCD34D'>Watch: {escape(x)}</div>" for x in n.get("watch_next", []))
        badge = chip("Claude " + r["model"], ACCENT) if r["model"] != "template" else chip("Template (no Claude)", "#7E8BA0")
        warn = "" if n.get("faithful", True) else chip("Numbers not in the facts: check", BAD)
        html(bz(f"<div class='t' style='display:flex;gap:8px;align-items:center'>{badge}{warn}<span class='kicker'>{_age(r['t'])}</span></div>"
                f"<div class='card-n' style='margin-top:6px'>{escape(n.get('headline', ''))}</div>{changes}"
                f"<div class='card-d'><b>Southwest:</b> {escape(n.get('impact_southwest', ''))}</div>{watch}", "rise"))
    if not replay and st.button("Update the analysis now", icon=":material/auto_awesome:", width="stretch"):
        with st.spinner("Reading the live picture…"):
            try:
                analyst.run(c, reason=["requested from the page"])
            except Exception as e:
                st.error(f"Claude could not run: {type(e).__name__}. {str(e)[:160]}")
        st.rerun()


def ask_panel() -> None:
    q = st.chat_input("Ask the airport, e.g. how many Southwest arrivals in the last hour?")
    if q:
        with st.spinner("Claude is reading the live data…"):
            try:
                a = analyst.ask(q)
                st.session_state["mci_answer"] = (q, a)
            except Exception as e:
                st.session_state["mci_answer"] = (q, {"answer": f"Could not answer: {type(e).__name__}. {str(e)[:160]}",
                                                      "cost_usd": 0, "source": "error"})
    if "mci_answer" in st.session_state:
        q, a = st.session_state["mci_answer"]
        html(bz(f"<div class='card-n'>{escape(q)}</div><div class='card-d'>{escape(a['answer'])}</div>"
                f"<div class='foot'>{escape(a['source'])}, {a['cost_usd']:.3f} USD</div>", "rise"))


def regulatory_panel(c) -> None:
    r = c.execute("select t, payload from notes where kind='regulatory' order by t desc limit 1").fetchone()
    if not r:
        st.caption("No regulatory watch yet. It runs twice a day once Claude is on, or with the button.")
    else:
        p = json.loads(r["payload"])
        st.markdown(p["text"] or "_No text returned._")
        if p["citations"]:
            st.caption("Sources: " + " · ".join(f"[{x['title'][:40]}]({x['url']})" for x in p["citations"][:8]))
        st.caption(f"Updated {_age(r['t'])}; searched only: {', '.join(p['domains'])}.")
    if regulatory.available() and st.button("Run the regulatory watch now (about 0.05 USD)", icon=":material/policy:"):
        with st.spinner("Searching FAA, DOT, NTSB, TSA, NWS, the airport and Southwest…"):
            try:
                regulatory.run(c)
            except Exception as e:
                st.error(f"Could not run: {type(e).__name__}. {str(e)[:160]}")
        st.rerun()


PLAYBOOK = {   # real event kind -> the closest moment of the synthetic storm replay (Live Demo, "Jump to a key moment")
    "faa_mci": ("Day 2 12:20 · Ground stop", "the FAA stops traffic to MCI and the agents re-plan crews, aircraft and passengers"),
    "weather": ("Day 2 11:15 · Ground Delay Program", "thunder near the field: lightning rules close the ramp and delays build"),
    "nws": ("Day 2 07:00 · Storm morning", "a warning for the area: the agents position crews and protect vulnerable passengers"),
}


def bridge(c, at: str) -> None:
    """When code detects a real disruption at MCI, point to how STORMDESK handles the same situation in the replay."""
    since = (datetime.fromisoformat(at) - timedelta(hours=6)).isoformat()
    e = c.execute("select kind, summary, t from events where t>? and t<=? and severity='high' order by t desc limit 1",
                  (since, at)).fetchone()
    if not e or e["kind"] not in PLAYBOOK:
        return
    moment, what = PLAYBOOK[e["kind"]]
    html(bz(f"<div class='card-n'>{chip('Real event at MCI', BAD)} {escape(e['summary'])}</div>"
            f"<div class='card-d'>How STORMDESK handles this: open <b>Live Demo</b> and jump to <b>{escape(moment)}</b>, where "
            f"{escape(what)}. That replay runs on the class's synthetic operations; the event here is real.</div>",
            "human rise", f"--c:{BAD};margin:8px 0"))


def render(embedded: bool = False) -> None:
    if not embedded:
        st.title("MCI live")
    with store.connect() as c:
        recorded = store.times(c)
    if not recorded:
        st.warning("No live data yet. Start the recorder in a terminal: `cd stormdesk` then "
                   "`python -m stormdesk.live.poller`.")
        return
    a, b, cc, d = st.columns([1.9, 1, 0.9, 1.1], vertical_alignment="bottom")
    view = a.segmented_control("View", list(VIEWS), default="Area, 30 NM", key="mci_view") or "Area, 30 NM"
    mode = b.segmented_control("Mode", ["Live", "Replay"], default="Live", key="mci_mode") or "Live"
    radar = cc.toggle("Weather radar", value=True, key="mci_radar")
    at = None
    if mode == "Replay":
        at = d.select_slider("Recorded moment", options=recorded, value=recorded[-1], key="mci_at",
                             format_func=lambda t: analyst.local(t)[11:])
    else:
        d.button("Refresh now", icon=":material/refresh:", key="mci_refresh", width="stretch",
                 help="Reads the newest recording now. It also refreshes by itself every 20 s while this page is open.")

    @st.fragment(run_every=20 if mode == "Live" else None)
    def live_view():
        with store.connect() as c:
            freshness(c)
            t, rows = store.picture_at(c, at)
            s = picture.summary(rows) if rows else {}
            hour_ago = (datetime.fromisoformat(t) - timedelta(hours=1)).isoformat()
            mv = store.movements_since(c, hour_ago, t)
            html(tiles([tile(s.get("aircraft_within_30nm", 0), "Aircraft within 30 NM", 0),
                        tile(s.get("arriving", 0), "Arriving", 1), tile(s.get("departing", 0), "Departing", 2),
                        tile(s.get("on_ground", 0), "Seen on the ground at MCI", 3),
                        tile(sum(1 for m in mv if m["kind"] == "arrival" and m["carrier"]), "Airline arrivals, last hour", 4),
                        tile(sum(1 for m in mv if m["kind"] == "departure" and m["carrier"]), "Airline departures, last hour", 5),
                        tile(s.get("est_people_airborne", 0), "People in the air nearby (estimate)", 6)], 7))
            left, right = st.columns([1.75, 1])
            with left:
                st.pydeck_chart(deck(rows, store.trails(c, t), view, radar, agents=embedded), height=620,
                                alt="3D map of aircraft around Kansas City International")
                if embedded:
                    html("<div class='foot'>Live agents: only these three work on real data (a code detector and two Claude "
                         "agents). The 12 storm agents run on the replay, so they are not drawn here. Positions are schematic.</div>")
                html(f"<div class='foot'>{analyst.local(t)}. Blue arriving, green departing, amber on the ground, grey "
                     "overflight; gold ring = Southwest. Altitudes are real. People on board are estimates (seats by type x "
                     f"{picture.LOAD_FACTOR:.0%} load factor). Data: adsb.lol (ODbL), OpenSky Network, FAA NAS Status, NOAA "
                     "aviationweather.gov and NWS, NEXRAD radar via Iowa Environmental Mesonet, OpenStreetMap, CARTO.</div>")
                if mv:
                    df = pd.DataFrame(mv)
                    df["t"] = df.t.map(lambda x: analyst.local(x)[11:16])
                    df = df.rename(columns={"t": "Time", "callsign": "Flight", "kind": "Movement", "runway": "Runway",
                                            "type": "Type", "carrier": "Airline", "est_people": "People (est.)"})
                    st.markdown("**Arrivals and departures counted in the last hour** (from ADS-B)")
                    st.dataframe(df[["Time", "Flight", "Movement", "Runway", "Type", "Airline", "People (est.)"]].head(20),
                                 hide_index=True, width="stretch")
            with right:
                bridge(c, t)
                panels(c, t)
                ev = c.execute("select t, severity, summary from events where t<=? and kind!='system' order by t desc limit 5",
                               (t,)).fetchall()
                if ev:
                    html("<div class='sec'>Events (decided by code)</div>")
                    for e in ev:
                        col = {"high": BAD, "medium": WARN}.get(e["severity"], INFO)
                        html(bz(f"<div class='card-d'><span class='live' style='background:{col};display:inline-block;margin-right:6px'>"
                                f"</span>{escape(analyst.local(e['t'])[11:])} {escape(e['summary'])}</div>", "", "margin-bottom:6px"))

    live_view()
    st.header("What it means")
    l2, r2 = st.columns([1.2, 1])
    with store.connect() as c:
        with l2:
            claude_panel(c, at or store.now(), mode == "Replay")
            ask_panel()
        with r2:
            st.markdown("**Scheduled flights**")
            schedule(c, at or store.now())
    st.header("Regulators and official news")
    with store.connect() as c:
        regulatory_panel(c)
