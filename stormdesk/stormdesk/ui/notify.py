"""Approval notifications: how many requests wait for a role at the chosen moment.

The requests come from the stored run (simulated humans), so they appear as the moment moves forward, not by themselves.
"""

from __future__ import annotations

from html import escape

import streamlit as st

from stormdesk.auth import access
from stormdesk.ui.theme import html


def _applies(user: dict) -> bool:
    return bool(access.ROLES[user["role"]].approvals) and "inbox" in access.pages_for(user["role"])


def requests_for(rv, event_id: str, role: str):
    """(this_cycle, earlier): T2/T3 requests owned by `role` up to the event; the first are new at this moment."""
    steps = rv.until(event_id, rv.steps)
    t = steps[steps.tier.isin(["T2", "T3"])]
    t = t[t.approver.map(lambda a: access.owns_approval(role, a))]
    return t[t.event_id == event_id], t[t.event_id != event_id]


def banner(user: dict, rv, ev, deadlines: dict) -> None:
    """Strip at the top of every page except the Inbox: what is waiting for this person."""
    if not _applies(user):
        return
    now, earlier = requests_for(rv, ev["event_id"], user["role"])
    if now.empty:
        return
    first = now.iloc[0]
    human_only = int((now.tier == "T3").sum())
    msg = (f"<b>{len(now)} approval{'s' if len(now) > 1 else ''} waiting for you</b> since {escape(ev['time'][11:16])}"
           + (f" · {human_only} only a person can decide" if human_only else "")
           + f" · first: {escape(str(first.task))} (deadline {escape(str(deadlines.get(first.task_id, '-')))})"
           + (f" · {len(earlier)} earlier" if len(earlier) else "") + " · open Approval Inbox in the menu")
    html("<div style='border:1px solid #F59E0B;background:rgba(245,158,11,.10);border-radius:12px;padding:10px 14px;margin:0 0 12px'>"
         f"{msg}</div>")


def toast_if_new(user: dict, rv, ev) -> int:
    """One toast when the moment brings new requests for this role. Returns the count for the menu badge."""
    if not _applies(user):
        return 0
    now, _ = requests_for(rv, ev["event_id"], user["role"])
    key = f"_notified_{user['username']}"
    if len(now) and st.session_state.get(key) != ev["event_id"]:
        st.toast(f"{len(now)} new approval{'s' if len(now) > 1 else ''} for you at {ev['time'][11:16]}",
                 icon=":material/notifications:")
    st.session_state[key] = ev["event_id"]
    return len(now)
