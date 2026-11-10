"""Passenger re-accommodation as a transportation LP (GLOP; integral because the matrix is totally unimodular).

Sources are (cancelled flight, need class) groups of individual passengers. Targets are operating flights to the
same destination with open seats, then the later-capacity pool per destination (other flights and connections).
  maximize Σ y[g,t] · (weight(class_g) − ε·rank_t)
Vulnerable passengers are served first; among targets, same-day flights are preferred to the later pool.
"""

from __future__ import annotations

import pandas as pd
from ortools.linear_solver import pywraplp

# Priority order from AGENT_SPECS §2 (Customer Service mission)
CLASS_WEIGHT = {"um": 100, "wheelchair": 60, "international": 40, "connecting": 25, "last_flight": 15, "other": 10}
CLASS_ORDER = list(CLASS_WEIGHT)


def need_class(p: pd.DataFrame) -> pd.Series:
    """One class per passenger, highest priority first."""
    out = pd.Series("other", index=p.index)
    for col, cls in (("last_flight_of_day_to_dest", "last_flight"), ("connecting", "connecting"),
                     ("international_itinerary", "international"), ("wheelchair_service", "wheelchair"),
                     ("unaccompanied_minor", "um")):
        out[p[col].astype(bool)] = cls
    return out


def reaccommodate(passengers: pd.DataFrame, cancelled: list[str], targets: pd.DataFrame,
                  later_pool: dict[str, int], flight_dest: dict[str, str]) -> dict:
    """passengers: individual rows; targets: operating flights with columns flight_id, dest, open_seats, dep_time."""
    pax = passengers[passengers.flight_id.isin(cancelled)].copy()
    if pax.empty:
        return {"pax": 0, "consolidated": 0, "later_flights": 0, "unprotected": 0, "by_flight": [], "by_class": {}}
    pax["cls"] = need_class(pax)
    groups = pax.groupby(["flight_id", "cls"]).size().reset_index(name="n")
    groups["dest"] = groups.flight_id.map(flight_dest)

    solver = pywraplp.Solver.CreateSolver("GLOP")
    tgt = targets.sort_values("dep_time").reset_index(drop=True)
    y, cap_rows = {}, {}
    for gi, g in groups.iterrows():
        for ti, t in tgt[tgt.dest == g.dest].iterrows():
            y[(gi, ("flight", t.flight_id))] = solver.NumVar(0, solver.infinity(), "")
        if later_pool.get(g.dest, 0) > 0:
            y[(gi, ("later", g.dest))] = solver.NumVar(0, solver.infinity(), "")
    for gi, g in groups.iterrows():
        solver.Add(sum(v for (k, _), v in y.items() if k == gi) <= int(g.n))
    for t in tgt.itertuples():
        cap_rows[("flight", t.flight_id)] = int(max(0, t.open_seats))
    for dest, n in later_pool.items():
        cap_rows[("later", dest)] = int(max(0, n))
    for key, cap in cap_rows.items():
        vs = [v for (_, k), v in y.items() if k == key]
        if vs:
            solver.Add(sum(vs) <= cap)
    rank = {("flight", t.flight_id): i for i, t in enumerate(tgt.itertuples())}
    obj = solver.Objective()
    for (gi, key), v in y.items():
        w = CLASS_WEIGHT[groups.loc[gi, "cls"]]
        pref = 0.01 * rank.get(key, 0) + (5 if key[0] == "later" else 0)
        obj.SetCoefficient(v, w - pref)
    obj.SetMaximization()
    if solver.Solve() != pywraplp.Solver.OPTIMAL:
        raise RuntimeError("passenger solver did not reach optimum")

    moved = {(gi, key): int(round(v.solution_value())) for (gi, key), v in y.items() if v.solution_value() > 0.5}
    by_flight, by_class = [], {c: {"pax": 0, "protected": 0} for c in CLASS_ORDER}
    for fid in cancelled:
        gs = groups[groups.flight_id == fid]
        if gs.empty:
            continue
        cons = sum(n for (gi, key), n in moved.items() if gi in gs.index and key[0] == "flight")
        later = sum(n for (gi, key), n in moved.items() if gi in gs.index and key[0] == "later")
        total = int(gs.n.sum())
        um = int(gs.loc[gs.cls == "um", "n"].sum())
        um_left = um - sum(n for (gi, key), n in moved.items() if gi in gs.index and groups.loc[gi, "cls"] == "um")
        by_flight.append({"flight_id": fid, "dest": gs.dest.iloc[0], "pax": total, "consolidated": cons,
                          "later_flights": later, "unprotected": total - cons - later, "um": um, "um_unprotected": um_left})
    for gi, g in groups.iterrows():
        by_class[g.cls]["pax"] += int(g.n)
        by_class[g.cls]["protected"] += sum(n for (k, _), n in moved.items() if k == gi)
    used = {}
    for (gi, key), n in moved.items():
        if key[0] == "flight":
            used[key[1]] = used.get(key[1], 0) + n
    return {"pax": int(groups.n.sum()), "consolidated": sum(r["consolidated"] for r in by_flight),
            "later_flights": sum(r["later_flights"] for r in by_flight),
            "unprotected": sum(r["unprotected"] for r in by_flight), "by_flight": by_flight, "by_class": by_class,
            "seats_used": used}
