"""Workflow page: the nine stages every event goes through, read from the catalog, with the stages that ran in this cycle lit."""

from __future__ import annotations

from html import escape

import streamlit as st

from stormdesk.ui.theme import html
from stormdesk.workflow import catalog as C

STAGE_OF = {t: s.number for s in C.STAGES for t in s.tasks}


def render(rv, ev, label) -> None:
    st.title("Workflow: what happens every time something changes")
    st.caption("The nine stages come from the catalog (the same one that writes ORG_WORKFLOW_MAP.md). Lit stages ran in the "
               "cycle selected in the sidebar; dim stages did not need to run. If the check blocks a plan it goes back to "
               "stage 4, at most 2 rounds.")
    steps = rv.steps[rv.steps.event_id == ev["event_id"]]
    ran = steps.task_id.map(STAGE_OF).dropna().astype(int).tolist()
    lit = set(ran) | {1}
    st.markdown(f"**Cycle:** {ev['time'][11:16]} · {ev.get('event', '')}  ·  **{len(steps)} actions** in {len(lit)} of 9 stages")
    cards = []
    for s in C.STAGES:
        mine = steps[steps.task_id.isin(s.tasks)]
        on = s.number in lit
        tiers = " · ".join(f"{t} {int((mine.tier == t).sum())}" for t in ("T0", "T1", "T2", "T3") if (mine.tier == t).any())
        agents = ", ".join(sorted({label(a) for a in mine.agent.dropna()})) or ("Event Monitor" if s.number == 1 else "none this cycle")
        cards.append(
            f"<div style='flex:1 1 30%;min-width:260px;border-radius:14px;padding:14px 16px;"
            f"border:1px solid {'#34D399' if on else '#2A3647'};background:{'rgba(52,211,153,.10)' if on else 'rgba(255,255,255,.02)'}'>"
            f"<div style='font-weight:700;font-size:1.05rem'>{s.number} · {escape(s.name)}"
            f"<span style='float:right;font-size:.8rem;color:{'#34D399' if on else '#C3CEDD'}'>{'RAN' if on else 'idle'}</span></div>"
            f"<div style='color:#C3CEDD;font-size:.85rem;margin:2px 0 8px'>{escape(s.owner)}</div>"
            f"<div style='font-size:.9rem'>{escape(s.does)}</div>"
            f"<div style='font-size:.85rem;margin-top:8px'><b>This cycle:</b> {len(mine)} actions"
            f"{' (' + tiers + ')' if tiers else ''}<br><b>Agents:</b> {escape(agents)}</div>"
            f"<div style='font-size:.8rem;color:#C3CEDD;margin-top:6px'>Done when: {escape(s.exit)}</div></div>")
    html("<div style='display:flex;flex-wrap:wrap;gap:12px'>" + "".join(cards) + "</div>")
    st.caption("T0 = automatic, T1 = reversible, T2 = a named person approves, T3 = only a person decides. "
               "Human decisions in stored runs are simulated.")
