"""Agents on the 3D map: every agent floats above the airport area it is responsible for, people stand near their agents,
and the messages of the selected cycle are drawn as arcs between them. Step through the conversation to see who asks
whom, who reports, where a proposal turns into an approval request and where a human decides.

The relation is hub and spoke (a design rule of the system): specialists never talk to each other, they talk to the
Orchestrator; the Approval Gate checks every action; people receive requests only through the gate.

SCHEMATIC: the agents have no physical place. Their position is a visual device (above the area they serve); heights and
offsets carry no operational meaning. Messages and who sent them are real data from the stored run.
"""

from __future__ import annotations

import math
import time
from html import escape

import pydeck as pdk
import streamlit as st

from stormdesk.auth import access
from stormdesk.ui import airport
from stormdesk.ui.data import ROLE_TITLES, label
from stormdesk.ui.theme import BAD, INFO, OK, WARN, bz, chip, html
from stormdesk.workflow import catalog as C

TYPE_COLOR = {"Delegation": [96, 165, 250], "Report": [52, 211, 153], "Proposal": [245, 158, 11], "ApprovalRequest": [251, 146, 60],
              "Decision": [255, 255, 255], "Event": [148, 163, 184], "Notice": [196, 181, 253], "HumanOnly": [248, 113, 113]}
TYPE_MEANING = {"Delegation": "Orchestrator asks an agent", "Report": "Agent answers the Orchestrator",
                "Proposal": "Agent proposes an action", "ApprovalRequest": "The gate asks a person to approve",
                "Decision": "A person decides", "Event": "A new event arrives", "Notice": "Information sent out",
                "HumanOnly": "Only a person may decide (the AI has no tool)"}
AGENT_KEYS = {a.key for a in C.AGENTS}
ROLE_KEYS = {r.key for r in C.ROLES}
SERVICES = {"event_monitor": "Event Monitor (code)", "gate": "Approval Gate (code)", "audiences": "Staff, vendors, airport"}
EXTRA = {"passenger_assistant"}


def _deg(lon, lat, dx, dy):
    return lon + dx / (111320 * math.cos(math.radians(lat))), lat + dy / 110540


def _centroid(path):
    return sum(p[0] for p in path) / len(path), sum(p[1] for p in path) / len(path)


@st.cache_data(show_spinner=False)
def anchors() -> dict[str, list[float]]:
    """key -> [lon, lat, height_m] for every agent, person and service (see the SCHEMATIC note above)."""
    g = airport.geo()
    cx, cy = g["center"]

    def gates(prefix):
        pts = [(x["lon"], x["lat"]) for x in g["gates"] if x["ref"].startswith(prefix)]
        return sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)

    a_mid, b_mid = gates("A"), gates("B")
    rw = {r["ref"]: _centroid(r["path"]) for r in g["runways"]}
    apron = max((a for a in g["aprons"] if a["name"] == "Passenger apron"), key=lambda a: len(a["polygon"]))
    ap_c = _centroid(apron["polygon"])
    P = lambda base, dx=0, dy=0, z=0: [*_deg(base[0], base[1], dx, dy), z]
    A = {
        "orchestrator": P((cx, cy), 0, 0, 520), "gate": P((cx, cy), 280, 0, 470), "event_monitor": P((cx, cy), 0, 950, 380),
        "audiences": P((cx, cy), 380, -620, 130),
        "aircraft_route": P(rw.get("01R/19L", (cx, cy)), 0, 0, 280), "compliance": P(ap_c, 0, 0, 260),
        "customer_service": P(b_mid, 0, 0, 210), "passenger_assistant": P(b_mid, 70, -70, 150),
        "crew_legality": P(a_mid, 0, 0, 210), "scheduling": P(a_mid, 70, 70, 150),
        "maintenance": P(ap_c, 0, -650, 190), "logistics": P((cx, cy), 720, -300, 190),
        "communications": P((cx, cy), -260, 210, 390), "finance": P((cx, cy), -330, -120, 340), "legal": P((cx, cy), -120, -330, 340),
    }
    # people: next to the first agent of their perspective, lower down; the COO stands under the Orchestrator
    from stormdesk.ui.stakeholders import PERSPECTIVES
    seen: dict[str, int] = {}
    for p in PERSPECTIVES.values():
        base = A.get(p["agents"][0], A["orchestrator"])
        for r in p["roles"]:
            if r not in A:
                i = seen.get(p["agents"][0], 0)
                seen[p["agents"][0]] = i + 1
                ang = math.radians(60 + 70 * i)
                A[r] = [*_deg(base[0], base[1], 90 * math.cos(ang), 90 * math.sin(ang)), 85]
    A["coo"] = P((cx, cy), 0, -190, 130)
    # any other person in the catalog stands next to the agent of their department
    dept_agent = {a.department: a.key for a in C.AGENTS}
    for r in C.ROLES:
        if r.key not in A:
            base = A.get(dept_agent.get(r.department, "orchestrator"), A["orchestrator"])
            i = seen.get(dept_agent.get(r.department, "orchestrator"), 0)
            seen[dept_agent.get(r.department, "orchestrator")] = i + 1
            ang = math.radians(60 + 70 * i)
            A[r.key] = [*_deg(base[0], base[1], 90 * math.cos(ang), 90 * math.sin(ang)), 85]
    return A


def pos(key: str) -> list[float]:
    return anchors().get(key) or anchors()["orchestrator"]


def kind(key: str) -> str:
    return "agent" if key in AGENT_KEYS or key in EXTRA else "service" if key in SERVICES else "human"


def name(key: str) -> str:
    return SERVICES.get(key) or label(key)


def short(key: str) -> str:
    n = name(key)
    return n if len(n) <= 22 else n[:21] + "…"


def visible_messages(msgs, role: str):
    """Messages a role may follow: all for wide roles, else the ones touching its agents, its people or the Orchestrator."""
    if access.wide(role):
        return msgs
    r = access.ROLES[role]
    mine = (set(r.agents) - {"orchestrator"}) | set(r.approvals)      # the hub touches every message: it does not count
    return msgs[msgs.sender.isin(mine) | msgs.receiver.isin(mine)]


def layers(msgs, upto: int, node_keys: set[str], all_labels: bool = False) -> list:
    shown = msgs.iloc[:upto]
    cur = msgs.iloc[upto - 1] if upto else None
    active = {cur.sender, cur.receiver} if cur is not None else set()
    keys = sorted(node_keys | set(shown.sender) | set(shown.receiver))
    nodes = []
    for k in keys:
        x, y, z = pos(k)
        kd = kind(k)
        col = {"agent": [52, 211, 153], "human": [245, 158, 11], "service": [96, 165, 250]}[kd]
        nodes.append({"position": [x, y, z], "ground": [x, y, 0], "name": name(k), "short": short(k),
                      "label": all_labels or k in active or k == "orchestrator",
                      "detail": {"agent": "AI agent", "human": "Person (decides or approves)", "service": "Code service"}[kd]
                      + (". Sending or receiving now." if k in active else ""),
                      "color": (col + [255]) if k in active else (col + [185]), "radius": (62 if k in active else 40) * (0.8 if kd == "human" else 1)})
    arcs = []
    for i, m in enumerate(shown.itertuples()):
        is_cur = i == upto - 1
        c = TYPE_COLOR.get(m.type, [148, 163, 184])
        arcs.append({"src": pos(m.sender), "dst": pos(m.receiver), "color": c + [255 if is_cur else 70], "w": 7 if is_cur else 1.6,
                     "name": f"{name(m.sender)} to {name(m.receiver)}", "detail": f"{m.type}: {m.summary[:140]}"})
    return [
        pdk.Layer("LineLayer", nodes, id="agent_stems", get_source_position="ground", get_target_position="position",
                  get_color=[169, 182, 201, 60], get_width=1),
        pdk.Layer("ArcLayer", arcs, id="agent_msgs", get_source_position="src", get_target_position="dst", get_source_color="color",
                  get_target_color="color", get_width="w", get_height=0.25, pickable=True, transitions={"getWidth": 400}),
        pdk.Layer("ScatterplotLayer", nodes, id="agent_nodes", get_position="position", get_fill_color="color", get_radius="radius",
                  radius_min_pixels=5, radius_max_pixels=18, stroked=True, get_line_color=[7, 11, 20, 255], line_width_min_pixels=1.5,
                  pickable=True, auto_highlight=True),
        pdk.Layer("TextLayer", [n for n in nodes if n["label"]], id="agent_labels", get_position="position",
                  get_text="short", get_size=13, get_color=[234, 240, 248, 235], get_pixel_offset=[0, -20], outline_width=2,
                  outline_color=[7, 11, 20, 255]),
    ]


def controls(n: int, event_id: str, cols) -> tuple[bool, int, bool]:
    """(show, upto, playing) drawn in three given columns. `upto` = how many messages of the cycle are drawn."""
    c_show, c_play, c_slider = cols
    show = c_show.toggle("Agents", value=True, key="agents_on", help="Draw the agents above the airport and the messages they send")
    if st.session_state.get("_msg_event") != event_id:
        st.session_state["_msg_event"] = event_id
        st.session_state["msg_idx"] = n
        st.session_state["msg_play"] = False
    if st.session_state.pop("msg_play_stop", False):      # widget values can only be set before the widget is drawn
        st.session_state["msg_play"] = False
    if not show or n == 0:
        return show, n, False
    playing = c_play.toggle("Play messages", key="msg_play", help="Reveals one message at a time, with its arc on the map")
    if playing and st.session_state.get("msg_idx", n) >= n:
        st.session_state["msg_idx"] = 0
    upto = c_slider.slider("Message", 0, n, key="msg_idx", label_visibility="collapsed", help="0 = none, the last number = the whole cycle")
    return show, upto, playing


def advance(n: int, playing: bool) -> None:
    if playing:
        time.sleep(1.3)
        if st.session_state["msg_idx"] < n:
            st.session_state["msg_idx"] += 1
        else:
            st.session_state["msg_play_stop"] = True
        st.rerun()


def _detail(m, msgs, rv, open_now: bool) -> None:
    """What lies behind one message: its full text, the exchange it belongs to and the action (task, numbers, decision)."""
    steps = rv.steps[rv.steps.n == m.step_n]
    note = rv.notes[(rv.notes.event_id == m.event_id) & (rv.notes.agent == m.sender)]
    with st.expander(f"Open message {m.n}: full text, reply and numbers", expanded=open_now):
        st.markdown(f"**{name(m.sender)} to {name(m.receiver)}** ({m.type}). {m.summary}")
        same = msgs[(msgs.step_n == m.step_n) & (msgs.n != m.n)]
        for r in same.itertuples():
            st.markdown(f"- {'Reply' if r.n > m.n else 'Request'} · **{name(r.sender)} to {name(r.receiver)}** ({r.type}): {r.summary}")
        if len(steps):
            s = steps.iloc[0]
            st.markdown(f"**Action** `{s.task_id}` {s.task} · {s.tier} · {s.status}"
                        + (f" · approver: {label(s.approver)}" if isinstance(s.approver, str) and s.approver else ""))
            if isinstance(s.detail, str) and s.detail and s.detail != m.summary:
                st.markdown(s.detail)
            if isinstance(s.decision, str) and s.decision:
                st.markdown(f"**Decision:** {s.decision}")
            if isinstance(s.numbers, dict) and s.numbers:
                st.json(s.numbers, expanded=False)
            if isinstance(s.explanation, str) and s.explanation:
                st.caption(s.explanation)
        if len(note):
            n0 = note.iloc[0]
            st.caption(f"{name(m.sender)}'s note this cycle ({n0.source}): {n0.headline}")


def panel(msgs, upto: int, role: str, rv=None) -> None:
    """The conversation as text, current message highlighted, plus a legend of message types."""
    n = len(msgs)
    html(f"<div class='sec'>The conversation of this cycle · {upto} of {n} messages, newest first</div>")
    if n == 0:
        html(bz("<div class='card-d'>No messages in this cycle for your role.</div>", "rise"))
        return
    start = max(0, upto - 3)
    for i in reversed(range(start, max(upto, 1) if upto else 0)):      # newest on top, like a stack
        m = msgs.iloc[i]
        cur = i == upto - 1
        c = TYPE_COLOR.get(m.type, [148, 163, 184])
        html(bz(f"<div class='card-n'>{chip(m.type, '#%02x%02x%02x' % tuple(c))} {escape(name(m.sender))} to {escape(name(m.receiver))}</div>"
                f"<div class='card-d'>{escape(m.summary[:220])}</div>"
                + (f"<div class='card-d' style='color:#A9B6C9'>{escape(TYPE_MEANING.get(m.type, ''))}</div>" if cur else ""),
                "rise" if cur else "", f"margin:6px 0;{'' if cur else 'box-shadow:none;background:transparent'}"))
        if rv is not None:
            _detail(m, msgs, rv, cur)
    if upto == 0:
        html(bz("<div class='card-d'>Press Play or move the slider to follow the messages one by one.</div>", "rise"))
    with st.expander("What the arcs mean"):
        html("".join(f"<div class='card-d'>{chip(t, '#%02x%02x%02x' % tuple(c))} {escape(TYPE_MEANING[t])}</div>"
                     for t, c in TYPE_COLOR.items())
             + "<div class='card-d' style='margin-top:8px'>Green spheres are AI agents, amber are people, blue are code services. "
               "Each agent floats above the area it is responsible for. <b>The hub is the Orchestrator</b>: specialists never "
               "talk to each other, only to it; the Approval Gate sits between agents and people. Positions are schematic.</div>")
