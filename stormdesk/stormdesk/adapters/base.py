"""Adapter interfaces and the offline adapters used by the prototype."""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from typing import Iterator, Protocol

import pandas as pd

from stormdesk import config


@dataclass
class Event:
    event_id: str
    time: str            # ISO local time
    kind: str            # forecast | weather | atc | gdp | ground_stop | lightning | airborne | rumor | directive | closure_risk
    summary: str
    payload: dict
    source: str


class OperationalData(Protocol):
    """Read access to the operational picture (flights, aircraft, crews, passengers, hotels...)."""

    def table(self, name: str) -> pd.DataFrame: ...


class EventSource(Protocol):
    """A stream of operational events (scenario replay now, live feeds later)."""

    def events_until(self, time_iso: str) -> Iterator[Event]: ...


class ClassFilesAdapter:
    """Operational data from the SQLite database built by `python -m stormdesk.data.build_db`."""

    def __init__(self, db_path=config.DB_PATH):
        if not db_path.exists():
            raise FileNotFoundError(f"{db_path} not found. Run: python -m stormdesk.data.build_db")
        self.db_path = db_path

    def table(self, name: str) -> pd.DataFrame:
        with sqlite3.connect(self.db_path) as con:
            return pd.read_sql(f"SELECT * FROM {name}", con)   # name comes from code, not user input


class ScenarioTimelineAdapter:
    """Replays the keynote timeline (plus synthetic detail) stored in the `timeline` table."""

    def __init__(self, data: OperationalData):
        df = data.table("timeline").sort_values("time")
        self._events = [Event(r.event_id, r.time, r.kind, r.summary, json.loads(r.payload), r.source)
                        for r in df.itertuples()]

    def events_until(self, time_iso: str) -> Iterator[Event]:
        return (e for e in self._events if e.time <= time_iso)

    def events_between(self, start_iso: str, end_iso: str) -> list[Event]:
        return [e for e in self._events if start_iso < e.time <= end_iso]
