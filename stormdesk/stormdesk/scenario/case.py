"""Case run: the MCI storm solved step by step by the agents, through the approval gate.

Replays the keynote timeline (table `timeline`). Each event wakes the Orchestrator, which runs the
catalog tasks of the affected agents in dependency order (maintenance → aircraft → crew → passengers →
compliance → communications). Agent logic here is deterministic (heuristics over the database); in live
mode the LLM agents explain and negotiate these same proposals. Every action goes through the gate.

Human decisions are SIMULATED: the named approver accepts the recommended option unless a rule below says
otherwise. They are labelled as simulated in every output.

Run: python -m stormdesk.scenario.case   → reports/CASE_RUN.md and reports/case_run.json
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field

import pandas as pd

from stormdesk import config
from stormdesk.adapters.base import ClassFilesAdapter
from stormdesk.rules import kernel
from stormdesk.scoring import engine
from stormdesk.solvers import aircraft as solve_aircraft
from stormdesk.solvers import first_wave as first_wave_solver
from stormdesk.solvers import hotels as hotel_solver
from stormdesk.solvers import passengers as passenger_solver
from stormdesk.workflow import catalog as C
from stormdesk.workflow import gate as G

D2, D3 = config.DAY2.isoformat(), config.DAY3.isoformat()
COSTS = config.COSTS
TABLES = ("flights", "aircraft", "aircraft_legs", "crews", "crew_duty", "reserves", "later_capacity", "hotels",
          "passengers", "day3_schedule", "timeline", "network")

# Playbook thresholds come from the carrier pack (STORMDESK defaults until validated with the carrier)
PB = config.PLAYBOOK
PROACTIVE_CANCEL_CONFIDENCE = PB.proactive_cancel_confidence
GS_EXPECTED_DELAY_MIN = PB.ground_stop_expected_delay_min
GDP_EXPECTED_DELAY_MIN = PB.gdp_expected_delay_min
FIRST_WAVE_BY = f"{D3}T{PB.first_wave_by}"
RESERVE_REPORT_LEAD_MIN = PB.reserve_report_lead_min
FUEL_APPROACH_MIN = 15                # ASSUMPTION: approach and landing allowance for diversion reach


def _ts(s: str) -> pd.Timestamp:
    return pd.Timestamp(s)


def _iso(t: pd.Timestamp) -> str:
    return t.strftime("%Y-%m-%dT%H:%M")


def _plus(iso: str, minutes: float) -> str:
    return _iso(_ts(iso) + pd.Timedelta(minutes=minutes))


def _dep(hhmm: str) -> str:
    return f"{D2}T{hhmm}"


def _miles(a: str, b: str) -> float:
    from math import asin, cos, radians, sin, sqrt
    (la1, lo1), (la2, lo2) = config.AIRPORTS[a], config.AIRPORTS[b]
    h = sin(radians(la2 - la1) / 2) ** 2 + cos(radians(la1)) * cos(radians(la2)) * sin(radians(lo2 - lo1) / 2) ** 2
    return 3958.8 * 2 * asin(sqrt(h))


def _count_people(field: str) -> int:
    return len([p for p in str(field).replace(",", "/").split("/") if p.strip()])


@dataclass
class Step:
    n: int
    time: str
    level: str
    event_id: str
    event: str
    agent: str
    task_id: str
    task: str
    tier: str
    status: str
    approver: str | None
    decision: str
    detail: str
    numbers: dict = field(default_factory=dict)


class Case:
    def __init__(self):
        src = ClassFilesAdapter()
        self.t = {n: src.table(n) for n in TABLES}
        self.f = self.t["flights"].set_index("flight_id")
        self.ac = self.t["aircraft"].set_index("aircraft_id")
        self.cd = self.t["crew_duty"].set_index("crew_id")
        self.crews = self.t["crews"].set_index("crew_id")
        self.legs = self.t["aircraft_legs"]
        self.tasks = {t.id: t for t in C.TASKS}
        self.roles = {r.key: r.title for r in C.ROLES}
        self.gate = G.Gate()
        self.level, self.now, self.event_id, self.event = "watch", "", "", ""
        self.cancelled: dict[str, str] = {}       # flight -> reason
        self.must_go: dict[str, dict] = {}        # aircraft -> maintenance constraint
        self.reserve_for: dict[str, str] = {}     # flight -> FA reserve team
        self.pilot_reserve_for: dict[str, str] = {}
        self.released: dict[str, str] = {}        # crew -> time released from duty
        self.room_plan: dict = {}
        self.diverted: set[str] = set()           # aircraft that diverted away from MCI
        self.gs_start: str | None = None
        self.scores = None
        self.options: list[dict] = []
        self.cost_ledger: list[dict] = []
        self.steps: list[Step] = []
        self.open_seats = {r.flight_id: int(r.seats - r.booked) for r in self.t['flights'].itertuples()}
        self.later_left = self.t['later_capacity'].set_index('dest').open_seats_later.astype(int).to_dict()
        self.pax_results: list[dict] = []
        self.snapshots: list[dict] = []
        self.ramp_open = True
        self.first_wave: dict = {}

    # ---------------------------------------------------------------- plumbing
    def act(self, task_id: str, detail: str, numbers: dict | None = None, deadline_min: int = 30,
            approve: bool = True, reason: str = "accepts the recommendation", decide_after: int = 5) -> G.Request:
        """Submit a catalog task through the gate; for T2, simulate the named human's decision."""
        task = self.tasks[task_id]
        deadline = _plus(self.now, deadline_min) if task.tier == C.T2 else None
        req = self.gate.submit(task_id, task.agent, {"detail": detail}, self.gate.state_version, self.now, deadline)
        decision = {"EXECUTED": "automatic", "REFUSED": f"human only: {self.roles.get(task.approver, '')}"}.get(req.status, "")
        if req.status == G.PENDING:
            req = self.gate.decide(req.id, approve, task.approver, f"SIMULATED: {reason}", _plus(self.now, decide_after))
            decision = f"{'Approved' if approve else 'Rejected'} by {self.roles[task.approver]} (simulated): {reason}"
        self.steps.append(Step(len(self.steps) + 1, self.now, self.level, self.event_id, self.event, task.agent,
                               task_id, task.name, task.tier, req.status, task.approver, decision, detail, numbers or {}))
        return req

    def future(self, after: str | None = None) -> pd.DataFrame:
        """Departures not yet gone and not cancelled."""
        after = after or self.now
        f = self.t["flights"]
        keep = f.dep_time.map(_dep) > after
        return f[keep & ~f.flight_id.isin(self.cancelled)]

    def rescore(self, confidence: float) -> pd.DataFrame:
        self.scores = engine.flight_scores(self.t, now_iso=self.now, forecast_confidence=confidence).set_index("flight_id")
        return self.scores

    def crew_rules(self, flight_ids, delay_min: int) -> list[kernel.RuleResult]:
        """Safety kernel on a set of operated flights with a uniform expected delay; reserves applied."""
        out = []
        mci = self.legs[self.legs.kind == "mci_departure"].set_index("linked_mci_flight")
        res = self.t["reserves"].set_index("reserve_id")
        for fid in flight_ids:
            r, leg = self.f.loc[fid], mci.loc[fid]
            crew = self.cd.loc[r.crew_id]
            block_h = leg.block_min / 60
            report = int(crew.pilot_report_time[11:13]) * 100 + int(crew.pilot_report_time[14:16])
            if fid in self.pilot_reserve_for:
                pil = kernel.check_pilots(r.crew_id, float(res.loc[self.pilot_reserve_for[fid], "duty_hours"]), 1200, 1,
                                          delay_min=delay_min, remaining_block_h=block_h)
            else:
                pil = kernel.check_pilots(r.crew_id, float(crew.pilot_duty_left_at_dep_h), report, int(crew.segments_planned),
                                          delay_min=delay_min, remaining_block_h=block_h)
            fa_left = float(res.loc[self.reserve_for[fid], "duty_hours"]) if fid in self.reserve_for else float(crew.fa_duty_left_at_dep_h)
            fa = kernel.check_flight_attendants(r.crew_id, fa_left, delay_min, block_h)
            end = _plus(leg.arr_time, delay_min)
            mx = kernel.check_maintenance(r.aircraft_id, self.ac.loc[r.aircraft_id, "mx_deadline"],
                                          self.ac.loc[r.aircraft_id, "mx_status"], end, self.now)
            um = kernel.check_minors(fid, int(r.um), bool(r.is_international), diversion_risk=delay_min > 0)
            for x in (pil, fa, mx, um):
                x.data["flight_id"] = fid
                out.append(x)
        return out

    def cancel(self, fids, reason: str) -> None:
        for fid in fids:
            self.cancelled.setdefault(fid, reason)
            self.released.setdefault(self.f.loc[fid, "crew_id"], self.now)

    # ---------------------------------------------------------------- agent skills
    def maintenance_deadlines(self) -> pd.DataFrame:
        """MX-01/02: aircraft whose deadline falls before tomorrow's first wave. Trapped risk if the MCI departure is in the
        storm window, or if the aircraft is scheduled back at MCI (not a hangar base) before its deadline."""
        mci = self.legs[self.legs.kind == "mci_departure"].set_index("aircraft_id")
        back = self.legs[self.legs.kind == "return_to_mci"].set_index("aircraft_id").arr_time.to_dict()
        rows = []
        for aid, a in self.ac.iterrows():
            if a.mx_deadline > FIRST_WAVE_BY:
                continue
            leg = mci.loc[aid]
            fid = leg.linked_mci_flight
            must_dep = min(_ts(a.mx_deadline) - pd.Timedelta(minutes=int(leg.block_min)), _ts(_dep(config.STORM_WINDOW[0])))
            in_window = self.f.loc[fid, "dep_time"] >= config.STORM_WINDOW[0]
            returns_first = aid in back and back[aid] <= a.mx_deadline
            rows.append({"aircraft_id": aid, "flight_id": fid, "dep": self.f.loc[fid, "dep_time"], "dest": leg.dest,
                         "deadline": a.mx_deadline, "status": a.mx_status, "dest_is_hangar_base": leg.dest in config.HANGAR_BASES,
                         "returns_to_mci_before_deadline": returns_first, "trapped_risk": in_window or returns_first,
                         "must_depart_by": _iso(must_dep)})
        return pd.DataFrame(rows)

    def reaccommodate(self, fids) -> dict:
        """CS-01/03: passenger solver (vulnerable first). Seats and the later-flight pool are consumed across events."""
        fids = [f for f in fids if f in self.f.index]
        fut = self.future()
        fut = fut[~fut.flight_id.isin(fids)]
        targets = pd.DataFrame({"flight_id": fut.flight_id, "dest": fut.dest, "dep_time": fut.dep_time,
                                "open_seats": fut.flight_id.map(self.open_seats).fillna(0).astype(int)})
        res = passenger_solver.reaccommodate(self.t["passengers"], fids, targets, dict(self.later_left),
                                             self.f.dest.to_dict())
        for fid, n in res.get("seats_used", {}).items():
            self.open_seats[fid] = self.open_seats.get(fid, 0) - n
        for r in res["by_flight"]:
            self.later_left[r["dest"]] = self.later_left.get(r["dest"], 0) - r["later_flights"]
        self.pax_results.append(res)
        return res

    def _probe(self, fids, delay_min: int) -> dict[str, dict]:
        """Crew and aircraft status per flight under a delay, with reserves already assigned applied."""
        out = {}
        for r in self.crew_rules(fids, delay_min):
            d = out.setdefault(r.data["flight_id"], {"pilots_ok": True, "fas_ok": True, "mx_ok": True})
            if r.status == kernel.FAIL and r.rule_id in ("R1", "R6", "R27"):
                d[{"R1": "pilots_ok", "R6": "fas_ok", "R27": "mx_ok"}[r.rule_id]] = False
        return out

    def _reserve_inputs(self, fids, delay_min: int) -> list:
        used = set(self.reserve_for.values()) | set(self.pilot_reserve_for.values())
        mci = self.legs[self.legs.kind == "mci_departure"].set_index("linked_mci_flight")
        out = []
        for _, r in self.t["reserves"].iterrows():
            if r.reserve_id in used:
                continue
            ok = []
            for fid in fids:
                dep = _dep(self.f.loc[fid, "dep_time"])
                need_h = (mci.loc[fid, "block_min"] + delay_min) / 60 + 1
                arrival = _plus(mci.loc[fid, "arr_time"], delay_min)
                if (_dep(r.available_time) <= _plus(dep, -RESERVE_REPORT_LEAD_MIN) and r.duty_hours >= need_h
                        and not (r.constraint == "Late-night restriction" and arrival[11:] > "23:00")):
                    ok.append(fid)
            out.append(solve_aircraft.ReserveIn(r.reserve_id, "FA" if r.resource_type.startswith("FA") else "Pilot",
                                                frozenset(ok)))
        return out

    def plan_flights(self, fids, delay_min: int, risk_aversion: float, must_cancel=(), crews_matter: bool = True) -> dict:
        """AR-01 + SC-02 in one model: which flights operate and which reserves cover them (integrated recovery)."""
        fids = list(fids)
        probe = self._probe(fids, delay_min) if crews_matter else {}
        must_operate = {fid for fid in fids if self.f.loc[fid, "aircraft_id"] in self.must_go
                        and self.must_go[self.f.loc[fid, "aircraft_id"]]["dest_is_hangar_base"]}
        flights = []
        for fid in fids:
            pr = probe.get(fid, {"pilots_ok": True, "fas_ok": True, "mx_ok": True})
            s = self.scores.loc[fid]
            flights.append(solve_aircraft.FlightIn(fid, int(self.f.loc[fid, "booked"]), float(s.FPS), float(s.FRS),
                                                   pr["pilots_ok"], pr["fas_ok"],
                                                   must_cancel=fid in set(must_cancel) or not pr["mx_ok"],
                                                   must_operate=fid in must_operate))
        reserves = self._reserve_inputs(fids, delay_min) if crews_matter else []
        return solve_aircraft.plan_operations(flights, reserves, risk_aversion)

    def crew_room_count(self, fids) -> int:
        """Rooms for crews whose flights are cancelled; the dataset flag `hotel_if_cancelled` says which crews need one
        (13 crews are listed as MCI-based, a conflict with reality that the Data Steward logs)."""
        crews = {self.f.loc[fid, "crew_id"] for fid in fids}
        return int(sum(self.crew_size(c) for c in crews if int(self.crews.loc[c, "hotel_if_cancelled"]) == 1))

    def aircraft_positions(self, held_after: str) -> dict[str, tuple[str, str]]:
        """Where each aircraft ends the day: legs into MCI that would land after `held_after` stay at their origin
        (ground stop); a cancelled MCI departure keeps the aircraft where it is. Returns aircraft -> (station, last arrival)."""
        pos = {}
        for aid, legs in self.legs.sort_values("dep_time").groupby("aircraft_id"):
            here, last = None, ""
            for _, l in legs.iterrows():
                here = here or l.origin
                if l.kind == "mci_departure" and l.linked_mci_flight in self.cancelled:
                    break
                if l.dest == "MCI" and l.arr_time > held_after:
                    break
                here, last = l.dest, l.arr_time
            pos[aid] = (here, last)
        return pos

    def diversion_options(self, payload: dict) -> list[dict]:
        """AR-05: ranked, advisory. Reachable with the fuel left at the block speed, crew base and hangar base preferred."""
        reach_mi = max(0, payload["fuel_min"] - FUEL_APPROACH_MIN) / 60 * config.BLOCK_SPEED_KT * 1.15
        out = []
        for apt in config.DIVERSION_CANDIDATES:
            d = _miles("MCI", apt)
            out.append({"airport": apt, "miles_from_mci": round(d), "reachable": d <= reach_mi,
                        "crew_base": apt in config.REAL_CREW_BASES, "hangar_base": apt in config.HANGAR_BASES})
        return sorted(out, key=lambda x: (not x["reachable"], not x["crew_base"], x["miles_from_mci"]))

    def crew_size(self, crew_id: str) -> int:
        """Pilots are listed 'P01A / P01B'; flight attendants as a range 'FA01A-D' (4 people)."""
        fa = str(self.crews.loc[crew_id, "flight_attendants"])
        n_fa = ord(fa[-1]) - ord(fa[-3]) + 1 if "-" in fa else _count_people(fa)
        return _count_people(self.crews.loc[crew_id, "pilots"]) + n_fa

    def rooms(self) -> dict:
        """SC-04 + CS-04: hotel solver. Crew first, then unprotected minors and wheelchair passengers, then the rest."""
        crew_rooms = self.crew_room_count(self.cancelled)
        pax_rooms = int(self.f.loc[list(self.cancelled), "hotel_rooms_est"].sum()) if self.cancelled else 0
        vuln = 0
        for res in self.pax_results:
            for cls in ("um", "wheelchair"):
                c = res.get("by_class", {}).get(cls, {"pax": 0, "protected": 0})
                vuln += c["pax"] - c["protected"]
        vuln = min(vuln, pax_rooms)
        plan = hotel_solver.allocate({"crew": crew_rooms, "vulnerable": vuln, "other": pax_rooms - vuln}, self.t["hotels"])
        return {"crew_rooms": crew_rooms, "crew_unhoused": plan["shortfall"]["crew"], "pax_rooms_needed": pax_rooms,
                "vulnerable_rooms_needed": vuln, "vulnerable_unhoused": plan["shortfall"]["vulnerable"],
                "inventory": plan["inventory"], "pax_rooms_available": plan["housed"]["vulnerable"] + plan["housed"]["other"],
                "pax_shortfall": plan["shortfall"]["vulnerable"] + plan["shortfall"]["other"],
                "crew_hotels": plan["allocation"]["crew"], "over_contract_hotels": plan["over_contract_crew_hotels"],
                "allocation": plan["allocation"]}

    def option_metrics(self, name: str, base_cancel: list[str], delay_min: int, risk_aversion: float | None = None,
                       solve: bool = True) -> dict:
        """One COO option. With `solve`, the integrated solver decides what else to cancel and which reserves to use;
        without it the option is evaluated as given (e.g. 'wait it out')."""
        fut = list(self.future().flight_id)
        fa_add, pil_add, why = {}, {}, {}
        cancel = list(base_cancel)
        if solve:
            lam = config.PLAYBOOK.risk_aversion if risk_aversion is None else risk_aversion
            plan = self.plan_flights(fut, delay_min, lam, must_cancel=base_cancel)
            cancel, fa_add, pil_add, why = plan["cancel"], plan["fa_reserves"], plan["pilot_reserves"], plan["why_cancel"]
        saved = dict(self.reserve_for), dict(self.pilot_reserve_for)
        self.reserve_for.update(fa_add)
        self.pilot_reserve_for.update(pil_add)
        operated = [x for x in fut if x not in cancel]
        results = self.crew_rules(operated, delay_min)
        self.reserve_for, self.pilot_reserve_for = saved
        pcs = engine.plan_compliance_score(results)
        open_saved, later_saved, pax_saved = dict(self.open_seats), dict(self.later_left), list(self.pax_results)
        pax = self.reaccommodate(cancel)                      # evaluate without consuming capacity
        self.open_seats, self.later_left, self.pax_results = open_saved, later_saved, pax_saved
        fares = self.t["passengers"]
        refund_cap = float(fares[fares.flight_id.isin(cancel)].fare_usd.sum())
        crew_rooms = self.crew_room_count(cancel)
        op = self.f.loc[operated]
        delay_cost = len(operated) * delay_min * COSTS["block_minute_usd"]
        return {"option": name, "cancelled": len(cancel), "operated": len(operated), "expected_delay_min": delay_min,
                "fa_reserves": fa_add, "pilot_reserves": pil_add, "why_cancel": why,
                "pax_on_cancelled": pax["pax"], "pax_unprotected": pax["unprotected"],
                "pax_delay_hours": round(float(op.booked.sum()) * delay_min / 60),
                "pcs": pcs["score"], "pcs_status": pcs["status"], "fails": pcs["fails"],
                "fail_detail": sorted({f"{r.data['flight_id']} {r.rule_id}" for r in pcs["blocking"]}),
                "crew_rooms": crew_rooms, "cost_delay_usd": round(delay_cost),
                "cost_crew_hotels_usd": round(crew_rooms * COSTS["crew_hotel_usd"]),
                "refund_exposure_max_usd": round(refund_cap), "cancel_list": cancel}

    # ---------------------------------------------------------------- the run
    def run(self) -> "Case":
        for _, e in self.t["timeline"].iterrows():
            self.now, self.event_id, self.event = e.time, e.event_id, e.summary
            payload = json.loads(e.payload) if isinstance(e.payload, str) else (e.payload or {})
            getattr(self, f"on_{e.kind}")(payload)
            self.snapshots.append(self.snapshot())
        return self

    def wake(self, level: str | None, detail: str) -> None:
        if level and level != self.level:
            self.level = level
        lv = next(l for l in C.LEVELS if l.key == self.level)
        self.act("OR-01", f"{self.event}. Level {lv.number} ({lv.name}); cycle every {lv.heartbeat_min} min. {detail}",
                 {"level": lv.number})

    def on_forecast(self, p: dict) -> None:
        conf = float(p["confidence"])
        self.wake("watch", f"Forecast confidence {conf:.0%}, window {p['window']}.")
        s = self.rescore(conf)
        fut = s.loc[s.index.isin(self.future().flight_id)]
        q = fut.quadrant.value_counts().to_dict()
        self.act("CP-01", f"Scored {len(fut)} remaining departures at {conf:.0%} confidence.", q)
        base = engine.plan_compliance_score(self.crew_rules(list(fut.index), 0 if conf < 0.9 else 60))
        self.act("CP-02", f"Current plan scores {base['score']} ({base['status']}): {base['fails']} blocking violations, "
                          f"{base['warnings']} warnings.", {"pcs": base["score"], "fails": base["fails"]})

        if self.event_id == "E01":
            mx = self.maintenance_deadlines()
            trapped = mx[mx.trapped_risk]
            self.must_go = {r.aircraft_id: r.to_dict() for _, r in trapped.iterrows()}
            self.act("MX-01", f"{len(mx)} aircraft have a maintenance deadline before Thursday 05:00. "
                              f"{len(mx) - len(trapped)} leave MCI before the storm window and are safe.",
                     {"deadline_aircraft": len(mx)})
            self.act("MX-02", "Trapped-at-MCI risk: " + ", ".join(
                f"{r.aircraft_id} ({r.flight_id} {r.dep}→{r.dest}{', hangar base' if r.dest_is_hangar_base else ''}; deadline "
                f"{r.deadline[5:]}{'; back at MCI before it' if r.returns_to_mci_before_deadline else ''})"
                for _, r in trapped.iterrows()) + ". Rule: the maintenance deadline wins.", {"trapped_risk": len(trapped)})
            back = trapped[trapped.returns_to_mci_before_deadline]
            if not back.empty:
                self.act("MX-04", f"{', '.join(back.aircraft_id)} are scheduled back at MCI, which is not a hangar base, before "
                                  "their deadline. Swap them tomorrow onto a rotation that ends at a hangar base, or send a "
                                  "maintenance team to MCI.", {"aircraft": len(back)}, deadline_min=120)
            intl_um = self.t["flights"].query("is_international == 1 and um > 0")
            for _, r in intl_um.iterrows():
                self.act("CS-08", f"{r.flight_id} to {r.dest} carries {r.um} unaccompanied minors; Southwest does not accept "
                                  "minors on international flights (R21). Plan: do not board them; a human agent calls each "
                                  "guardian and rebooks with an adult or refunds.", {"flight": r.flight_id, "um": int(r.um)},
                         deadline_min=60)
            self.act("SC-01", f"Crew countdown at the current forecast: {int((s.rule_fa == 'FAIL').sum())} flight-attendant "
                              f"teams and {int((s.rule_pilots == 'FAIL').sum())} pilot pairs would exceed duty; "
                              f"{int((s.rule_pilots == 'WARN').sum())} pilot pairs need the 2-hour extension.",
                     {"fa_fail": int((s.rule_fa == "FAIL").sum()), "pilot_warn": int((s.rule_pilots == "WARN").sum())})
            self.act("LG-01", "Missing input: fuel inventory at MCI and the diversion airports is not in the class files. "
                              "Escalated: ask the fuel consortium for tank levels before 11:00 tomorrow.", {"missing_inputs": 1})
            self.act("OR-05", "Sitrep: storm likely tomorrow 11:00-19:00 (50%). Six aircraft could be trapped past their "
                              "maintenance deadline. Two minors are booked on Cancún. No action on flights yet.")

        if self.event_id == "E02" and conf >= PROACTIVE_CANCEL_CONFIDENCE:
            cand = list(fut[fut.window != "outside"].index)
            lam = config.PLAYBOOK.risk_aversion
            plan = self.plan_flights(cand, 0, lam, crews_matter=False)      # crews are fixed tomorrow morning (E03)
            cancel = plan["cancel"]
            keep = [fid for fid in cand if fid not in cancel and fut.loc[fid, "quadrant"] == "CONSOLIDATE_OR_CANCEL"]
            round_trips = set(self.legs[self.legs.kind == "return_to_mci"].linked_mci_flight)
            self.act("AR-01", f"Proactive plan for tomorrow (integrated solver, risk aversion {lam:g}): of {len(cand)} flights "
                              f"inside or near the storm window, cancel {len(cancel)}: {', '.join(cancel)} "
                              f"({sum(1 for x in cancel if x in round_trips)} round trips, so those aircraft stay at MCI for "
                              f"Thursday). Kept although high risk: {', '.join(keep) or 'none'} (aircraft must reach a hangar "
                              "base, or priority outweighs risk).", {"cancel": len(cancel), "kept_high_risk": len(keep),
                                                                     "pax_on_cancelled": plan["pax_on_cancelled"]},
                     deadline_min=60)
            self.cancel(cancel, "proactive (Day 1 evening)")
            pax = self.reaccommodate(cancel)
            self.act("CS-01", f"{pax['pax']} passengers on the cancelled flights: {pax['consolidated']} fit on other flights to "
                              f"the same city, {pax['later_flights']} on later flights, {pax['unprotected']} have no seat "
                              f"tomorrow yet.", {k: pax[k] for k in ("pax", "consolidated", "later_flights", "unprotected")})
            self.act("CS-03", "Bulk rebooking of the cancelled flights into the seats found above, sent as offers; each "
                              "passenger can accept, pick another flight, or take a refund.", {"pax": pax["pax"]}, deadline_min=30)
            self.act("CP-03", "Cause: weather (uncontrollable). Passengers get rebooking or a refund on request; meals and "
                              "hotels are not owed, but discounted hotel rates are offered (R17, R19).")
            self.act("CO-01", "Drafts: passenger notices for the cancelled flights; crew and station notices; vendor "
                              "schedule changes for catering and fuel.")
            self.act("CO-02", "Every draft matches plan version " + str(self.gate.state_version) + ".")
            self.act("CO-03", f"Send notices for {len(cancel)} cancellations tonight, more than 12 h before departure.",
                     {"messages": len(cancel)}, deadline_min=30)
            self.act("LG-02", f"Catering and provisioning: remove {len(cancel)} departures from tomorrow's load plan.",
                     {"flights": len(cancel)}, deadline_min=120)

        if self.event_id == "E03":
            fut = s.loc[s.index.isin(self.future().flight_id)]
            probe = self._probe(list(fut.index), GDP_EXPECTED_DELAY_MIN)
            at_risk = sorted(f for f, d in probe.items() if not d["fas_ok"] or not d["pilots_ok"])
            plan = self.plan_flights(list(fut.index), GDP_EXPECTED_DELAY_MIN, 0.0)   # fix crews only; no risk-based cuts now
            given = {**plan["fa_reserves"], **plan["pilot_reserves"]}
            unfixed = [f for f in plan["cancel"] if f in at_risk]
            self.act("SC-01", f"With the storm now 90% likely and a {GDP_EXPECTED_DELAY_MIN}-min expected delay: {len(at_risk)} "
                              f"crews would exceed their duty limit ({', '.join(at_risk)}). Pilots: "
                              f"{int((fut.rule_pilots == 'WARN').sum())} pairs need the extension, which is the captain's call.",
                     {"crews_at_risk": len(at_risk)})
            self.act("SC-02", "Reserves chosen by the integrated solver (most passengers protected, fewest reserves used): "
                     + "; ".join(f"{k} ← {v}" for k, v in given.items())
                     + (f". No legal reserve for {', '.join(unfixed)}." if unfixed else "."),
                     {"covered": len(given), "uncovered": len(unfixed)}, deadline_min=60)
            self.reserve_for.update(plan["fa_reserves"])
            self.pilot_reserve_for.update(plan["pilot_reserves"])
            self.act("SC-03", f"Assignments pushed to {len(given)} reserve teams; all acknowledged within 15 min (simulated).",
                     {"assignments": len(given)}, deadline_min=15)
            if unfixed:
                self.act("AR-01", f"Crew cannot be covered for {', '.join(unfixed)}: consolidate or cancel now, before crews report.",
                         {"cancel": len(unfixed)}, deadline_min=60)
                self.cancel(unfixed, "no legal crew (Day 2 morning)")
                pax = self.reaccommodate(unfixed)
                self.act("CS-03", f"Rebook {pax['pax']} passengers: {pax['consolidated']} consolidated, {pax['later_flights']} "
                                  f"on later flights, {pax['unprotected']} unprotected.", {"pax": pax["pax"]})
            self.act("LE-03", "Reserve call-outs checked against the flight-attendant contract: no issue found in the data "
                              "available (contract rules are not in the class files).")
            returns = self.legs[self.legs.kind == "return_to_mci"]
            late = returns[returns.arr_time >= _dep(config.STORM_WINDOW[0])]
            self.act("OR-05", f"Sitrep: Thursday's first wave needs {int(self.t['day3_schedule'].first_wave.sum())} aircraft at MCI "
                              f"by 05:00. Of the {len(returns)} aircraft scheduled to return tonight, {len(late)} land inside or "
                              "after the storm window and may be held away by a ground stop. Watch item for the closure plan.",
                     {"returns": len(returns), "returns_at_risk": len(late)})

    def on_atc(self, p: dict) -> None:
        if "avg_inbound_delay_min" in p:
            d = int(p["avg_inbound_delay_min"])
            soon = self.future()
            soon = soon[soon.dep_time.map(_dep) <= _plus(self.now, 120)]
            self.wake(None, f"Arrival rate cut; inbound delay {d} min.")
            self.act("CO-03", f"Delay notices within 30 min (14 CFR 259.8) for {len(soon)} departures in the next 2 h, "
                              f"{int(soon.booked.sum())} passengers.", {"flights": len(soon), "pax": int(soon.booked.sum())},
                     deadline_min=30)
        else:
            self.wake(None, "No action: watch for traffic-management initiatives.")

    def on_weather(self, p: dict) -> None:
        self.wake(None, f"Cells {p['cell_distance_mi']} mi west.")
        self.act("OR-05", f"Sitrep: storm {p['cell_distance_mi']} mi away; departures still running"
                          + (f" (completion {p['departure_completion_pct']}%)." if "departure_completion_pct" in p else "."))

    def on_rumor(self, p: dict) -> None:
        self.wake(None, "Rumor detected.")
        self.act("CO-04", f"Correction to staff, airport partners and social channels: MCI is {p['verified_status']}; flights "
                          "are delayed, not cancelled airport-wide.", deadline_min=15)

    def on_lightning(self, p: dict) -> None:
        self.ramp_open = bool(p["ramp_open"])
        self.wake(None, "Ramp " + ("reopened." if p["ramp_open"] else "closed."))
        if p["ramp_open"]:
            self.act("CP-04", "Ramp open: no strikes within 5 mi for 15 min (R24). Fueling and loading resume.")
        else:
            st = kernel.ramp_status(p.get("radius_mi", 3), 0)
            self.act("CP-04", f"Ramp closed (R24); fueling stopped (R25). Tarmac clocks start for any boarded aircraft. "
                              f"Kernel: {st.status if hasattr(st, 'status') else st}.")
            self.act("CO-01", "Notice to ramp, fuel consortium and caterers: hold all ramp work until the all-clear.")

    def on_gdp(self, p: dict) -> None:
        self.wake("gdp", f"GDP average {p['avg_delay_min']} min, potential {p['potential_delay_min']} min.")
        s = self.rescore(0.95)
        inbound = self.legs[(self.legs.kind == "inbound") & self.legs.linked_mci_flight.isin(self.future().flight_id)]
        inbound = inbound[inbound.arr_time > self.now].copy()
        inbound["FPS"] = inbound.linked_mci_flight.map(s.FPS)
        top = inbound.sort_values("FPS", ascending=False).head(5)
        self.act("AR-02", f"Slot substitution: {len(inbound)} inbound Southwest arrivals hold EDCTs. Give the earliest slots "
                          "to aircraft that turn into the most important departures: " + ", ".join(
                              f"{r.aircraft_id}→{r.linked_mci_flight} (FPS {r.FPS:.0f})" for _, r in top.iterrows()) + ".",
                 {"inbound": len(inbound)}, deadline_min=20)
        fut = self.future()
        self.act("CS-01", f"{len(fut)} departures remain, {int(fut.booked.sum())} passengers; expected delay "
                          f"{p['potential_delay_min']} min.", {"flights": len(fut), "pax": int(fut.booked.sum())})
        self.act("CO-03", f"Delay notices for every departure with an EDCT-driven delay of 30 min or more ({len(fut)} flights).",
                 {"flights": len(fut)}, deadline_min=30)

    def on_ground_stop(self, p: dict) -> None:
        poe = p["probability_of_extension"]
        self.gs_start = self.gs_start or self.now
        self.wake("ground_stop", f"Probability of extension {poe}.")
        if poe == "Medium":
            self.act("CP-04", "Clocks: crew duty counting down on every delayed crew; 30-min notification clock started for all "
                              "departures; tarmac clock for aircraft held at gates with passengers aboard.")
            return
        # POE High: move to the closure plan (Level 3 preparation)
        rest = list(self.future().flight_id)
        self.act("OR-06", f"Ground stop extended, extension now likely. Recommend the closure plan: cancel the remaining "
                          f"{len(rest)} departures today so crews can rest for Thursday's first wave.",
                 {"cancel": len(rest)}, deadline_min=30)
        self.act("AR-01", f"Cancel {len(rest)} remaining departures: {', '.join(rest)}.", {"cancel": len(rest)}, deadline_min=20)
        self.cancel(rest, "closure plan (ground stop extended)")
        pax = self.reaccommodate(rest)
        self.act("CS-03", f"{pax['pax']} more passengers to rebook: {pax['later_flights']} on later flights, "
                          f"{pax['unprotected']} need Thursday seats, ground transport or a refund.",
                 {k: pax[k] for k in ("pax", "later_flights", "unprotected")})
        rm = self.rooms()
        self.room_plan = rm
        self.act("SC-04", f"Crews overnighting at MCI need {rm['crew_rooms']} rooms (MCI is not a crew base).",
                 {"crew_rooms": rm["crew_rooms"]})
        self.act("CS-04", f"Hold {rm['crew_rooms'] - rm['crew_unhoused']} rooms for crews first, closest hotels "
                          f"({', '.join(f'{k}:{v}' for k, v in rm['crew_hotels'].items())}). "
                          f"{rm['pax_rooms_available']} rooms left for {rm['pax_rooms_needed']} passenger rooms needed; "
                          f"shortfall {rm['pax_shortfall']}. Order: minors with escorts, assisted passengers, then others.",
                 {k: rm[k] for k in ("crew_rooms", "pax_rooms_needed", "pax_rooms_available", "pax_shortfall")})
        if rm["over_contract_hotels"]:
            self.act("CS-05", f"Crew rooms at {', '.join(rm['over_contract_hotels'])} cost more than the contracted rate.",
                     deadline_min=60)
        cost = rm["crew_rooms"] * COSTS["crew_hotel_usd"]
        self.cost_ledger.append({"time": self.now, "item": "crew hotels", "usd": cost})
        self.act("FI-02", f"Crew hotel spend {cost:,.0f} USD at the assumed crew rate; above-contract rooms flagged.",
                 {"usd": cost})
        self.act("FI-03", "Approve the crew-hotel spend and the above-contract rooms.", deadline_min=60)
        released_ok = [c for c, t in self.released.items() if _plus(t, 600) <= _plus(FIRST_WAVE_BY, -60)]
        self.act("SC-05", f"Station staffing: release ramp and gate shifts not needed tonight; keep customer service and "
                          f"bag-room staff for rebooking and bags. {len(released_ok)} crews already released can be legal "
                          "for the first wave.", deadline_min=60)
        self.act("CO-01", "Drafts for all audiences: cancellation notices, crew hotel assignments, vendor stand-downs, "
                          "airport operations update.")
        self.act("CO-02", f"Every draft matches plan version {self.gate.state_version}.")
        self.act("CO-03", "Send all messages.", deadline_min=30)

    def on_airborne(self, p: dict) -> None:
        self.wake(None, f"{p['aircraft_id']} airborne from {p['origin']} with {p['fuel_min']} min of hold/diversion fuel.")
        opts = self.diversion_options(p)
        reach = [o for o in opts if o["reachable"]]
        self.act("AR-05", f"{p['aircraft_id']}: ranked diversion list for dispatch: " + ", ".join(
            f"{o['airport']} {o['miles_from_mci']} mi" + (" (crew base)" if o["crew_base"] else "") for o in reach[:4])
                 + ". Weather at each must be checked by the dispatcher. Hold at MCI only if the ramp is expected to reopen "
                   "within the fuel window.", {"reachable": len(reach)})
        self.act("AR-06", "Decision to hold or divert, and where: dispatcher + captain.")
        self.diverted.add(p["aircraft_id"])
        nxt = [x for x in self.t["flights"].query("aircraft_id == @p['aircraft_id']").flight_id if x not in self.cancelled]
        already = [x for x in self.t["flights"].query("aircraft_id == @p['aircraft_id']").flight_id if x in self.cancelled]
        freed = [self.reserve_for.pop(x) for x in nxt if x in self.reserve_for]
        if nxt:
            self.act("AR-03", f"{p['aircraft_id']} will not be at MCI for {', '.join(nxt)}: swap another aircraft or cancel in the "
                              "next plan." + (f" Reserve team {', '.join(freed)} released back to the pool." if freed else ""),
                     deadline_min=20)
        elif already:
            self.act("OR-05", f"{p['aircraft_id']}'s next departure {', '.join(already)} was already cancelled in the proactive "
                              "plan, so the diversion does not break today's schedule.")
        self.act("SC-01", f"{p['aircraft_id']} crew has {p['crew_duty_left_h']} h of duty left: enough to divert and wait "
                          "about 2-3 h, not enough to divert and then fly the next leg.", {"crew_left_h": p["crew_duty_left_h"]})
        self.act("CS-09", f"{p['wheelchair']} wheelchair passengers and {p['connecting']} connections on {p['aircraft_id']}: "
                          "agent at the diversion station meets the aircraft; connections rebooked from there.")

    def on_directive(self, p: dict) -> None:
        self.wake(None, "COO asks for a plan in 30 minutes.")
        s = self.rescore(0.95)
        fut = s.loc[s.index.isin(self.future().flight_id)]
        in_win = fut[fut.window.isin(["in_window", "edge"])]
        no_aircraft = [x for x in fut.index if self.f.loc[x, "aircraft_id"] in self.diverted]
        self.options = [
            self.option_metrics("A. Wait it out", no_aircraft, GS_EXPECTED_DELAY_MIN, solve=False),
            self.option_metrics("B. Targeted cancellations", no_aircraft, GDP_EXPECTED_DELAY_MIN),
            self.option_metrics("C. Shut down the window", sorted(set(in_win.index) | set(no_aircraft)),
                                GDP_EXPECTED_DELAY_MIN, risk_aversion=0.0),
        ]
        for o in self.options:
            self.act("FI-01", f"{o['option']}: delay cost {o['cost_delay_usd']:,} USD, crew hotels {o['cost_crew_hotels_usd']:,} "
                              f"USD, refund exposure up to {o['refund_exposure_max_usd']:,} USD.",
                     {k: o[k] for k in ("cost_delay_usd", "cost_crew_hotels_usd", "refund_exposure_max_usd")})
            self.act("CP-02", f"{o['option']}: compliance {o['pcs']} {o['pcs_status']}"
                              + (f" ({o['fails']} blocking: {', '.join(o['fail_detail'][:6])})" if o["fails"] else "") + ".",
                     {"pcs": o["pcs"], "fails": o["fails"]})
        self.act("LE-01", "Legal scan: refunds on request for every cancellation (14 CFR 260); minors on cancelled flights "
                          "need custody plans; no international diversion involved.")
        viable = [o for o in self.options if o["pcs_status"] != "BLOCKED"]
        best = min(viable, key=lambda o: (o["pax_on_cancelled"] + o["pax_unprotected"], o["cost_delay_usd"])) if viable else None
        self.act("OR-03", "Options for the COO (blocked options cannot be chosen): " + "; ".join(
            f"{o['option']}: {o['cancelled']} cancelled, {o['pax_on_cancelled']} pax affected, compliance {o['pcs']} "
            f"{o['pcs_status']}" for o in self.options) + (f". Recommended: {best['option']}." if best else "."))
        if best is None:
            return
        self.act("OR-04", f"COO decision on {best['option']} (expires 13:00, the 30-minute deadline).", deadline_min=30,
                 reason=f"chooses {best['option']}: safe, fewest passengers affected")
        self.act("AR-01", f"Execute {best['option']}: cancel {', '.join(best['cancel_list'])}.", {"cancel": best["cancelled"]},
                 deadline_min=15)
        self.cancel(best["cancel_list"], f"COO {best['option'][:1]} (ground stop)")
        if best["fa_reserves"] or best["pilot_reserves"]:
            self.act("SC-02", "Reserves for the chosen plan: " + "; ".join(
                f"{k} ← {v}" for k, v in {**best["fa_reserves"], **best["pilot_reserves"]}.items()) + ".", deadline_min=20)
            self.reserve_for.update(best["fa_reserves"])
            self.pilot_reserve_for.update(best["pilot_reserves"])
            self.act("SC-03", "Assignments pushed; acknowledgment required within 15 min.", deadline_min=15)
        pax = self.reaccommodate(best["cancel_list"])
        self.act("CS-03", f"Rebook {pax['pax']} passengers: {pax['consolidated']} consolidated, {pax['later_flights']} on "
                          f"later flights, {pax['unprotected']} unprotected.", {"pax": pax["pax"]})
        self.act("CO-03", "Send cancellation and delay notices for the new plan.", deadline_min=30)

    def on_closure_risk(self, p: dict) -> None:
        self.wake("closure_risk", f"{p['extra_hours']} h more, worst case {p['worst_case_hours']} h.")
        d3 = self.t["day3_schedule"].query("first_wave == 1")
        pos = self.aircraft_positions(held_after=self.gs_start or self.now)
        deadline_soon = {a for a in self.ac.index if self.ac.loc[a, "mx_deadline"] <= FIRST_WAVE_BY}
        at_mci = sorted(a for a, (st, _) in pos.items() if st == "MCI" and a not in self.diverted)
        mx_blocked = [a for a in at_mci if a in deadline_soon]
        usable = [a for a in at_mci if a not in mx_blocked]
        away_mx = [f"{a} at {pos[a][0]}{' (hangar base)' if pos[a][0] in config.HANGAR_BASES else ''}"
                   for a in sorted(deadline_soon) if pos[a][0] != "MCI"]
        crews_ok = [c for c, t in self.released.items() if _plus(t, 600) <= _plus(FIRST_WAVE_BY, -60)]
        self.act("MX-02", f"Aircraft on the ground at MCI tonight: {len(at_mci)} ({', '.join(at_mci)}). "
                          f"{len(mx_blocked)} pass their maintenance deadline before 05:00 at MCI"
                          + (f" ({', '.join(mx_blocked)})" if mx_blocked else "") + ". Deadline aircraft held at other "
                          f"stations: {', '.join(away_mx) or 'none'}; maintenance control at those stations takes them.",
                 {"at_mci": len(at_mci), "mx_blocked": len(mx_blocked), "mx_away": len(away_mx)})
        if mx_blocked:
            self.act("MX-04", f"Ferry {', '.join(mx_blocked)} to a hangar base at the first ramp opening, or bring a "
                              "maintenance team to MCI.", deadline_min=120)
            self.act("LG-03", "Parts and a maintenance team kit staged for MCI in case the ferry is not possible.",
                     deadline_min=120)
        fleet = []
        for a, (st, last) in pos.items():
            reason = ("maintenance deadline before the first wave" if a in deadline_soon else
                      "diverted" if a in self.diverted else
                      "station unknown" if st not in config.AIRPORTS else
                      "crew cannot rest 10 h" if st != "MCI" and last and _plus(last, 600) > f"{D3}T03:30" else "")
            fleet.append(first_wave_solver.AircraftIn(a, st, 0.0 if st == "MCI" else _miles(st, "MCI"), not reason, reason))
        fw = first_wave_solver.position(list(d3.flight_id), fleet)
        self.first_wave = fw
        moves = fw["positioning"]
        self.act("AR-07", f"Thursday first wave: {len(d3)} departures from 05:45. Covered from aircraft already at MCI: "
                          f"{fw['from_hub']}. Crews at MCI released early enough for 10 h rest: {len(crews_ok)}. "
                          + (f"Positioning plan (solver, fewest miles): {len(moves)} aircraft at first light, each with its "
                             "rested crew: " + ", ".join(f"{m['aircraft']} from {m['from']} ({m['miles']} mi)" for m in moves)
                             + f"; {fw['positioning_miles']:,} positioning miles." if moves else "Covered.")
                 + (f" Uncovered: {', '.join(fw['uncovered'])}." if fw["uncovered"] else ""),
                 {"needed": len(d3), "aircraft_at_mci": fw["from_hub"], "positioning": len(moves),
                  "positioning_miles": fw["positioning_miles"], "crews": len(crews_ok)},
                 deadline_min=120)
        usable = [None] * fw["covered"]
        stranded_um = int(self.f.loc[list(self.cancelled), "um"].sum())
        self.act("CS-08", f"{stranded_um} unaccompanied minors are on cancelled flights: each stays with a Southwest "
                          "employee or goes home with the guardian; none is left alone overnight (R22).",
                 {"um": stranded_um}, deadline_min=60)
        self.act("LE-02", "Counsel reviews the minor custody plan and the overnight terminal plan.", deadline_min=30)
        short = self.room_plan.get("pax_shortfall", 0)
        self.act("LG-04", f"About {short} passenger rooms short: cots, water and food in the terminal; vans to the "
                          "farther hotels while they last.", {"pax_without_room": short}, deadline_min=60)
        self.act("FI-04", f"Event cost so far: crew hotels {sum(x['usd'] for x in self.cost_ledger):,.0f} USD logged; "
                          "delay and refund exposure tracked per option.")
        self.act("CO-03", "Evening update to all audiences: closure risk, Thursday plan, hotel and terminal support.",
                 deadline_min=30)
        self.act("OR-05", f"Sitrep: {len(self.cancelled)} departures cancelled; first wave "
                          + ("covered." if len(usable) >= len(d3) and len(crews_ok) >= len(d3) else "short, recovery plan ready.")
                          + " Recovery (Level 4) starts when the FAA lifts the ground stop.")

    def snapshot(self) -> dict:
        """The whole picture after an event: what the Control Room, Insights and Replay pages show."""
        fut = self.future()
        totals = {k: sum(r[k] for r in self.pax_results) for k in ("pax", "consolidated", "later_flights", "unprotected")}
        by_class: dict[str, dict] = {}
        for r in self.pax_results:
            for c, v in r.get("by_class", {}).items():
                b = by_class.setdefault(c, {"pax": 0, "protected": 0})
                b["pax"] += v["pax"]
                b["protected"] += v["protected"]
        scores = []
        if self.scores is not None:
            for fid, s in self.scores.iterrows():
                scores.append({"flight_id": fid, "dep_time": s.dep_time, "dest": s.dest, "FPS": float(s.FPS),
                               "FRS": float(s.FRS), "quadrant": s.quadrant, "booked": int(s.booked),
                               "crew_margin_h": float(s.crew_margin_h),
                               "status": "cancelled" if fid in self.cancelled else
                                         ("departed" if _dep(s.dep_time) <= self.now else "scheduled")})
        clocks = sorted(({"flight_id": x["flight_id"], "dep_time": x["dep_time"], "crew_margin_h": x["crew_margin_h"],
                          "reserve": self.reserve_for.get(x["flight_id"]) or self.pilot_reserve_for.get(x["flight_id"])}
                         for x in scores if x["status"] == "scheduled"), key=lambda x: x["crew_margin_h"])[:12]
        mx = [{"aircraft_id": a, "flight_id": v["flight_id"], "deadline": v["deadline"], "dest": v["dest"],
               "hangar": bool(v["dest_is_hangar_base"])} for a, v in self.must_go.items()]
        return {"event_id": self.event_id, "time": self.now, "event": self.event, "level": self.level,
                "state_version": self.gate.state_version, "ramp_open": self.ramp_open,
                "departures_remaining": int(len(fut)), "pax_remaining": int(fut.booked.sum()),
                "cancelled": dict(self.cancelled), "fa_reserves": dict(self.reserve_for),
                "pilot_reserves": dict(self.pilot_reserve_for), "passengers": totals, "by_class": by_class,
                "rooms": self.room_plan, "first_wave": self.first_wave, "clocks": clocks, "mx_watch": mx,
                "scores": scores, "options": self.options if self.event_id == "E16" else [],
                "approvals_so_far": sum(1 for s in self.steps if s.tier == "T2"),
                "cost_ledger_usd": sum(x["usd"] for x in self.cost_ledger)}

    # ---------------------------------------------------------------- outputs
    def _step(self, event_id: str, task_id: str) -> Step | None:
        return next((s for s in self.steps if s.event_id == event_id and s.task_id == task_id), None)

    def findings(self) -> list[dict]:
        """What the run shows, in the order it happened. Every number comes from a recorded step."""
        out = []
        mx = self._step("E01", "MX-04")
        if mx:
            out.append({"time": mx.time, "title": "Maintenance traps found a day early",
                        "text": f"{mx.numbers['aircraft']} aircraft are scheduled back at MCI, which is not a hangar base, "
                                "before their maintenance deadline. Maintenance flags them the day before the storm."})
        um = self._step("E01", "CS-08")
        if um:
            out.append({"time": um.time, "title": "Minors on an international flight",
                        "text": f"{um.numbers['um']} unaccompanied minors are booked on {um.numbers['flight']} to Cancún, which "
                                "Southwest policy does not allow. A person calls each guardian before the flight."})
        pro = self._step("E02", "AR-01")
        if pro:
            out.append({"time": pro.time, "title": "Proactive cancellations the evening before",
                        "text": f"The integrated solver cancels {pro.numbers['cancel']} flights 17 h ahead "
                                f"({pro.numbers['pax_on_cancelled']} passengers, rebooked tonight); "
                                f"{pro.numbers['kept_high_risk']} high-risk flights are kept because their aircraft must "
                                "reach a hangar base or their priority outweighs the risk."})
        res = self._step("E03", "SC-02")
        if res:
            out.append({"time": res.time, "title": "Crew limits fixed before crews report",
                        "text": f"{res.numbers['covered']} reserve flight-attendant teams assigned by flight priority; "
                                f"{res.numbers['uncovered']} flights left without a legal crew."})
        div = self._step("E15", "AR-05")
        if div:
            out.append({"time": div.time, "title": "A31 diversion list in the same cycle",
                        "text": f"{div.numbers['reachable']} reachable airports ranked for dispatch; the decision stays with the "
                                "dispatcher and the captain. " + ("Its next departure comes out of the plan."
                                if self._step("E15", "AR-03") else "Its next departure had already been cancelled the evening "
                                "before, so the diversion breaks nothing.")})
        if self.options:
            a, b, c = self.options
            out.append({"time": _dep("12:30"), "title": "Waiting it out is not legal",
                        "text": f"At 12:30 option A breaks {a['fails']} crew or maintenance limits and is blocked. Option B "
                                f"affects {b['pax_on_cancelled']} passengers; option C affects {c['pax_on_cancelled']}. "
                                "The COO chooses B."})
        clo = self._step("E17", "OR-06")
        if clo and self.room_plan:
            rm = self.room_plan
            out.append({"time": clo.time, "title": "Closure plan at 14:00",
                        "text": f"{clo.numbers['cancel']} remaining departures cancelled so crews can rest. Crews need "
                                f"{rm['crew_rooms']} rooms and get them first; passengers are {rm['pax_shortfall']} rooms short "
                                f"of {rm['pax_rooms_needed']}."})
        fw = self._step("E20", "AR-07")
        if fw:
            n = fw.numbers
            out.append({"time": fw.time, "title": "Thursday's problem is aircraft, not crews",
                        "text": f"The ground stop holds returning aircraft away: {n['aircraft_at_mci']} usable aircraft at MCI "
                                f"for {n['needed']} first-wave departures, while {n['crews']} crews can be rested. "
                                f"{n['positioning']} aircraft are positioned at first light. Lesson for the playbook: cancel "
                                "round trips earlier so aircraft stay at MCI."})
        load = pd.Series([s.approver for s in self.steps if s.tier == C.T2]).value_counts()
        out.append({"time": self.steps[-1].time, "title": "Who carried the approvals",
                    "text": f"{int(load.sum())} human approvals in the run; the busiest were "
                            + ", ".join(f"{self.roles[r]} ({n})" for r, n in load.head(3).items()) + "."})
        return out

    def summary(self) -> dict:
        tiers = pd.Series([s.tier for s in self.steps]).value_counts().to_dict()
        final = engine.plan_compliance_score(self.crew_rules(list(self.future(_dep("11:00")).flight_id), GDP_EXPECTED_DELAY_MIN))
        return {"steps": len(self.steps), "by_tier": tiers, "human_decisions": sum(1 for s in self.steps if s.tier == C.T2),
                "human_only": sum(1 for s in self.steps if s.tier == C.T3), "cancelled": len(self.cancelled),
                "cancelled_by_reason": pd.Series(self.cancelled).value_counts().to_dict(),
                "reserves_used": len(self.reserve_for), "rooms": self.room_plan, "options": self.options,
                "audit_entries": len(self.gate.audit), "state_version": self.gate.state_version,
                "final_plan_pcs": final["score"], "final_plan_status": final["status"]}


def write_reports(case: Case) -> None:
    config.REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    out = {"summary": case.summary(), "findings": case.findings(), "steps": [asdict(s) for s in case.steps]}
    (config.REPORTS_DIR / "case_run.json").write_text(json.dumps(out, indent=2, default=str), encoding="utf-8")
    names = {a.key: a.name for a in C.AGENTS}
    sm = out["summary"]
    lines = ["# Case run: the MCI storm, solved step by step", "",
             "*Generated by `python -m stormdesk.scenario.case`. Human decisions are **simulated** (the approver accepts "
             "the recommendation). Agent logic is deterministic; live LLM agents will explain and negotiate the same steps.*",
             "", f"**{sm['steps']} steps** · {sm['human_decisions']} human approvals · {sm['human_only']} human-only "
             f"decisions · {sm['cancelled']} departures cancelled · {sm['reserves_used']} reserve teams used · "
             f"{sm['audit_entries']} audit entries.", "", "## What the run shows", ""]
    lines += [f"- **{x['time'][5:].replace('T', ' ')} · {x['title']}.** {x['text']}" for x in out["findings"]]
    lines.append("")
    if sm["options"]:
        lines += ["## The 12:30 options", "", "| Option | Cancelled | Pax affected | Pax unprotected | Compliance | "
                  "Delay cost | Crew hotels | Refund exposure (max) |", "|---|---|---|---|---|---|---|---|"]
        lines += [f"| {o['option']} | {o['cancelled']} | {o['pax_on_cancelled']} | {o['pax_unprotected']} | {o['pcs']} "
                  f"{o['pcs_status']} | {o['cost_delay_usd']:,} | {o['cost_crew_hotels_usd']:,} | "
                  f"{o['refund_exposure_max_usd']:,} |" for o in sm["options"]]
        lines.append("")
    current = None
    for s in case.steps:
        if s.event_id != current:
            current = s.event_id
            lines += ["", f"## {s.time[5:].replace('T', ' ')} · {s.event}", "",
                      "| # | Agent | Task | Tier | Result | What happened |", "|---|---|---|---|---|---|"]
        lines.append(f"| {s.n} | {names[s.agent]} | {s.task_id} {s.task} | {s.tier} | {s.decision} | {s.detail} |")
    (config.PROJECT_ROOT / "CASE_RUN.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    case = Case().run()
    write_reports(case)
    from stormdesk.core import store
    run_id = store.save_run(case, label="deterministic agents, simulated approvals")
    print(f"saved run {run_id}")
    sm = case.summary()
    print(f"{sm['steps']} steps, {sm['human_decisions']} approvals, {sm['cancelled']} cancelled, "
          f"final plan {sm['final_plan_pcs']} {sm['final_plan_status']}")


if __name__ == "__main__":
    main()
