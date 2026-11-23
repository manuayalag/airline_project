"""Airport 3D: what is happening in each area of MCI at the selected moment, on the real airport geometry.

Sources (see research/07_mci_airport_layout.md):
- Runways, taxiways, aprons, terminal, jet bridges and the 40 gate positions: OpenStreetMap (ODbL), data/geo/mci.json.
- Southwest's gates (Concourse B: B54, B56, B58, B60, B62, B63, B64, B65, B66, B68) and the international gates
  (A12-A20): Kansas City Star, 11 Oct 2023. Gate assignments change; this is a 2023 snapshot.
- Destination coordinates: OurAirports (public domain), data/geo/airports.json.
SYNTHETIC: which flight stands at which gate (greedy assignment by departure time) and the storm cell's drawn position
(the distance comes from the event feed; direction west as the feed says; overhead when the ramp is closed).
ASSUMPTION: terminal drawn 18 m tall for the 3D view.
"""

from __future__ import annotations

import json
import math
import sqlite3
from html import escape

import pydeck as pdk
import streamlit as st

from stormdesk import config
from stormdesk.ui import live
from stormdesk.ui.data import LEVELS, ROLE_TITLES, label
from stormdesk.ui.theme import BAD, INFO, OK, WARN, bz, chip, html, tile, tiles

GEO_DIR = config.REPO_ROOT / "data" / "geo"
SW_GATES = ["B54", "B56", "B58", "B60", "B62", "B63", "B64", "B65", "B66", "B68"]
INTL_GATES = ["A12", "A14", "A16", "A18", "A20"]
BOARD_MIN = 60                       # ASSUMPTION: an aircraft occupies its gate from 60 min before departure
STORM_MILES = {"E05": 170, "E07": 25}   # stated in the event feed; ramp closures mean within 3 mi
MILE = 1609.34


def _rgb(hexc: str, a: int = 255) -> list[int]:
    h = hexc.lstrip("#")
    return [int(h[i:i + 2], 16) for i in (0, 2, 4)] + [a]


@st.cache_data(show_spinner=False)
def geo() -> dict:
    g = json.loads((GEO_DIR / "mci.json").read_text(encoding="utf-8"))
    g["airports"] = json.loads((GEO_DIR / "airports.json").read_text(encoding="utf-8"))["airports"]
    poly = g["terminal"][0]["polygon"]
    g["center"] = [sum(p[0] for p in poly) / len(poly), sum(p[1] for p in poly) / len(poly)]
    lat0 = g["center"][1]
    for r in g["runways"]:
        r["polygon"] = ribbon(r["path"], r["width_m"] or 46, lat0)
    for x in g["taxiways"]:
        x["polygon"] = ribbon(x["path"], 18, lat0)
    for j in g["jet_bridges"]:
        j["polygon"] = ribbon(j["path"], 4, lat0)
    for group in ("runways", "taxiways", "jet_bridges"):          # 6 decimals = 11 cm; the map payload shrinks by about half
        for x in g[group]:
            x["polygon"] = [[round(c, 6) for c in pt] for pt in x["polygon"]]
    return g


def ribbon(path: list[list[float]], width_m: float, lat0: float) -> list[list[float]]:
    """A line of a given width as a polygon (left side out, right side back), so it renders as a filled shape."""
    kx, ky = 111320 * math.cos(math.radians(lat0)), 110540
    pts = [(lon * kx, lat * ky) for lon, lat in path]
    if len(pts) < 2:
        return []
    left, right = [], []
    for i, (x, y) in enumerate(pts):
        a, b = pts[max(i - 1, 0)], pts[min(i + 1, len(pts) - 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        n = math.hypot(dx, dy) or 1.0
        ox, oy = -dy / n * width_m / 2, dx / n * width_m / 2
        left.append([(x + ox) / kx, (y + oy) / ky])
        right.append([(x - ox) / kx, (y - oy) / ky])
    return left + right[::-1]


@st.cache_data(show_spinner=False)
def flight_table() -> list[dict]:
    with sqlite3.connect(config.DB_PATH) as c:
        c.row_factory = sqlite3.Row
        return [dict(r) for r in c.execute("select flight_id, dep_time, dest, booked, is_international, aircraft_id, "
                                           "um, wheelchair, connecting from flights order by dep_time")]


def _mins(hhmm: str) -> int:
    return int(hhmm[:2]) * 60 + int(hhmm[3:5])


def gate_state(rv, ev) -> tuple[dict, list[dict], int]:
    """gate ref -> occupant dict, plus the list of occupants and how many waited at a remote stand (no free gate)."""
    snap = rv.snapshot(ev["event_id"])
    if ev["time"][:10] == config.DAY1.isoformat():
        return {}, [], 0
    t = _mins(ev["time"][11:16])
    status = live.flights(snap)
    margin = {c["flight_id"]: c["crew_margin_h"] for c in snap.get("clocks", [])}
    occ, out, remote = {}, [], 0
    free = {"dom": list(SW_GATES), "intl": list(INTL_GATES)}
    for f in flight_table():
        s = status.get(f["flight_id"], ("st-sched", "SCHEDULED", ""))
        if s[1] in ("DEPARTED", "CANCELLED"):
            continue
        dep = _mins(f["dep_time"])
        if dep - BOARD_MIN > t:
            continue
        pool = free["intl" if f["is_international"] else "dom"]
        state = "held" if t > dep else "boarding"
        row = {**f, "state": state, "swap": s[1].startswith("NEW CREW"), "label": s[1], "crew_margin_h": margin.get(f["flight_id"])}
        if not pool:
            remote += 1
            continue
        row["gate"] = pool.pop(0)
        occ[row["gate"]] = row
        out.append(row)
    return occ, out, remote


def _offset(center, miles_west: float) -> list[float]:
    lon, lat = center
    return [lon - miles_west * MILE / (111320 * math.cos(math.radians(lat))), lat]


def storm_report(rv, ev) -> tuple[float | None, str]:
    """Distance of the storm (miles west) to draw, and the sentence that justifies it."""
    snap = rv.snapshot(ev["event_id"])
    if not snap.get("ramp_open"):
        return 2.0, "Lightning within 3 miles: ramp closed (drawn overhead)."
    ids = [e["event_id"] for e in rv.events[: rv.event_index(ev["event_id"]) + 1]]
    stated = [(i, STORM_MILES[i]) for i in ids if i in STORM_MILES]
    if ev["event_id"] == "E11" or ev["event_id"] == "E18":
        return 7.0, "No strikes within 5 miles: ramp open (drawn just outside the 5-mile ring)."
    if stated:
        i, mi = stated[-1]
        when = next(e["time"][11:16] for e in rv.events if e["event_id"] == i)
        return float(mi), f"Last report {when}: cells about {mi} miles west."
    return None, "No storm cells reported yet (forecast only)."


def _airport_layers(rv, ev, occ: dict, selected: str | None) -> list:
    g = geo()
    snap = rv.snapshot(ev["event_id"])
    ramp_open = snap.get("ramp_open")
    level = ev["level"]
    rw_color = _rgb(WARN, 235) if level in ("ground_stop", "closure_risk") else _rgb("#EAB308", 220) if level == "gdp" else [150, 162, 184, 230]
    aprons = [{"polygon": a["polygon"], "name": a["name"],
               "detail": ("Passenger apron. " + ("RAMP CLOSED: lightning within 3 miles." if not ramp_open else "Ramp open."))
               if a["name"] == "Passenger apron" else "Cargo apron (not Southwest).",
               "fill": (_rgb(BAD, 95) if not ramp_open else [52, 211, 153, 40]) if a["name"] == "Passenger apron" else [70, 80, 100, 70]}
              for a in g["aprons"]]
    runways = [{"polygon": r["polygon"], "name": f"Runway {r['ref']}",
                "detail": f"{r['length_m']:.0f} m. " + {"watch": "Normal flow.", "gdp": "Ground Delay Program: arrivals metered by the FAA.",
                                                       "ground_stop": "Ground Stop: no departures toward MCI from other airports.",
                                                       "closure_risk": "Closure risk: 12-24 h more storms forecast."}.get(level, "")}
               for r in g["runways"]]
    gates = []
    for gt in g["gates"]:
        ref = gt["ref"]
        o = occ.get(ref)
        sw = ref in SW_GATES or ref in INTL_GATES
        if o:
            color = _rgb(BAD if o["state"] == "held" else WARN) if not o["swap"] else _rgb(INFO)
            if o["state"] == "boarding" and not o["swap"]:
                color = _rgb("#EAB308")
            elev = 20 + o["booked"] * 0.45
            detail = (f"{o['flight_id']} to {o['dest']}, {o['dep_time']}, {o['booked']} booked. "
                      + ("Held past departure (ramp or FAA)." if o["state"] == "held" else "Boarding.")
                      + (" Reserve crew assigned." if o["swap"] else ""))
        else:
            color, elev = ([120, 135, 160, 150] if sw else [70, 80, 100, 110]), (12 if sw else 6)
            detail = "Southwest gate, empty." if sw else "Other airlines (not modelled)."
        if selected == ref:
            color = [255, 255, 255, 255]
        gates.append({"position": [gt["lon"], gt["lat"]], "name": f"Gate {ref}", "ref": ref, "detail": detail, "color": color, "elev": elev})
    center = g["center"]
    miles, _ = storm_report(rv, ev)
    rings = [{"position": center, "r": 3 * MILE, "name": "3-mile lightning ring", "detail": "Lightning inside: ramp closes.",
              "line": _rgb(BAD, 230) if not ramp_open else [169, 182, 201, 120]},
             {"position": center, "r": 5 * MILE, "name": "5-mile ring", "detail": "15 min without strikes inside: ramp reopens.",
              "line": [169, 182, 201, 90]}]
    layers = [
        pdk.Layer("PolygonLayer", aprons, id="aprons", get_polygon="polygon", get_fill_color="fill", stroked=False, pickable=True,
                  transitions={"getFillColor": 600}),
        pdk.Layer("PolygonLayer", [{"polygon": t["polygon"]} for t in g["taxiways"]], id="taxiways", get_polygon="polygon",
                  get_fill_color=[64, 76, 100, 200], stroked=False),
        pdk.Layer("PolygonLayer", runways, id="runways", get_polygon="polygon", get_fill_color=rw_color, stroked=False, pickable=True,
                  transitions={"getFillColor": 600}),
        pdk.Layer("PolygonLayer", [{"polygon": j["polygon"]} for j in g["jet_bridges"]], id="bridges", get_polygon="polygon",
                  extruded=True, get_elevation=5, get_fill_color=[200, 210, 225, 220]),
        pdk.Layer("PolygonLayer", [{"polygon": g["terminal"][0]["polygon"], "name": "Terminal (opened 28 Feb 2023)",
                                    "detail": "Single terminal, Concourse A and Concourse B; 40 gates."}],
                  id="terminal", get_polygon="polygon", extruded=True, get_elevation=18, get_fill_color=[96, 165, 250, 70],
                  get_line_color=[147, 197, 253, 160], wireframe=True, pickable=True),
        pdk.Layer("ColumnLayer", gates, id="gates", get_position="position", get_elevation="elev", elevation_scale=1, radius=13,
                  disk_resolution=18, extruded=True, get_fill_color="color", pickable=True, auto_highlight=True,
                  transitions={"getElevation": 700, "getFillColor": 500}),
        pdk.Layer("TextLayer", [x for x in gates if x["ref"] in SW_GATES or x["ref"] in occ], id="gate_labels", get_position="position",
                  get_text="ref", get_size=12, get_color=[234, 240, 248, 230], get_pixel_offset=[0, -18]),
        pdk.Layer("ScatterplotLayer", rings, id="rings", get_position="position", get_radius="r", stroked=True, filled=False,
                  get_line_color="line", line_width_min_pixels=1.5, pickable=False),
    ]
    if miles is not None and miles <= 30:
        cell = _offset(center, miles)
        layers.append(pdk.Layer("ScatterplotLayer", [{"position": cell, "name": "Storm cell", "detail": storm_report(rv, ev)[1]}],
                                id="storm", get_position="position", get_radius=2.2 * MILE, get_fill_color=_rgb(BAD, 26),
                                get_line_color=_rgb(BAD, 200), stroked=True, line_width_min_pixels=2, pickable=True,
                                transitions={"getPosition": 900}))
    def mid(prefix):
        pts = [(x["lon"], x["lat"]) for x in g["gates"] if x["ref"].startswith(prefix)]
        return [sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts) + 0.0009]
    labels = [{"position": mid("B"), "text": "Concourse B (Southwest)"}, {"position": mid("A"), "text": "Concourse A"}]
    if not ramp_open:
        labels.append({"position": [center[0], center[1] - 0.006], "text": "RAMP CLOSED"})
    layers.append(pdk.Layer("TextLayer", labels, id="zone_labels", get_position="position", get_text="text", get_size=15,
                            get_color=[234, 240, 248, 255], font_weight=700, outline_width=2, outline_color=[7, 11, 20, 255]))
    return layers


def _network_layers(rv, ev) -> list:
    g = geo()
    ap = g["airports"]
    snap = rv.snapshot(ev["event_id"])
    status = live.flights(snap)
    mci = [ap["MCI"]["lon"], ap["MCI"]["lat"]]
    col = {"DEPARTED": _rgb(OK, 200), "CANCELLED": _rgb(BAD, 220), "SCHEDULED": _rgb("#EAB308", 200)}
    arcs = []
    for f in flight_table():
        s = status.get(f["flight_id"], ("", "SCHEDULED", ""))[1]
        d = ap.get(f["dest"])
        if not d:
            continue
        arcs.append({"from": mci, "to": [d["lon"], d["lat"]], "c": col.get(s, _rgb(INFO, 220)), "w": 1 + f["booked"] / 60,
                     "name": f"{f['flight_id']} MCI to {f['dest']}", "detail": f"{f['dep_time']}, {f['booked']} booked, {s.lower()}"})
    layers = [pdk.Layer("ArcLayer", arcs, id="arcs", get_source_position="from", get_target_position="to", get_source_color="c",
                        get_target_color="c", get_width="w", great_circle=True, pickable=True, transitions={"getSourceColor": 600})]
    ids = [e["event_id"] for e in rv.events]
    if "E15" in ids and rv.event_index(ev["event_id"]) >= ids.index("E15"):
        a31 = [{"from": [ap["DEN"]["lon"], ap["DEN"]["lat"]], "to": mci, "name": "A31 inbound from DEN",
                "detail": "158 passengers; the dispatcher and the captain decide where it lands (human only)."}]
        div = [{"from": mci, "to": [ap[c]["lon"], ap[c]["lat"]], "name": f"Diversion option {c}", "detail": "Ranked by Aircraft & Route Planning"}
               for c in ("OMA", "DSM", "ICT", "TUL") if c in ap]
        layers += [pdk.Layer("ArcLayer", a31, id="a31", get_source_position="from", get_target_position="to", get_source_color=_rgb(INFO),
                             get_target_color=_rgb(INFO), get_width=4, great_circle=True, pickable=True),
                   pdk.Layer("ArcLayer", div, id="diversions", get_source_position="from", get_target_position="to",
                             get_source_color=[255, 255, 255, 140], get_target_color=[255, 255, 255, 140], get_width=1.5, pickable=True)]
    pts = [{"position": [v["lon"], v["lat"]], "code": k, "name": v["name"], "detail": k} for k, v in ap.items()]
    layers += [pdk.Layer("ScatterplotLayer", pts, id="airports", get_position="position", get_radius=18000, get_fill_color=[234, 240, 248, 200],
                         pickable=True),
               pdk.Layer("TextLayer", pts, id="airport_labels", get_position="position", get_text="code", get_size=12,
                         get_color=[234, 240, 248, 230], get_pixel_offset=[0, -14])]
    return layers


TOOLTIP = {"html": "<b>{name}</b><br/>{detail}",
           "style": {"backgroundColor": "#0F1626", "color": "#EAF0F8", "fontFamily": "Plus Jakarta Sans, sans-serif", "fontSize": "13px",
                     "border": "1px solid rgba(255,255,255,.18)", "borderRadius": "10px", "padding": "8px 10px"}}


def _deck(layers, view: str) -> pdk.Deck:
    c = geo()["center"]
    vs = (pdk.ViewState(longitude=c[0], latitude=c[1] - 0.0025, zoom=15.1, pitch=52, bearing=-18) if view == "Airport"
          else pdk.ViewState(longitude=-96.5, latitude=36.5, zoom=3.4, pitch=35, bearing=0))
    return pdk.Deck(layers=layers, initial_view_state=vs, map_provider="carto", map_style=pdk.map_styles.CARTO_DARK, tooltip=TOOLTIP)


AREAS = [   # area, agents in charge, people who decide there
    ("Airspace and runways", ["aircraft_route"], ["faa", "dispatcher_captain", "noc_director", "chief_dispatcher"]),
    ("Ramp", ["compliance"], ["ramp_supervisor", "station_leader", "safety_manager"]),
    ("Southwest gates, Concourse B", ["customer_service"], ["cs_supervisor", "cs_agent", "station_leader"]),
    ("Crews", ["crew_legality", "scheduling"], ["crew_scheduler", "crew_sched_director", "crew_member"]),
    ("Maintenance", ["maintenance"], ["mx_control", "mx_supervisor", "certified_mechanic"]),
    ("Hotels and ground transport", ["logistics"], ["provisioning_manager", "supply_chain_director"]),
    ("Passengers and public messages", ["communications", "customer_service"], ["comms_lead", "corporate_comms", "cs_director"]),
    ("Money", ["finance", "legal"], ["finance_director", "budget_manager", "counsel"]),
]


def area_status(rv, ev, occ, remote) -> dict:
    snap = rv.snapshot(ev["event_id"])
    level = ev["level"]
    held = sum(1 for o in occ.values() if o["state"] == "held")
    clocks = snap.get("clocks", [])
    uncovered = sum(1 for c in clocks if c["crew_margin_h"] < 0 and not c.get("reserve"))
    reserves = len(snap.get("fa_reserves", {})) + len(snap.get("pilot_reserves", {}))
    rooms = snap.get("rooms") or {}
    by = snap.get("by_class") or {}
    vul = sum(v["pax"] - v["protected"] for k, v in by.items() if k in ("um", "wheelchair"))
    pax = snap.get("passengers") or {}
    lv = LEVELS[level]
    return {
        "Airspace and runways": ({"watch": OK, "gdp": WARN, "ground_stop": BAD, "closure_risk": BAD}.get(level, INFO),
                                 f"Level {lv.number} · {lv.name}"),
        "Ramp": (OK if snap.get("ramp_open") else BAD, "Open" if snap.get("ramp_open") else "Closed: lightning within 3 miles"),
        "Southwest gates, Concourse B": (BAD if held else WARN if occ else OK,
                                         f"{len(occ)} aircraft at gates, {held} held past departure" + (f", {remote} at a remote stand" if remote else "")),
        "Crews": (BAD if uncovered else OK, f"{reserves} reserve crews assigned, {uncovered} crews over their limit without cover"),
        "Maintenance": (WARN if snap.get("mx_watch") else OK, f"{len(snap.get('mx_watch', []))} aircraft could be trapped past a maintenance deadline"),
        "Hotels and ground transport": ((BAD if rooms.get("pax_shortfall") else OK), f"{rooms.get('crew_rooms', 0)} crew rooms booked, "
                                        f"{rooms.get('pax_shortfall', 0)} passenger rooms short") if rooms else (OK, "No overnight needs yet"),
        "Passengers and public messages": (BAD if vul else WARN if pax.get("unprotected") else OK,
                                           f"{pax.get('consolidated', 0) + pax.get('later_flights', 0):,} rebooked, {pax.get('unprotected', 0):,} without a seat today, "
                                           f"{vul} minors or wheelchair users without a seat"),
        "Money": (INFO, f"{snap.get('cost_ledger_usd', 0):,.0f} USD committed so far (crew hotels at the assumed rate)"),
    }


def _real_layers() -> tuple[list, str | None, int]:
    """Real aircraft near MCI from the live recorder, drawn over the replay map (only for the Compare mode)."""
    try:
        from stormdesk.live import store as ls
        from stormdesk.ui import live_mci
        with ls.connect() as c:
            if not ls.times(c):
                return [], None, 0
            t, rows = ls.picture_at(c, None)
            rows = [r for r in rows if (r.get("dist_nm") or 99) <= 12]
            return live_mci.aircraft_layers(rows, {}), t, len(rows)
    except Exception:
        return [], None, 0


def render(rv, ev, extra=None) -> None:
    from stormdesk.auth import access
    from stormdesk.ui import agent_map, characters
    role = (st.session_state.get("user") or {}).get("role", "observer")
    simple = st.session_state.get("detail", "Simple") == "Simple"
    st.html("<style>[data-testid='stMainBlockContainer']{padding-top:1.4rem !important}</style>")
    d_a, d_b = extra if extra else st.columns([2.4, 1], vertical_alignment="bottom")
    data_mode = d_a.segmented_control("Data", ["Replay (storm)", "Live (now)", "Compare"], default="Replay (storm)", key="map_data",
                                     help="Replay: the simulated storm day with the 12 agents. Live: real aircraft right now with the "
                                          "agents that work on real data. Compare: real aircraft drawn over the replay.") or "Replay (storm)"
    if data_mode == "Live (now)":
        from stormdesk.ui import live_mci
        st.caption("LIVE: real aircraft, FAA, weather and radar around MCI right now. Replay moment and storm do not apply here.")
        live_mci.render(embedded=True)
        return
    occ, rows, remote = gate_state(rv, ev)
    live.banner(rv, ev, rv.snapshot(ev["event_id"]), compact=True)
    view = st.segmented_control("View", ["Agents at work", "3D airport", "Network"], default="Agents at work", key="map_view",
                                label_visibility="collapsed",
                                help="Agents at work: a plan of MCI with every message travelling between agents and people. "
                                     "3D airport: gates, ramp and storm in 3D. Network: Southwest's routes from MCI.") or "Agents at work"
    if data_mode == "Compare" and view == "Agents at work":
        view = "3D airport"                                   # real aircraft can only be drawn on the 3D map
    msgs = agent_map.visible_messages(rv.messages[rv.messages.event_id == ev["event_id"]].sort_values("n"), role)
    own = set(access.ROLES[role].agents) - {"*"}
    agent_keys = {"orchestrator"} | (own if not access.wide(role) else {a.key for a in agent_map.C.AGENTS})
    if view == "Agents at work":
        _agents_at_work(rv, ev, msgs, agent_keys, role, occ, remote, simple)
        return
    view = "Airport" if view == "3D airport" else view
    chars = False
    if view == "Airport":
        c1, c2, c3, c4 = st.columns([0.9, 0.9, 1.3, 2.6], vertical_alignment="bottom")
        chars = c1.toggle("Characters", value=False, key="chars_on",
                          help="Show the agents and people as characters standing in the airport, with their minds below the map")
        show_agents, upto, playing = agent_map.controls(len(msgs), ev["event_id"], (c2, c3, c4))
    else:
        show_agents, upto, playing = False, 0, False
    sel_key = "map_sel"
    selected = st.session_state.get(sel_key)
    real_n, real_t = 0, None
    panel_args = None
    left, right = st.columns([1.75, 1])
    with left:
        if view == "Network":
            layers = _network_layers(rv, ev)
        else:
            layers = _airport_layers(rv, ev, occ, selected)
            if show_agents:
                keys = agent_keys
                al = agent_map.layers(msgs, upto, keys, all_labels=not simple)
                if chars:
                    al = [l for l in al if l.id not in characters.SPHERE_LAYERS]
                    al += characters.layers(msgs, upto, keys, rv, ev, st.session_state.get("char_pick"))
                    panel_args = (rv, ev, keys, msgs, upto)
                layers += al
            if data_mode == "Compare":
                real_layers, real_t, real_n = _real_layers()
                layers += real_layers
        state = st.pydeck_chart(_deck(layers, view), height=480, on_select="rerun", selection_mode="single-object",
                                key=f"deck_{view}_{int(show_agents)}_{data_mode}", alt="3D map of Kansas City International with gates, ramp, runways, storm and agents")
        try:
            objs = state.selection.objects
            hit = (objs.get("gates") or [None])[0]
            if hit and hit.get("ref") != selected:
                st.session_state[sel_key] = hit.get("ref")
                st.rerun()
        except Exception:
            pass
        if data_mode == "Compare":
            html("<div class='foot' style='border-left:3px solid #60A5FA;padding-left:10px'><b>Two different times on one map.</b> "
                 "Gate columns, storm and agents are the <b>synthetic storm replay</b>. The aircraft shaped like planes within 12 NM "
                 + (f"are <b>real</b> ({real_n} at {escape(str(real_t)[11:16])} UTC, from ADS-B)." if real_t
                    else "would be real, but no live recording is available (start LIVE.bat).")
                 + " They are never the same flights.</div>")
        miles, sentence = storm_report(rv, ev)
        if panel_args:
            characters.panel(*panel_args)
        if selected:
            o = occ.get(selected)
            body = (f"{escape(o['flight_id'])} to {escape(o['dest'])} at {o['dep_time']}. {o['booked']} booked, {o['connecting']} connecting, "
                    f"{o['um']} unaccompanied minors, {o['wheelchair']} wheelchair. "
                    + ("Held past departure." if o["state"] == "held" else "Boarding.")
                    + (f" Crew duty margin {o['crew_margin_h']:+.1f} h." if o.get("crew_margin_h") is not None else "")
                    + (" Reserve crew assigned." if o["swap"] else "")) if o else "No aircraft at this gate now."
            html(bz(f"<div class='card-n'>Gate {escape(selected)}</div><div class='card-d'>{body}</div>", "rise", "margin-top:10px"))
            if st.button("Clear selection", icon=":material/close:", key="clear_gate"):
                st.session_state[sel_key] = None
                st.rerun()
    with right:
        steps = rv.steps[rv.steps.event_id == ev["event_id"]]
        notes = {n.agent: n.headline for n in rv.notes[rv.notes.event_id == ev["event_id"]].itertuples()}
        stat = area_status(rv, ev, occ, remote)
        held = sum(1 for o in occ.values() if o["state"] == "held")
        if show_agents and view == "Airport":
            with st.container(height=330, border=False):
                agent_map.panel(msgs, upto, role, rv)
        else:
            html(tiles([tile(len(occ), "Aircraft at gates", 1), tile(held, "Held past departure", 2, tone="bad" if held else ""),
                        tile(remote, "Waiting for a gate", 3)], 3))
    _area_cards(rv, ev, occ, remote, role, simple)
    if view == "Airport":
        agent_map.advance(len(msgs), playing)

def _area_cards(rv, ev, occ, remote, role, simple) -> None:
    from stormdesk.auth import access
    steps = rv.steps[rv.steps.event_id == ev["event_id"]]
    notes = {n.agent: n.headline for n in rv.notes[rv.notes.event_id == ev["event_id"]].itertuples()}
    stat = area_status(rv, ev, occ, remote)
    sentence = storm_report(rv, ev)[1]
    mine = [(a, ag, ro) for a, ag, ro in AREAS if access.sees_area(role, a)]
    calm, cards = 0, []
    for k, (area, agents, roles) in enumerate(mine):
        color, text = stat[area]
        act = [notes[a] for a in agents if a in notes] or [t for t in steps[steps.agent.isin(agents)].task.head(1)]
        asks = steps[steps.approver.isin(roles) & steps.tier.isin(["T2", "T3"])]
        if simple and color == OK and not asks.shape[0] and not act:
            calm += 1                                    # simple view: only areas that need attention
            continue
        who = ", ".join(label(a) for a in agents)
        ask_html = (f"<div class='card-d clamp' style='color:#FCD34D'>Needs {escape(ROLE_TITLES.get(asks.iloc[0].approver, asks.iloc[0].approver))}: "
                    f"{escape(asks.iloc[0].task)}" + (f" (+{len(asks) - 1})" if len(asks) > 1 else "") + "</div>") if len(asks) else ""
        cards.append(bz(f"<div class='card-n'><span class='live' style='background:{color}'></span>{escape(area)}</div>"
                        f"<div class='card-d clamp' title='{escape(text, quote=True)}'><b>{escape(text)}</b></div>"
                        f"<div class='card-d clamp' title='{escape(who + ': ' + (act[0] if act else 'standing by'), quote=True)}'>"
                        f"{escape(who)}: {escape(act[0]) if act else 'standing by'}</div>{ask_html}",
                        f"agent {'on' if act else 'idle'} rise-s", f"--i:{k};margin:0;height:100%"))
    if cards:
        html("<style>.clamp{display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}"
             ".agrid .card-n{font-size:.9rem;line-height:1.25}.agrid .card-d{font-size:.8rem;line-height:1.35;margin-top:3px}</style>"
             "<div class='agrid' style='display:grid;grid-template-columns:repeat(auto-fit,minmax(128px,1fr));gap:8px;margin-top:4px'>"
             + "".join(cards) + "</div>")
    with st.expander("About this map and its data"):
        html(f"<div class='foot'>{escape(sentence)} Gates: columns are aircraft, height = passengers booked; yellow boarding, "
             "red held past departure, blue reserve crew. Agent positions are schematic (above the area each serves); the messages "
             "are real data from the run. Map: OpenStreetMap contributors (ODbL), CARTO basemap. Flight-to-gate assignment and "
             "storm position are synthetic; Southwest gates from the Kansas City Star (Oct 2023).</div>")
    if calm:
        st.caption(f"{calm} more area{'s' if calm > 1 else ''} normal. Switch Detail to Full in the sidebar to see them.")


def _agents_at_work(rv, ev, msgs, keys, role, occ, remote, simple) -> None:
    """Default view: the 2D plan with messages travelling between stations (browser-side playback), then what lies
    behind the current message and inside the agents' minds."""
    from stormdesk.ui import agent_map, agent_stage, characters
    ramp_open = bool(rv.snapshot(ev["event_id"]).get("ramp_open"))
    idx = min(agent_stage.stage(msgs, keys, ev["event_id"], role, ramp_open, key="agent_stage"), len(msgs))
    detail = st.container()
    with detail:                                            # stacked, full width: the shared-state table needs the room
        if idx and len(msgs):
            m = msgs.iloc[idx - 1]
            html(f"<div class='sec'>Selected message: {idx} of {len(msgs)}</div>"
                 "<div class='foot' style='margin:-4px 0 6px 2px'>Pause or step on the map to select another one.</div>")
            agent_map._detail(m, msgs, rv, True)
        else:
            html("<div class='sec'>What lies behind a message</div><div class='foot'>Pause or step the conversation on the map "
                 "to open the message here: full text, the reply, the action and its numbers.</div>")
    characters.panel(rv, ev, keys, msgs, idx)
    _area_cards(rv, ev, occ, remote, role, simple)

