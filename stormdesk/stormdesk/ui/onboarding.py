"""Onboarding: a short guided tour on first sign-in (and from the Tour button), plus the Guide page.

The tour is written for the person's role: what they will see, what they will not (and why), what is real and what is
synthetic, how to read the map, and a first mission of two or three things to try. It is marked as done per user.
"""

from __future__ import annotations

from html import escape

import streamlit as st

from stormdesk.auth import access, store
from stormdesk.ui import theme
from stormdesk.ui.theme import bz, chip, html

SAFETY_RULE = "AI proposes, people decide, code checks safety."


def steps(user: dict) -> list[tuple[str, str]]:
    """(title, html body) for each tour step, for this user's role."""
    r = access.ROLES[user["role"]]
    pages = [access.PAGES[p] for p in access.pages_for(user["role"]) if p not in ("guide", "users")]
    hidden = len(access.PAGES) - len(r.pages)
    out = [
        ("Welcome to STORMDESK",
         "<div class='lead'>An operations desk for an airline storm disruption: a severe thunderstorm at Kansas City International "
         "in a Southwest Airlines scenario. AI agents watch the storm, plan crews, aircraft, passengers and hotels together, and "
         "give people clear options.</div>"
         f"<div class='card-d' style='margin-top:10px'><b>The rule that never changes:</b> {SAFETY_RULE} Code decides what is legal; "
         "the agents explain and propose; a named person approves what matters.</div>"),
        (f"You are signed in as {r.title}",
         f"<div class='lead'>{escape(r.blurb)}</div>"
         f"<div class='card-d' style='margin-top:10px'>You see {len(r.pages)} of the {len(access.PAGES)} pages. The other {hidden} are hidden on "
         "purpose: showing everyone everything makes it hard to find what is yours, and some data (money, passengers, accounts) "
         "is only for the people who act on it.</div>"),
        ("What is real and what is not",
         "<div class='card-d'><b>Synthetic:</b> the flights, passengers and crews of the storm replay come from the class dataset "
         "(dates moved to the storm day). The decisions people make in the replay are <b>simulated</b>.</div>"
         "<div class='card-d'><b>Real:</b> the page MCI Live (if your role has it) shows real aircraft, FAA status and weather "
         "around Kansas City right now, and the airport layout is the real one (OpenStreetMap).</div>"
         "<div class='card-d'><b>Estimates:</b> people on board are estimated from the aircraft type. Every screen labels this.</div>"),
        ("Your pages",
         "".join(f"<div class='card-d'>{chip(sec, '#34D399', ghost=True)} <b>{escape(title)}</b>: {escape(what)}</div>"
                 for sec, title, what in pages)),
    ]
    if "airport" in r.pages:
        out.append(("How to read the 3D map",
                    "<div class='card-d'>The ground is the real airport. <b>Green spheres</b> floating above it are AI agents, each "
                    "above the area it is responsible for. <b>Amber</b> spheres are people. <b>Blue</b> are code services (the Event "
                    "Monitor and the Approval Gate).</div>"
                    "<div class='card-d'>The coloured <b>arcs</b> are messages. The system is a hub: specialists talk to the "
                    "<b>Orchestrator</b>, never to each other; requests for people go through the <b>Approval Gate</b>. Press "
                    "<i>Play the conversation</i> to watch one cycle message by message.</div>"
                    "<div class='card-d' style='color:#A9B6C9'>Agent positions are schematic; the messages are real data from the run.</div>"))
    out.append(("Your first mission",
                "<div class='lead'>Three minutes, and you will know your way around.</div>"
                + "".join(f"<div class='card-d'>{i + 1}. {escape(m)}</div>" for i, m in enumerate(r.mission))
                + "<div class='card-d' style='margin-top:10px;color:#A9B6C9'>Reopen this tour any time with the Tour button in the "
                  "sidebar, or read the Guide page.</div>"))
    return out


@st.dialog("Welcome tour", width="large", dismissible=False)
def _tour(user: dict) -> None:
    s = steps(user)
    i = min(st.session_state.get("tour_step", 0), len(s) - 1)
    title, body = s[i]
    st.progress((i + 1) / len(s), text=f"Step {i + 1} of {len(s)}")
    html(bz(f"<div class='big' style='font-size:1.45rem'>{escape(title)}</div>{body}", "rise"))
    c1, c2, c3 = st.columns([1, 1, 1])
    if c1.button("Back", icon=":material/arrow_back:", disabled=i == 0, key="tour_back", width="stretch"):
        st.session_state["tour_step"] = i - 1
        st.rerun(scope="fragment")
    if i < len(s) - 1:
        if c3.button("Next", icon=":material/arrow_forward:", type="primary", key="tour_next", width="stretch"):
            st.session_state["tour_step"] = i + 1
            st.rerun(scope="fragment")
        if c2.button("Skip tour", key="tour_skip", width="stretch"):
            _finish(user)
    elif c3.button("Start", icon=":material/check:", type="primary", key="tour_done", width="stretch"):
        _finish(user)


def _finish(user: dict) -> None:
    store.mark_onboarded(user["username"], True)
    st.session_state["user"] = {**user, "onboarded": True}
    st.session_state["tour_open"] = False
    st.rerun()


def maybe_show(user: dict) -> None:
    """Open the tour on first sign-in or when the Tour button asked for it."""
    if st.session_state.get("tour_open"):
        _tour(user)


GLOSSARY = [
    ("Escalation level", "How serious the disruption is, 0 to 4: Watch, Ground Delay Program, Ground Stop, Closure risk, Recovery. Each level sets how often the agents plan and who joins the bridge."),
    ("Ramp closed", "Lightning within 3 miles: nobody may load, unload or refuel outside until 15 minutes pass without strikes inside 5 miles."),
    ("Ground Stop / GDP", "FAA traffic programs: a Ground Stop holds all departures toward an airport; a Ground Delay Program spaces them out."),
    ("T0, T1, T2, T3", "How much authority an agent action has. T0 automatic, T1 reversible, T2 a named person approves first, T3 only a person can decide (the AI has no tool)."),
    ("Orchestrator", "The one agent that talks to the COO. Specialists report to it, never to each other."),
    ("Approval Gate", "Code that checks every action: right tier, right approver, plan not stale. Nothing risky runs without it."),
    ("Compliance score", "0 to 100 rules check of a plan. Any broken safety or legal rule makes the plan BLOCKED, and it cannot be chosen."),
    ("Priority and risk score", "Priority (how important it is to operate a flight) and risk (how likely it is to fail). They place each flight in one of four plans."),
    ("Reserve crew", "A crew on standby that replaces one that would exceed its legal duty time."),
    ("Estimated people", "Seats of the aircraft type times a load factor of about 77%. Not a passenger count."),
]


def guide_page(user: dict) -> None:
    r = access.ROLES[user["role"]]
    st.title("Guide")
    html(bz(f"<div class='kicker'>Signed in as</div><div class='big' style='font-size:1.5rem'>{escape(user['name'])} · {escape(r.title)}</div>"
            f"<div class='lead'>{escape(r.blurb)}</div>", "lv-banner rise"))
    if st.button("Replay the welcome tour", icon=":material/tour:", key="guide_tour"):
        st.session_state.update({"tour_open": True, "tour_step": 0})
        st.rerun()
    t1, t2, t3, t4 = st.tabs(["Your first mission", "Your pages", "Words used here", "Real or synthetic"])
    with t1:
        for i, m in enumerate(r.mission):
            html(bz(f"<div class='card-n'>{i + 1}. {escape(m)}</div>", "rise-s", f"--i:{i};margin-bottom:8px"))
    with t2:
        for k, p in enumerate(access.pages_for(user["role"])):
            sec, title, what = access.PAGES[p]
            html(bz(f"<div class='card-n'>{chip(sec, '#34D399', ghost=True)} {escape(title)}</div><div class='card-d'>{escape(what)}</div>",
                    "rise-s", f"--i:{k};margin-bottom:8px"))
        gone = [access.PAGES[p][1] for p in access.PAGES if p not in r.pages]
        if gone:
            st.caption("Not in your role: " + ", ".join(gone) + ".")
    with t3:
        for k, (w, d) in enumerate(GLOSSARY):
            html(bz(f"<div class='card-n'>{escape(w)}</div><div class='card-d'>{escape(d)}</div>", "rise-s", f"--i:{k};margin-bottom:8px"))
    with t4:
        for k, (w, d) in enumerate([
            ("Synthetic", "Flights, passengers and crews of the storm replay, the flight-to-gate assignment, the storm cell's drawn position, the agents' positions on the map, and every human decision in the replay."),
            ("Real", "Everything on MCI Live: aircraft (ADS-B), FAA status, METAR and TAF, National Weather Service alerts, radar, schedules. The airport layout. Southwest's gates (Kansas City Star, October 2023)."),
            ("Estimated", "People on board; arrivals and departures counted from ADS-B tracks (validated against OpenSky, about half on a short sample)."),
            ("Simulated outcomes", "The comparison against a reactive control center comes from 50 simulated storms with assumed storm behaviour. It compares policies; it does not forecast Southwest's results.")]):
            html(bz(f"<div class='card-n'>{chip(w, '#60A5FA')}</div><div class='card-d'>{escape(d)}</div>", "rise-s", f"--i:{k};margin-bottom:8px"))


def users_page(user: dict) -> None:
    """Administrator: accounts, roles, passwords and recent sign-ins."""
    import pandas as pd
    from datetime import datetime
    st.title("Users and roles")
    rows = store.list_users()
    df = pd.DataFrame(rows)
    df["role"] = df.role.map(lambda k: access.ROLES[k].title)
    df["last sign-in"] = df.last_login.map(lambda t: datetime.fromtimestamp(t).strftime("%Y-%m-%d %H:%M") if pd.notna(t) and t else "never")
    df["status"] = ["active" if a else "disabled" for a in df.active]
    df["tour done"] = df.onboarded.map(bool)
    st.dataframe(df[["username", "display_name", "role", "status", "tour done", "last sign-in"]], hide_index=True, width="stretch")
    t1, t2, t3 = st.tabs(["Change a user", "Create a user", "Who sees what"])
    with t1:
        who = st.selectbox("User", [r["username"] for r in rows], key="usr_pick")
        cur = next(r for r in rows if r["username"] == who)
        c1, c2 = st.columns(2)
        role_keys = list(access.ROLES)
        new_role = c1.selectbox("Role", role_keys, index=role_keys.index(cur["role"]), format_func=lambda k: access.ROLES[k].title, key=f"usr_role_{who}")
        active = c2.toggle("Active", value=bool(cur["active"]), key=f"usr_active_{who}")
        if st.button("Save role and status", icon=":material/save:", key="usr_save"):
            err = store.update_user(who, role=new_role, active=active)
            st.error(err) if err else st.success("Saved.")
            if not err:
                st.rerun()
        pw = st.text_input("New password (min 8 characters)", type="password", key=f"usr_pw_{who}")
        if st.button("Reset password", icon=":material/key:", key="usr_reset"):
            err = store.update_user(who, password=pw)
            st.error(err) if err else st.success("Password changed; that user was signed out everywhere.")
        if st.button("Show the welcome tour again to this user", key="usr_tour"):
            store.mark_onboarded(who, False)
            st.success("Done: the tour opens the next time they sign in.")
    with t2:
        with st.form("usr_new", clear_on_submit=True):
            n1, n2 = st.columns(2)
            uname = n1.text_input("Username")
            dname = n2.text_input("Display name")
            rk = st.selectbox("Role", list(access.ROLES), format_func=lambda k: access.ROLES[k].title)
            pw2 = st.text_input("Password (min 8 characters)", type="password")
            if st.form_submit_button("Create user", type="primary"):
                err = store.create_user(uname, dname, rk, pw2)
                st.error(err) if err else st.success(f"Created {uname.strip().lower()}.")
    with t3:
        mat = pd.DataFrame({access.ROLES[k].title: {access.PAGES[p][1]: ("yes" if p in access.ROLES[k].pages else "") for p in access.PAGES}
                            for k in access.ROLES})
        st.dataframe(mat, width="stretch")
        st.caption("Rows are pages, columns are roles. Beyond pages: scoped roles see only their own approvals, areas and agents; "
                   "money is for Finance and legal, the COO, the Observer and the Administrator.")
    st.markdown("**Recent sign-ins**")
    ev = pd.DataFrame(store.recent_logins())
    if not ev.empty:
        ev["time"] = ev.t.map(lambda t: datetime.fromtimestamp(t).strftime("%H:%M:%S"))
        ev["result"] = ev.ok.map(lambda o: "ok" if o else "failed")
        st.dataframe(ev[["time", "username", "result", "note"]], hide_index=True, width="stretch")
