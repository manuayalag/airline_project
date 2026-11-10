"""Hotel room allocation (GLOP). Crew first, then vulnerable passengers, then the rest; closest hotels first.

  maximize Σ r[c,h] · (priority(c) − distance_penalty(h))   s.t. rooms per hotel ≤ available, rooms per class ≤ demand
Priorities are lexicographic in practice (1,000 / 100 / 10 against a distance penalty below 1).
"""

from __future__ import annotations

import pandas as pd
from ortools.linear_solver import pywraplp

PRIORITY = {"crew": 1000, "vulnerable": 100, "other": 10}


def allocate(demand: dict[str, int], hotels: pd.DataFrame) -> dict:
    """demand: rooms per class (crew, vulnerable, other). hotels: hotel_id, rooms_available, miles, rate_usd,
    contracted_rate_usd, last_checkin."""
    solver = pywraplp.Solver.CreateSolver("GLOP")
    h = hotels.reset_index(drop=True)
    max_mi = max(1.0, float(h.miles.max()))
    r = {(c, i): solver.NumVar(0, solver.infinity(), "") for c in demand for i in h.index}
    for c, n in demand.items():
        solver.Add(sum(r[c, i] for i in h.index) <= int(n))
    for i, row in h.iterrows():
        solver.Add(sum(r[c, i] for c in demand) <= int(row.rooms_available))
    obj = solver.Objective()
    for (c, i), v in r.items():
        obj.SetCoefficient(v, PRIORITY[c] - 0.5 * float(h.loc[i, "miles"]) / max_mi)
    obj.SetMaximization()
    if solver.Solve() != pywraplp.Solver.OPTIMAL:
        raise RuntimeError("hotel solver did not reach optimum")
    alloc = {c: {h.loc[i, "hotel_id"]: int(round(r[c, i].solution_value()))
                 for i in h.index if r[c, i].solution_value() > 0.5} for c in demand}
    housed = {c: sum(v.values()) for c, v in alloc.items()}
    over = sorted({hid for hid in alloc.get("crew", {})
                   if float(h.set_index("hotel_id").loc[hid, "rate_usd"]) > float(h.set_index("hotel_id").loc[hid, "contracted_rate_usd"])})
    return {"demand": dict(demand), "housed": housed, "shortfall": {c: int(demand[c]) - housed[c] for c in demand},
            "allocation": alloc, "inventory": int(h.rooms_available.sum()), "over_contract_crew_hotels": over}
