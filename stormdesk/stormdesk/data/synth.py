"""Synthetic data that the class files do not provide, generated to be consistent with them.

Everything here is labeled synthetic in the database and the data dictionary. Generation is
deterministic (config.SEED). Inputs are the reconciled class tables; outputs never contradict them:
per-flight passenger counts, crew duty remaining, aircraft legs and hotel inventory A-G are kept.
"""

from __future__ import annotations

import math
import random
import string
from datetime import datetime, timedelta

import pandas as pd

from stormdesk import config
from stormdesk.data.reconcile import Reconciled
from stormdesk.rules import part117

DAY_MIN = 24 * 60


# --- time and distance helpers ----------------------------------------------------------------
def t2m(hhmm: str) -> int:
    h, m = hhmm.split(":")
    return int(h) * 60 + int(m)


def iso(minutes: int, base=config.DAY2) -> str:
    dt = datetime(base.year, base.month, base.day) + timedelta(minutes=int(minutes))
    return dt.strftime("%Y-%m-%dT%H:%M")


def dist_nm(a: str, b: str) -> float:
    (la1, lo1), (la2, lo2) = config.AIRPORTS[a], config.AIRPORTS[b]
    p1, p2 = math.radians(la1), math.radians(la2)
    dp, dl = p2 - p1, math.radians(lo2 - lo1)
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * 3440.065 * math.asin(math.sqrt(h))


def block_min(a: str, b: str) -> int:
    raw = config.BLOCK_FIXED_MIN + dist_nm(a, b) / config.BLOCK_SPEED_KT * 60
    return int(5 * round(raw / 5))


# --- 1. aircraft rotations and MCI arrivals ---------------------------------------------------
def build_rotations(rec: Reconciled, rng: random.Random) -> tuple[pd.DataFrame, pd.DataFrame]:
    flights = rec.flights.sort_values("dep_time").reset_index(drop=True)
    ac = rec.aircraft.set_index("aircraft_id")
    overnighters = set(flights.head(config.OVERNIGHT_AIRCRAFT)["aircraft_id"])
    station_pool = flights["dest"].tolist()            # inbound origins weighted like MCI's network
    legs, implied_extra = [], []
    for _, f in flights.iterrows():
        a = f.aircraft_id
        dep = t2m(f.dep_time)
        if a not in overnighters:
            origin = "DEN" if a == "A31" else rng.choice([s for s in station_pool if s not in config.INTERNATIONAL])
            arr = dep - config.TURN_MIN
            bdep = arr - block_min(origin, config.HUB)
            legs.append(_leg(a, f"ARR-{f.flight_id[1:]}", origin, config.HUB, bdep, arr, "inbound", f.flight_id))
        # the scheduled MCI departure
        arr_out = dep + block_min(config.HUB, f.dest)
        legs.append(_leg(a, f.flight_id, config.HUB, f.dest, dep, arr_out, "mci_departure", f.flight_id))
        # downstream legs: docx next destination, then xlsx legs 3 and 4
        here, t = f.dest, arr_out
        for nxt in [f.next_dest, ac.loc[a, "leg3"], ac.loc[a, "leg4"]]:
            if not nxt or nxt == here:
                continue
            d0 = t + config.TURN_MIN
            if d0 > DAY_MIN - 1:
                break
            a1 = d0 + block_min(here, nxt)
            kind = "return_to_mci" if nxt == config.HUB else "downstream"
            legs.append(_leg(a, f"{a}-{here}{nxt}", here, nxt, d0, a1, kind, f.flight_id))
            here, t = nxt, a1
            if nxt == config.HUB:          # the 67-departure schedule has no second MCI departure
                later = [x for x in [ac.loc[a, "leg3"], ac.loc[a, "leg4"]] if x and x != config.HUB]
                if later and kind == "return_to_mci":
                    implied_extra.append({"aircraft_id": a, "next_leg_after_return": later[0]})
                break
    legs_df = pd.DataFrame(legs)
    end = legs_df.sort_values("arr_min").groupby("aircraft_id").tail(1)[["aircraft_id", "dest", "arr_time"]]
    end = end.rename(columns={"dest": "end_of_day_station", "arr_time": "end_of_day_arrival"})
    end["overnight_at_mci_day1"] = end["aircraft_id"].isin(overnighters)
    legs_df.attrs["implied_extra_mci_departures"] = implied_extra
    return legs_df, end


def _leg(aircraft_id, leg_id, origin, dest, dep, arr, kind, linked_flight):
    return {"leg_id": leg_id, "aircraft_id": aircraft_id, "origin": origin, "dest": dest,
            "dep_min": dep, "arr_min": arr, "dep_time": iso(dep), "arr_time": iso(arr),
            "block_min": arr - dep, "kind": kind, "linked_mci_flight": linked_flight, "synthetic": kind != "mci_departure"}


# --- 2. crew duty timelines consistent with the dataset's remaining hours ----------------------
def build_crew_duty(rec: Reconciled, rng: random.Random) -> pd.DataFrame:
    flights = rec.flights.set_index("crew_id")
    rows = []
    for _, c in rec.crews.iterrows():
        f = flights.loc[c.crew_id]
        dep = t2m(f.dep_time)
        target = float(c.pilot_duty_left_h)
        best = None
        for report in range(dep - 12 * 60, dep - 55, 5):
            elapsed = (dep - report) / 60
            before = 0 if elapsed < 1.75 else 1 if elapsed < 4.5 else 2 if elapsed < 7.5 else 3
            for after in (0, 1, 2):
                n = before + 1 + after
                limit = part117.max_fdp_hours(part117.hhmm(report), n)
                err = abs(limit - elapsed - target)
                cand = (err, report, n, before, after, limit)
                if best is None or cand < best:
                    best = cand
        err, report, n, before, after, limit = best
        fa_elapsed = max(1.0, 14.0 - float(c.fa_duty_left_h))
        fa_report = dep - int(round(fa_elapsed * 60))
        duty_end = report + int(limit * 60)
        rows.append({
            "crew_id": c.crew_id, "flight_id": f.flight_id, "mci_dep_time": f.dep_time,
            "pilot_report_time": iso(report), "segments_planned": n, "segments_before_mci": before,
            "segments_after_mci": after, "pilot_fdp_limit_h": limit, "pilot_duty_left_at_dep_h": target,
            "pilot_duty_left_model_h": round(limit - (dep - report) / 60, 2), "model_error_h": round(err, 2),
            "pilot_fdp_end_time": iso(duty_end), "max_extension_h": part117.MAX_EXTENSION_H,
            "fa_report_time": iso(fa_report), "fa_duty_limit_h": 14.0, "fa_duty_left_at_dep_h": float(c.fa_duty_left_h),
            "fa_duty_end_time": iso(fa_report + 14 * 60),
            "earliest_next_report_pilot": iso(duty_end + int(part117.MIN_REST_H * 60)),
            "earliest_next_report_fa": iso(fa_report + 14 * 60 + 10 * 60),
            "ack_channel": rng.choice(["app", "app", "app", "text", "phone"]),
            "synthetic": True,
        })
    return pd.DataFrame(rows)


# --- 3. individual passengers and PNRs ----------------------------------------------------------
def _pick(rng: random.Random, dist: dict):
    r, acc = rng.random(), 0.0
    for k, p in dist.items():
        acc += p
        if r <= acc:
            return k
    return list(dist)[-1]


def build_passengers(rec: Reconciled, legs: pd.DataFrame, rng: random.Random) -> tuple[pd.DataFrame, pd.DataFrame]:
    flights = rec.flights.sort_values("dep_time")
    arrivals = legs[legs.dest == config.HUB].copy()
    last_to_dest = flights.groupby("dest")["dep_time"].max().to_dict()
    pax_rows, pnr_rows = [], []
    letters = string.ascii_uppercase
    used_pnr = set()

    def new_pnr():
        while True:
            p = "".join(rng.choice(letters) for _ in range(6))
            if p not in used_pnr:
                used_pnr.add(p)
                return p

    for _, f in flights.iterrows():
        n, dep = int(f.booked), t2m(f.dep_time)
        idx = list(range(n))
        rng.shuffle(idx)
        um = set(idx[: f.um])
        rest = idx[f.um:]
        wheel = set(rest[: f.wheelchair])
        conn_pool = [i for i in idx if i not in um]
        rng.shuffle(conn_pool)
        conn = set(conn_pool[: f.connecting])
        intl = set(range(n)) if f.dest in config.INTERNATIONAL else set(rng.sample([i for i in idx if i not in um], min(f.international, n - f.um)))
        feeders = arrivals[(arrivals.arr_min <= dep - 35) & (arrivals.arr_min >= dep - 6 * 60)]
        # parties: UMs travel alone; others grouped
        others = [i for i in idx if i not in um]
        parties = [[i] for i in um]
        k = 0
        while k < len(others):
            size = min(_pick(rng, config.PARTY_SIZE_DIST), len(others) - k)
            parties.append(others[k:k + size])
            k += size
        for party in parties:
            pnr = new_pnr()
            bundle = _pick(rng, config.FARE_BUNDLE_DIST)
            channel = _pick(rng, config.CHANNEL_DIST)
            party_conn = any(i in conn for i in party)
            feeder = feeders.sample(1, random_state=rng.randint(0, 10**6)).iloc[0] if party_conn and len(feeders) else None
            origin = feeder.origin if feeder is not None else config.HUB
            for i in party:
                is_intl = i in intl
                final = f.dest
                onward = None
                if is_intl and f.dest not in config.INTERNATIONAL:
                    onward = rng.choice(sorted(config.INTERNATIONAL))
                    final = onward
                age = rng.randint(5, 11) if i in um else rng.randint(62, 90) if i in wheel and rng.random() < 0.7 else rng.randint(18, 80)
                fare = round(config.COSTS["base_fare_usd"] + config.COSTS["fare_per_mile_usd"] * dist_nm(origin, final) if origin in config.AIRPORTS and final in config.AIRPORTS else config.COSTS["base_fare_usd"], 2)
                pax_rows.append({
                    "pax_id": f"{f.flight_id}-P{i + 1:03d}", "pnr": pnr, "flight_id": f.flight_id, "party_size": len(party),
                    "origin": origin, "final_dest": final, "onward_international": onward,
                    "connecting": i in conn, "inbound_leg_id": feeder.leg_id if feeder is not None and i in conn else None,
                    "unaccompanied_minor": i in um, "wheelchair_service": i in wheel, "international_itinerary": is_intl,
                    "age": age, "fare_bundle": "Choice" if i in um and bundle == "Basic" else bundle,
                    "rr_tier": _pick(rng, config.RR_TIER_DIST), "contact_channel": channel,
                    "last_flight_of_day_to_dest": f.dep_time == last_to_dest[f.dest], "fare_usd": fare, "synthetic": True,
                })
            pnr_rows.append({"pnr": pnr, "flight_id": f.flight_id, "party_size": len(party), "fare_bundle": bundle,
                             "contact_channel": channel, "has_um": any(i in um for i in party), "synthetic": True})
    return pd.DataFrame(pax_rows), pd.DataFrame(pnr_rows)


# --- 4. hotels (20 within 15 miles) --------------------------------------------------------------
def build_hotels(rec: Reconciled, rng: random.Random) -> pd.DataFrame:
    ds = rec.hotels_dataset.copy()
    ds["letter"] = ds.hotel.str.split().str[-1]
    tiers = rec.hotel_tiers.set_index("hotel_letter")
    rows = []
    for letter, t in tiers.iterrows():
        match = ds[ds.letter == letter]
        if not match.empty:
            h = match.iloc[0]
            rows.append({"hotel_id": f"H-{letter}", "name": h.hotel, "tier": t.tier, "radius_mi": t.radius_mi,
                         "miles": float(h.miles), "total_rooms": int(h.total_rooms), "rooms_sold": int(h.rooms_sold),
                         "rooms_available": int(h.rooms_available), "rate_usd": float(h.disruption_rate_usd),
                         "contracted_rate_usd": float(t.contracted_rate_usd), "shuttle": h.shuttle,
                         "bus_capacity": int(h.bus_capacity), "last_checkin": str(h.last_checkin),
                         "use_preference": h.use_preference, "synthetic": False})
        else:
            total = {"Luxury": rng.randint(150, 240), "Moderate": rng.randint(110, 190), "Economy": rng.randint(70, 130)}[t.tier]
            sold = int(total * rng.uniform(0.86, 0.97))
            lo, hi = (5, 10) if t.radius_mi == 10 else (10.5, 15)
            rows.append({"hotel_id": f"H-{letter}", "name": f"{'Airport' if t.radius_mi == 10 else 'Metro'} Hotel {letter}",
                         "tier": t.tier, "radius_mi": t.radius_mi, "miles": round(rng.uniform(lo, hi), 1),
                         "total_rooms": total, "rooms_sold": sold, "rooms_available": total - sold,
                         "rate_usd": float(t.contracted_rate_usd), "contracted_rate_usd": float(t.contracted_rate_usd),
                         "shuttle": "Yes" if t.radius_mi == 10 and rng.random() < 0.7 else "Limited",
                         "bus_capacity": rng.choice([14, 20, 24, 30]), "last_checkin": rng.choice(["23:00", "24:00"]),
                         "use_preference": rng.choice(["Mixed", "Passenger preferred", "Crew preferred"]), "synthetic": True})
    return pd.DataFrame(rows)


# --- 5. MCI staff roster and vendors --------------------------------------------------------------
STAFF_PLAN = {  # role: (AM, PM, Night) headcount — ASSUMPTION
    "gate_agent": (18, 16, 6), "customer_service_agent": (12, 12, 4), "ramp_agent": (40, 36, 12),
    "operations_agent": (4, 4, 2), "station_leader": (2, 2, 1), "line_mechanic": (6, 6, 4),
    "baggage_service": (3, 3, 1), "cleaning_contractor": (10, 10, 6), "catering_contractor": (8, 8, 2),
    "fuel_contractor": (6, 6, 4),
}
SHIFTS = {"AM": ("04:00", "12:30"), "PM": ("12:00", "20:30"), "Night": ("20:00", "04:30")}


def build_staff(rng: random.Random) -> pd.DataFrame:
    rows = []
    for role, counts in STAFF_PLAN.items():
        for (shift, (start, end)), n in zip(SHIFTS.items(), counts):
            for k in range(n):
                rows.append({"staff_id": f"{role[:3].upper()}-{shift}-{k + 1:02d}", "role": role, "shift": shift,
                             "shift_start": start, "shift_end": end,
                             "employer": "contractor" if role.endswith("contractor") else "Southwest",
                             "commute_miles": round(rng.uniform(3, 40), 1), "on_call": rng.random() < 0.12,
                             "synthetic": True})
    return pd.DataFrame(rows)


VENDORS = [
    ("V-CAT", "Caterer", "catering", "contract POC call / email", "Approve schedule"),
    ("V-FUEL", "Fuel consortium", "fuel", "radio call", "Confirm fueling plan"),
    ("V-DEICE", "Deice vendor", "deicing", "radio call", "Confirmation"),
    ("V-LUG", "Luggage handlers", "baggage", "call, radio", "Confirm luggage process changes"),
    ("V-CLEAN", "Cleaning contractor", "cleaning", "contract POC call / DM / email", "Verify reports and schedules"),
    ("V-CONC", "Concession vendors", "concessions", "email, phone", "Restock"),
    ("V-BUS", "Bus / van company", "ground_transport", "call, text, web", "Confirm booking"),
    ("V-HOTELS", "Hotel group (A-V)", "lodging", "call, text, email, web", "Confirm room block"),
]


def build_vendors() -> pd.DataFrame:
    return pd.DataFrame([{"vendor_id": v[0], "name": v[1], "service": v[2], "touchpoint": v[3],
                          "human_role": v[4], "synthetic": True} for v in VENDORS])


# --- 6. stakeholder touchpoint registry (from the class board) -------------------------------------
STAKEHOLDERS = [
    # name, group, activity, goal, touchpoint, ai_role, human_role, owner_agent
    ("Cabin crew", "1E", "Assist passengers", "Keep them safe and satisfied", "internal direct call / DM", "Book rooms; revised schedule recommendation", "Authorize leave or schedule change", "scheduling"),
    ("Cleaning personnel", "1E", "Clean", "Clean and safe environment", "contract POC call / DM / email", "Generate revised schedules", "Verify reports and schedules", "scheduling"),
    ("ATC", "3", "Track flights, coordinate takeoff and landing", "Optimize traffic, flight safety", "radio", "Recommend schedule; detect bottlenecks", "Make final decisions", "aircraft_route"),
    ("Airport management", "3", "Operate facilities", "Smooth airport operations", "email, phone, messaging", "Analyze risks and recommendations", "Coordinate opening/closure decisions", "communications"),
    ("Pilots", "3", "Fly aircraft", "Arrive safely", "radio, call, DM", "NO gen AI", "Enable autopilot / fly", "scheduling"),
    ("Emergency services", "3", "Manage incidents", "Rapid response, protect people", "phone, emergency radio", "Recommend strategic staging point", "Proceed with emergency procedures", "communications"),
    ("Ramp and airfield operations", "3", "Coordinate supporting services", "On-time schedule", "phone, radio", "Recommend gate assignments", "Approve gate assignments", "aircraft_route"),
    ("Mechanics", "1E", "Fix aircraft issues", "Maximum safety and usability", "radio, ticket system, phone", "Possible solutions; source parts", "Fix plane", "maintenance"),
    ("Customer service MCI", "4", "Provide passenger info", "Better experience, less stress", "chatbot, phone, in person", "Handle minor issues", "Complex situations", "customer_service"),
    ("Southwest at MCI leadership", "4", "Support SW priorities locally", "Local leadership", "internal call, email, DM", "Continuous updates", "Local decisions", "communications"),
    ("COO / Southwest HQ", "1E", "Big decision making", "Maintain operations system-wide", "call, email, DM", "Decision support", "Make decisions and provide direction", "orchestrator"),
    ("Gate agents", "1E", "Ticketing and boarding", "Get passengers safely on the plane", "gate announcements", "Info about passengers and solutions", "Communicate with passengers", "customer_service"),
    ("Caterers", "4", "Provide food and drinks aboard", "Keep customers satisfied", "contract POC call / email", "Generate revised schedules", "Approve schedule", "communications"),
    ("Other carriers", "3", "Find seats/routes", "Get passengers to destination", "digital system, email, call", "Find seats in partner network", "Confirm booking", "customer_service"),
    ("Customs and Border Protection", "5", "Inspect people and goods", "Laws followed at entry", "official channels", "Generate revised schedules", "Approve schedule changes", "communications"),
    ("TSA", "5", "Oversee checkpoints", "Keep everyone safe", "official channels", "Generate revised schedules", "Adjust staffing", "communications"),
    ("FAA", "5", "Monitor and support the NAS", "Federal oversight of airspace", "official channels / CDM", "Generate revised schedules", "Traffic management decisions", "aircraft_route"),
    ("Luggage handlers", "5", "Move and sort luggage", "Bags to the right place", "call, radio", "Confirm luggage process changes; update staffing", "Confirmation", "communications"),
    ("Deice vendor", "5", "Deice aircraft", "Safe-to-fly aircraft", "radio", "Schedule and aircraft state updates", "Confirmation", "communications"),
    ("Fuel consortium", "5", "Supply fuel", "Correct fuel load", "radio", "Schedule and priority changes", "Confirmation", "communications"),
    ("Customer service Southwest", "4", "Complaints and customer help", "Help with any issue", "external chatbot, call support", "Handle minor issues", "Complex situations", "customer_service"),
    ("Concession vendors", "4", "Sell food", "Resources for customers", "email, phone", "Status and restock outlook", "Restock", "communications"),
    ("Hotels and transport", "4", "Host and transport passengers", "Comfortable stay", "call, text, email, web/app", "See availability; book rooms", "Confirm booking", "customer_service"),
    ("KC community", "-", "-", "-", "media / public channels", "Status updates", "Public statements", "communications"),
    ("Passengers (all types)", "1C", "Travel", "Reach destination safely and on time", "email / text / app, announcements, chatbot", "Simple redirection workflow / support", "Face-to-face contact", "customer_service"),
]


def build_stakeholders() -> pd.DataFrame:
    cols = ["name", "group", "activity", "goal", "touchpoint", "ai_role", "human_role", "owner_agent"]
    df = pd.DataFrame(STAKEHOLDERS, columns=cols)
    df.insert(0, "stakeholder_id", [f"S{i + 1:02d}" for i in range(len(df))])
    df["source"] = "class whiteboard (Class_Workshop_Notes.md)"
    return df


# --- 7. scenario timeline (keynote events + synthetic detail) --------------------------------------
def build_timeline() -> pd.DataFrame:
    d1 = lambda hm: f"{config.DAY1.isoformat()}T{hm}"
    d2 = lambda hm: f"{config.DAY2.isoformat()}T{hm}"
    ev = [
        (d1("08:00"), "forecast", "Severe storms possible tomorrow 11:00-19:00", {"confidence": 0.5, "window": "11:00-19:00", "hazards": "heavy rain, lightning, gusts >50 mph, flooding, hail, possible tornado"}, "keynote"),
        (d1("18:00"), "forecast", "Confidence rises; 60-70 mph winds; closure possible", {"confidence": 0.7, "window": "11:00-19:00", "winds_mph": "60-70"}, "keynote"),
        (d2("07:00"), "forecast", "Storm developing faster; multiple waves possible", {"confidence": 0.9, "window": "11:00-19:00", "waves": "multiple"}, "keynote"),
        (d2("07:00"), "atc", "ATC discussing traffic-management initiatives later today", {}, "keynote"),
        (d2("09:00"), "weather", "Cells about 170 miles west", {"cell_distance_mi": 170, "departure_completion_pct": 96}, "keynote"),
        (d2("09:00"), "atc", "Arrival rates could begin decreasing around 10:00", {"aar_expected_drop_at": "10:00"}, "keynote"),
        (d2("10:00"), "weather", "Thunderstorms about 25 miles west; lightning near airport", {"cell_distance_mi": 25, "lightning_near_airport": True}, "keynote"),
        (d2("10:00"), "atc", "Significant arrival restrictions; average inbound delay 38 min", {"avg_inbound_delay_min": 38, "aar": 28}, "keynote (aar synthetic)"),
        (d2("10:00"), "rumor", "Social media: 'the airport is closing' (it is not)", {"verified_status": "open"}, "keynote"),
        (d2("10:40"), "lightning", "Lightning within 3 miles: ramp closed", {"radius_mi": 3, "ramp_open": False}, "synthetic"),
        (d2("11:05"), "lightning", "No strikes within 5 miles for 15 min: ramp reopened", {"ramp_open": True}, "synthetic"),
        (d2("11:15"), "gdp", "FAA Ground Delay Program for MCI", {"avg_delay_min": 47, "potential_delay_min": "90-120", "aar": 20}, "keynote (aar synthetic)"),
        (d2("12:05"), "lightning", "Lightning within 3 miles: ramp closed", {"radius_mi": 3, "ramp_open": False}, "synthetic"),
        (d2("12:20"), "ground_stop", "GDP converted to Ground Stop: no departures toward MCI", {"probability_of_extension": "Medium", "aar": 0}, "keynote (POE synthetic)"),
        (d2("12:20"), "airborne", "A31 airborne from DEN: 158 pax, 42 connecting, 3 wheelchair, crew 4:20 duty left, 55 min hold/diversion fuel", {"aircraft_id": "A31", "origin": "DEN", "pax": 158, "connecting": 42, "wheelchair": 3, "crew_duty_left_h": 4.33, "fuel_min": 55}, "keynote"),
        (d2("12:30"), "directive", "COO: we have an airline system problem; team has 30 minutes", {}, "keynote"),
        (d2("14:00"), "ground_stop", "Ground Stop extended", {"probability_of_extension": "High"}, "synthetic"),
        (d2("15:10"), "lightning", "Gap between waves: ramp reopened for 25 min", {"ramp_open": True}, "synthetic"),
        (d2("15:35"), "lightning", "Second wave: ramp closed", {"ramp_open": False}, "synthetic"),
        (d2("18:00"), "closure_risk", "Slow-moving complex: 12-24 h more, worst case 24-36 h; hotels nearly exhausted", {"extra_hours": "12-24", "worst_case_hours": "24-36"}, "keynote"),
    ]
    return pd.DataFrame([{"event_id": f"E{i + 1:02d}", "time": t, "kind": k, "summary": s, "payload": p, "source": src}
                         for i, (t, k, s, p, src) in enumerate(ev)])


# --- 8. costs ------------------------------------------------------------------------------------
COST_SOURCES = config.PACK.cost_sources


def build_costs() -> pd.DataFrame:
    return pd.DataFrame([{"item": k, "value": v, "source": COST_SOURCES.get(k, "")} for k, v in config.COSTS.items()])


# --- 9. Thursday (Day 3) schedule ----------------------------------------------------------------
def build_day3(rec: Reconciled, end_of_day: pd.DataFrame) -> pd.DataFrame:
    d3 = rec.flights[["flight_id", "dep_time", "dest", "aircraft_type", "seats"]].copy()
    d3["flight_id"] = d3["flight_id"] + "-D3"
    d3["date"] = config.DAY3.isoformat()
    first_wave = d3.sort_values("dep_time").head(config.OVERNIGHT_AIRCRAFT)["flight_id"]
    d3["first_wave"] = d3["flight_id"].isin(first_wave)
    d3["aircraft_id"] = None                 # tail assignment is decided by the recovery plan
    d3["crew_id"] = None                     # crew assignment is decided by the recovery plan
    d3["assumption"] = "same daily schedule repeats on Thursday; tails and crews assigned during recovery"
    return d3


def generate(rec: Reconciled) -> dict[str, pd.DataFrame]:
    rng = random.Random(config.SEED)
    legs, end = build_rotations(rec, rng)
    crew_duty = build_crew_duty(rec, rng)
    pax, pnrs = build_passengers(rec, legs, rng)
    return {
        "aircraft_legs": legs, "aircraft_end_of_day": end, "crew_duty": crew_duty,
        "passengers": pax, "pnrs": pnrs, "hotels": build_hotels(rec, rng), "staff": build_staff(rng),
        "vendors": build_vendors(), "stakeholders": build_stakeholders(), "timeline": build_timeline(),
        "costs": build_costs(), "day3_schedule": build_day3(rec, end),
    }
