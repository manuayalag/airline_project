"""Agents as characters inside the airport, what each one thinks, and the shared state they all read.

Characters stand on the ground at the area they serve (the positions are schematic, like the spheres in agent_map). What a
character "thinks" is the note it wrote in this cycle (Claude when recorded, otherwise the code's template: the source is
shown), or its tasks and the requests waiting for it. The shared state is the versioned snapshot of the run; the diff against
the previous version is measured, not drawn by hand.
"""

from __future__ import annotations

import textwrap
from html import escape

import pydeck as pdk
import streamlit as st

from stormdesk.ui import agent_map
from stormdesk.ui.theme import bz, chip, html

EMOJI = {"agent": "\U0001F916", "human": "\U0001F9D1‍\U0001F4BC", "service": "⚙️"}
COLOR = {"agent": [52, 211, 153], "human": [245, 158, 11], "service": [96, 165, 250]}
SPHERE_LAYERS = {"agent_nodes", "agent_stems", "agent_labels"}

STATE_LABELS = [   # (key, plain label, how to show it)
    ("state_version", "State version", "int"), ("level", "Escalation level", "text"), ("ramp_open", "Ramp open", "bool"),
    ("departures_remaining", "Departures left", "int"), ("pax_remaining", "Passengers left to fly", "int"),
    ("cancelled", "Flights cancelled", "len"), ("fa_reserves", "Flight attendant reserves used", "len"),
    ("pilot_reserves", "Pilot reserves used", "len"), ("mx_watch", "Aircraft on maintenance watch", "len"),
    ("approvals_so_far", "Human approvals so far", "int"), ("cost_ledger_usd", "Money committed (USD)", "usd"),
]


def _fmt(v, how):
    if how == "len":
        return len(v or {})
    if how == "bool":
        return "yes" if v else "no"
    if how == "usd":
        return f"{float(v or 0):,.0f}"
    return v


def _wrap(text: str, width: int = 34, lines: int = 3) -> str:
    out = textwrap.wrap(str(text), width)
    return "\n".join(out[:lines]) + ("…" if len(out) > lines else "")


def thought(key: str, rv, ev, steps) -> dict:
    """What this character is thinking now: headline, detail, risks, asks, source."""
    n = rv.notes[(rv.notes.event_id == ev["event_id"]) & (rv.notes.agent == key)]
    if len(n):
        r = n.iloc[0]
        head = str(r.headline) if str(r.headline).strip() not in ("", "A.") else str(r.explanation)
        return {"head": head, "detail": str(r.explanation), "risks": list(r.risks or []), "asks": list(r.asks or []),
                "source": str(r.source), "confidence": r.confidence, "faithful": r.faithful, "kind": "note"}
    mine = steps[steps.agent == key] if "agent" in steps else steps.iloc[0:0]
    if len(mine):
        r = mine.iloc[-1]
        return {"head": f"{r.task}", "detail": str(r.detail), "risks": [], "asks": [], "source": "code", "kind": "task"}
    waits = steps[(steps.approver == key) & steps.tier.isin(["T2", "T3"])] if "approver" in steps else steps.iloc[0:0]
    if len(waits):
        r = waits.iloc[0]
        return {"head": f"Waiting to decide: {r.task}", "detail": str(r.detail), "risks": [], "asks": [], "source": "request", "kind": "wait"}
    return {"head": "Standing by: nothing to do in this cycle.", "detail": "", "risks": [], "asks": [], "source": "-", "kind": "idle"}


def layers(msgs, upto: int, node_keys: set[str], rv, ev, selected: str | None) -> list:
    shown = msgs.iloc[:upto]
    cur = msgs.iloc[upto - 1] if upto else None
    active = {cur.sender, cur.receiver} if cur is not None else set()
    steps = rv.steps[rv.steps.event_id == ev["event_id"]]
    keys = sorted(node_keys | set(shown.sender) | set(shown.receiver))
    people = []
    for k in keys:
        x, y, _ = agent_map.pos(k)
        kd = agent_map.kind(k)
        on = k in active or k == selected
        people.append({"ground": [x, y, 0], "body": [x, y, 0], "head": [x, y, 62], "top": [x, y, 92], "bubble": [x, y, 130],
                       "emoji": EMOJI[kd], "name": agent_map.name(k), "short": agent_map.short(k), "on": on,
                       "color": COLOR[kd] + [255 if on else 200], "ring": COLOR[kd] + [255 if on else 0],
                       "detail": {"agent": "AI agent", "human": "Person (decides or approves)", "service": "Code service"}[kd]
                       + (". Speaking now." if k in active else ""), "key": k})
    speaking = [p for p in people if p["on"]][:4]
    bubbles = [{**p, "text": _wrap(thought(p["key"], rv, ev, steps)["head"])} for p in speaking]
    return [
        pdk.Layer("ScatterplotLayer", [p for p in people if p["on"]], id="char_ring", get_position="ground", get_fill_color=[0, 0, 0, 0],
                  stroked=True, get_line_color="ring", line_width_min_pixels=2, get_radius=55, radius_min_pixels=12),
        pdk.Layer("ColumnLayer", people, id="char_body", get_position="body", get_elevation=52, radius=15, disk_resolution=10,
                  get_fill_color="color", extruded=True, pickable=True),
        pdk.Layer("ScatterplotLayer", people, id="char_head", get_position="head", get_fill_color=[238, 224, 205, 255], get_radius=20,
                  radius_min_pixels=7, stroked=True, get_line_color="color", line_width_min_pixels=2, pickable=True),
        pdk.Layer("TextLayer", [p for p in people if p["on"] or p["key"] == "orchestrator"], id="char_names", get_position="top",
                  get_text="short", get_size=12, get_color=[234, 240, 248, 255], get_pixel_offset=[0, -18], outline_width=2,
                  outline_color=[7, 11, 20, 255], font_family="'Segoe UI',sans-serif"),
        pdk.Layer("TextLayer", bubbles, id="char_thoughts", get_position="bubble", get_text="text", get_size=12,
                  get_color=[240, 244, 250, 255], get_pixel_offset=[0, -52], background=True, get_background_color=[15, 23, 36, 235],
                  background_padding=[8, 5], font_family="'Segoe UI',sans-serif", get_text_anchor="'middle'", get_alignment_baseline="'bottom'"),
    ]


def state_rows(rv, ev) -> list[dict]:
    i = rv.event_index(ev["event_id"])
    cur = rv.snapshot(ev["event_id"])
    prev = rv.snapshot(rv.events[i - 1]["event_id"]) if i > 0 else {}
    rows = []
    for key, name, how in STATE_LABELS:
        a, b = _fmt(cur.get(key), how), _fmt(prev.get(key), how) if prev else None
        rows.append({"name": name, "now": a, "before": b, "changed": prev != {} and a != b})
    p = cur.get("passengers") or {}
    q = prev.get("passengers") or {}
    rows.append({"name": "Passengers without a seat today", "now": p.get("unprotected", 0), "before": q.get("unprotected") if prev else None,
                 "changed": bool(prev) and p.get("unprotected") != q.get("unprotected")})
    return rows


def panel(rv, ev, node_keys: set[str], msgs, upto: int) -> None:
    """Below the map: pick a character to read its mind, and see the shared state next to it."""
    steps = rv.steps[rv.steps.event_id == ev["event_id"]]
    cur = msgs.iloc[upto - 1] if upto else None
    options = sorted(node_keys | set(msgs.sender) | set(msgs.receiver), key=lambda k: (agent_map.kind(k) != "agent", agent_map.name(k)))
    default = cur.sender if cur is not None and cur.sender in options else ("orchestrator" if "orchestrator" in options else options[0])
    follow = (ev["event_id"], int(cur.n) if cur is not None else 0)      # a new selected message brings its sender forward
    if st.session_state.get("_char_follow") != follow or st.session_state.get("char_pick") not in options:
        st.session_state["_char_follow"] = follow
        st.session_state["char_pick"] = default
    st.markdown("## Inside the minds")
    left, right = st.columns([1.15, 1])
    with left:
        who = st.selectbox("Character", options, key="char_pick", format_func=lambda k: f"{agent_map.name(k)} ({agent_map.kind(k)})")
        t = thought(who, rv, ev, steps)
        src = {"claude": "Claude wrote this", "template": "Template text (the code, no Claude call)", "code": "Computed by code",
               "request": "A request is waiting for this person", "-": "Idle"}.get(t["source"], t["source"])
        body = f"<div class='card-n'>{escape(agent_map.name(who))}</div><div class='card-d'>{escape(t['head'])}</div>"
        if t["detail"] and t["detail"] != t["head"]:
            body += f"<div class='card-d' style='margin-top:6px;color:#C3CEDD'>{escape(t['detail'][:600])}</div>"
        if t["risks"]:
            body += "<div class='card-d' style='margin-top:6px'><b>Risks:</b> " + escape("; ".join(map(str, t["risks"]))) + "</div>"
        if t["asks"]:
            body += "<div class='card-d' style='margin-top:6px'><b>Asks:</b> " + escape("; ".join(map(str, t["asks"]))) + "</div>"
        html(bz(body, "", "margin:4px 0"))
        st.caption(f"{src}. This is what the agent reported in the {ev['time'][11:16]} cycle, not a hidden chain of thought.")
        mine = steps[steps.agent == who] if "agent" in steps else steps.iloc[0:0]
        if len(mine):
            st.markdown("**Did this cycle**")
            for r in mine.itertuples():
                st.markdown(f"- `{r.task_id}` {r.task} ({r.tier}, {r.status})")
        sent = int((msgs.sender == who).sum())
        got = int((msgs.receiver == who).sum())
        st.caption(f"Messages in this cycle: {sent} sent, {got} received.")
    with right:
        st.markdown("**Shared state** (every agent reads the same versioned snapshot)")
        rows = state_rows(rv, ev)
        cards = "".join(
            f"<div style='display:flex;justify-content:space-between;padding:5px 0;border-bottom:1px solid #223045;"
            f"{'color:#F59E0B;font-weight:600' if r['changed'] else ''}'><span>{escape(r['name'])}</span>"
            f"<span>{escape(str(r['now']))}"
            + (f" <span style='color:#C3CEDD;font-weight:400'>(was {escape(str(r['before']))})</span>" if r["changed"] else "")
            + "</span></div>" for r in rows)
        html(bz(cards, "", "margin:4px 0"))
        n_changed = sum(r["changed"] for r in rows)
        st.caption(f"{n_changed} fields changed since the previous version. The state is written only through the Approval Gate "
                   "and read by every agent; amber = changed in this cycle.")
