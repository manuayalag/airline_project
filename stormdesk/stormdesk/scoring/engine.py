"""Scoring Engine (owned by the Compliance/Safety agent).

- Flight Protection Priority Score (FPS, 0-100): how important it is to operate the flight.
- Flight Operational Risk Score (FRS, 0-100): how likely it is to fail or cause harm today.
- Quadrant: PROTECT / MITIGATE / MONITOR / CONSOLIDATE-OR-CANCEL.
- Plan Compliance & Safety Score (PCS, 0-100): penalties for warnings; any FAIL blocks the plan (cap 49).

All numbers come from data + the safety kernel. Weights live in scoring/weights.py.
"""

from __future__ import annotations

import pandas as pd

from stormdesk import config
from stormdesk.rules import kernel, part117
from stormdesk.scoring import weights as W


def _t2m(hhmm: str) -> int:
    h, m = hhmm.split(":")
    return int(h) * 60 + int(m)


def _window_class(dep: str) -> str:
    start, end = (_t2m(x) for x in config.STORM_WINDOW)
    d = _t2m(dep)
    if start <= d <= end:
        return "in_window"
    if start - 60 <= d < start or end < d <= end + 60:
        return "edge"
    return "outside"


def _minmax(s: pd.Series) -> pd.Series:
    lo, hi = s.min(), s.max()
    return (s - lo) / (hi - lo) if hi > lo else s * 0


def flight_scores(t: dict, now_iso: str = "2026-10-07T07:00", forecast_confidence: float = 0.9) -> pd.DataFrame:
    f = t["flights"].copy()
    ac = t["aircraft"].set_index("aircraft_id")
    cd = t["crew_duty"].set_index("crew_id")
    legs = t["aircraft_legs"]
    later = t["later_capacity"].set_index("dest")

    mci_leg = legs[legs.kind == "mci_departure"].set_index("linked_mci_flight")
    after = legs[legs.kind.isin(["downstream", "return_to_mci"])]
    downstream_n = after.groupby("linked_mci_flight").size()
    returns_tonight = set(legs[legs.kind == "return_to_mci"].linked_mci_flight)
    next_intl = after[after.dest.isin(config.INTERNATIONAL)].linked_mci_flight

    rows, results = [], []
    for _, r in f.iterrows():
        fid = r.flight_id
        win = _window_class(r.dep_time)
        delay_h = W.EXPECTED_DELAY_H[win]
        leg = mci_leg.loc[fid]
        block_h = leg.block_min / 60
        crew = cd.loc[r.crew_id]
        report_hhmm = int(crew.pilot_report_time[11:13]) * 100 + int(crew.pilot_report_time[14:16])

        pil = kernel.check_pilots(r.crew_id, float(crew.pilot_duty_left_at_dep_h), report_hhmm, int(crew.segments_planned),
                                  delay_min=int(delay_h * 60), remaining_block_h=block_h)
        fa = kernel.check_flight_attendants(r.crew_id, float(crew.fa_duty_left_at_dep_h), int(delay_h * 60), block_h)
        end_iso = (pd.Timestamp(leg.arr_time) + pd.Timedelta(hours=delay_h)).strftime("%Y-%m-%dT%H:%M")
        mx = kernel.check_maintenance(r.aircraft_id, ac.loc[r.aircraft_id, "mx_deadline"], ac.loc[r.aircraft_id, "mx_status"], end_iso, now_iso)
        um = kernel.check_minors(fid, int(r.um), bool(r.is_international), diversion_risk=(win == "in_window"))
        for res in (pil, fa, mx, um):
            res.data["flight_id"] = fid
            results.append(res)

        # ----- FPS raw components
        rating = later.loc[r.dest, "recovery_capacity"] if r.dest in later.index else "Tight"
        rows.append({
            "flight_id": fid, "dep_time": r.dep_time, "dest": r.dest, "aircraft_id": r.aircraft_id, "crew_id": r.crew_id,
            "booked": r.booked, "priority_docx": r.priority_docx, "priority_xlsx": r.priority_xlsx, "window": win,
            "c_load": min(1.0, r.booked / r.seats),
            "v_raw": 3 * r.um + r.wheelchair + 0.5 * r.international,
            "conn_raw": r.connecting / r.booked,
            "c_recovery_difficulty": 0.6 * (r.uncovered / r.booked) + 0.4 * W.RECOVERY_RATING.get(rating, 1.0),
            "c_aircraft_network_value": min(1.0, 0.7 * downstream_n.get(fid, 0) / 3 + 0.3 * (fid in set(next_intl) or r.is_international)),
            "c_tomorrow_readiness": 1.0 if fid in returns_tonight else 0.0,
            # ----- FRS raw components
            "crew_margin_h": min(pil.margin, fa.margin),
            "c_crew_legality": 0.7 * min(1.0, max(0.0, 1 - min(pil.margin, fa.margin) / 3)) + 0.3 * W.LEGALITY_LABEL[t["crews"].set_index("crew_id").loc[r.crew_id, "legality_risk"]],
            "c_maintenance": 1.0 if mx.status == kernel.FAIL else W.MX_STATUS.get(ac.loc[r.aircraft_id, "mx_status"], 0.0),
            "c_storm_exposure": {"in_window": 1.0, "edge": 0.5, "outside": 0.0}[win] * forecast_confidence,
            "c_handling_complexity": 1.0 if r.is_international else 0.5 if r.um > 0 else 0.0,
            "hotel_raw": r.hotel_rooms_est,
            "rule_pilots": pil.status, "rule_fa": fa.status, "rule_mx": mx.status, "rule_um": um.status,
        })
    s = pd.DataFrame(rows)
    s["c_vulnerable"] = _minmax(s.v_raw)
    s["c_connections"] = _minmax(s.conn_raw)
    s["c_hotel_exposure"] = _minmax(s.hotel_raw)

    def weighted(prefix_weights):
        tot = sum(prefix_weights.values())
        return sum(s[f"c_{k}"] * w for k, w in prefix_weights.items()) / tot * 100

    s["FPS"] = weighted(W.FPS_WEIGHTS).round(1)
    s["FRS"] = weighted(W.FRS_WEIGHTS).round(1)
    th = W.QUADRANT_THRESHOLD
    s["quadrant"] = s.apply(lambda x: ("PROTECT" if x.FRS < th else "MITIGATE") if x.FPS >= th
                            else ("MONITOR" if x.FRS < th else "CONSOLIDATE_OR_CANCEL"), axis=1)
    s["why_priority"] = s.apply(lambda x: _top(x, W.FPS_WEIGHTS), axis=1)
    s["why_risk"] = s.apply(lambda x: _top(x, W.FRS_WEIGHTS), axis=1)
    s.attrs["rule_results"] = results
    return s


def _top(row, wts: dict, k: int = 3) -> str:
    contrib = sorted(((row[f"c_{n}"] * w, n) for n, w in wts.items()), reverse=True)[:k]
    return ", ".join(f"{n.replace('_', ' ')} ({v:.0f})" for v, n in contrib if v > 0)


def plan_compliance_score(results: list[kernel.RuleResult]) -> dict:
    """PCS for a plan = mean of per-flight scores (100 minus warning penalties, capped at 49 when the flight
    has a FAIL). Results without a flight_id count as one plan-level item. Any FAIL blocks the plan."""
    groups: dict[str, list[kernel.RuleResult]] = {}
    for r in results:
        groups.setdefault(r.data.get("flight_id", "_plan"), []).append(r)
    per_item = {}
    for key, rs in groups.items():
        sc = 100.0 - sum(W.PCS_WARN_PENALTY.get(r.rule_id, W.PCS_DEFAULT_WARN_PENALTY) for r in rs if r.status == kernel.WARN)
        sc = max(0.0, sc)
        if any(r.status == kernel.FAIL for r in rs):
            sc = min(sc, W.PCS_BLOCKED_CAP)
        per_item[key] = sc
    fails = [r for r in results if r.status == kernel.FAIL]
    warns = [r for r in results if r.status == kernel.WARN]
    score = round(sum(per_item.values()) / len(per_item), 1) if per_item else 100.0
    return {"score": score, "status": "BLOCKED" if fails else "OK", "fails": len(fails), "warnings": len(warns),
            "blocking": fails, "per_item": per_item}
