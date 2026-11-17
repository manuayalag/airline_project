"""Live Demo scene: the storm as it unfolds, in plain words. One airport board, one row of agents, one row of people.

`render(rv, ev)` draws the picture for the selected event. Autoplay and controls live in app.py; styles in theme.py.
"""

from __future__ import annotations

from html import escape

import streamlit as st

from stormdesk import config
from stormdesk.ui.data import LEVELS, ROLE_TITLES, label
from stormdesk.ui.theme import LEVEL_COLORS, bz, chip, html, tile, tiles

STORY = {   # plain-English line per event, only restating what the event itself says
    "E01": ("Day before the storm", "A forecast says severe thunderstorms may hit Kansas City tomorrow, 11:00-19:00. Nothing is wrong yet. The agents start watching."),
    "E02": ("Day before the storm", "The forecast is firmer: 60-70 mph winds, closure possible. STORMDESK proposes cancelling the riskiest flights tonight, while it is still cheap and passengers can be told early."),
    "E03": ("Storm morning", "The storm is forming faster than forecast and may come in several waves. The agents re-check every plan."),
    "E04": ("Storm morning", "The FAA is discussing traffic limits for later today. The agents prepare for them before they are announced."),
    "E05": ("Storm morning", "Storm cells are about 170 miles west. Time to position crews and aircraft."),
    "E06": ("Storm morning", "Arrival rates may start dropping around 10:00."),
    "E07": ("Storm morning", "Thunderstorms 25 miles west and lightning near the airport."),
    "E08": ("Storm morning", "Heavy arrival restrictions: inbound flights are delayed 38 minutes on average."),
    "E09": ("Storm morning", "A rumor on social media says the airport is closing. It is not. The Communications agent drafts a correction for a person to approve."),
    "E10": ("Lightning at the airport", "Lightning within 3 miles: the ramp is CLOSED. Nobody can load, unload or refuel outside, so flights wait."),
    "E11": ("Lightning at the airport", "15 minutes without strikes within 5 miles: the ramp REOPENS and flights can move again."),
    "E12": ("FAA action", "The FAA starts a Ground Delay Program for Kansas City: flights toward MCI leave later."),
    "E13": ("Lightning at the airport", "Lightning again within 3 miles: the ramp is CLOSED again."),
    "E14": ("FAA action", "The delay program becomes a Ground Stop: no departures toward Kansas City at all."),
    "E15": ("Decision for people only", "Flight A31 is already in the air from Denver with 158 passengers (42 connecting, 3 in wheelchairs) and a crew with 4:20 of legal duty left. Only the dispatcher and the captain can decide where it goes. The AI has no tool for that."),
    "E16": ("Decision for the COO", "12:30. The COO says: 'we have an airline system problem, the team has 30 minutes'. The agents show three complete plans. A plan that breaks a safety rule is blocked by code."),
    "E17": ("Long stop", "The Ground Stop is extended. Many flights cannot be saved: the agents cancel them in order of risk and rebook passengers, vulnerable ones first."),
    "E18": ("Gap between waves", "A 25-minute gap between waves: the ramp reopens briefly."),
    "E19": ("Second wave", "The second wave arrives and the ramp closes again."),
    "E20": ("Closure risk", "A slow storm complex: 12-24 more hours, worst case 24-36. Hotels are nearly exhausted. Tomorrow's flying is now at risk."),
}
TIER = {"T0": ("Done automatically", "#34D399"), "T1": ("Done, can be undone", "#34D399"),
        "T2": ("Waiting for a person to approve", "#F59E0B"), "T3": ("Only a person can decide", "#F87171")}


def flights(snap) -> dict:
    """flight_id -> (css class, label, tooltip) for the departures board."""
    swaps = {c["flight_id"]: c["reserve"] for c in snap.get("clocks", []) if c.get("reserve")}
    canc = snap.get("cancelled", {})
    out = {}
    for s in snap.get("scores", []):
        fid = s["flight_id"]
        if fid in canc:
            out[fid] = ("st-cancelled", "CANCELLED", str(canc[fid]))
        elif s["status"] == "departed":
            out[fid] = ("st-departed", "DEPARTED", "")
        elif fid in swaps:
            out[fid] = ("st-swap", f"NEW CREW {swaps[fid]}", "Original crew would exceed legal duty; a reserve crew covers it")
        else:
            out[fid] = ("st-sched", "SCHEDULED", "")
    return out


def counts(snap) -> dict:
    scores = snap.get("scores", [])
    pax = snap.get("passengers", {})
    return {"departed": sum(1 for s in scores if s["status"] == "departed"), "cancelled": len(snap.get("cancelled", {})),
            "rebooked": pax.get("consolidated", 0) + pax.get("later_flights", 0), "asked": snap.get("approvals_so_far", 0) or 0}


def banner(rv, ev, snap, compact: bool = False) -> None:
    lv = LEVELS[ev["level"]]
    when = ("Day before the storm" if ev["time"][:10] == config.DAY1.isoformat() else "Storm day") + " " + ev["time"][11:16]
    kicker, story = STORY.get(ev["event_id"], ("", ev["event"]))
    storm = "storm" if not snap.get("ramp_open") else ""
    html(bz(f"<div class='t'>{chip(f'Level {lv.number} · {lv.name}', LEVEL_COLORS.get(ev['level'], '#60A5FA'))}"
            f"<span class='kicker'>{escape(when)}. {escape(kicker)}</span></div>"
            f"<div class='big' style='{'font-size:1.25rem' if compact else ''}'>{escape(ev['event'])}</div>"
            + ("" if compact else f"<div class='lead'>{escape(story)}</div>"), f"lv-banner rise {storm}", "--i:0"))


def render(rv, ev) -> None:
    snap = rv.snapshot(ev["event_id"])
    i = rv.event_index(ev["event_id"])
    prev = rv.snapshot(rv.events[i - 1]["event_id"]) if i else snap
    steps = rv.steps[rv.steps.event_id == ev["event_id"]]
    notes = rv.notes[rv.notes.event_id == ev["event_id"]]
    banner(rv, ev, snap)

    simple = st.session_state.get("detail", "Simple") == "Simple"
    n_on, n_auto = steps.agent.nunique(), int(steps.tier.isin(["T0", "T1"]).sum())
    n_ask = int(steps.tier.isin(["T2", "T3"]).sum())
    if not simple:
        html("<div class='lv-pipe rise' style='--i:1'>"
             "<span class='lv-node on'>Event arrives</span><span class='lv-link'></span>"
             "<span class='lv-node on'>Orchestrator opens the cycle</span><span class='lv-link'></span>"
             f"<span class='lv-node on'><b>{n_on}</b>agents work</span><span class='lv-link'></span>"
             f"<span class='lv-node on'><b>{n_auto}</b>safe actions run</span><span class='lv-link'></span>"
             f"<span class='lv-node {'ask' if n_ask else ''}'><b>{n_ask}</b>wait for a person</span></div>")

    cur, old = counts(snap), counts(prev)
    ramp = snap.get("ramp_open")
    html(tiles([tile("OPEN" if ramp else "CLOSED", "Ramp (lightning rule)", 2, tone="ok" if ramp else "bad"),
                tile(cur["departed"], "Flights departed", 3, old["departed"]),
                tile(cur["cancelled"], "Flights cancelled", 4, old["cancelled"]),
                tile(cur["rebooked"], "Passengers rebooked", 5, old["rebooked"]),
                tile(cur["asked"], "Decisions asked of people so far", 6, old["asked"])]))

    left, right = st.columns([1, 1.35])
    with left:
        html("<div class='sec'>Departures board</div>")
        now, before = flights(snap), flights(prev)
        rows = ["<div class='lv-row h'><span>TIME</span><span>FLT</span><span>TO</span><span>STATUS</span></div>"]
        ordered = sorted(snap.get("scores", []), key=lambda x: (now[x["flight_id"]][1] == "DEPARTED", x["dep_time"]))   # live items first
        for s in (ordered[:14] if simple else ordered):
            fid = s["flight_id"]
            cls, txt, tip = now[fid]
            chg = "chg" if i and before.get(fid, now[fid])[1] != txt else ""
            rows.append(f"<div class='lv-row {chg}' title='{escape(tip)}'><span>{s['dep_time']}</span><span>{fid}</span>"
                        f"<span>{s['dest']}</span><span class='lv-st {cls}'>{txt}</span></div>")
        html(bz("<div class='lv-board' tabindex='0' role='region' aria-label='Departures board, scrollable'>" + "".join(rows) + "</div>",
                "rise", "--i:3"))
        todo = sum(1 for v in now.values() if v[1] == "SCHEDULED" or v[1].startswith("NEW CREW"))
        if simple and len(ordered) > 14:
            html(f"<div class='foot'>Showing the 14 flights that matter now. Detail: Full shows all {len(ordered)}.</div>")
        html(f"<div class='foot'>Synthetic flights from the class dataset, shifted to the storm day. {todo} still to depart.</div>")

    with right:
        html("<div class='sec'>Who is doing what in this cycle</div>")
        active = {a: g for a, g in steps.groupby("agent")}
        note_of = {n.agent: n.headline for n in notes.itertuples()}
        orch = active.get("orchestrator")
        o_line = ("Runs the cycle: " + ", ".join(escape(t) for t in orch.task.head(3))) if orch is not None else "Watching. Nothing new this cycle."
        html(bz(f"<div class='card-n'>Orchestrator, the only voice to the COO</div><div class='card-d'>{o_line}</div>", "rise", "--i:3;margin-bottom:10px"))
        cards = []
        idle = 0
        for k, a in enumerate([x for x in rv.steps.agent.unique() if x != "orchestrator"]):
            g = active.get(a)
            if simple and g is None:
                idle += 1                                    # simple view: only the agents that work in this cycle
                continue
            text = (note_of.get(a) or "; ".join(g.task.head(2))) if g is not None else "Standing by"
            cards.append(bz(f"<div class='card-n'><span class='live'></span>{escape(label(a))}</div><div class='card-d'>{escape(text)}</div>",
                            f"agent {'on' if g is not None else 'idle'} rise-s", f"--i:{k}"))
        html("<div class='grid2'>" + "".join(cards) + "</div>")
        if idle:
            st.caption(f"{idle} agents standing by. Switch Detail to Full in the sidebar to see them.")

        html("<div class='sec' style='margin-top:18px'>Who has to act</div>")
        asks = steps[steps.tier.isin(["T2", "T3"])]
        if asks.empty:
            html(bz("<div class='card-n'>No one needs to act this cycle</div><div class='card-d'>Everything the agents did was "
                    "automatic or reversible.</div>", "human rise", "--i:6;--c:#34D399;margin:8px 0"))
        for k, s in enumerate(asks.itertuples()):
            what, color = TIER[s.tier]
            who = ROLE_TITLES.get(s.approver, s.approver)
            html(bz(f"<div class='card-n'>{escape(str(who))}: {escape(s.task)}</div>"
                    f"<div class='card-d'>{what}. Prepared by {escape(label(s.agent))}. {escape(str(s.detail))[:220]}</div>",
                    "human rise-s", f"--i:{k + 6};--c:{color};margin:8px 0"))
    html("<div class='foot'>Human decisions in stored runs are simulated. Agent text comes from Claude when recorded, "
         "otherwise from the code.</div>")
