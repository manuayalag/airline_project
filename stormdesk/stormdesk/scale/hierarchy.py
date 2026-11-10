"""Scale: one Network Orchestrator above Station Orchestrators (plan §4.3, course Week 14).

Station Orchestrators are created only when two or more stations are in IROPS at once. Each builds its station's
requests for shared resources (reserve crews, positioning aircraft) from its own solver run. The Network Orchestrator
is the single writer: it arbitrates shared resources with one joint model and is the only one that turns plans into
approval requests, so the airline keeps one version of the truth.

Arbitration (CP-SAT): each request has a value (passengers protected × priority); a resource serves at most one
request it is feasible for; maximize total value. The alternative a hierarchy without a single writer produces is
"first come, first served" between stations, which `first_come` reproduces for comparison.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from ortools.sat.python import cp_model

from stormdesk.workflow import catalog as C
from stormdesk.workflow import gate as G


@dataclass(frozen=True)
class Request:
    station: str
    request_id: str
    kind: str                 # "reserve_crew" | "aircraft"
    value: float              # passengers protected × priority weight
    feasible: frozenset[str]  # resource ids that can serve it
    requested_at: int         # minute the station sent it (for first-come comparison)


@dataclass
class StationOrchestrator:
    station: str
    level: str
    requests: list[Request] = field(default_factory=list)

    def ask(self, request_id: str, kind: str, value: float, feasible, at: int) -> Request:
        r = Request(self.station, request_id, kind, value, frozenset(feasible), at)
        self.requests.append(r)
        return r


def arbitrate(requests: list[Request], resources: list[str]) -> dict:
    m = cp_model.CpModel()
    x = {(r.request_id, s): m.NewBoolVar("") for r in requests for s in r.feasible if s in resources}
    for r in requests:
        m.Add(sum(v for (rid, _), v in x.items() if rid == r.request_id) <= 1)
    for s in resources:
        m.Add(sum(v for (_, sid), v in x.items() if sid == s) <= 1)
    val = {r.request_id: r.value for r in requests}
    m.Maximize(sum(int(round(val[rid] * 100)) * v for (rid, _), v in x.items()))
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 10
    solver.parameters.num_workers = 1          # deterministic: same inputs, same plan
    solver.parameters.random_seed = 701
    solver.Solve(m)
    given = {rid: s for (rid, s), v in x.items() if solver.Value(v)}
    return {"assignment": given, "value": sum(val[r] for r in given),
            "unserved": [r.request_id for r in requests if r.request_id not in given]}


def first_come(requests: list[Request], resources: list[str]) -> dict:
    free, given = list(resources), {}
    for r in sorted(requests, key=lambda r: r.requested_at):
        s = next((s for s in free if s in r.feasible), None)
        if s:
            given[r.request_id] = s
            free.remove(s)
    val = {r.request_id: r.value for r in requests}
    return {"assignment": given, "value": sum(val[r] for r in given),
            "unserved": [r.request_id for r in requests if r.request_id not in given]}


class NetworkOrchestrator:
    """Single writer: only this object submits approval requests to the gate."""

    def __init__(self, gate: G.Gate | None = None):
        self.gate = gate or G.Gate()
        self.stations: dict[str, StationOrchestrator] = {}

    def open_station(self, station: str, level: str) -> StationOrchestrator:
        self.stations.setdefault(station, StationOrchestrator(station, level))
        return self.stations[station]

    def needs_hierarchy(self) -> bool:
        return sum(1 for s in self.stations.values() if s.level != "watch") >= 2

    def resolve(self, resources: list[str], now: str) -> dict:
        reqs = [r for s in self.stations.values() for r in s.requests]
        joint = arbitrate(reqs, resources)
        naive = first_come(reqs, resources)
        # the single writer turns the joint plan into approval requests (SC-02 reserve moves) on the gate
        submitted = [self.gate.submit("SC-02", "scheduling", {"request": rid, "resource": res}, self.gate.state_version,
                                      now, now).id for rid, res in joint["assignment"].items()]
        return {"joint": joint, "first_come": naive, "gain": joint["value"] - naive["value"],
                "approval_requests": submitted, "writer": "network_orchestrator"}


def demo() -> dict:
    """Two stations in IROPS at once, competing for four reserve flight-attendant teams based at MCI (illustrative:
    the class data covers MCI only, so the DEN requests are synthetic)."""
    net = NetworkOrchestrator()
    mci = net.open_station("MCI", "ground_stop")
    den = net.open_station("DEN", "gdp")
    den.ask("DEN-F2105", "reserve_crew", 120 * 1.0, {"R07", "R12"}, at=600)        # synthetic DEN flight, sends first
    den.ask("DEN-F2140", "reserve_crew", 95 * 1.0, {"R07", "R12", "R09"}, at=605)
    mci.ask("MCI-F26", "reserve_crew", 141 * 1.6, {"R07"}, at=615)                  # 3 minors on board: weight 1.6
    mci.ask("MCI-F46", "reserve_crew", 141 * 1.2, {"R12", "R11"}, at=620)
    mci.ask("MCI-F50", "reserve_crew", 171 * 1.2, {"R11"}, at=625)
    out = net.resolve(["R07", "R09", "R11", "R12"], "2026-10-07T10:30")
    out["hierarchy_active"] = net.needs_hierarchy()
    return out
