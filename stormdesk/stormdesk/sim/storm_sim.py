"""Monte Carlo simulation of the MCI storm day: STORMDESK vs. a reactive NOC (plan §9).

Each seed draws one storm (window shift, ground-stop start and length, lightning ramp closures, ground-delay size,
and whether the "extension is likely" signal is right). Both policies face the same storm:

Reactive NOC (baseline)
  - no action the day before or in the morning; reserves stay on call
  - a flight is cancelled when its crew times out (no reserve free at that moment) or its aircraft never arrives,
    usually close to departure, with passengers at the airport
  - passengers and hotel rooms first come, first served; crews compete with passengers for rooms
  - Thursday is planned after the day ends: no positioning flights

STORMDESK
  - the evening before: integrated solver cancels low-priority, high-risk window flights (risk aversion from the pack)
  - 07:00: reserves assigned by the solver for crews predicted to time out
  - at the ground stop: solver option B; when the "extension likely" signal arrives: closure plan (cancel the rest
    early). The signal can be a false alarm; then STORMDESK cancels flights that could have flown, and pays for it.
  - passengers vulnerable-first (LP), hotels crew-first (LP), Thursday positioning (assignment)

The day itself (aircraft arrivals, ramp closures, departures, crew clocks) runs as SimPy processes.
All storm parameters are ASSUMPTIONS around the keynote values; they are listed in STORM_PARAMS.

    python -m stormdesk.sim.storm_sim --seeds 50
"""

from __future__ import annotations

import argparse
import json
import random
from dataclasses import asdict, dataclass, field

import pandas as pd
import simpy

from stormdesk import config
from stormdesk.adapters.base import ClassFilesAdapter
from stormdesk.scoring import engine
from stormdesk.solvers import aircraft as solve_aircraft
from stormdesk.solvers import first_wave as first_wave_solver
from stormdesk.solvers import hotels as hotel_solver
from stormdesk.solvers import passengers as passenger_solver

DAY_END = 24 * 60
PB = config.PLAYBOOK
STORM_PARAMS = {   # ASSUMPTIONS, centred on the keynote (window 11:00-19:00, GDP 11:15, ground stop 12:20)
    "window_shift_min": (-45, 45),
    "ground_stop_start": ("11:50", "13:00"),
    "p_long_ground_stop": 0.5,          # long = the airport stays shut into the night (keynote: 12-36 h risk)
    "short_ground_stop_min": (90, 300),
    "gdp_inbound_delay_min": (30, 120), # keynote: average 47, potential 90-120
    "signal_lead_min": 100,             # "extension likely" arrives ~100 min after the stop starts (keynote: 12:20 -> 14:00)
    "signal_hit_rate": 0.85,            # P(signal | long stop)
    "signal_false_alarm": 0.15,         # P(signal | short stop)
    "confirm_lead_min": 220,            # a second, confirming update ~2 h after the first (staged closure)
    "confirm_hit_rate": 0.97,
    "confirm_false_alarm": 0.03,
    "stage_horizon_min": 180,           # staged closure: first wave of cancellations covers the next 3 h only
    "lightning_closures": (1, 3),
    "lightning_closure_min": (20, 45),
    "reserve_callout_min": 60,
}


def _m(hhmm: str) -> int:
    h, m = hhmm[-5:].split(":")
    return int(h) * 60 + int(m)


@dataclass
class Storm:
    seed: int
    window: tuple[int, int]
    gs_start: int
    gs_end: int                 # > DAY_END means the airport stays shut tonight
    gdp_delay: int
    signal: bool
    closures: list = field(default_factory=list)
    confirm: bool = False
    kind: str = "storm"                # storm | outage | snow (see SCENARIOS)
    forecast: bool = True              # known the day before: STORMDESK can plan on Day 1 and call reserves in the morning
    blocks_departures: bool = False    # nationwide stop: no departures from MCI while it lasts
    overhead: bool = True              # thunderstorm overhead closes the ramp for up to 4 h after the stop starts
    deice: int = 0                     # minutes added to every departure inside the event window (snow)

    @property
    def long(self) -> bool:
        return self.gs_end >= DAY_END

    def ramp_open(self, t: int) -> bool:
        if self.blocks_departures and self.gs_start <= t < self.gs_end:
            return False
        if self.overhead and self.gs_start - 15 <= t < min(self.gs_end, self.gs_start + 240):      # storm overhead
            return False
        return not any(a <= t < b for a, b in self.closures)

    def deice_at(self, t: int) -> int:
        return self.deice if self.window[0] <= t < self.window[1] else 0


def draw_storm(seed: int) -> Storm:
    r = random.Random(seed)
    P = STORM_PARAMS
    s = r.randint(*P["window_shift_min"])
    w = (_m("11:00") + s, _m("19:00") + s)
    g0 = r.randint(_m(P["ground_stop_start"][0]), _m(P["ground_stop_start"][1]))
    long = r.random() < P["p_long_ground_stop"]
    g1 = DAY_END + 600 if long else g0 + r.randint(*P["short_ground_stop_min"])
    signal = r.random() < (P["signal_hit_rate"] if long else P["signal_false_alarm"])
    closures = []
    for _ in range(r.randint(*P["lightning_closures"])):
        a = r.randint(w[0], w[1] - 30)
        closures.append((a, a + r.randint(*P["lightning_closure_min"])))
    confirm = r.random() < (P["confirm_hit_rate"] if long else P["confirm_false_alarm"])
    return Storm(seed, w, g0, g1, r.randint(*P["gdp_inbound_delay_min"]), signal, closures, confirm)


# Systems outage, inspired by the 13 Nov 2026 nationwide FAA ground stop (20:54 UTC = 14:54 Central, about 265 min;
# CNBC and Wikipedia, read 2026-11-17). The spread around those values is an ASSUMPTION.
OUTAGE_PARAMS = {
    "ground_stop_start": ("13:00", "17:00"),
    "p_long_ground_stop": 0.1,
    "short_ground_stop_min": (120, 300),
}

# Snow at MCI. ASSUMPTIONS with no source yet, approved by Manu on 2026-11-23 for the demo (docs/SCENARIOS_PLAN.md 2.2).
SNOW_PARAMS = {
    "window": ("05:00", "13:00"),
    "window_shift_min": (-60, 60),
    "deice_min": (15, 40),
    "plow_closures": (2, 4),
    "plow_closure_min": (30, 60),
    "gdp_inbound_delay_min": (45, 150),
    "ground_stop_start": ("07:00", "11:00"),
    "p_long_ground_stop": 0.25,
    "short_ground_stop_min": (60, 180),
}


def _signals(r: random.Random, long: bool) -> tuple[bool, bool]:
    P = STORM_PARAMS
    signal = r.random() < (P["signal_hit_rate"] if long else P["signal_false_alarm"])
    confirm = r.random() < (P["confirm_hit_rate"] if long else P["confirm_false_alarm"])
    return signal, confirm


def draw_outage(seed: int) -> Storm:
    r = random.Random(seed)
    P = OUTAGE_PARAMS
    g0 = r.randint(_m(P["ground_stop_start"][0]), _m(P["ground_stop_start"][1]))
    long = r.random() < P["p_long_ground_stop"]
    g1 = DAY_END + 600 if long else g0 + r.randint(*P["short_ground_stop_min"])
    signal, confirm = _signals(r, long)
    return Storm(seed, (g0, min(g1, DAY_END)), g0, g1, 0, signal, [], confirm,
                 kind="outage", forecast=False, blocks_departures=True, overhead=False)


def draw_snow(seed: int) -> Storm:
    r = random.Random(seed)
    P = SNOW_PARAMS
    s = r.randint(*P["window_shift_min"])
    w = (_m(P["window"][0]) + s, _m(P["window"][1]) + s)
    g0 = r.randint(_m(P["ground_stop_start"][0]), _m(P["ground_stop_start"][1]))
    long = r.random() < P["p_long_ground_stop"]
    g1 = DAY_END + 600 if long else g0 + r.randint(*P["short_ground_stop_min"])
    signal, confirm = _signals(r, long)
    closures = []
    for _ in range(r.randint(*P["plow_closures"])):
        a = r.randint(w[0], w[1] - 30)
        closures.append((a, a + r.randint(*P["plow_closure_min"])))
    return Storm(seed, w, g0, g1, r.randint(*P["gdp_inbound_delay_min"]), signal, closures, confirm,
                 kind="snow", forecast=True, blocks_departures=False, overhead=False, deice=r.randint(*P["deice_min"]))


SCENARIOS = {   # key -> (name, draw, status)
    "storm": ("Thunderstorm", draw_storm, "keynote assumptions"),
    "outage": ("Systems outage (inspired by 13 Nov 2026)", draw_outage, "start and length from the real event; spread assumed"),
    "snow": ("Snow", draw_snow, "assumptions approved 2026-11-23, no source yet"),
}


class Data:
    """Static inputs, prepared once."""

    def __init__(self):
        src = ClassFilesAdapter()
        t = {n: src.table(n) for n in ("flights", "aircraft", "aircraft_legs", "crews", "crew_duty", "reserves", "hotels",
                                       "later_capacity", "passengers", "day3_schedule")}
        self.t = t
        f = t["flights"].set_index("flight_id")
        legs = t["aircraft_legs"]
        mci = legs[legs.kind == "mci_departure"].set_index("linked_mci_flight")
        inb = legs[legs.kind == "inbound"].set_index("linked_mci_flight")
        ret = legs[legs.kind == "return_to_mci"].set_index("linked_mci_flight")
        cd = t["crew_duty"].set_index("crew_id")
        crews = t["crews"].set_index("crew_id")
        pax = t["passengers"]
        vul = pax[(pax.unaccompanied_minor == 1) | (pax.wheelchair_service == 1)].groupby("flight_id").size()
        rows = []
        for fid, r in f.iterrows():
            c = cd.loc[r.crew_id]
            block = int(mci.loc[fid, "block_min"])
            fa = str(crews.loc[r.crew_id, "flight_attendants"])
            size = 2 + (ord(fa[-1]) - ord(fa[-3]) + 1 if "-" in fa else 4)
            rows.append({
                "flight_id": fid, "dep": _m(r.dep_time), "dest": r.dest, "aircraft_id": r.aircraft_id, "block": block,
                "booked": int(r.booked), "seats": int(r.seats), "vulnerable": int(vul.get(fid, 0)),
                "inbound_arr": _m(inb.loc[fid, "arr_time"]) if fid in inb.index else None,
                "inbound_block": int(inb.loc[fid, "block_min"]) if fid in inb.index else None,
                "inbound_origin": inb.loc[fid, "origin"] if fid in inb.index else "MCI",
                "return_arr": _m(ret.loc[fid, "arr_time"]) + (DAY_END if ret.loc[fid, "arr_time"][:10] > config.DAY2.isoformat() else 0)
                if fid in ret.index else None,
                # legal margin in minutes of delay: pilots may extend 2 h (14 CFR 117.19, captain's call), FAs may not
                "pilot_margin": int((float(c.pilot_duty_left_at_dep_h) + 2) * 60 - block),
                "fa_margin": int(float(c.fa_duty_left_at_dep_h) * 60 - block),
                "crew_rooms": size if int(crews.loc[r.crew_id, "hotel_if_cancelled"]) == 1 else 0,
                "pax_rooms": int(r.hotel_rooms_est), "mx_deadline": t["aircraft"].set_index("aircraft_id").loc[r.aircraft_id, "mx_deadline"]})
        self.f = pd.DataFrame(rows).set_index("flight_id").sort_values("dep")
        base = dict(t=t, now_iso=f"{config.DAY1.isoformat()}T18:00")
        self.scores_day1 = engine.flight_scores(t, now_iso=base["now_iso"], forecast_confidence=0.7).set_index("flight_id")
        self.scores_day2 = engine.flight_scores(t, now_iso=f"{config.DAY2.isoformat()}T12:30", forecast_confidence=0.95).set_index("flight_id")
        self.later = t["later_capacity"].set_index("dest").open_seats_later.astype(int).to_dict()
        self.reserves = t["reserves"].copy()
        self.reserves["avail"] = self.reserves.available_time.map(_m)
        self.first_wave = int(t["day3_schedule"].first_wave.sum())


@dataclass
class Outcome:
    policy: str
    seed: int
    long_stop: bool
    signal: bool
    cancelled: int = 0
    cancelled_early: int = 0           # decided >= 2 h before departure
    late_cancels: int = 0              # decided < 2 h before departure (passengers at the airport)
    pax_on_cancelled: int = 0
    pax_rebooked_same_day: int = 0
    pax_without_seat_today: int = 0
    vulnerable_without_seat: int = 0
    stranded_no_room: int = 0
    crews_without_room: int = 0
    pax_delay_hours: float = 0.0
    illegal_departures: int = 0
    reserves_used: int = 0
    first_wave_uncovered: int = 0
    cost_usd: float = 0.0
    avoidable_cancels: int = 0         # cancelled although the flight could have operated legally
    avoidable_by_stage: dict = field(default_factory=dict)
    scenario: str = "storm"


class Day:
    """One storm day under one policy. SimPy runs the aircraft arrivals, ramp and departures."""

    def __init__(self, data: Data, storm: Storm, policy: str, risk_aversion: float | None = None, closure: str = "staged"):
        self.d, self.s, self.policy, self.closure = data, storm, policy, closure
        self.lam = PB.risk_aversion if risk_aversion is None else risk_aversion
        self.cancel_at: dict[str, int] = {}      # flight -> minute the cancellation was decided
        self.cancel_why: dict[str, str] = {}
        self.reserve_for: dict[str, str] = {}
        self.departed: dict[str, int] = {}
        self.illegal = 0
        self.out = Outcome(policy, storm.seed, storm.long, storm.signal, scenario=storm.kind)

    # ------------------------------------------------------------------ physics
    def aircraft_ready(self, fid: str) -> int | None:
        r = self.d.f.loc[fid]
        if r.inbound_arr is None or pd.isna(r.inbound_arr):
            return 0
        arr = int(r.inbound_arr)
        if arr >= self.s.window[0]:
            arr += self.s.gdp_delay
        if self.s.gs_start - 30 <= arr < self.s.gs_end:              # held at origin by the ground stop
            arr = self.s.gs_end + int(r.inbound_block)
        return arr + config.TURN_MIN if arr < DAY_END else None

    def legal_margin(self, fid: str) -> int:
        r = self.d.f.loc[fid]
        fa = r.fa_margin if fid not in self.reserve_for else 9 * 60 - r.block
        return min(int(r.pilot_margin), int(fa))

    def flight(self, env: simpy.Environment, fid: str):
        r = self.d.f.loc[fid]
        if fid in self.cancel_at:
            return
        yield env.timeout(max(0, r.dep - 120 - env.now))
        ready = self.aircraft_ready(fid)
        t = max(r.dep, ready) if ready is not None else None
        while t is not None and t < DAY_END and not self.s.ramp_open(t):
            t += 5
        if t is not None:
            t += self.s.deice_at(t)
        if t is not None and t >= DAY_END:
            t = None
        if fid in self.cancel_at:                                   # cancelled meanwhile by a plan
            return
        if t is None:                                               # no aircraft or no departure possible tonight
            self.cancel(fid, max(env.now, min(r.dep, self.s.gs_start if self.s.long else r.dep)), "no aircraft / airport shut")
            return
        delay = t - r.dep
        if delay > self.legal_margin(fid):
            # the crew times out at dep + margin: a free reserve may cover it, else the flight is cancelled then
            when = r.dep + max(0, self.legal_margin(fid))
            res = self.free_reserve(fid, when, delay)
            if res:
                self.reserve_for[fid] = res
                t = max(t, when + STORM_PARAMS["reserve_callout_min"])
                delay = t - r.dep
                if delay > self.legal_margin(fid):              # pilots still out of time: no legal crew
                    del self.reserve_for[fid]
                    self.cancel(fid, max(env.now, when), "crew timeout")
                    return
            else:
                self.cancel(fid, max(env.now, when), "crew timeout")
                return
        yield env.timeout(max(0, t - env.now))
        if fid in self.cancel_at:
            return
        self.departed[fid] = t
        self.out.pax_delay_hours += r.booked * delay / 60
        if delay > self.legal_margin(fid):
            self.illegal += 1

    def free_reserve(self, fid: str, at: int, delay: int) -> str | None:
        r = self.d.f.loc[fid]
        used = set(self.reserve_for.values())
        need = (r.block + delay) / 60 + 1
        ok = self.d.reserves[(self.d.reserves.resource_type.str.startswith("FA")) & (self.d.reserves.avail <= at)
                             & (self.d.reserves.duty_hours >= need) & ~self.d.reserves.reserve_id.isin(used)]
        return ok.reserve_id.iloc[0] if len(ok) else None

    def cancel(self, fid: str, at: int, why: str = "reactive") -> None:
        if fid not in self.cancel_at:
            self.cancel_at[fid] = at
            self.cancel_why[fid] = why

    # ------------------------------------------------------------------ STORMDESK decisions
    def plan(self, fids: list[str], scores: pd.DataFrame, delay: int, lam: float, crews: bool) -> dict:
        flights = []
        for fid in fids:
            r, s = self.d.f.loc[fid], scores.loc[fid]
            ok_p = delay <= r.pilot_margin
            ok_fa = delay <= r.fa_margin or fid in self.reserve_for
            flights.append(solve_aircraft.FlightIn(fid, int(r.booked), float(s.FPS), float(s.FRS),
                                                   ok_p or not crews, ok_fa or not crews))
        used = set(self.reserve_for.values())
        reserves = []
        if crews:
            for _, res in self.d.reserves[~self.d.reserves.reserve_id.isin(used)].iterrows():
                feas = [fid for fid in fids if res.avail <= self.d.f.loc[fid, "dep"] - PB.reserve_report_lead_min
                        and res.duty_hours >= (self.d.f.loc[fid, "block"] + delay) / 60 + 1]
                reserves.append(solve_aircraft.ReserveIn(res.reserve_id, "FA" if res.resource_type.startswith("FA") else "Pilot",
                                                         frozenset(feas)))
        return solve_aircraft.plan_operations(flights, reserves, lam, time_limit_s=5)

    def stormdesk(self, env: simpy.Environment):
        f, s = self.d.f, self.s
        if s.forecast:                                # an outage gives no warning: these two steps cannot happen
            # Day 1 18:00 (t < 0): proactive cancellations among window flights
            window = [x for x in f.index if s.window[0] - 60 <= f.loc[x, "dep"] <= s.window[1] + 60]
            p = self.plan(window, self.d.scores_day1, 0, self.lam, crews=False)
            for x in p["cancel"]:
                self.cancel(x, -360, "proactive day before")
            # 07:00: reserves for crews predicted to time out at the expected GDP delay
            yield env.timeout(_m("07:00"))
            rest = [x for x in f.index if x not in self.cancel_at and f.loc[x, "dep"] > env.now]
            p = self.plan(rest, self.d.scores_day2, PB.gdp_expected_delay_min, 0.0, crews=True)
            self.reserve_for.update(p["fa_reserves"])     # reversible: reserves only; cancellations wait for certainty
        # ground stop + 10 min: option B
        yield env.timeout(max(0, s.gs_start + 10 - env.now))
        rest = [x for x in f.index if x not in self.cancel_at and x not in self.departed and f.loc[x, "dep"] > env.now]
        p = self.plan(rest, self.d.scores_day2, PB.gdp_expected_delay_min, self.lam, crews=True)
        self.reserve_for.update(p["fa_reserves"])
        for x in p["cancel"]:
            self.cancel(x, env.now, "option B at ground stop")
        # "extension likely" signal: closure plan
        yield env.timeout(max(0, s.gs_start + STORM_PARAMS["signal_lead_min"] - env.now))
        def held(x):
            arr = f.loc[x, "inbound_arr"]
            return arr is not None and not pd.isna(arr) and int(arr) + (s.gdp_delay if arr >= s.window[0] else 0) >= s.gs_start - 30

        def close(horizon, why):
            for x in f.index:
                if x in self.cancel_at or x in self.departed or f.loc[x, "dep"] <= env.now:
                    continue
                if held(x) and f.loc[x, "dep"] <= env.now + horizon:
                    self.cancel(x, env.now, why)

        if s.signal:
            # closure plan: cancel the departures whose aircraft is held away by the stop; flights with aircraft and crew
            # at MCI wait for the ramp. "staged": only the next few hours now, the rest after a confirming update.
            close(STORM_PARAMS["stage_horizon_min"] if self.closure == "staged" else 10**6, "closure plan (signal)")
        if self.closure == "staged":
            yield env.timeout(max(0, s.gs_start + STORM_PARAMS["confirm_lead_min"] - env.now))
            if s.confirm:
                close(10**6, "closure plan (confirmed)")

    # ------------------------------------------------------------------ run + outcomes
    def run(self) -> Outcome:
        env = simpy.Environment(initial_time=-420)                  # Day 1 17:00
        if self.policy == "stormdesk":
            env.process(self.stormdesk(env))
        for fid in self.d.f.index:
            env.process(self.flight(env, fid))
        env.run(until=DAY_END + 1)
        self.score()
        return self.out

    def could_have_flown(self, fid: str) -> bool:
        ready = self.aircraft_ready(fid)
        if ready is None:
            return False
        t = max(self.d.f.loc[fid, "dep"], ready)
        while t < DAY_END and not self.s.ramp_open(t):
            t += 5
        t += self.s.deice_at(t)
        return t < DAY_END and (t - self.d.f.loc[fid, "dep"]) <= self.d.f.loc[fid, "pilot_margin"] and \
            (t - self.d.f.loc[fid, "dep"]) <= self.d.f.loc[fid, "fa_margin"]

    def score(self) -> None:
        f, o = self.d.f, self.out
        canc = list(self.cancel_at)
        o.cancelled = len(canc)
        o.cancelled_early = sum(1 for x in canc if f.loc[x, "dep"] - self.cancel_at[x] >= 120)
        o.late_cancels = o.cancelled - o.cancelled_early
        avoid = [x for x in canc if self.could_have_flown(x)]
        o.avoidable_cancels = len(avoid)
        o.avoidable_by_stage = pd.Series([self.cancel_why[x] for x in avoid]).value_counts().to_dict() if avoid else {}
        o.reserves_used = len(self.reserve_for)
        o.illegal_departures = self.illegal
        o.pax_on_cancelled = int(f.loc[canc, "booked"].sum()) if canc else 0
        # passengers
        ops = [x for x in f.index if x in self.departed]
        open_seats = {x: int(f.loc[x, "seats"] - f.loc[x, "booked"]) for x in ops}
        if self.policy == "stormdesk":
            targets = pd.DataFrame({"flight_id": ops, "dest": [f.loc[x, "dest"] for x in ops],
                                    "dep_time": [f"{f.loc[x, 'dep'] // 60:02d}:{f.loc[x, 'dep'] % 60:02d}" for x in ops],
                                    "open_seats": [open_seats[x] for x in ops]})
            res = passenger_solver.reaccommodate(self.d.t["passengers"], canc, targets, dict(self.d.later), f.dest.to_dict())
            same_day = res["consolidated"]
            vul_unprot = sum(v["pax"] - v["protected"] for k, v in res["by_class"].items() if k in ("um", "wheelchair"))
            unprot = res["unprotected"] + res["later_flights"]
        else:
            same_day, unprot, vul_unprot = 0, 0, 0
            later = dict(self.d.later)
            for x in sorted(canc, key=lambda x: self.cancel_at[x]):            # first come, first served
                need, dest = int(f.loc[x, "booked"]), f.loc[x, "dest"]
                for y in ops:
                    if f.loc[y, "dest"] == dest and f.loc[y, "dep"] > self.cancel_at[x] and open_seats[y] > 0 and need:
                        k = min(need, open_seats[y]); open_seats[y] -= k; need -= k; same_day += k
                share_left = need / max(1, int(f.loc[x, "booked"]))
                vul_unprot += round(int(f.loc[x, "vulnerable"]) * share_left)
                k = min(need, later.get(dest, 0)); later[dest] = later.get(dest, 0) - k
                unprot += need
        o.pax_rebooked_same_day = int(same_day)
        o.pax_without_seat_today = int(unprot)
        o.vulnerable_without_seat = int(vul_unprot)
        # hotels
        crew_rooms = int(f.loc[canc, "crew_rooms"].sum()) if canc else 0
        share_unprot = unprot / max(1, o.pax_on_cancelled)
        pax_rooms = int(round((f.loc[canc, "pax_rooms"].sum() if canc else 0) * share_unprot))
        inventory = int(self.d.t["hotels"].rooms_available.sum())
        if self.policy == "stormdesk":
            plan = hotel_solver.allocate({"crew": crew_rooms, "vulnerable": 0, "other": pax_rooms}, self.d.t["hotels"])
            o.crews_without_room = plan["shortfall"]["crew"]
            o.stranded_no_room = plan["shortfall"]["other"]
        else:                                                                 # requests in cancellation order, pax first
            left = inventory
            crews_short = 0
            for x in sorted(canc, key=lambda x: self.cancel_at[x]):
                pr = int(round(f.loc[x, "pax_rooms"] * share_unprot))
                take = min(left, pr); left -= take
                cr = int(f.loc[x, "crew_rooms"]); ct = min(left, cr); left -= ct; crews_short += cr - ct
            o.crews_without_room = crews_short
            o.stranded_no_room = max(0, pax_rooms - (inventory - crew_rooms + crews_short))
        # Thursday first wave
        at_mci, away = [], []
        for x in f.index:
            a = f.loc[x, "aircraft_id"]
            ready = self.aircraft_ready(x)
            if x in self.cancel_at:
                (at_mci if ready is not None else away).append((a, f.loc[x, "inbound_origin"]))
            elif x in self.departed and f.loc[x, "return_arr"] is not None and not pd.isna(f.loc[x, "return_arr"]):
                ra = int(f.loc[x, "return_arr"])
                held = self.s.gs_start - 30 <= ra < self.s.gs_end
                (away if held or ra >= DAY_END else at_mci).append((a, f.loc[x, "dest"]))
        deadline = f"{config.DAY3.isoformat()}T{PB.first_wave_by}"
        usable = [a for a, _ in at_mci if f.set_index("aircraft_id").loc[a, "mx_deadline"] > deadline]
        crews_ok = sum(1 for x in canc if self.cancel_at[x] <= _m("19:00")) + (o.crews_without_room == 0) * 0
        crews_ok = max(0, crews_ok - o.crews_without_room)
        need = self.d.first_wave
        if self.policy == "stormdesk":
            fleet = [first_wave_solver.AircraftIn(a, "MCI", 0.0, True) for a in usable]
            fleet += [first_wave_solver.AircraftIn(a, st, 1.0 + i, st in config.AIRPORTS) for i, (a, st) in enumerate(away)]
            fw = first_wave_solver.position([f"D3-{i}" for i in range(need)], fleet, time_limit_s=3)
            covered = min(fw["covered"], need)
        else:
            covered = min(len(usable), need)
        covered = min(covered, crews_ok + (need if self.policy == "stormdesk" else 0) * 0 + len(away) * (self.policy == "stormdesk"))
        o.first_wave_uncovered = max(0, need - covered)
        # cost: delay at the A4A block-minute rate + crew hotels + passenger time
        C = config.COSTS
        o.cost_usd = round(sum((self.departed[x] - f.loc[x, "dep"]) for x in ops) * C["block_minute_usd"]
                           + (crew_rooms - o.crews_without_room) * C["crew_hotel_usd"]
                           + o.pax_delay_hours * C["passenger_time_usd_per_h"])
        o.pax_delay_hours = round(o.pax_delay_hours)


def simulate(seeds: int = 50, start: int = 1000, risk_aversion: float | None = None, data: Data | None = None,
             closure: str = "staged", scenario: str = "storm") -> pd.DataFrame:
    data = data or Data()
    draw = SCENARIOS[scenario][1]
    rows = []
    for k in range(start, start + seeds):
        storm = draw(k)
        for policy in ("baseline", "stormdesk"):
            rows.append(asdict(Day(data, storm, policy, risk_aversion, closure).run()))
    return pd.DataFrame(rows)


def calibrate(lams=(0.6, 0.8, 1.0, 1.2), seeds: int = 30, start: int = 5000) -> pd.DataFrame:
    """Risk-aversion sweep on seeds that are NOT used for the reported evaluation (start=5000 vs 1000)."""
    data = Data()
    rows = []
    for lam in lams:
        df = simulate(seeds, start, lam, data)
        s = df[df.policy == "stormdesk"]
        rows.append({"risk_aversion": lam, **{c: s[c].mean() for c in
                     ("cancelled", "late_cancels", "avoidable_cancels", "pax_without_seat_today", "vulnerable_without_seat",
                      "first_wave_uncovered", "pax_delay_hours", "cost_usd")}})
    return pd.DataFrame(rows)


METRICS = [("cancelled", "Departures cancelled", "lower"), ("late_cancels", "Late cancellations (< 2 h, passengers at the airport)", "lower"),
           ("avoidable_cancels", "Cancelled although it could have flown", "lower"),
           ("pax_without_seat_today", "Passengers without a seat today", "lower"),
           ("vulnerable_without_seat", "Minors and wheelchair passengers without a seat", "lower"),
           ("crews_without_room", "Crew members without a hotel room", "lower"),
           ("stranded_no_room", "Passengers needing a room who get none", "lower"),
           ("first_wave_uncovered", "Thursday first-wave departures without an aircraft or crew", "lower"),
           ("pax_delay_hours", "Passenger delay hours (flown flights)", "lower"),
           ("illegal_departures", "Departures beyond crew legal limits", "lower"),
           ("reserves_used", "Reserve crews used", "info"), ("cost_usd", "Delay and crew-hotel cost (cancellations not priced)", "lower")]


def summarize(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    b, s = df[df.policy == "baseline"].set_index("seed"), df[df.policy == "stormdesk"].set_index("seed")
    for col, name, better in METRICS:
        diff = s[col] - b[col]
        rows.append({"metric": name, "key": col, "baseline_mean": b[col].mean(), "stormdesk_mean": s[col].mean(),
                     "change_pct": (s[col].mean() - b[col].mean()) / b[col].mean() * 100 if b[col].mean() else None,
                     "stormdesk_better_in": int((diff < 0).sum() if better == "lower" else 0),
                     "worse_in": int((diff > 0).sum() if better == "lower" else 0),
                     "p10_diff": diff.quantile(0.1), "p90_diff": diff.quantile(0.9)})
    return pd.DataFrame(rows)


def write_report(df: pd.DataFrame, path=None, sweep: pd.DataFrame | None = None) -> None:
    path = path or config.PROJECT_ROOT / "EVALUATION.md"
    sm = summarize(df)
    n = df.seed.nunique()
    longs = int(df[df.policy == "baseline"].long_stop.sum())
    fa = int(((df.policy == "baseline") & df.signal & ~df.long_stop).sum())
    lines = ["# STORMDESK — Evaluation: STORMDESK vs. a reactive NOC", "",
             f"*Generated by `python -m stormdesk.sim.storm_sim --seeds {n}`. {n} simulated storm days ({longs} with a ground "
             f"stop that lasts into the night, {fa} with a false \"extension likely\" signal). Both policies face the same "
             "storms. Storm parameters are assumptions centred on the keynote and listed in `storm_sim.STORM_PARAMS`; data "
             "are the class files plus synthetic passengers and crews. Human approvals are assumed to follow the "
             "recommendation.*", "",
             "| Metric | Reactive NOC (mean) | STORMDESK (mean) | Change | STORMDESK better in | Worse in |",
             "|---|---|---|---|---|---|"]
    for r in sm.itertuples():
        ch = "-" if r.change_pct is None or pd.isna(r.change_pct) else f"{r.change_pct:+.0f}%"
        fmt = (lambda v: f"${v:,.0f}") if r.key == "cost_usd" else (lambda v: f"{v:,.1f}")
        better = "-" if r.key == "reserves_used" else f"{r.stormdesk_better_in}/{n}"
        worse = "-" if r.key == "reserves_used" else f"{r.worse_in}/{n}"
        lines.append(f"| {r.metric} | {fmt(r.baseline_mean)} | {fmt(r.stormdesk_mean)} | {ch} | {better} | {worse} |")
    st = df[df.policy == "stormdesk"]
    fa_days = st[st.signal & ~st.long_stop]
    lines += ["", "## Reading the results", "",
              f"- **Cancelling earlier is the trade.** STORMDESK decides most cancellations at least 2 hours ahead "
              f"(mean {st.cancelled_early.mean():.1f} early vs {st.late_cancels.mean():.1f} late per day).",
              f"- **False alarms cost flights.** On the {len(fa_days)} days with a false \"extension likely\" signal, STORMDESK "
              f"cancelled on average {fa_days.avoidable_cancels.mean() if len(fa_days) else 0:.1f} flights that could have flown. "
              "This is the price of acting early; the COO can raise the signal threshold to trade it off.",
              "- **The cost line is partial.** It adds delay minutes of flown flights, crew hotel rooms and passenger delay hours. "
              "A cancelled flight adds nothing (no refunds, rebooking or lost revenue), so a policy that cancels more looks cheaper. "
              "Do not quote it as a total saving.",
              "- **Model limits:** one station (MCI), synthetic passengers and crews, assumed storm distributions, "
              "Thursday crews assumed rested if released by 19:00, positioning flights assume the aircraft's own crew is rested at the outstation, no aircraft swaps in the reactive policy. Numbers "
              "compare policies; they are not a forecast of Southwest's real results."]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=50)
    ap.add_argument("--scenario", choices=list(SCENARIOS), default="storm")
    a = ap.parse_args()
    if a.scenario != "storm":
        df = simulate(a.seeds, scenario=a.scenario)
        config.REPORTS_DIR.mkdir(parents=True, exist_ok=True)
        df.to_csv(config.REPORTS_DIR / f"evaluation_{a.scenario}.csv", index=False)
        print(summarize(df)[["metric", "baseline_mean", "stormdesk_mean", "change_pct"]].to_string(index=False))
        return
    df = simulate(a.seeds)
    out = config.REPORTS_DIR / "evaluation.csv"
    config.REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    df.to_csv(out, index=False)
    sweep = calibrate()
    sweep.to_csv(config.REPORTS_DIR / "calibration.csv", index=False)
    write_report(df, sweep=sweep)
    print(summarize(df)[["metric", "baseline_mean", "stormdesk_mean", "change_pct", "stormdesk_better_in", "worse_in"]]
          .to_string(index=False))


if __name__ == "__main__":
    main()
