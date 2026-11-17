"""Stakeholder perspectives: each person sees only what they need to act on at the selected moment.

A perspective = the roles it speaks for (catalog keys), the agents that work for it, three or four numbers, the decisions
waiting for it, and one focused view. Nothing here is new data: it is the same stored run, filtered by who is looking.
"""

from __future__ import annotations

from html import escape

import pandas as pd
import plotly.express as px
import streamlit as st

from stormdesk.ui import airport, live
from stormdesk.ui.data import LEVELS, ROLE_TITLES, label
from stormdesk.ui.theme import BAD, INFO, OK, WARN, bz, chip, html, tile, tiles

PERSPECTIVES = {
    "COO": dict(icon=":material/stars:", roles=["coo", "ceo", "evp"], agents=["orchestrator"],
                need="One brief, the options, and the calls only you can make."),
    "Network operations": dict(icon=":material/flight:", roles=["noc_director", "chief_dispatcher", "dispatcher_captain", "faa"],
                               agents=["aircraft_route", "compliance"], need="Which flights go, which wait, which divert."),
    "Crew scheduling": dict(icon=":material/badge:", roles=["crew_scheduler", "crew_sched_director", "crew_member"],
                            agents=["crew_legality", "scheduling"], need="Who runs out of legal duty time and who covers them."),
    "Maintenance control": dict(icon=":material/build:", roles=["mx_control", "mx_supervisor", "certified_mechanic"],
                                agents=["maintenance"], need="Aircraft that could get stuck past a maintenance deadline."),
    "Customer service": dict(icon=":material/support_agent:", roles=["cs_supervisor", "cs_director", "cs_agent"],
                             agents=["customer_service", "passenger_assistant"], need="Who has no seat yet, vulnerable passengers first."),
    "Communications": dict(icon=":material/campaign:", roles=["comms_lead", "corporate_comms"], agents=["communications"],
                           need="What to tell passengers, staff and the public, and when."),
    "Station and ramp (MCI)": dict(icon=":material/local_airport:", roles=["station_leader", "ramp_supervisor", "safety_manager"],
                                   agents=["compliance", "logistics"], need="The ramp, the gates and the people on the ground."),
    "Finance and legal": dict(icon=":material/payments:", roles=["finance_director", "budget_manager", "counsel", "counsel_lead"],
                              agents=["finance", "legal"], need="Money committed and anything with legal exposure."),
}
TIER_TEXT = {"T2": ("Approve before it runs", WARN), "T3": ("Only you can decide; the AI has no tool", BAD)}


def _numbers(name: str, rv, ev, snap) -> list[str]:
    pax = snap.get("passengers") or {}
    by = snap.get("by_class") or {}
    clocks = snap.get("clocks", [])
    rooms = snap.get("rooms") or {}
    c = live.counts(snap)
    lv = LEVELS[ev["level"]]
    vul = sum(v["pax"] - v["protected"] for k, v in by.items() if k in ("um", "wheelchair"))
    unc = sum(1 for x in clocks if x["crew_margin_h"] < 0 and not x.get("reserve"))
    res = len(snap.get("fa_reserves", {})) + len(snap.get("pilot_reserves", {}))
    occ, _, remote = airport.gate_state(rv, ev)
    held = sum(1 for o in occ.values() if o["state"] == "held")
    return {
        "COO": [tile(f"{lv.number} · {lv.name}", "Escalation level", 0), tile(c["cancelled"], "Flights cancelled", 1),
                tile(int(pax.get("unprotected", 0)), "Passengers without a seat today", 2), tile(c["asked"], "Decisions asked of people", 3)],
        "Network operations": [tile(int(snap.get("departures_remaining") or 0), "Departures left today", 0), tile(c["departed"], "Departed", 1),
                               tile("OPEN" if snap.get("ramp_open") else "CLOSED", "Ramp", 2, tone="ok" if snap.get("ramp_open") else "bad"),
                               tile(held, "Held past departure at a gate", 3, tone="bad" if held else "")],
        "Crew scheduling": [tile(res, "Reserve crews assigned", 0), tile(unc, "Crews over the limit, no cover", 1, tone="bad" if unc else "ok"),
                            tile(int(rooms.get("crew_rooms", 0)), "Crew hotel rooms booked", 2)],
        "Maintenance control": [tile(len(snap.get("mx_watch", [])), "Aircraft on maintenance watch", 0, tone="warn" if snap.get("mx_watch") else "ok"),
                                tile("No", "MCI is a Southwest hangar base", 1)],
        "Customer service": [tile(c["rebooked"], "Passengers rebooked", 0), tile(int(pax.get("unprotected", 0)), "Without a seat today", 1),
                             tile(vul, "Minors or wheelchair users without a seat", 2, tone="bad" if vul else "ok")],
        "Communications": [tile(c["cancelled"], "Cancellations to announce", 0), tile(c["rebooked"], "Rebooking messages", 1)],
        "Station and ramp (MCI)": [tile("OPEN" if snap.get("ramp_open") else "CLOSED", "Ramp", 0, tone="ok" if snap.get("ramp_open") else "bad"),
                                   tile(len(occ), "Aircraft at gates", 1), tile(remote, "Waiting for a gate", 2),
                                   tile(int(rooms.get("pax_shortfall", 0)), "Passenger hotel rooms short", 3)],
        "Finance and legal": [tile(int(snap.get("cost_ledger_usd") or 0), "USD committed (crew hotels, assumed rate)", 0),
                              tile(len(rooms.get("over_contract_hotels", []) or []), "Rooms above contract flagged", 1)],
    }[name]


def _focus(name: str, rv, ev, snap) -> None:
    """One view per perspective: the thing that person looks at first."""
    if name == "COO":
        b = rv.brief(ev["event_id"])
        if b:
            html(bz(f"<div class='card-n'>Brief</div><div class='card-d'>{'<br>'.join(escape(x) for x in str(b.get('sitrep', '')).splitlines())}</div>"
                    f"<div class='card-d' style='margin-top:8px'><b>Recommendation:</b> {escape(str(b.get('recommendation', '')))}</div>", "rise"))
        opts = rv.summary.get("options", [])
        if opts and rv.event_index(ev["event_id"]) >= [e["event_id"] for e in rv.events].index("E16"):
            df = pd.DataFrame(opts)[["option", "pcs_status", "cancelled", "pax_unprotected", "cost_delay_usd"]]
            st.dataframe(df.rename(columns={"option": "Option", "pcs_status": "Rules check", "cancelled": "Cancelled",
                                            "pax_unprotected": "Without a seat", "cost_delay_usd": "Delay cost USD"}),
                         hide_index=True, width="stretch")
    elif name == "Crew scheduling":
        cl = pd.DataFrame(snap.get("clocks", []))
        if cl.empty:
            st.caption("No departures left to staff.")
            return
        cl["who"] = cl.flight_id + " " + cl.dep_time
        cl["state"] = ["Covered by a reserve" if r else ("Needs a reserve" if m < 0 else "Legal")
                       for r, m in zip(cl.reserve.fillna(""), cl.crew_margin_h)]
        fig = px.bar(cl.sort_values("crew_margin_h"), x="crew_margin_h", y="who", color="state", orientation="h", height=340,
                     color_discrete_map={"Legal": OK, "Needs a reserve": BAD, "Covered by a reserve": INFO},
                     labels={"crew_margin_h": "Legal duty margin of the original crew (h)", "who": "", "state": ""},
                     title="Crew clocks on the next departures")
        fig.add_vline(x=0, line_color=BAD)
        st.plotly_chart(fig, width="stretch")
    elif name == "Maintenance control":
        mx = pd.DataFrame(snap.get("mx_watch", []))
        if mx.empty:
            st.caption("Nothing on maintenance watch.")
        else:
            st.dataframe(mx.rename(columns={"aircraft_id": "Aircraft", "flight_id": "Flight", "deadline": "Deadline", "dest": "To",
                                            "hangar": "Hangar base at destination"}), hide_index=True, width="stretch")
    elif name == "Customer service":
        by = snap.get("by_class") or {}
        if by:
            names = {"um": "Unaccompanied minors", "wheelchair": "Wheelchair", "international": "International", "connecting": "Connecting",
                     "last_flight": "On the last flight of the day", "other": "Everyone else"}
            df = pd.DataFrame([{"group": names.get(k, k), "share": v["protected"] / v["pax"] if v["pax"] else 1, "pax": v["pax"],
                                "protected": v["protected"]} for k, v in by.items()])
            fig = px.bar(df, x="share", y="group", orientation="h", height=320, range_x=[0, 1], text=df.protected.astype(str) + " of " + df.pax.astype(str),
                         labels={"share": "Share with a seat", "group": ""}, title="Who has a seat, by group (vulnerable are served first)")
            fig.update_traces(marker_color=OK, textposition="outside")
            fig.update_xaxes(tickformat=".0%")
            st.plotly_chart(fig, width="stretch")
    elif name in ("Network operations", "Station and ramp (MCI)"):
        occ, rows, remote = airport.gate_state(rv, ev)
        if rows:
            df = pd.DataFrame(rows)[["gate", "flight_id", "dest", "dep_time", "booked", "state", "label"]]
            st.dataframe(df.rename(columns={"gate": "Gate", "flight_id": "Flight", "dest": "To", "dep_time": "Departs", "booked": "Booked",
                                            "state": "At gate", "label": "Board"}), hide_index=True, width="stretch")
        else:
            st.caption("No aircraft at Southwest gates at this moment.")
        st.caption("The same gates are drawn in 3D on the Airport 3D page.")
    else:
        steps = rv.until(ev["event_id"], rv.steps)
        mine = steps[steps.agent.isin(PERSPECTIVES[name]["agents"])].tail(6).iloc[::-1]
        for k, s in enumerate(mine.itertuples()):
            html(bz(f"<div class='card-n'>{escape(s.task)}</div><div class='card-d'>{escape(s.time[11:16])}. {escape(str(s.detail))[:260]}</div>",
                    "rise-s", f"--i:{k};margin-bottom:8px"))


def render(rv, ev) -> None:
    from stormdesk.auth import access
    role = access.ROLES[(st.session_state.get("user") or {}).get("role", "observer")]
    names = list(PERSPECTIVES)
    if role.perspective:                                       # a person sees only their own perspective
        name = role.perspective
        st.title("My view")
    else:                                                      # observer, administrator: may look at every perspective
        st.title("All perspectives")
        name = st.segmented_control("Perspective", names, default=names[0], key="persona", label_visibility="collapsed") or names[0]
    p = PERSPECTIVES[name]
    snap = rv.snapshot(ev["event_id"])
    titles = ", ".join(ROLE_TITLES.get(r, r) for r in p["roles"])
    html(bz(f"<div class='t'>{chip(name, '#34D399')}<span class='kicker'>{escape(ev['time'][11:16])} · {escape(ev['event'])}</span></div>"
            f"<div class='big' style='font-size:1.5rem'>{escape(p['need'])}</div><div class='lead'>For: {escape(titles)}. "
            f"Agents working for you: {escape(', '.join(label(a) for a in p['agents']))}.</div>", "lv-banner rise", "--i:0"))
    nums = _numbers(name, rv, ev, snap)
    if not role.money:
        nums = [n for n in nums if "USD committed" not in n]      # cost figures are for Finance, the COO and view-all roles
    html(tiles(nums, len(nums)))

    left, right = st.columns([1.25, 1])
    with left:
        html("<div class='sec'>What to look at</div>")
        _focus(name, rv, ev, snap)
        notes = rv.notes[(rv.notes.event_id == ev["event_id"]) & rv.notes.agent.isin(p["agents"])]
        for k, n in enumerate(notes.itertuples()):
            html(bz(f"<div class='card-n'><span class='live' style='background:#34D399'></span>{escape(label(n.agent))}</div>"
                    f"<div class='card-d'>{escape(n.headline)}</div><div class='card-d' style='color:#A9B6C9'>{escape(n.explanation)}</div>",
                    "agent on rise-s", f"--i:{k};margin-top:10px"))
    with right:
        steps = rv.until(ev["event_id"], rv.steps)
        asks = steps[steps.approver.isin(p["roles"]) & steps.tier.isin(["T2", "T3"])].iloc[::-1]
        now = asks[asks.event_id == ev["event_id"]]
        html(f"<div class='sec'>Your decisions · {len(now)} now, {len(asks)} so far</div>")
        if asks.empty:
            html(bz("<div class='card-n'>Nothing for you yet</div><div class='card-d'>The agents handled everything in your area "
                    "automatically or reversibly up to this moment.</div>", "human rise", "--c:#34D399"))
        for k, s in enumerate(asks.head(8).itertuples()):
            what, color = TIER_TEXT[s.tier]
            fresh = s.event_id == ev["event_id"]
            html(bz(f"<div class='card-n'>{escape(s.task)}{' ' + chip('Now', WARN) if fresh else ''}</div>"
                    f"<div class='card-d'>{escape(s.time[11:16])}. {what}. Asked by {escape(label(s.agent))}.</div>"
                    f"<div class='card-d' style='color:#A9B6C9'>{escape(str(s.detail))[:230]}</div>"
                    f"<div class='card-d'>Simulated decision: {escape(str(s.decision))}</div>",
                    f"human rise-s", f"--i:{k};--c:{color};margin-bottom:8px"))
        html("<div class='foot'>Decisions in stored runs are simulated and labelled so.</div>")
