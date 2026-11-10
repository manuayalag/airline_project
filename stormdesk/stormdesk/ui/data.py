"""Data access for the UI: one run from the run store, cut at the selected moment (event)."""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from stormdesk.core import store
from stormdesk.workflow import catalog as C

AGENT_NAMES = {a.key: a.name for a in C.AGENTS}
ROLE_TITLES = {r.key: r.title for r in C.ROLES}
LEVELS = {l.key: l for l in C.LEVELS}
DEPT_OF = {a.key: a.department for a in C.AGENTS}


def label(key: str) -> str:
    return AGENT_NAMES.get(key) or ROLE_TITLES.get(key) or {
        "event_monitor": "Event Monitor", "gate": "Approval Gate", "audiences": "Staff, vendors, airport"}.get(key, key)


@dataclass
class RunView:
    run_id: str
    steps: pd.DataFrame
    messages: pd.DataFrame
    snapshots: pd.DataFrame
    audit: pd.DataFrame
    notes: pd.DataFrame
    briefs: pd.DataFrame
    llm: pd.DataFrame
    summary: dict

    @property
    def events(self) -> list[dict]:
        ev = self.steps.drop_duplicates("event_id")[["event_id", "time", "event", "level"]]
        return ev.to_dict("records")

    def event_index(self, event_id: str) -> int:
        return [e["event_id"] for e in self.events].index(event_id)

    def until(self, event_id: str, df: pd.DataFrame) -> pd.DataFrame:
        order = {e["event_id"]: i for i, e in enumerate(self.events)}
        cut = order[event_id]
        return df[df.event_id.map(order) <= cut]

    def snapshot(self, event_id: str) -> dict:
        row = self.snapshots[self.snapshots.event_id == event_id]
        return row.state.iloc[0] if len(row) else {}

    def brief(self, event_id: str) -> dict:
        row = self.briefs[self.briefs.event_id == event_id]
        return row.brief.iloc[0] if len(row) else {}


def load_run(run_id: str | None = None) -> RunView | None:
    runs = store.list_runs()
    if runs.empty:
        return None
    run_id = run_id or runs.run_id.iloc[0]
    return RunView(run_id, store.load(run_id, "steps"), store.load(run_id, "messages"),
                   store.load(run_id, "snapshots"), store.load(run_id, "audit"), store.load(run_id, "notes"),
                   store.load(run_id, "briefs"), store.load(run_id, "llm_calls"), store.run_summary(run_id))
