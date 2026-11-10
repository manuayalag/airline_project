"""Agent network graph (PyVis / vis-network): hub and spoke around the Orchestrator, humans on the outer ring.
Edges are the messages exchanged up to the selected moment; the current event's traffic is highlighted."""

from __future__ import annotations

import math

import pandas as pd
from pyvis.network import Network

from stormdesk.ui.data import DEPT_OF, ROLE_TITLES, label

AI, SUB, NEW, HUMAN, CODE, ACCENT = "#1D7650", "#7FBF9F", "#4C9A7A", "#C2611F", "#3C4E74", "#E8590C"
RING_AGENTS = ["maintenance", "aircraft_route", "scheduling", "crew_legality", "customer_service", "passenger_assistant",
               "communications", "compliance", "finance", "logistics", "legal"]
PROPOSED = {"finance", "logistics", "legal"}
SUBS = {"crew_legality", "passenger_assistant"}


def build(messages: pd.DataFrame, current_event: str, steps_until: pd.DataFrame, height: int = 640) -> str:
    net = Network(height=f"{height}px", width="100%", directed=True, bgcolor="#0B1220", font_color="#EAF0F8",
                  cdn_resources="remote")
    net.toggle_physics(False)
    activity = steps_until.agent.value_counts().to_dict()
    active_now = set(steps_until[steps_until.event_id == current_event].agent)

    def add(node, x, y, color, shape="dot", size=18, title=""):
        border = ACCENT if node in active_now or node in current_humans else color
        net.add_node(node, label=label(node), x=x, y=y, color={"background": color, "border": border},
                     shape=shape, size=size, title=title or label(node), borderWidth=4 if border == ACCENT else 1,
                     font={"size": 14, "face": "Arial"})

    cur = messages[messages.event_id == current_event]
    current_humans = set(cur.receiver[cur.type == "ApprovalRequest"]) | set(cur.receiver[cur.type == "HumanOnly"])
    add("orchestrator", 0, 0, AI, "dot", 34, "Orchestrator: the only hub")
    add("event_monitor", -820, 0, CODE, "box", 16, "Event Monitor (code): FAA, weather, lightning, airport")
    add("gate", 0, 520, CODE, "box", 16, "Approval Gate + Audit (code)")
    add("audiences", 820, 0, CODE, "box", 14, "Staff, vendors, airport, CBP, TSA")
    add("coo", 0, -520, HUMAN, "diamond", 24, "COO: chooses the option")
    r = 270
    for i, a in enumerate(RING_AGENTS):
        ang = -math.pi / 2 + 2 * math.pi * (i + 0.5) / len(RING_AGENTS)
        color = SUB if a in SUBS else NEW if a in PROPOSED else AI
        size = 14 + min(18, activity.get(a, 0))
        add(a, r * math.cos(ang) * 1.7, r * math.sin(ang), color, "dot", size,
            f"{label(a)} · {DEPT_OF.get(a, '')} · {activity.get(a, 0)} steps so far")
    humans = sorted((set(messages.receiver) | set(messages.sender)) & set(ROLE_TITLES) - {"coo"})
    for i, h in enumerate(humans):
        ang = -math.pi / 2 + 2 * math.pi * (i + 0.5) / max(1, len(humans))
        add(h, 470 * math.cos(ang) * 1.55, 470 * math.sin(ang), HUMAN, "diamond", 12, ROLE_TITLES.get(h, h))

    agg = messages.groupby(["sender", "receiver"]).size().reset_index(name="n")
    now_pairs = set(zip(cur.sender, cur.receiver))
    nodes = set(net.get_nodes())
    for _, e in agg.iterrows():
        if e.sender not in nodes or e.receiver not in nodes:
            continue
        hot = (e.sender, e.receiver) in now_pairs
        net.add_edge(e.sender, e.receiver, value=int(e.n), title=f"{e.n} messages",
                     color={"color": ACCENT if hot else "#B8C2CC", "opacity": 1.0 if hot else 0.55},
                     width=4 if hot else 1 + math.log1p(e.n), arrows="to", smooth={"type": "curvedCW", "roundness": 0.08})
    net.set_options('{"physics": {"enabled": false}, "interaction": {"hover": true, "zoomView": true, '
                    '"dragNodes": true}, "edges": {"arrowStrikethrough": false}, "nodes": {"font": {"size": 15}}}')
    return net.generate_html(notebook=False)
