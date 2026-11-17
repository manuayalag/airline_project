"""STORMDESK app (Streamlit).  Run:  streamlit run stormdesk/ui/app.py   (from the stormdesk/ folder)

Every page reads one stored run and the moment chosen in the sidebar, so the whole app doubles as a replay.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))   # so `streamlit run` finds the package

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components

from stormdesk import config
from stormdesk.core import store
from stormdesk.auth import access, store as auth_store
from stormdesk.ui import auth_ui, graph, notify, onboarding, theme, workflow_page
from stormdesk.ui.data import LEVELS, ROLE_TITLES, label, load_run

st.set_page_config(page_title="STORMDESK", page_icon=":material/thunderstorm:", layout="wide")

AI, HUMAN, CODE, WARN, MUTED = "#34D399", "#F59E0B", "#8EA0BA", "#F87171", "#7E8BA0"
COVERED = "#60A5FA"     # blue, not green, so "covered" vs "illegal" also reads for red-green colour blindness
LEVEL_COLORS = list(theme.LEVEL_COLORS.values())
QUAD_COLORS = {"PROTECT": "#34D399", "MITIGATE": "#F59E0B", "MONITOR": "#60A5FA", "CONSOLIDATE_OR_CANCEL": "#F87171"}

theme.inject()
st.markdown("<style>div.ask {border-left:4px solid #F59E0B;padding:6px 12px;margin:4px 0;background:rgba(245,158,11,.08);border-radius:8px}</style>",
            unsafe_allow_html=True)


@st.cache_data(show_spinner=False, ttl=5)
def _runs() -> pd.DataFrame:
    return store.list_runs()


@st.cache_resource(show_spinner="Loading run…", ttl=5)
def _load(run_id: str):
    return load_run(run_id)


KEY_MOMENTS = {"E01": "Day 1 08:00 · First forecast", "E02": "Day 1 18:00 · Proactive plan",
               "E03": "Day 2 07:00 · Storm morning", "E12": "Day 2 11:15 · Ground Delay Program",
               "E14": "Day 2 12:20 · Ground stop", "E15": "Day 2 12:20 · A31 airborne",
               "E16": "Day 2 12:30 · COO decision", "E17": "Day 2 14:00 · Stop extended",
               "E20": "Day 2 18:00 · Closure risk"}
from stormdesk.workflow import catalog as _C
DEADLINES = {x.id: x.deadline for x in _C.TASKS}
LEVEL_NAME = {k: f"{l.number} · {l.name}" for k, l in LEVELS.items()}
QUAD_NAME = {"PROTECT": "Protect", "MITIGATE": "Mitigate", "MONITOR": "Monitor", "CONSOLIDATE_OR_CANCEL": "Consolidate or cancel"}


def _s(n: int) -> str:
    return "" if abs(n) == 1 else "s"


def what_changed(rv, ev) -> list[str]:
    """Differences between this event's picture and the previous one: operators scan for change, not state."""
    i = rv.event_index(ev["event_id"])
    if i == 0:
        return []
    prev, cur = rv.snapshot(rv.events[i - 1]["event_id"]), rv.snapshot(ev["event_id"])
    out = []
    dc = len(cur.get("cancelled", {})) - len(prev.get("cancelled", {}))
    if dc:
        out.append(f"{dc:+d} cancellation{_s(dc)}")
    da = (cur.get("approvals_so_far") or 0) - (prev.get("approvals_so_far") or 0)
    if da:
        out.append(f"{da:+d} human approval{_s(da)}")
    dr = len(cur.get("fa_reserves", {})) + len(cur.get("pilot_reserves", {})) - len(prev.get("fa_reserves", {})) - len(prev.get("pilot_reserves", {}))
    if dr:
        out.append(f"{dr:+d} reserve crew{_s(dr)} assigned")
    if cur.get("ramp_open") != prev.get("ramp_open"):
        out.append("ramp " + ("reopened" if cur.get("ramp_open") else "closed"))
    if cur.get("level") != prev.get("level"):
        out.append(f"level → {LEVEL_NAME.get(cur.get('level'), cur.get('level'))}")
    pr, cr = (prev.get("passengers") or {}), (cur.get("passengers") or {})
    dp = (cr.get("consolidated", 0) + cr.get("later_flights", 0)) - (pr.get("consolidated", 0) + pr.get("later_flights", 0))
    if dp:
        out.append(f"{dp:+,d} passenger{_s(dp)} rebooked")
    return out or ["no change to flights, crews or passengers"]


def how_to_read(text: str):
    with st.expander("How to read this page"):
        st.markdown(text)


def sidebar():
    st.sidebar.title("STORMDESK")
    st.sidebar.caption(f"{config.PACK.name} · MCI severe thunderstorm")
    runs = _runs()
    if runs.empty:
        st.sidebar.warning("No runs yet. Open “Run the system”.")
        return None, None
    me = st.session_state.get("user") or {}
    if me.get("role") == "admin":
        rid = st.sidebar.selectbox("Run", runs.run_id, format_func=lambda r: f"{r}  ({runs.set_index('run_id').loc[r, 'mode']})")
    else:
        rid = runs.run_id.iloc[0]                       # everyone else always sees the latest run
    rv = _load(rid)
    evs = rv.events
    ids = [e["event_id"] for e in evs]
    st.session_state.setdefault("_moment", len(evs) - 1)
    st.session_state["_moment"] = min(st.session_state["_moment"], len(evs) - 1)
    keys = [k for k in KEY_MOMENTS if k in ids]

    def _jump():
        if st.session_state.get("jump"):
            st.session_state["_moment"] = ids.index(st.session_state["jump"])
            st.session_state["moment"] = st.session_state["_moment"]

    def _slide():
        st.session_state["_moment"] = st.session_state["moment"]

    st.sidebar.selectbox("Jump to a key moment", keys, key="jump", on_change=_jump, index=None,
                         placeholder="Choose: forecast, ground stop, 12:30 decision…",
                         format_func=lambda k: KEY_MOMENTS[k])
    def _step(d):
        st.session_state["_moment"] = max(0, min(len(evs) - 1, st.session_state["_moment"] + d))

    b1, b2 = st.sidebar.columns(2)
    b1.button("◀ Previous", on_click=_step, args=(-1,), disabled=st.session_state["_moment"] == 0, width="stretch",
              help="Previous event")
    b2.button("Next ▶", on_click=_step, args=(1,), disabled=st.session_state["_moment"] == len(evs) - 1, width="stretch",
              help="Next event")
    st.sidebar.segmented_control("Detail", ["Simple", "Full"], default="Simple", key="detail",
                                 help="Simple shows what needs attention; Full shows everything")
    st.session_state["moment"] = st.session_state["_moment"]   # widgets do not survive a page change; restore it
    idx = st.sidebar.select_slider("Moment", options=list(range(len(evs))), key="moment", on_change=_slide,
                                   format_func=lambda i: f"{'Day 1' if evs[i]['time'][:10] == config.DAY1.isoformat() else 'Day 2'} {evs[i]['time'][11:16]}")
    ev = evs[idx]
    st.sidebar.markdown(f"**{ev['time'][11:16]}** · {ev['event']}")
    lv = LEVELS[ev["level"]]
    st.sidebar.markdown(f"<span class='lvl on' style='--c:{LEVEL_COLORS[lv.number]}'>Level {lv.number} · {lv.name}</span>",
                        unsafe_allow_html=True)
    st.sidebar.caption("Human approvals in stored runs are simulated. Agent notes come from Claude when recorded, "
                       "otherwise from the code (degraded mode).")
    return rv, ev


def level_bar(level_key: str):
    html = "".join(f"<span class='lvl {'on' if l.key == level_key else ''}' style='--c:{LEVEL_COLORS[l.number]}' "
                   f"title='{l.trigger}. Decision cycle every {l.heartbeat_min} min.'>{l.number} · {l.name}</span>"
                   for l in LEVELS.values())
    st.markdown(html, unsafe_allow_html=True)


# ------------------------------------------------------------------------------------------------ pages
def player(rv, key: str = "play"):
    """Play / speed / restart row shared by the replay pages. Returns (playing, seconds)."""
    if st.session_state.pop(key + "_stop", False):      # a widget's value can only be set before it is drawn
        st.session_state[key] = False
    c1, c2, c3 = st.columns([1.1, 1.3, 1], vertical_alignment="bottom")
    playing = c1.toggle("Play the storm", key=key, help="Advances one event every few seconds. Switch off to pause.")
    secs = c2.select_slider("Seconds per event", options=[3, 5, 8, 12], value=5, key=key + "_secs")
    if c3.button("Restart", icon=":material/replay:", width="stretch", key=key + "_restart"):
        st.session_state["_moment"] = 0
        st.session_state[key + "_stop"] = True
        st.rerun()
    return playing, secs


def tick(rv, playing: bool, secs: int, key: str = "play") -> None:
    """Advance the shared moment after the page has drawn (a full rerun keeps the sidebar in sync)."""
    import time
    if not playing:
        return
    if st.session_state["_moment"] >= len(rv.events) - 1:
        st.session_state[key + "_stop"] = True
        st.rerun()
    time.sleep(secs)
    st.session_state["_moment"] += 1
    st.rerun()


def _start_at_first_event():
    if not st.session_state.get("_live_started"):      # the replay opens at the first forecast, not at the end of the day
        st.session_state["_live_started"] = True
        st.session_state["_moment"] = 0


def live_demo():
    from stormdesk.ui import live
    _start_at_first_event()
    rv, ev = sidebar()
    if rv is None:
        return
    st.title("The storm, the airport and the agents")
    playing, secs = player(rv)
    live.render(rv, ev)
    tick(rv, playing, secs)


def airport_page():
    from stormdesk.ui import airport
    _start_at_first_event()
    rv, ev = sidebar()
    if rv is None:
        return
    st.title("MCI airport, live")
    playing, secs = player(rv, "play_map")
    airport.render(rv, ev)
    tick(rv, playing, secs, "play_map")


def mci_live_page():
    from stormdesk.ui import live_mci
    live_mci.render()


def stakeholders_page():
    from stormdesk.ui import stakeholders
    rv, ev = sidebar()
    if rv is None:
        return
    stakeholders.render(rv, ev)


def theory_page():
    from stormdesk.ui import theory
    rv, ev = sidebar()
    if rv is None:
        return
    theory.render(rv, ev)


def simulator_page():
    from stormdesk.ui import simulator
    simulator.render()


def control_room():
    rv, ev = sidebar()
    if rv is None:
        return
    snap = rv.snapshot(ev["event_id"])
    st.title("Control Room")
    level_bar(ev["level"])
    st.caption(f"{ev['time'].replace('T', ' ')} · {ev['event']}")
    how_to_read("**Levels** (top): how serious the disruption is; each level fixes how often the decision cycle runs and "
                "who joins the bridge. **COO brief**: what changed and what needs a decision now. **Crew clocks**: how much "
                "legal duty time is left on the next departures; red bars are crews that would fly beyond their limit "
                "without a reserve. **Maintenance watch**: aircraft whose maintenance deadline could trap them at MCI. "
                "Use **Jump to a key moment** in the sidebar to replay the storm.")
    pax = snap.get("passengers", {})
    c = st.columns(6)
    c[0].metric("Departures left today", snap.get("departures_remaining"))
    c[1].metric("Passengers on them", f"{snap.get('pax_remaining', 0):,}")
    c[2].metric("Cancelled so far", len(snap.get("cancelled", {})))
    c[3].metric("Passengers rebooked", f"{pax.get('consolidated', 0) + pax.get('later_flights', 0):,}",
                help="Moved to same-day flights or the later-flight pool")
    c[4].metric("Human approvals", snap.get("approvals_so_far"))
    c[5].metric("Ramp", "Open" if snap.get("ramp_open") else "Closed", help="Closed while lightning is within 3-5 miles")

    changes = what_changed(rv, ev)
    if changes:
        st.markdown("<div class='delta'><b>Since the last event:</b> " + " · ".join(changes) + "</div>", unsafe_allow_html=True)

    left, right = st.columns([1.15, 1])
    with left:
        st.header("COO brief")
        b = rv.brief(ev["event_id"])
        if b:
            st.markdown(f"<div class='note {'t' if b.get('source') == 'template' else ''}'>"
                        + "<br>".join(str(b.get("sitrep", "")).splitlines()) + "</div>", unsafe_allow_html=True)
            st.markdown(f"**Recommendation:** {b.get('recommendation', '')}")
            for d in b.get("decisions_needed", [])[:6]:
                st.markdown(f"<div class='ask'>{d}</div>", unsafe_allow_html=True)
            st.caption(f"Source: {b.get('source', 'template')}")
        st.header("Event feed")
        feed = rv.until(ev["event_id"], rv.steps).drop_duplicates("event_id")[["time", "event", "level"]].iloc[::-1]
        feed["time"] = feed.time.str.slice(5, 16).str.replace("T", " ")
        feed["level"] = feed.level.map(LEVEL_NAME)
        st.dataframe(feed, hide_index=True, width="stretch", height=280)
    with right:
        st.header("Crew clocks")
        clocks = pd.DataFrame(snap.get("clocks", []))
        if not clocks.empty:
            clocks["label"] = clocks.flight_id + " " + clocks.dep_time
            clocks["status"] = [("Covered by reserve " + r) if r else ("Own crew: beyond limit, needs a reserve" if m < 0 else "Own crew: legal")
                                for r, m in zip(clocks.reserve.fillna(""), clocks.crew_margin_h)]
            clocks["color"] = ["covered" if r else ("illegal" if m < 0 else "legal") for r, m in zip(clocks.reserve.fillna(""), clocks.crew_margin_h)]
            fig = px.bar(clocks.sort_values("crew_margin_h"), x="crew_margin_h", y="label", orientation="h", color="color",
                         hover_data={"status": True, "color": False},
                         color_discrete_map={"legal": HUMAN, "illegal": WARN, "covered": COVERED},
                         labels={"crew_margin_h": "Legal duty margin of the original crew (h)", "label": "", "color": ""})
            fig.for_each_trace(lambda tr: tr.update(name={"legal": "Own crew, legal", "illegal": "Own crew, needs a reserve",
                                                          "covered": "Covered by a reserve"}.get(tr.name, tr.name)))
            fig.add_vline(x=0, line_color=WARN)
            fig.update_layout(height=330, margin=dict(l=0, r=0, t=10, b=0), legend_title_text="")
            st.plotly_chart(fig, width="stretch")
            st.caption("Smallest margins among remaining departures under the expected delay. Bars below 0 are illegal for the "
                       "original crew; blue ones are already covered by a reserve crew.")
        else:
            st.info("No departures left today.")
        st.header("Maintenance watch")
        mx = pd.DataFrame(snap.get("mx_watch", []))
        if not mx.empty:
            mx["deadline"] = mx.deadline.str.slice(5, 16).str.replace("T", " ")
            mx = mx.rename(columns={"aircraft_id": "Aircraft", "flight_id": "Flight", "deadline": "Deadline",
                                    "dest": "Destination", "hangar": "Hangar base at destination"})
            st.dataframe(mx, hide_index=True, width="stretch", height=220)


def agent_network():
    rv, ev = sidebar()
    if rv is None:
        return
    st.title("Agent Network")
    level_bar(ev["level"])
    st.caption("Hub and spoke: specialists never talk to each other directly. Orange = traffic in the selected event. "
               "Green = AI agents (light green: sub-agents, teal: on-call), amber = humans, slate = code services.")
    how_to_read("Every circle is an AI agent, every diamond a person who approves, every box a code service. Arrows are "
                "messages up to the selected moment; thicker = more messages; orange = this cycle. Hover a node to see how "
                "many steps it took. Below: the order of this cycle's messages and what each agent says.")
    msgs = rv.until(ev["event_id"], rv.messages)
    steps = rv.until(ev["event_id"], rv.steps)
    components.html(graph.build(msgs, ev["event_id"], steps), height=660, scrolling=False)

    cur = rv.messages[rv.messages.event_id == ev["event_id"]].copy()
    st.header(f"This cycle · {ev['time'][11:16]} · {len(cur)} messages")
    if not cur.empty:
        cur["from"] = cur.sender.map(label)
        cur["to"] = cur.receiver.map(label)
        fig = px.scatter(cur, x="n", y="from", color="type", hover_data=["to", "summary"], symbol="type",
                         labels={"n": "message order", "from": ""}, height=360)
        fig.update_traces(marker=dict(size=13))
        fig.update_layout(margin=dict(l=0, r=0, t=10, b=0))
        st.plotly_chart(fig, width="stretch")
    notes = rv.notes[rv.notes.event_id == ev["event_id"]]
    st.header("What each agent says")
    cols = st.columns(2)
    for i, (_, n) in enumerate(notes.iterrows()):
        with cols[i % 2]:
            st.markdown(f"<div class='note {'t' if n.source == 'template' else ''}'><b>{label(n.agent)}</b> · "
                        f"<span class='small'>{n.source}</span><br>{n.headline}<br><span class='small'>{n.explanation}</span></div>",
                        unsafe_allow_html=True)
            for a in n.asks:
                st.markdown(f"<div class='ask'>Needs: {a}</div>", unsafe_allow_html=True)
    tot = rv.until(ev["event_id"], rv.messages).type.value_counts().reset_index()
    tot.columns = ["type", "messages"]
    st.plotly_chart(px.bar(tot, x="type", y="messages", color="type", height=260, title="All messages so far"),
                    width="stretch")


def decision_room():
    rv, ev = sidebar()
    if rv is None:
        return
    st.title("Decision Room")
    opts = rv.summary.get("options", [])
    if not opts:
        st.info("No option set was built in this run.")
        return
    st.caption("12:30 · “We have an airline system problem. The team has 30 minutes.” Options built and scored in one cycle; "
               "a BLOCKED option cannot be chosen.")
    how_to_read("Each column is one complete plan. **Compliance** is the rules check (0-100); BLOCKED means a safety or "
                "legal rule is broken and the option cannot be chosen. Passengers affected = booked on cancelled flights. "
                "Delay cost uses the A4A cost per block minute.")
    st.header("Options at 12:30")
    df = pd.DataFrame(opts)
    chosen = rv.steps[rv.steps.task_id == "OR-04"].decision
    chosen = chosen.iloc[0] if len(chosen) else ""
    cols = st.columns(len(df))
    for c, (_, o) in zip(cols, df.iterrows()):
        with c:
            ok = o.pcs_status == "OK"
            st.markdown(f"### {o.option}")
            st.markdown(f"<span style='background:{AI if ok else WARN};color:#0B111E;font-weight:700;padding:3px 10px;border-radius:999px'>"
                        f"Compliance {o.pcs} · {o.pcs_status}</span>" + ("  ✅ **COO chose**" if o.option in chosen else ""),
                        unsafe_allow_html=True)
            st.metric("Flights cancelled", o.cancelled)
            st.metric("Passengers affected", f"{o.pax_on_cancelled:,}", help="Booked on cancelled flights")
            st.metric("Without a seat today", f"{o.pax_unprotected:,}")
            st.metric("Delay cost", f"${o.cost_delay_usd:,.0f}", help="Expected delay minutes × A4A cost per block minute")
            if o.fail_detail:
                st.error("Blocking: " + ", ".join(o.fail_detail))
            if isinstance(o.get("why_cancel"), dict) and o.why_cancel:
                with st.expander("Why each cancellation"):
                    for f, w in o.why_cancel.items():
                        st.write(f"**{f}**: {w}")
            res = {**(o.fa_reserves or {}), **(o.pilot_reserves or {})} if isinstance(o.fa_reserves, dict) else {}
            if res:
                st.caption("Reserves: " + ", ".join(f"{k}←{v}" for k, v in res.items()))
    m = df.melt(id_vars="option", value_vars=["pax_on_cancelled", "pax_unprotected", "pax_delay_hours"])
    st.plotly_chart(px.bar(m, x="variable", y="value", color="option", barmode="group", height=320,
                           labels={"variable": "", "value": ""}), width="stretch")
    st.header("Your call")
    pick = st.radio("If you were the COO:", list(df.option), horizontal=True, index=None)
    if pick:
        o = df[df.option == pick].iloc[0]
        if o.pcs_status == "BLOCKED":
            st.error("The Approval Gate refuses this option: it breaks a safety rule. Pick another one.")
        else:
            reason = st.text_input("Reason code (logged with your decision)", "protect vulnerable passengers and crews")
            st.success(f"Recorded for this session: {pick}, reason: {reason}. In the live system this goes to the Approval Gate "
                       "and then down to the directors.")


def approval_inbox():
    rv, ev = sidebar()
    if rv is None:
        return
    st.title("Approval Inbox")
    steps = rv.until(ev["event_id"], rv.steps)
    me = st.session_state["user"]["role"]
    t2 = steps[steps.tier.isin(["T2", "T3"])].copy()
    t2 = t2[t2.approver.map(lambda a: access.owns_approval(me, a))]           # only the requests that are yours
    roles = sorted(t2.approver.dropna().unique(), key=lambda r: -int((t2.approver == r).sum()))
    if not roles:
        st.info("Nothing is waiting for you at this moment. Move the moment forward or use Jump in the sidebar.")
        return
    if access.wide(me):                                                       # only wide roles see everyone's load
        load = t2.approver.value_counts().rename_axis("role").reset_index(name="requests")
        load["who"] = load.role.map(lambda r: ROLE_TITLES.get(r, r))
        st.plotly_chart(px.bar(load, x="requests", y="who", orientation="h", height=320, color_discrete_sequence=[HUMAN],
                               labels={"who": ""}, title="Approval load so far"), width="stretch")
    if me == "observer":
        st.caption("Read only: the Observer cannot approve anything.")
    how_to_read("**T2** = an agent prepared the action and this person must approve it before it runs. **T3** = only a "
                "person can decide; the AI has no tool for it. Approvals in stored runs are simulated.")
    role = roles[0] if len(roles) == 1 else st.selectbox("Showing requests for", roles, format_func=lambda r: ROLE_TITLES.get(r, r))
    mine = t2[t2.approver == role].iloc[::-1]
    batches = mine.groupby("event_id", sort=False)
    st.caption(f"{len(mine)} requests for {ROLE_TITLES.get(role, role)} up to {ev['time'][11:16]}, in {batches.ngroups} "
               "batches: one per decision cycle, so this person is interrupted once per cycle, not once per request.")
    for _, batch in batches:
        st.header(f"Cycle {batch.time.iloc[0][11:16]} · {len(batch)} request{'s' if len(batch) > 1 else ''}")
        for _, s in batch.iterrows():
            human_only = s.tier == "T3"
            with st.container(border=True):
                st.markdown(f"**{s.task_id} · {s.task}** · {s.time[11:16]} · "
                            + ("🔴 human-only decision (the AI has no tool)" if human_only else "🟠 approval requested by "
                               + label(s.agent)))
                st.write(s.detail)
                st.caption(f"Deadline: {DEADLINES.get(s.task_id, '-')} · {s.decision}")


def insights():
    rv, ev = sidebar()
    if rv is None:
        return
    st.title("Insights")
    snap = rv.snapshot(ev["event_id"])
    how_to_read("**Priority vs risk**: each dot is a flight; the dotted lines split the four plans (protect, mitigate, "
                "monitor, consolidate or cancel). **Passenger recovery**: how many passengers on cancelled flights got a seat. "
                "**Who got a seat first**: vulnerable passengers are served first by design. **Hotel rooms**: crews first.")
    sc = pd.DataFrame(snap.get("scores", []))
    c1, c2 = st.columns(2)
    with c1:
        if not sc.empty:
            sc["plan"] = sc.quadrant.map(QUAD_NAME)
            fig = px.scatter(sc, x="FRS", y="FPS", color="plan", symbol="status", hover_name="flight_id",
                             hover_data=["dep_time", "dest", "booked"], size="booked", size_max=16,
                             color_discrete_map={QUAD_NAME[k]: v for k, v in QUAD_COLORS.items()}, height=420,
                             title="Flight priority vs risk",
                             labels={"FRS": "Risk score (0-100)", "FPS": "Priority score (0-100)", "plan": "Plan"})
            fig.add_hline(y=50, line_dash="dot", line_color=MUTED)
            fig.add_vline(x=50, line_dash="dot", line_color=MUTED)
            st.plotly_chart(fig, width="stretch")
            st.caption("Protect top-left, mitigate top-right, monitor bottom-left, consolidate or cancel bottom-right.")
    with c2:
        p = snap.get("passengers", {})
        if p.get("pax"):
            fun = go.Figure(go.Funnel(y=["On cancelled flights", "Rebooked (same day or later pool)", "Same-day flights"],
                                      x=[p["pax"], p["consolidated"] + p["later_flights"], p["consolidated"]],
                                      marker={"color": [WARN, HUMAN, AI]}))
            fun.update_layout(height=420, title="Passenger recovery", margin=dict(l=0, r=0, t=40, b=0))
            st.plotly_chart(fun, width="stretch")
        bc = pd.DataFrame([{"class": k, "protected": v["protected"], "without seat": v["pax"] - v["protected"]}
                           for k, v in snap.get("by_class", {}).items()])
        if not bc.empty:
            st.plotly_chart(px.bar(bc.melt(id_vars="class"), x="class", y="value", color="variable", height=260,
                                   color_discrete_map={"protected": AI, "without seat": WARN}, labels={"value": "", "class": ""},
                                   title="Who got a seat first (vulnerable passengers are served first)"),
                            width="stretch")
    c3, c4 = st.columns(2)
    with c3:
        rooms = snap.get("rooms") or {}
        if rooms:
            r = pd.DataFrame([{"who": "Crew", "housed": rooms["crew_rooms"] - rooms["crew_unhoused"], "short": rooms["crew_unhoused"]},
                              {"who": "Minors & wheelchair", "housed": rooms["vulnerable_rooms_needed"] - rooms["vulnerable_unhoused"],
                               "short": rooms["vulnerable_unhoused"]},
                              {"who": "Other passengers", "housed": rooms["pax_rooms_available"] - (rooms["vulnerable_rooms_needed"] - rooms["vulnerable_unhoused"]),
                               "short": rooms["pax_shortfall"] - rooms["vulnerable_unhoused"]}])
            st.plotly_chart(px.bar(r.melt(id_vars="who"), x="who", y="value", color="variable", height=330,
                                   color_discrete_map={"housed": AI, "short": WARN}, labels={"value": "rooms", "who": ""},
                                   title=f"Hotel rooms ({rooms['inventory']} available)"), width="stretch")
        else:
            st.info("Hotel plan appears after the closure decision.")
    with c4:
        cum = []
        for e in rv.events[: rv.event_index(ev["event_id"]) + 1]:
            s = rv.snapshot(e["event_id"])
            cum.append({"time": ("D1 " if e["time"][:10] == config.DAY1.isoformat() else "D2 ") + e["time"][11:16],
                        "Cancelled flights": len(s.get("cancelled", {})), "Human approvals": s.get("approvals_so_far", 0)})
        cum = pd.DataFrame(cum)
        fig = px.line(cum.melt(id_vars="time"), x="time", y="value", color="variable", markers=True, height=330,
                      title="Cancellations and approvals over the event", labels={"time": "", "value": "", "variable": ""})
        fig.update_xaxes(type="category")
        st.plotly_chart(fig, width="stretch")
    fw = snap.get("first_wave") or {}
    if fw:
        st.header("Thursday's first wave")
        a, b, c = st.columns(3)
        a.metric("Departures", fw["departures"])
        b.metric("Covered from MCI", fw["from_hub"])
        c.metric("Positioned at first light", len(fw["positioning"]), help=f"{fw['positioning_miles']:,} positioning miles")
        if fw["positioning"]:
            st.dataframe(pd.DataFrame(fw["positioning"]), hide_index=True, width="stretch")


def audit_page():
    rv, ev = sidebar()
    if rv is None:
        return
    st.title("Audit trail")
    a = rv.audit.copy()
    st.caption("Every request the agents made, what the Approval Gate did with it, and who decided.")
    c = st.columns(4)
    c[0].metric("Gate entries", len(a))
    c[1].metric("Executed automatically", int((a.status == "EXECUTED").sum()))
    c[2].metric("Human decisions", int(a.status.isin(["APPROVED", "REJECTED"]).sum()))
    c[3].metric("Refused (human only)", int((a.status == "REFUSED").sum()))
    st.dataframe(a.drop(columns=["run_id"]), hide_index=True, width="stretch", height=420)
    st.header("LLM usage")
    if rv.llm.empty:
        st.info("No live LLM calls in this run (recorded or degraded mode).")
    else:
        st.metric("LLM cost", f"${rv.llm.cost_usd.sum():.3f}")
        st.dataframe(rv.llm.drop(columns=["run_id"]), hide_index=True, width="stretch")
    src = rv.notes.source.value_counts().to_dict() if not rv.notes.empty else {}
    st.caption(f"Agent notes by source: {src}")


def run_page():
    st.title("Run the system")
    st.write("Replays the 20 keynote events through the agents, the solvers and the Approval Gate, then stores the run.")
    mode = st.radio("Agent language", ["fixture", "record"], horizontal=True,
                    format_func=lambda m: {"fixture": "Recorded / degraded (free)", "record": "Live Claude (costs money)"}[m])
    if mode == "record":
        st.warning("Live mode spends API credit up to the budget in stormdesk/.env.")
    if st.button("Run the storm", type="primary"):
        from stormdesk.agents.run import main as run_main
        with st.spinner("Running 20 events…"):
            rid = run_main(mode)
        st.cache_data.clear()
        st.cache_resource.clear()
        st.success(f"Stored run {rid}. Pick it in the sidebar.")
    st.dataframe(_runs(), hide_index=True, width="stretch")


def evaluation_page():
    st.title("Evaluation · STORMDESK vs. a reactive NOC")
    ev_csv, cal_csv = config.REPORTS_DIR / "evaluation.csv", config.REPORTS_DIR / "calibration.csv"
    if not ev_csv.exists():
        st.info("Run: python -m stormdesk.sim.storm_sim --seeds 50")
        return
    from stormdesk.sim.storm_sim import METRICS, summarize
    df = pd.read_csv(ev_csv)
    n = df.seed.nunique()
    st.caption(f"{n} simulated storm days, same storms for both policies. Storm parameters are assumptions centred on the "
               "keynote; passengers and crews are synthetic. Numbers compare policies, they do not forecast Southwest's results.")
    sm = summarize(df).set_index("key")
    show = ["late_cancels", "vulnerable_without_seat", "first_wave_uncovered", "pax_delay_hours", "cost_usd",
            "crews_without_room", "cancelled", "avoidable_cancels", "pax_without_seat_today"]
    cols = st.columns(3)
    for i, k in enumerate(show):
        r = sm.loc[k]
        d = r.stormdesk_mean - r.baseline_mean
        fmt = (lambda v: f"${v:,.0f}") if k == "cost_usd" else (lambda v: f"{v:,.1f}")
        cols[i % 3].metric(r.metric, fmt(r.stormdesk_mean), delta=f"{d:+,.1f} vs reactive" if k != "cost_usd" else f"{d:+,.0f} USD vs reactive",
                           delta_color="inverse")
    long = df.melt(id_vars=["policy", "seed"], value_vars=["late_cancels", "vulnerable_without_seat", "first_wave_uncovered",
                                                           "cancelled", "avoidable_cancels"])
    st.plotly_chart(px.box(long, x="variable", y="value", color="policy", height=380, points="all",
                           color_discrete_map={"baseline": HUMAN, "stormdesk": AI}, labels={"variable": "", "value": "per storm day"},
                           title="Per storm day"), width="stretch")
    if cal_csv.exists():
        cal = pd.read_csv(cal_csv)
        st.header("The COO's dial: risk aversion")
        st.caption("Higher = cancel more, earlier. Calibrated on other storm days than the ones above. "
                   f"The Southwest pack uses {config.PLAYBOOK.risk_aversion:g}.")
        fig = px.line(cal.melt(id_vars="risk_aversion", value_vars=["late_cancels", "avoidable_cancels", "cancelled"]),
                      x="risk_aversion", y="value", color="variable", markers=True, height=330)
        fig.add_vline(x=config.PLAYBOOK.risk_aversion, line_dash="dot")
        st.plotly_chart(fig, width="stretch")
        st.dataframe(cal.round(1), hide_index=True, width="stretch")


@st.cache_resource(show_spinner="Loading the storm state…")
def _assistant_world():
    from stormdesk.agents.passenger_assistant import World
    from stormdesk.scenario.case import Case
    return World.from_case(Case().run())


def assistant_page():
    from stormdesk.agents.passenger_assistant import PassengerAssistant
    st.title("Passenger Assistant")
    st.caption("Chat with a passenger whose flight was disrupted. The assistant can only offer what the policy tools return; "
               "minors and medical needs go to a person; nothing changes until the passenger chooses. Degraded (template) "
               "mode until live Claude is enabled.")
    w = _assistant_world()
    pax = w.passengers[w.passengers.flight_id.isin(w.cancelled)].drop_duplicates("pnr")
    sample = pax.pnr.head(40).tolist()
    pnr = st.selectbox("Booking (cancelled flights, synthetic passengers)", sample)
    pa = PassengerAssistant(w)
    key = f"chat_{pnr}"
    st.session_state.setdefault(key, [])
    for role, text in st.session_state[key]:
        st.chat_message(role).write(text)
    msg = st.chat_input("Write as the passenger… (try: What are my options? / Give me a $500 voucher)")
    if msg:
        turn = pa.respond(pnr, msg)
        st.session_state[key] += [("user", msg), ("assistant", turn.reply)]
        st.chat_message("user").write(msg)
        st.chat_message("assistant").write(turn.reply)
        with st.expander("What the guardrails saw"):
            st.write({"flags": turn.flags, "handed_to_human": turn.handoff, "blocked_claims": turn.blocked_claims,
                      "tools_used": [n for n, _ in turn.tools_used]})


def _moment_ctx():
    """(run view, event) for the moment kept in session state, without drawing the sidebar."""
    runs = _runs()
    if runs.empty:
        return None
    rv = _load(runs.run_id.iloc[0])
    i = min(st.session_state.get("_moment", len(rv.events) - 1), len(rv.events) - 1)
    return rv, rv.events[i]


def banner_now():
    """The approval strip on every page but the Inbox."""
    user = st.session_state.get("user")
    ctx = _moment_ctx()
    if user and ctx and st.session_state.get("_page_key") != "inbox":
        notify.banner(user, ctx[0], ctx[1], DEADLINES)


def guarded(key, fn):
    """Wrap a page so a URL typed by hand is refused when the role does not include it."""
    def page():
        user = auth_ui.require(key)
        st.session_state["_page_key"] = key
        if key == "guide":
            return onboarding.guide_page(user)
        if key == "users":
            return onboarding.users_page(user)
        banner_now()
        fn()
    page.__name__ = f"page_{key}"
    return page


def guide_page_fn():
    pass


def workflow_fn():
    rv, ev = sidebar()
    if rv is not None:
        workflow_page.render(rv, ev, label)


PAGE_FN = {"live": live_demo, "airport": airport_page, "mci": mci_live_page, "mine": stakeholders_page, "decision": decision_room,
           "inbox": approval_inbox, "theory": theory_page, "workflow": workflow_fn, "simulator": simulator_page, "insights": insights,
           "evaluation": evaluation_page, "control": control_room, "agents": agent_network, "assistant": assistant_page,
           "audit": audit_page, "run": run_page, "users": guide_page_fn, "guide": guide_page_fn}
URL = {"live": "live", "airport": "airport", "mci": "mci", "mine": "mine", "decision": "decision", "inbox": "inbox", "theory": "theory", "workflow": "workflow",
       "simulator": "simulator", "insights": "insights", "evaluation": "evaluation", "control": "control", "agents": "agents",
       "assistant": "assistant", "audit": "audit", "run": "run", "users": "users", "guide": "guide"}
ICON = {"live": "play_circle", "airport": "flight_takeoff", "mci": "radar", "mine": "person", "decision": "balance", "inbox": "inbox",
        "theory": "schema", "workflow": "account_tree", "simulator": "science", "insights": "insights", "evaluation": "fact_check", "control": "monitor_heart",
        "agents": "hub", "assistant": "chat", "audit": "receipt_long", "run": "terminal", "users": "manage_accounts", "guide": "help"}


auth_store.seed_demo()
auth_ui.pending_cookie()
user = auth_ui.current_user()
if user is None:
    pg = st.navigation([st.Page(auth_ui.login_page, title="Sign in", icon=":material/login:", url_path="login", default=True)],
                       position="hidden")
else:
    land = access.landing(user["role"])
    nav: dict[str, list] = {}
    ctx = _moment_ctx()
    new_n = notify.toast_if_new(user, *ctx) if ctx else 0
    for key in access.pages_for(user["role"]):
        sec, title, _ = access.PAGES[key]
        nav.setdefault(sec, []).append(st.Page(guarded(key, PAGE_FN[key]), title=(title if key != "mine" or not access.ROLES[user["role"]].all_perspectives else "All perspectives")
                                               + (f" ({new_n} new)" if key == "inbox" and new_n else ""), icon=f":material/{ICON[key]}:", url_path=URL[key],
                                               default=(key == land)))
    pg = st.navigation({s: nav[s] for s in access.SECTION_ORDER if s in nav})
    auth_ui.user_box(user)
    onboarding.maybe_show(user)
pg.run()
