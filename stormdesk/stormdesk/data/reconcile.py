"""Reconcile the class files into canonical tables and a conflict log.

Source precedence (team decision 2026-10-26, PROGRESS.md):
- operational fields (aircraft type/status, crew, maintenance, passenger attributes) -> xlsx dataset
- schedule fields (departure time, next destination) -> docx schedule
- priority -> both kept, disagreement logged
- passenger totals -> kept per source
Conflicts are never resolved silently: every disagreement becomes a row in the conflict log.
"""

from __future__ import annotations

from dataclasses import dataclass, field, asdict

import pandas as pd

from stormdesk import config

KEYNOTE_FACTS = [
    # (fact, value, where in the keynote) — used to cross-check dataset totals
    ("southwest_departures", 67, "Day 1 08:00 slide"),
    ("expected_arrivals", 67, "Day 1 08:00 slide"),
    ("arriving_departing_pax", 15000, "Day 1 08:00 slide (approx.)"),
    ("overnight_aircraft", 11, "Day 1 08:00 slide"),
    ("departing_pax_day2_0700", 7400, "Day 2 07:00 slide (approx.)"),
    ("departing_pax_day2_1000", 8215, "Day 2 10:00 slide"),
    ("departures_remaining_day2_1000", 53, "Day 2 10:00 slide"),
]

TIER_CODE_FIXES = {"MDM": "MDW", "PHX": "PHX", "BOX": "BOS"}   # typos in the tiers file


@dataclass
class Conflict:
    category: str
    entity: str
    field: str
    sources: dict
    chosen: object
    rule: str
    severity: str = "info"          # info | warning | material

    def row(self) -> dict:
        d = asdict(self)
        d["sources"] = "; ".join(f"{k}={v}" for k, v in self.sources.items())
        return d


@dataclass
class Reconciled:
    flights: pd.DataFrame
    aircraft: pd.DataFrame
    crews: pd.DataFrame
    reserves: pd.DataFrame
    later_capacity: pd.DataFrame
    hotels_dataset: pd.DataFrame
    network: pd.DataFrame
    transport: pd.DataFrame
    hotel_tiers: pd.DataFrame
    conflicts: list[Conflict] = field(default_factory=list)

    def conflicts_df(self) -> pd.DataFrame:
        return pd.DataFrame([c.row() for c in self.conflicts])


def reconcile(raw: dict) -> Reconciled:
    sched: pd.DataFrame = raw["schedule"]
    ds: dict = raw["dataset"]
    conflicts: list[Conflict] = []

    pax = ds["passengers"].rename(columns={
        "Flight ID": "flight_id", "Departure": "dep_time_xlsx", "Destination": "dest_xlsx", "Aircraft": "aircraft_id",
        "Crew": "crew_id_xlsx", "Booked Pax": "booked_xlsx", "Connecting Pax": "connecting", "Unaccompanied Minors": "um",
        "Wheelchair/Service": "wheelchair", "International Pax": "international", "Hotel Rooms Est.": "hotel_rooms_est",
        "Seats on Later Flights": "later_seats", "Pax Not Covered by Later Capacity": "uncovered",
        "Operational Priority": "priority_xlsx"})
    ac = ds["aircraft"].rename(columns={
        "Aircraft ID": "aircraft_id", "Type": "type_xlsx", "Current Location": "location_xlsx", "Fuel %": "fuel_pct",
        "Maintenance Deadline": "mx_deadline_raw", "Maintenance Status": "mx_status", "Next Leg 1": "leg1",
        "Next Leg 2": "leg2", "Next Leg 3": "leg3", "Next Leg 4": "leg4", "Recovery Priority": "recovery_priority"})

    # Rows align by order: docx seq i <-> xlsx F{i:02d} <-> A{i:02d}. Verify that alignment first.
    f = sched.merge(pax, left_on="aircraft_id", right_on="aircraft_id", how="outer", indicator=True)
    assert (f["_merge"] == "both").all(), "docx and xlsx do not share the same aircraft ids"
    f = f.drop(columns="_merge").merge(ac, on="aircraft_id", how="left")

    rows = []
    for _, r in f.sort_values("seq").iterrows():
        fid = r["flight_id"]
        if r["crew_id"] != r["crew_id_xlsx"]:
            conflicts.append(Conflict("crew", fid, "crew_id", {"docx": r["crew_id"], "xlsx": r["crew_id_xlsx"]},
                                      r["crew_id_xlsx"], "operational fields -> xlsx", "material"))
        # departure time: schedule wins
        if r["dep_time"] != r["dep_time_xlsx"]:
            conflicts.append(Conflict("schedule", fid, "dep_time", {"docx": r["dep_time"], "xlsx": r["dep_time_xlsx"]},
                                      r["dep_time"], "schedule fields -> docx", "warning"))
        # destination
        if r["dest"] != r["dest_xlsx"]:
            conflicts.append(Conflict("schedule", fid, "dest", {"docx": r["dest"], "xlsx": r["dest_xlsx"]},
                                      r["dest"], "schedule fields -> docx", "material"))
        # aircraft type: operational -> xlsx
        if r["aircraft_type"] != r["type_xlsx"]:
            conflicts.append(Conflict("aircraft", r["aircraft_id"], "type", {"docx": r["aircraft_type"], "xlsx": r["type_xlsx"]},
                                      r["type_xlsx"], "operational fields -> xlsx", "material"))
        # booked passengers: kept per source, xlsx used for passenger attributes
        if int(r["booked"]) != int(r["booked_xlsx"]):
            conflicts.append(Conflict("passengers", fid, "booked", {"docx": int(r["booked"]), "xlsx": int(r["booked_xlsx"])},
                                      int(r["booked_xlsx"]), "passenger attributes -> xlsx (docx kept as booked_docx)", "warning"))
        # priority: both kept
        if (r["priority"] or "") != (r["priority_xlsx"] or ""):
            conflicts.append(Conflict("priority", fid, "priority", {"docx": r["priority"] or "(blank)", "xlsx": r["priority_xlsx"]},
                                      "both kept; replaced by computed Flight Protection Priority Score",
                                      "priority -> keep both, use computed score", "material"))
        # next destination: schedule wins over xlsx Next Leg 2
        if r["next_dest"] != r["leg2"]:
            conflicts.append(Conflict("schedule", r["aircraft_id"], "next_destination", {"docx": r["next_dest"], "xlsx_leg2": r["leg2"]},
                                      r["next_dest"], "schedule fields -> docx", "warning"))
        if r["dest"] != r["leg1"]:
            conflicts.append(Conflict("schedule", r["aircraft_id"], "first_leg", {"docx_dest": r["dest"], "xlsx_leg1": r["leg1"]},
                                      r["dest"], "schedule fields -> docx", "warning"))
        seats = config.SEATS[r["type_xlsx"]]
        rows.append({
            "flight_id": fid, "seq": int(r["seq"]), "date": config.DAY2.isoformat(), "origin": config.HUB, "dest": r["dest"],
            "dep_time": r["dep_time"], "dep_time_xlsx": r["dep_time_xlsx"], "aircraft_id": r["aircraft_id"],
            "aircraft_type": r["type_xlsx"], "seats": seats, "crew_id": r["crew_id"],
            "booked": int(r["booked_xlsx"]), "booked_docx": int(r["booked"]),
            "connecting": int(r["connecting"]), "um": int(r["um"]), "wheelchair": int(r["wheelchair"]),
            "international": int(r["international"]), "hotel_rooms_est": int(r["hotel_rooms_est"]),
            "later_seats": int(r["later_seats"]), "uncovered": int(r["uncovered"]),
            "priority_docx": r["priority"], "priority_xlsx": r["priority_xlsx"],
            "next_dest": r["next_dest"], "is_international": r["dest"] in config.INTERNATIONAL,
        })
    flights = pd.DataFrame(rows)

    # capacity checks against the 2026 retrofit seat count (137) — informative only
    over = flights[(flights.aircraft_type == "737-700") & (flights.booked > config.SEATS_737_700_RETROFIT)]
    for _, r in over.iterrows():
        conflicts.append(Conflict("capacity", r.flight_id, "booked_vs_seats",
                                  {"booked": r.booked, "seats_2026_retrofit": config.SEATS_737_700_RETROFIT, "seats_legacy": 143},
                                  "use 143 (legacy config)", "seat count configurable (research/04 §2)", "info"))

    # aircraft
    aircraft = ac.copy()
    aircraft["type"] = aircraft["type_xlsx"]
    aircraft["seats"] = aircraft["type"].map(config.SEATS)
    aircraft["mx_deadline_literal"] = aircraft["mx_deadline_raw"].map(lambda s: _mmdd_to_iso(s, 0))
    shift = (config.DAY2 - config.DATASET_DATE).days if config.DATASET_DATE_MODE == "shift_to_storm_day" else 0
    aircraft["mx_deadline"] = aircraft["mx_deadline_raw"].map(lambda s: _mmdd_to_iso(s, shift))
    conflicts.append(Conflict("dates", "aircraft", "mx_deadline_date_basis",
                              {"dataset_date": config.DATASET_DATE.isoformat(), "storm_day": config.DAY2.isoformat(),
                               "mode": config.DATASET_DATE_MODE, "shift_days": shift},
                              "dataset dates read relative to the storm day" if shift else "literal dates",
                              "config.DATASET_DATE_MODE", "material"))
    aircraft["recovery_priority"] = aircraft["recovery_priority"]
    for _, r in aircraft.iterrows():
        if r["mx_deadline"] < f"{config.DAY2.isoformat()}T00:00":   # only possible in "literal" mode
            conflicts.append(Conflict("dates", r.aircraft_id, "mx_deadline",
                                      {"deadline": r["mx_deadline"], "storm_day": config.DAY2.isoformat()},
                                      r["mx_deadline"], "deadline already past on storm day: aircraft treated as AOG until maintained", "material"))
    loc_conf = (aircraft["location_xlsx"] == "MCI").sum()
    conflicts.append(Conflict("aircraft", "ALL", "current_location",
                              {"xlsx": f"{loc_conf} of 67 at MCI", "keynote": "11 aircraft overnight at MCI"},
                              "location_xlsx read as 'at MCI at its scheduled departure'; synthetic rotations place aircraft over the day",
                              "interpretation", "material"))
    aircraft = aircraft[["aircraft_id", "type", "seats", "location_xlsx", "fuel_pct", "mx_deadline", "mx_deadline_literal", "mx_status",
                         "leg1", "leg2", "leg3", "leg4", "recovery_priority"]]

    # crews
    crews = ds["crew"].rename(columns={
        "Crew ID": "crew_id", "Pilots": "pilots", "Flight Attendants": "flight_attendants", "Crew Base": "base",
        "Current Location": "location", "Pilot Duty Hrs Remaining": "pilot_duty_left_h", "FA Duty Hrs Remaining": "fa_duty_left_h",
        "Minimum Rest Hrs": "min_rest_h_dataset", "Hotel Needed if Cancelled": "hotel_if_cancelled",
        "Legality Risk": "legality_risk", "Deadhead Planned": "deadhead_planned"})
    crews["hotel_if_cancelled"] = crews["hotel_if_cancelled"].eq("Yes")
    crews["deadhead_planned"] = crews["deadhead_planned"].eq("Yes")
    low_rest = crews[crews.min_rest_h_dataset < 10]
    conflicts.append(Conflict("regulation", "crews", "min_rest_h",
                              {"dataset_values_below_10h": len(low_rest), "far_117_25": "10 h minimum"},
                              "enforce 10 h (pilots, 117.25) and 10 h (FAs, 121.467)", "regulation overrides dataset", "material"))
    mci_base = crews[crews.base == "MCI"]
    conflicts.append(Conflict("reality", "crews", "base",
                              {"dataset_MCI_based_crews": len(mci_base), "reality": "MCI is not a Southwest crew base (research/04 §3)"},
                              "keep dataset (simulation world)", "simulation keeps dataset; noted for realism", "info"))

    reserves = ds["reserves"].rename(columns={
        "Reserve ID": "reserve_id", "Resource Type": "resource_type", "Location": "location", "Available Time": "available_time",
        "Duty Hrs Available": "duty_hours", "Status": "status", "Constraint / Skill": "constraint"})

    later = ds["later_capacity"].rename(columns={
        "Destination": "dest", "Scheduled MCI Flights": "scheduled_flights", "Later Flights Remaining": "later_flights",
        "Total Open Seats Later": "open_seats_later", "Next Later Departure": "next_later_departure",
        "Connection Alternative": "connection_alternative", "Recovery Capacity": "recovery_capacity"})
    per_flight_sum = flights["later_seats"].sum()
    conflicts.append(Conflict("capacity", "later_capacity", "open_seats",
                              {"sum_per_flight": int(per_flight_sum), "sum_by_destination": int(later.open_seats_later.sum())},
                              "use destination-level table (no double counting)", "shared seats counted once", "material"))
    sched_count = flights.groupby("dest").size()
    for _, r in later.iterrows():
        n = int(sched_count.get(r.dest, 0))
        if n != int(r.scheduled_flights):
            conflicts.append(Conflict("schedule", r.dest, "scheduled_mci_flights",
                                      {"schedule_count": n, "later_capacity_tab": int(r.scheduled_flights)},
                                      n, "schedule fields -> docx", "warning"))

    hotels = ds["hotels"].rename(columns={
        "Hotel": "hotel", "Total Rooms": "total_rooms", "Rooms Sold": "rooms_sold", "Rooms Available": "rooms_available",
        "Disruption Rate $": "disruption_rate_usd", "Miles from MCI": "miles", "Shuttle": "shuttle",
        "Bus Capacity per Trip": "bus_capacity", "Last Check-in": "last_checkin", "Use Preference": "use_preference"})
    tiers = raw["transport"]["hotel_tiers"]
    for _, h in hotels.iterrows():
        letter = h.hotel.split()[-1]
        t = tiers[tiers.hotel_letter == letter]
        if not t.empty and float(t.contracted_rate_usd.iloc[0]) != float(h.disruption_rate_usd):
            conflicts.append(Conflict("hotels", h.hotel, "rate",
                                      {"inventory_disruption_rate": h.disruption_rate_usd,
                                       "transport_file_contracted_rate": t.contracted_rate_usd.iloc[0]},
                                      h.disruption_rate_usd, "inventory tab is the disruption-specific rate", "info"))

    # network tiers
    net = raw["tiers"].copy()
    tier_raw = net.attrs.get("tier_codes_raw", {})
    fixed = {}
    for code, tier in tier_raw.items():
        good = TIER_CODE_FIXES.get(code.upper(), code.upper())
        if good != code:
            conflicts.append(Conflict("network", code, "airport_code", {"tiers_file": code}, good, "typo fix", "info"))
        fixed[good] = tier
    net["tier"] = net["airport"].map(fixed).fillna("unlisted")

    # date of the schedule document vs storm day
    conflicts.append(Conflict("dates", "schedule", "date",
                              {"docx": sched.attrs.get("doc_date_text", ""), "xlsx_readme": "Simulation date October 6, 2026",
                               "keynote_storm_day": "Day 2 = Wednesday Oct 7, 2026"},
                              config.DAY2.isoformat(), "apply the daily schedule to the storm day", "material"))

    # totals vs keynote
    totals = {"docx_booked": int(flights.booked_docx.sum()), "xlsx_booked": int(flights.booked.sum()),
              "keynote_day2_0700": 7400, "keynote_day2_1000": 8215}
    conflicts.append(Conflict("passengers", "ALL", "departing_pax_total", totals, "xlsx for attributes; all shown",
                              "kept per source", "material"))

    return Reconciled(flights=flights, aircraft=aircraft, crews=crews, reserves=reserves, later_capacity=later,
                      hotels_dataset=hotels, network=net, transport=raw["transport"]["transport"],
                      hotel_tiers=tiers, conflicts=conflicts)


def _mmdd_to_iso(s: str, shift_days: int = 0) -> str:
    """'10/09 03:45' -> '2026-10-09T03:45' (plus an optional day shift)."""
    from datetime import datetime, timedelta
    mmdd, hm = str(s).split()
    m, d = mmdd.split("/")
    dt = datetime(config.DAY2.year, int(m), int(d), int(hm[:2]), int(hm[3:])) + timedelta(days=shift_days)
    return dt.strftime("%Y-%m-%dT%H:%M")


def summarize_conflicts(rec: Reconciled) -> pd.DataFrame:
    df = rec.conflicts_df()
    return df.groupby(["category", "field", "severity"]).size().reset_index(name="count")
