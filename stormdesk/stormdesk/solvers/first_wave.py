"""Tomorrow's first wave (CP-SAT assignment): one aircraft per first-wave departure.

Aircraft already at the hub cost nothing; any other aircraft must be positioned, costing its distance in miles.
Aircraft blocked by maintenance or whose crew cannot rest 10 h before the positioning flight are not candidates.
  minimize Σ assign[a,d] · miles(a)   s.t. each departure gets one aircraft, each aircraft serves one departure
"""

from __future__ import annotations

from dataclasses import dataclass

from ortools.sat.python import cp_model


@dataclass(frozen=True)
class AircraftIn:
    aircraft_id: str
    station: str
    miles_to_hub: float
    available: bool
    reason: str = ""


def position(departures: list[str], aircraft: list[AircraftIn], time_limit_s: float = 10.0) -> dict:
    cand = [a for a in aircraft if a.available]
    m = cp_model.CpModel()
    x = {(a.aircraft_id, d): m.NewBoolVar("") for a in cand for d in departures}
    covered = {d: m.NewBoolVar("") for d in departures}
    for d in departures:
        m.Add(sum(x[a.aircraft_id, d] for a in cand) == covered[d])
    for a in cand:
        m.Add(sum(x[a.aircraft_id, d] for d in departures) <= 1)
    miles = {a.aircraft_id: int(round(a.miles_to_hub)) for a in cand}
    m.Maximize(100000 * sum(covered.values()) - sum(miles[a] * v for (a, _), v in x.items()))
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = time_limit_s
    solver.parameters.num_workers = 1          # deterministic: same inputs, same plan
    solver.parameters.random_seed = 701
    status = solver.Solve(m)
    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        raise RuntimeError(f"first-wave solver: {solver.StatusName(status)}")
    plan = {d: a for (a, d), v in x.items() if solver.Value(v)}
    stations = {a.aircraft_id: a.station for a in cand}
    at_hub = [d for d, a in plan.items() if miles[a] == 0]
    moves = sorted(((d, a, stations[a], miles[a]) for d, a in plan.items() if miles[a] > 0), key=lambda x: x[3])
    return {"departures": len(departures), "covered": len(plan), "uncovered": [d for d in departures if d not in plan],
            "from_hub": len(at_hub), "positioning": [{"departure": d, "aircraft": a, "from": s, "miles": mi}
                                                     for d, a, s, mi in moves],
            "positioning_miles": sum(mi for *_, mi in moves),
            "excluded": {a.aircraft_id: a.reason for a in aircraft if not a.available}}
