"""Run store (SQLite): every run of the system is kept with its steps, agent messages, state snapshots per event,
audit log and LLM calls. The UI, the replay and the evaluation read from here.

Messages are derived from the steps with the protocol of AGENT_INTERACTIONS §3.2:
Event (Event Monitor → Orchestrator), Delegation (Orchestrator → agent), Proposal (agent → Orchestrator),
ApprovalRequest (Orchestrator → human), Decision (human → Gate), Notice (Communications → audiences).
"""

from __future__ import annotations

import json
import os
import sqlite3
from pathlib import Path
from dataclasses import asdict
from datetime import datetime, timezone

import pandas as pd

from stormdesk import config

RUNS_DB = Path(os.environ.get("STORMDESK_RUNS_DB", config.REPO_ROOT / "data" / "runs.db"))

SCHEMA = """
CREATE TABLE IF NOT EXISTS runs (run_id TEXT PRIMARY KEY, created_at TEXT, scenario TEXT, carrier TEXT, mode TEXT,
    label TEXT, summary TEXT);
CREATE TABLE IF NOT EXISTS steps (run_id TEXT, n INTEGER, time TEXT, level TEXT, event_id TEXT, event TEXT, agent TEXT,
    task_id TEXT, task TEXT, tier TEXT, status TEXT, approver TEXT, decision TEXT, detail TEXT, numbers TEXT,
    explanation TEXT);
CREATE TABLE IF NOT EXISTS messages (run_id TEXT, n INTEGER, time TEXT, event_id TEXT, sender TEXT, receiver TEXT,
    type TEXT, summary TEXT, step_n INTEGER);
CREATE TABLE IF NOT EXISTS snapshots (run_id TEXT, event_id TEXT, time TEXT, state TEXT);
CREATE TABLE IF NOT EXISTS audit (run_id TEXT, at TEXT, request_id TEXT, task_id TEXT, agent TEXT, tier TEXT, status TEXT,
    actor TEXT, reason TEXT);
CREATE TABLE IF NOT EXISTS llm_calls (run_id TEXT, at TEXT, agent TEXT, step_n INTEGER, purpose TEXT, model TEXT, mode TEXT,
    input_tokens INTEGER, output_tokens INTEGER, cache_read_tokens INTEGER, cost_usd REAL, latency_ms INTEGER,
    fixture_key TEXT, faithful INTEGER);
CREATE TABLE IF NOT EXISTS notes (run_id TEXT, event_id TEXT, agent TEXT, headline TEXT, explanation TEXT, risks TEXT,
    asks TEXT, confidence TEXT, source TEXT, faithful INTEGER, cost_usd REAL);
CREATE TABLE IF NOT EXISTS briefs (run_id TEXT, event_id TEXT, brief TEXT);
"""


def connect(path: Path | None = None) -> sqlite3.Connection:
    path = path or RUNS_DB
    path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(path)
    con.executescript(SCHEMA)
    return con


def derive_messages(steps: list[dict]) -> list[dict]:
    out, seen = [], set()
    for s in steps:
        ev = s["event_id"]
        if s["task_id"] == "OR-01":
            out.append({"sender": "event_monitor", "receiver": "orchestrator", "type": "Event", "summary": s["event"], **_at(s)})
            continue
        if s["agent"] != "orchestrator" and (ev, s["agent"]) not in seen:
            seen.add((ev, s["agent"]))
            out.append({"sender": "orchestrator", "receiver": s["agent"], "type": "Delegation",
                        "summary": f"{s['task_id']} {s['task']}", **_at(s)})
        if s["agent"] != "orchestrator":
            out.append({"sender": s["agent"], "receiver": "orchestrator", "type": "Proposal" if s["tier"] != "T0" else "Report",
                        "summary": s["detail"][:160], **_at(s)})
        if s["tier"] == "T2":
            out.append({"sender": "orchestrator", "receiver": s["approver"], "type": "ApprovalRequest",
                        "summary": f"{s['task_id']} {s['task']}", **_at(s)})
            out.append({"sender": s["approver"], "receiver": "gate", "type": "Decision", "summary": s["decision"], **_at(s)})
        if s["tier"] == "T3":
            out.append({"sender": "gate", "receiver": s["approver"], "type": "HumanOnly", "summary": s["detail"][:160], **_at(s)})
        if s["agent"] == "communications" and s["task_id"] in ("CO-03", "CO-04"):
            out.append({"sender": "communications", "receiver": "audiences", "type": "Notice", "summary": s["detail"][:160], **_at(s)})
    for i, m in enumerate(out, 1):
        m["n"] = i
    return out


def _at(s: dict) -> dict:
    return {"time": s["time"], "event_id": s["event_id"], "step_n": s["n"]}


def save_run(case, scenario: str = "mci_storm", mode: str = "deterministic", label: str = "", llm_calls=(),
             notes=(), briefs=None) -> str:
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + f"-{mode}"
    steps = [asdict(s) for s in case.steps]
    explanations = getattr(case, "explanations", {})
    with connect() as con:
        con.execute("INSERT INTO runs VALUES (?,?,?,?,?,?,?)",
                    (run_id, datetime.now(timezone.utc).isoformat(), scenario, config.PACK.key, mode, label,
                     json.dumps(case.summary(), default=str)))
        con.executemany("INSERT INTO steps VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                        [(run_id, s["n"], s["time"], s["level"], s["event_id"], s["event"], s["agent"], s["task_id"],
                          s["task"], s["tier"], s["status"], s["approver"], s["decision"], s["detail"],
                          json.dumps(s["numbers"], default=str), explanations.get(s["n"], "")) for s in steps])
        con.executemany("INSERT INTO messages VALUES (?,?,?,?,?,?,?,?,?)",
                        [(run_id, m["n"], m["time"], m["event_id"], m["sender"], m["receiver"], m["type"], m["summary"],
                          m["step_n"]) for m in derive_messages(steps)])
        con.executemany("INSERT INTO snapshots VALUES (?,?,?,?)",
                        [(run_id, sn["event_id"], sn["time"], json.dumps(sn, default=str)) for sn in case.snapshots])
        con.executemany("INSERT INTO audit VALUES (?,?,?,?,?,?,?,?,?)",
                        [(run_id, e.at, e.request_id, e.task_id, e.agent, e.tier, e.status, e.actor, e.reason)
                         for e in case.gate.audit])
        con.executemany("INSERT INTO llm_calls VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                        [(run_id, c["at"], c["agent"], c.get("step_n"), c["purpose"], c["model"], c["mode"],
                          c["input_tokens"], c["output_tokens"], c["cache_read_tokens"], c["cost_usd"], c["latency_ms"],
                          c["fixture_key"], c.get("faithful")) for c in llm_calls])
        con.executemany("INSERT INTO notes VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                        [(run_id, n.event_id, n.agent, n.headline, n.explanation, json.dumps(n.risks), json.dumps(n.asks),
                          n.confidence, n.source, int(n.faithful), n.cost_usd) for n in notes])
        con.executemany("INSERT INTO briefs VALUES (?,?,?)",
                        [(run_id, ev, json.dumps(b, default=str)) for ev, b in (briefs or {}).items()])
    return run_id


def list_runs() -> pd.DataFrame:
    with connect() as con:
        return pd.read_sql("SELECT run_id, created_at, scenario, carrier, mode, label FROM runs ORDER BY created_at DESC", con)


def load(run_id: str, table: str) -> pd.DataFrame:
    assert table in ("steps", "messages", "snapshots", "audit", "llm_calls", "notes", "briefs")
    with connect() as con:
        df = pd.read_sql(f"SELECT * FROM {table} WHERE run_id = ?", con, params=(run_id,))
    for col in ("numbers", "state", "brief", "risks", "asks"):
        if col in df:
            df[col] = df[col].map(lambda x: json.loads(x) if x else {})
    return df


def run_summary(run_id: str) -> dict:
    with connect() as con:
        row = con.execute("SELECT summary FROM runs WHERE run_id = ?", (run_id,)).fetchone()
    return json.loads(row[0]) if row else {}
