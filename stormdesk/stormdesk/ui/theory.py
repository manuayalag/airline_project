"""How it thinks: the model behind STORMDESK, drawn from the code that runs it, with this run's numbers on top.

Everything on this page is read from the catalog (stages, tiers, levels, tasks), the scoring weights, the pack and the
safety audit. If one of those files changes, this page changes with it.
"""

from __future__ import annotations

import re
from html import escape

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from stormdesk import config
from stormdesk.scoring import weights as W
from stormdesk.ui.data import LEVELS, label
from stormdesk.ui.theme import BAD, INFO, LEVEL_COLORS, OK, WARN, bz, chip, html, tile, tiles
from stormdesk.workflow import catalog as C

TIER_DEF = {"T0": ("Automatic", "Reads and computes. Nothing changes in the world.", OK),
            "T1": ("Reversible", "Executes, logs, and expires on its own if nobody confirms.", INFO),
            "T2": ("A named person approves", "The agent prepares it; it waits for the catalog's approver.", WARN),
            "T3": ("Human only", "The AI has no tool for it: release, airworthiness, fatigue, diversion.", BAD)}
QUAD = {"PROTECT": ("Protect", "operate, give it a slot", OK), "MITIGATE": ("Mitigate", "swap crew or aircraft, hold, pre-position", WARN),
        "MONITOR": ("Monitor", "low priority, low risk: keep watching", INFO),
        "CONSOLIDATE_OR_CANCEL": ("Consolidate or cancel", "low priority, high risk: first to go", BAD)}
NICE = {"load": "Passenger load", "vulnerable": "Vulnerable passengers", "connections": "Connections", "recovery_difficulty": "Hard to recover",
        "aircraft_network_value": "Aircraft needed elsewhere", "tomorrow_readiness": "Needed for tomorrow", "crew_legality": "Crew legal time",
        "maintenance": "Maintenance", "storm_exposure": "Storm exposure", "handling_complexity": "Handling complexity", "hotel_exposure": "Hotel exposure"}


def _stages() -> None:
    cells = "".join(bz(f"<div class='kicker'>{s.number}</div><div class='card-n'>{escape(s.name)}</div>"
                       f"<div class='card-d'>{escape(s.does)}</div><div class='card-d' style='color:#A9B6C9'>{escape(s.owner)}</div>",
                       "rise-s", f"--i:{k}") for k, s in enumerate(C.STAGES))
    html(f"<div style='display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:10px'>{cells}</div>")


def _tiers(rv, ev) -> None:
    steps = rv.until(ev["event_id"], rv.steps)
    counts = steps.tier.value_counts()
    cat = pd.Series([t.tier for t in C.TASKS]).value_counts()
    total = max(1, int(counts.sum()))
    rows = []
    for k, t in enumerate(C.TIERS):
        name, text, color = TIER_DEF[t]
        n = int(counts.get(t, 0))
        rows.append(bz(f"<div class='card-n'>{chip(t, color)} {escape(name)}</div><div class='card-d'>{escape(text)}</div>"
                       f"<div style='display:flex;align-items:center;gap:10px;margin-top:8px'>"
                       f"<div style='flex:1'><div class='bar' style='--c:{color};width:{n / total * 100:.1f}%'></div></div>"
                       f"<span class='mono' style='color:#EAF0F8'>{n}</span></div>"
                       f"<div class='card-d' style='color:#A9B6C9'>{int(cat.get(t, 0))} of the {len(C.TASKS)} catalog tasks are {t}.</div>",
                       "rise-s", f"--i:{k}"))
    html("<div class='grid2'>" + "".join(rows) + "</div>")
    html(f"<div class='foot'>Bars: actions taken in this run up to {escape(ev['time'][11:16])} ({total} in total).</div>")


def _levels(rv, ev) -> None:
    evs = rv.events[: rv.event_index(ev["event_id"]) + 1]
    df = pd.DataFrame([{"when": ("D1 " if e["time"][:10] == config.DAY1.isoformat() else "D2 ") + e["time"][11:16],
                        "level": LEVELS[e["level"]].number, "name": LEVELS[e["level"]].name, "event": e["event"]} for e in evs])
    fig = go.Figure(go.Scatter(x=list(range(len(df))), y=df.level, mode="lines+markers", line=dict(shape="hv", width=2, color=WARN),
                               marker=dict(size=9, color=[LEVEL_COLORS[e["level"]] for e in evs], line=dict(width=2, color="#070B14")),
                               customdata=df[["when", "name", "event"]], hovertemplate="%{customdata[0]}<br>%{customdata[1]}<br>%{customdata[2]}<extra></extra>"))
    fig.update_layout(height=280, title="Escalation level over the storm", showlegend=False,
                      yaxis=dict(tickvals=[l.number for l in LEVELS.values()], ticktext=[f"{l.number} {l.name}" for l in LEVELS.values()],
                                 range=[-0.4, max(l.number for l in LEVELS.values()) + 0.4]),
                      xaxis=dict(tickvals=list(range(len(df))), ticktext=df.when, tickangle=-45))
    st.plotly_chart(fig, width="stretch")
    cards = "".join(bz(f"<div class='card-n'>{chip(f'{l.number} · {l.name}', LEVEL_COLORS[l.key])}</div><div class='card-d'>{escape(l.trigger)}</div>"
                       f"<div class='card-d' style='color:#A9B6C9'>Decision cycle every {l.heartbeat_min} min. On the bridge: "
                       f"{escape(', '.join(label(b) for b in l.bridge))}.</div>", "rise-s", f"--i:{k}")
                    for k, l in enumerate(LEVELS.values()))
    html(f"<div style='display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:10px'>{cards}</div>")


def _scores(rv, ev) -> None:
    sc = pd.DataFrame(rv.snapshot(ev["event_id"]).get("scores", []))
    th = W.QUADRANT_THRESHOLD
    lam = config.PLAYBOOK.risk_aversion
    a, b = st.columns([1.3, 1])
    with a:
        if not sc.empty:
            sc["Plan"] = sc.quadrant.map(lambda q: QUAD[q][0])
            fig = px.scatter(sc, x="FRS", y="FPS", color="Plan", symbol="status", hover_data=["flight_id", "dest", "dep_time", "booked"],
                             color_discrete_map={v[0]: v[2] for v in QUAD.values()}, height=420, range_x=[0, 100], range_y=[0, 100],
                             labels={"FRS": "Risk score (0-100)", "FPS": "Priority score (0-100)", "status": "Status"},
                             title="Every flight, placed by priority and risk")
            fig.add_hline(y=th, line_dash="dot", line_color="rgba(255,255,255,.35)")
            fig.add_vline(x=th, line_dash="dot", line_color="rgba(255,255,255,.35)")
            fig.update_traces(marker=dict(size=11, line=dict(width=1.5, color="#070B14")))
            st.plotly_chart(fig, width="stretch")
    with b:
        html(bz(f"<div class='card-n'>What the optimiser maximises</div>"
                f"<div class='card-d mono' style='font-size:1rem;margin:10px 0;color:#EAF0F8'>Σ operate × passengers × (priority − {lam} × risk) / 100</div>"
                f"<div class='card-d'>Subject to crew legal limits, reserves, aircraft and maintenance. The {lam} is the COO's risk dial "
                "(calibrated on held-out simulated storms): higher means cancel risky flights sooner.</div>", "rise"))
        quads = "".join(f"<div class='card-d'>{chip(v[0], v[2])} {escape(v[1])}</div>" for v in QUAD.values())
        html(bz(f"<div class='card-n'>Four plans, split at {th}</div>{quads}", "rise", "--i:1;margin-top:10px"))
    w = pd.DataFrame([{"score": "Priority (FPS)", "factor": NICE[k], "weight": v} for k, v in W.FPS_WEIGHTS.items()]
                     + [{"score": "Risk (FRS)", "factor": NICE[k], "weight": v} for k, v in W.FRS_WEIGHTS.items()])
    fig = px.bar(w, x="weight", y="factor", color="score", facet_col="score", orientation="h", height=300,
                 color_discrete_map={"Priority (FPS)": INFO, "Risk (FRS)": WARN}, labels={"weight": "Weight", "factor": ""},
                 title="What goes into each score (weights from scoring/weights.py)")
    fig.for_each_annotation(lambda x: x.update(text=x.text.split("=")[-1]))
    fig.update_yaxes(matches=None, showticklabels=True)
    fig.update_layout(showlegend=False)
    st.plotly_chart(fig, width="stretch")


def _split() -> None:
    code = ["Crew legal limits (FAR Part 117 rules kernel)", "Scores, quadrants and the optimiser", "Which options are BLOCKED",
            "Seat and hotel allocation", "Who may approve what (Approval Gate)", "The spending guard"]
    llm = ["Reads the situation and explains it", "Writes the agent notes and the COO brief", "Drafts messages for people to approve",
           "Talks with passengers inside the tools' limits", "Never softens a FAIL: every number is checked against the facts"]
    a, b = st.columns(2)
    with a:
        html(bz("<div class='card-n'>Code decides what is legal and feasible</div>" + "".join(f"<div class='card-d'>{escape(x)}</div>" for x in code), "rise"))
    with b:
        html(bz("<div class='card-n'>The language model interprets, negotiates and explains</div>"
                + "".join(f"<div class='card-d'>{escape(x)}</div>" for x in llm), "rise", "--i:1"))
    path = config.REPO_ROOT.parent / "SAFETY_AUDIT.md"
    if path.exists():
        rows = [r for r in path.read_text(encoding="utf-8").splitlines() if re.match(r"^\| .+ \| (PASS|FAIL) \|", r)]
        items = []
        for k, r in enumerate(rows):
            cols = [c.strip() for c in r.strip("|").split("|")]
            ok = cols[3] == "PASS"
            items.append(bz(f"<div class='card-n'>{chip(cols[3], OK if ok else BAD)} {escape(cols[0])}</div><div class='card-d'>{escape(cols[1])}</div>"
                            f"<div class='card-d' style='color:#A9B6C9'>{escape(cols[4])}</div>", "rise-s", f"--i:{k}"))
        html(f"<div class='sec' style='margin-top:14px'>Safety audit: {sum('| PASS |' in r for r in rows)} of {len(rows)} checks pass</div>")
        html(f"<div style='display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:10px'>{''.join(items)}</div>")


def _roster() -> None:
    df = pd.DataFrame([{"agent": label(t.agent), "tier": t.tier} for t in C.TASKS])
    order = df.agent.value_counts().index.tolist()
    fig = px.histogram(df, y="agent", color="tier", orientation="h", height=380, category_orders={"agent": order[::-1], "tier": list(C.TIERS)},
                       color_discrete_map={t: TIER_DEF[t][2] for t in C.TIERS}, labels={"agent": "", "count": "Tasks", "tier": "Tier"},
                       title=f"Who can do what: {len(C.TASKS)} tasks in the catalog, by agent and tier")
    fig.update_layout(bargap=0.25, xaxis_title="Tasks")
    st.plotly_chart(fig, width="stretch")


def render(rv, ev) -> None:
    st.title("How STORMDESK thinks")
    html(bz(f"<div class='big' style='font-size:1.45rem'>One loop, run every cycle: detect, assess, plan, check, decide, act, tell, watch.</div>"
            f"<div class='lead'>Agents propose, code checks what is legal, and named people approve what matters. Numbers below are from "
            f"this run up to {escape(ev['time'][11:16])}; the model comes straight from the catalog and the scoring code.</div>", "lv-banner rise"))
    steps = rv.until(ev["event_id"], rv.steps)
    html(tiles([tile(len(C.STAGES), "Stages in the loop", 0), tile(len([a for a in C.AGENTS]), "Agents", 1), tile(len(C.TASKS), "Tasks in the catalog", 2),
                tile(int(len(steps)), "Actions so far in this run", 3), tile(int(steps.tier.isin(["T2", "T3"]).sum()), "Sent to a person", 4)]))
    tabs = st.tabs(["The loop", "Who may act", "Escalation", "Scoring", "Code vs AI", "Roster"])
    with tabs[0]:
        _stages()
    with tabs[1]:
        _tiers(rv, ev)
    with tabs[2]:
        _levels(rv, ev)
    with tabs[3]:
        _scores(rv, ev)
    with tabs[4]:
        _split()
    with tabs[5]:
        _roster()
