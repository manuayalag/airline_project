"""Integrated aircraft and crew recovery (CP-SAT).

Decides at once which flights operate and which reserve crew covers each legality gap:
  maximize  Σ operate_f · pax_f · (FPS_f - λ·FRS_f)/100  -  ε · reserves used
  s.t.      a flight whose flight attendants (pilots) fail the duty check operates only with a reserve FA team (pilot pair)
            each reserve covers at most one flight, only flights it is feasible for
            must-cancel flights (aircraft diverted or past its maintenance deadline) do not operate
            must-operate flights (aircraft must reach a hangar base) operate when a legal crew exists
λ (risk aversion) comes from the carrier pack. With λ = 0 every legal flight operates; larger λ cancels risky,
low-priority flights first, which is the continuous form of the PROTECT / MITIGATE / MONITOR / CANCEL quadrants.
"""

from __future__ import annotations

from dataclasses import dataclass

from ortools.sat.python import cp_model


@dataclass(frozen=True)
class FlightIn:
    flight_id: str
    pax: int
    fps: float
    frs: float
    pilots_ok: bool
    fas_ok: bool
    must_cancel: bool = False
    must_operate: bool = False


@dataclass(frozen=True)
class ReserveIn:
    reserve_id: str
    kind: str                      # "FA" or "Pilot"
    feasible: frozenset[str]       # flight ids this reserve can legally cover


def plan_operations(flights: list[FlightIn], reserves: list[ReserveIn], risk_aversion: float,
                    time_limit_s: float = 10.0) -> dict:
    m = cp_model.CpModel()
    op = {f.flight_id: m.NewBoolVar(f"op_{f.flight_id}") for f in flights}
    x = {(r.reserve_id, fid): m.NewBoolVar(f"x_{r.reserve_id}_{fid}")
         for r in reserves for fid in r.feasible if fid in op}
    by_id = {f.flight_id: f for f in flights}

    for r in reserves:
        m.Add(sum(v for (rid, _), v in x.items() if rid == r.reserve_id) <= 1)
    for (rid, fid), v in x.items():
        m.Add(v <= op[fid])
    kinds = {r.reserve_id: r.kind for r in reserves}
    for f in flights:
        if f.must_cancel:
            m.Add(op[f.flight_id] == 0)
            continue
        if not f.fas_ok:
            m.Add(op[f.flight_id] <= sum(v for (rid, fid), v in x.items() if fid == f.flight_id and kinds[rid] == "FA"))
        if not f.pilots_ok:
            m.Add(op[f.flight_id] <= sum(v for (rid, fid), v in x.items() if fid == f.flight_id and kinds[rid] == "Pilot"))

    def value(f: FlightIn) -> int:
        base = f.pax * (f.fps - risk_aversion * f.frs) / 100
        return int(round(base * 100)) + (10**6 if f.must_operate else 0)

    m.Maximize(sum(value(f) * op[f.flight_id] for f in flights) - sum(5 * v for v in x.values()))
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = time_limit_s
    solver.parameters.num_workers = 1          # deterministic: same inputs, same plan
    solver.parameters.random_seed = 701
    status = solver.Solve(m)
    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        raise RuntimeError(f"aircraft solver: {solver.StatusName(status)}")

    operate = sorted(fid for fid, v in op.items() if solver.Value(v))
    cancel = sorted(fid for fid in op if fid not in operate)
    assigned = {fid: rid for (rid, fid), v in x.items() if solver.Value(v)}
    fa_assign = {fid: rid for fid, rid in assigned.items() if kinds[rid] == "FA"}
    pilot_assign = {fid: rid for fid, rid in assigned.items() if kinds[rid] == "Pilot"}
    why = {}
    for fid in cancel:
        f = by_id[fid]
        if f.must_cancel:
            why[fid] = "aircraft unavailable (diverted or past maintenance deadline)"
        elif (not f.fas_ok or not f.pilots_ok) and f.fps - risk_aversion * f.frs > 0:
            why[fid] = "no legal crew and no feasible reserve"
        else:
            why[fid] = f"risk outweighs priority (FPS {f.fps:.0f} < {risk_aversion:g}×FRS {f.frs:.0f})"
    return {"status": solver.StatusName(status), "objective": solver.ObjectiveValue(), "operate": operate,
            "cancel": cancel, "why_cancel": why, "fa_reserves": fa_assign, "pilot_reserves": pilot_assign,
            "pax_on_cancelled": sum(by_id[f].pax for f in cancel), "risk_aversion": risk_aversion}
