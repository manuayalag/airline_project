"""Approval Gate + Audit (deterministic service, no LLM).

Agents never act directly. They submit a task from the catalog and the gate applies its tier:
  T0 executes · T1 executes, logs and carries an expiry · T2 waits for the named human approver
  T3 is refused: the AI has no tool for it.
Proposals built on an old state_version are rejected so the agent rebuilds them (AGENT_INTERACTIONS §3.1).
Every outcome is appended to the audit log with who decided and why.
"""

from __future__ import annotations

import itertools
from dataclasses import dataclass, field

from stormdesk.workflow import catalog as C

EXECUTED, PENDING, APPROVED, REJECTED, REFUSED, EXPIRED, STALE = (
    "EXECUTED", "PENDING", "APPROVED", "REJECTED", "REFUSED", "EXPIRED", "STALE")


@dataclass
class Request:
    id: str
    task_id: str
    agent: str
    tier: str
    approver: str | None
    payload: dict
    state_version: int
    submitted_at: str
    deadline: str | None
    status: str
    decided_by: str | None = None
    reason: str = ""


@dataclass
class AuditEntry:
    at: str
    request_id: str
    task_id: str
    agent: str
    tier: str
    status: str
    actor: str
    reason: str = ""


@dataclass
class Gate:
    include_proposed: bool = True
    state_version: int = 0
    requests: dict[str, Request] = field(default_factory=dict)
    audit: list[AuditEntry] = field(default_factory=list)

    def __post_init__(self):
        self._tasks = {t.id: t for t in C.catalog(self.include_proposed)["tasks"]}
        self._ids = itertools.count(1)

    def submit(self, task_id: str, agent: str, payload: dict, state_version: int, now: str,
               deadline: str | None = None) -> Request:
        """`now` and `deadline` are ISO strings ('2026-10-07T12:20'); they compare in time order."""
        task = self._tasks.get(task_id)
        req = Request(f"REQ-{next(self._ids):04d}", task_id, agent, task.tier if task else "?",
                      task.approver if task else None, payload, state_version, now, deadline, PENDING)
        if task is None or task.agent != agent:
            return self._close(req, REJECTED, "gate", f"{agent} has no catalog task {task_id}", now)
        if state_version < self.state_version:
            return self._close(req, STALE, "gate",
                               f"built on state {state_version}, current is {self.state_version}; rebuild", now)
        if task.tier == C.T3:
            return self._close(req, REFUSED, "gate", f"human only: {task.approver}", now)
        if task.tier in (C.T0, C.T1):
            return self._close(req, EXECUTED, agent, f"{task.tier} automatic", now, bump=task.tier == C.T1)
        self.requests[req.id] = req
        self._log(req, PENDING, agent, f"waiting for {task.approver}", now)
        return req

    def decide(self, request_id: str, approve: bool, role: str, reason: str, now: str) -> Request:
        req = self.requests[request_id]
        if req.status != PENDING:
            raise ValueError(f"{request_id} is already {req.status}")
        if role != req.approver:
            raise PermissionError(f"{request_id} must be decided by {req.approver}, not {role}")
        if req.deadline and now > req.deadline:
            return self._close(req, EXPIRED, role, "decision came after the deadline", now)
        return self._close(req, APPROVED if approve else REJECTED, role, reason, now, bump=approve)

    def expire(self, now: str) -> list[Request]:
        """Close every pending request whose deadline has passed; the Orchestrator re-plans them."""
        late = [r for r in self.requests.values() if r.status == PENDING and r.deadline and now > r.deadline]
        return [self._close(r, EXPIRED, "gate", "no decision before the deadline", now) for r in late]

    def pending(self, role: str | None = None) -> list[Request]:
        return [r for r in self.requests.values() if r.status == PENDING and (role is None or r.approver == role)]

    def _close(self, req: Request, status: str, actor: str, reason: str, now: str, bump: bool = False) -> Request:
        req.status, req.decided_by, req.reason = status, actor, reason
        if bump:
            self.state_version += 1     # a write creates a new version of the shared state
        self.requests[req.id] = req
        self._log(req, status, actor, reason, now)
        return req

    def _log(self, req: Request, status: str, actor: str, reason: str, now: str) -> None:
        self.audit.append(AuditEntry(now, req.id, req.task_id, req.agent, req.tier, status, actor, reason))
