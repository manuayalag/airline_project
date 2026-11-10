"""Build the STORMDESK database: load -> reconcile -> synthesize -> SQLite + CSV + reports.

Run:  python -m stormdesk.data.build_db
"""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime

import pandas as pd

from stormdesk import config
from stormdesk.data import loaders, reconcile, synth

DICTIONARY = {
    "flights": ("class (docx + xlsx, reconciled)", "One row per scheduled MCI departure on the storm day (Day 2). booked = xlsx, booked_docx kept; both priority labels kept."),
    "aircraft": ("class (xlsx)", "Aircraft status, maintenance deadline, next legs 1-4, recovery priority."),
    "crews": ("class (xlsx)", "Crew package (2 pilots + 4 FAs), base, duty hours remaining at departure, legality risk."),
    "reserves": ("class (xlsx)", "Reserve pilot pairs and FA teams at MCI."),
    "later_capacity": ("class (xlsx)", "Open seats on later same-day flights by destination (use this, not per-flight sums)."),
    "hotels_dataset": ("class (xlsx)", "Hotel inventory A-G as given."),
    "network": ("class (tiers xlsx)", "Southwest regions and frequency tiers (typos fixed and logged)."),
    "transport": ("class (transport xlsx)", "Van fleet, rentals and Uber XL rates."),
    "hotel_tiers": ("class (transport xlsx)", "Contracted hotel rates by tier for hotels A-V."),
    "conflicts": ("generated", "Every disagreement between sources, the value chosen and the rule used."),
    "aircraft_legs": ("SYNTHETIC", "Day-2 rotation of every aircraft: inbound to MCI, the MCI departure, downstream legs. Block times from great-circle distance."),
    "aircraft_end_of_day": ("SYNTHETIC", "Where each aircraft ends Day 2 (drives Thursday first-wave readiness)."),
    "crew_duty": ("SYNTHETIC", "Report times and FDP limits solved so Part 117 Table B reproduces the dataset's duty remaining."),
    "passengers": ("SYNTHETIC", "One row per booked passenger, consistent with the per-flight counts (UM, wheelchair, connecting, international)."),
    "pnrs": ("SYNTHETIC", "Booking records grouping passengers into parties."),
    "hotels": ("class A-G + SYNTHETIC H-V", "All 20 hotels within 15 miles with availability."),
    "staff": ("SYNTHETIC", "MCI station staff and contractors by role and shift."),
    "vendors": ("SYNTHETIC from class board", "Vendors and their touchpoints."),
    "stakeholders": ("class board", "Stakeholder touchpoint registry used by Communications."),
    "timeline": ("keynote + SYNTHETIC detail", "Scenario events Day 1 08:00 to Day 2 18:00 (ramp closures, AAR, POE are synthetic)."),
    "costs": ("A4A / class files / ASSUMPTION", "Cost parameters with source per item."),
    "day3_schedule": ("SYNTHETIC (assumption)", "Thursday schedule = same daily schedule; first wave = first 11 departures."),
}


def _to_sql(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    for c in out.columns:
        if out[c].map(lambda v: isinstance(v, (dict, list))).any():
            out[c] = out[c].map(lambda v: json.dumps(v) if isinstance(v, (dict, list)) else v)
    return out


def build() -> dict:
    raw = loaders.load_all()
    rec = reconcile.reconcile(raw)
    syn = synth.generate(rec)

    # extra policy check that needs synthetic context: UMs on international itineraries
    f = rec.flights
    for _, r in f[(f.um > 0) & (f.is_international)].iterrows():
        rec.conflicts.append(reconcile.Conflict(
            "policy", r.flight_id, "um_on_international", {"um": int(r.um), "dest": r.dest},
            "keep in data; Compliance flags it", "Southwest CoC: no UMs on international itineraries (research/04 §4)", "material"))

    legs = syn["aircraft_legs"]
    arrivals = legs[legs.dest == config.HUB]
    rec.conflicts.append(reconcile.Conflict(
        "schedule", "MCI", "arrivals_day2",
        {"synthetic_rotations": len(arrivals), "inbound_feeding_departures": int((arrivals.kind == "inbound").sum()),
         "returns_from_xlsx_legs": int((arrivals.kind == "return_to_mci").sum()), "keynote_expected_arrivals": 67},
        "keep rotations implied by the files", "xlsx next legs send more aircraft back to MCI than the keynote count", "material"))
    f31 = rec.flights.set_index("flight_id").loc["F31"]
    c31 = rec.crews.set_index("crew_id").loc["C31"]
    rec.conflicts.append(reconcile.Conflict(
        "scenario", "A31", "keynote_vs_files",
        {"keynote_pax": 158, "docx_pax_F31": int(f31.booked_docx), "xlsx_pax_F31": int(f31.booked),
         "keynote_crew_duty_left": "4:20", "xlsx_pilot_left_h": float(c31.pilot_duty_left_h), "xlsx_fa_left_h": float(c31.fa_duty_left_h)},
        "keynote values used for the airborne inbound leg ARR-31 (timeline event); files kept for F31",
        "the keynote scenario overrides for the A31 event", "material"))
    extra = legs.attrs.get("implied_extra_mci_departures", [])
    if extra:
        rec.conflicts.append(reconcile.Conflict(
            "schedule", "MCI", "implied_extra_departures",
            {"aircraft_returning_then_leaving_again": len(extra), "class_schedule_departures": 67},
            "rotations stop at the return to MCI", "the 67-departure schedule is the source of truth for MCI departures", "warning"))

    tables = {
        "flights": rec.flights, "aircraft": rec.aircraft, "crews": rec.crews, "reserves": rec.reserves,
        "later_capacity": rec.later_capacity, "hotels_dataset": rec.hotels_dataset, "network": rec.network,
        "transport": rec.transport, "hotel_tiers": rec.hotel_tiers, "conflicts": rec.conflicts_df(), **syn,
    }

    config.PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    config.REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    if config.DB_PATH.exists():
        config.DB_PATH.unlink()
    with sqlite3.connect(config.DB_PATH) as con:
        for name, df in tables.items():
            _to_sql(df).to_sql(name, con, index=False)
            _to_sql(df).to_csv(config.PROCESSED_DIR / f"{name}.csv", index=False)
        meta = pd.DataFrame([{"key": "built_at", "value": datetime.now().isoformat(timespec="seconds")},
                             {"key": "seed", "value": str(config.SEED)}, {"key": "state_version", "value": "1"}])
        meta.to_sql("meta", con, index=False)

    stats = summary_stats(tables)
    _write_conflicts_report(rec, stats)
    _write_dictionary(tables, stats)
    return {"tables": tables, "stats": stats, "reconciled": rec}


def summary_stats(t: dict) -> dict:
    legs, pax, crew, f = t["aircraft_legs"], t["passengers"], t["crew_duty"], t["flights"]
    arrivals = legs[legs.dest == config.HUB]
    end = t["aircraft_end_of_day"]
    d3 = t["day3_schedule"]
    at_mci = set(end[end.end_of_day_station == config.HUB].aircraft_id)
    first_wave = d3[d3.first_wave]
    first_wave_types = first_wave.aircraft_type.value_counts().to_dict()
    return {
        "flights": len(f), "booked_xlsx": int(f.booked.sum()), "booked_docx": int(f.booked_docx.sum()),
        "passenger_rows": len(pax), "pnrs": len(t["pnrs"]),
        "um": int(pax.unaccompanied_minor.sum()), "wheelchair": int(pax.wheelchair_service.sum()),
        "connecting": int(pax.connecting.sum()), "international_itinerary": int(pax.international_itinerary.sum()),
        "mci_arrivals_day2": len(arrivals), "inbound_arrivals": int((arrivals.kind == "inbound").sum()),
        "returns_to_mci": int((arrivals.kind == "return_to_mci").sum()),
        "aircraft_ending_day2_at_mci_normal_ops": len(at_mci), "thursday_first_wave_departures": len(first_wave),
        "thursday_first_wave_by_type": first_wave_types,
        "crew_model_max_error_h": float(crew.model_error_h.max()), "crew_model_mean_error_h": round(float(crew.model_error_h.mean()), 3),
        "hotels": len(t["hotels"]), "rooms_available_all_hotels": int(t["hotels"].rooms_available.sum()),
        "rooms_available_dataset_A_G": int(t["hotels_dataset"].rooms_available.sum()),
        "rooms_needed_estimate": int(f.hotel_rooms_est.sum()), "staff_rows": len(t["staff"]),
        "timeline_events": len(t["timeline"]), "conflicts": len(t["conflicts"]),
    }


def _write_conflicts_report(rec, stats: dict) -> None:
    df = rec.conflicts_df()
    summary = df.groupby(["category", "field", "severity"]).size().reset_index(name="count")
    lines = ["# Data conflicts report", "",
             f"*Generated by `python -m stormdesk.data.build_db`. {len(df)} conflict rows. The precedence rules are in PROGRESS.md.*",
             "", "## Summary", "", summary.to_markdown(index=False), "", "## Material conflicts (not per-flight noise)", ""]
    mat = df[(df.severity == "material") & ~df.field.isin(["type", "priority"])]
    lines.append(mat[["category", "entity", "field", "sources", "chosen", "rule"]].to_markdown(index=False))
    lines += ["", "## Aircraft type conflicts (docx vs xlsx)", "",
              df[df.field == "type"][["entity", "sources", "chosen"]].to_markdown(index=False),
              "", "## Priority conflicts (docx vs xlsx)", "",
              df[df.field == "priority"][["entity", "sources"]].to_markdown(index=False), ""]
    (config.REPORTS_DIR / "CONFLICTS.md").write_text("\n".join(lines), encoding="utf-8")


def _write_dictionary(tables: dict, stats: dict) -> None:
    lines = ["# Data dictionary", "", "*Generated by `python -m stormdesk.data.build_db`. SYNTHETIC tables are generated with seed "
             f"{config.SEED} to be consistent with the class files; assumptions live in `stormdesk/config.py`.*", "",
             "## Key numbers", "", pd.DataFrame(list(stats.items()), columns=["metric", "value"]).to_markdown(index=False), "",
             "## Tables", ""]
    for name, df in tables.items():
        origin, desc = DICTIONARY.get(name, ("", ""))
        lines += [f"### `{name}` · {len(df)} rows · {origin}", "", desc, "", "Columns: " + ", ".join(f"`{c}`" for c in df.columns), ""]
    (config.REPORTS_DIR / "DATA_DICTIONARY.md").write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    out = build()
    for k, v in out["stats"].items():
        print(f"{k:45s} {v}")
    print(f"\nDB: {config.DB_PATH}\nReports: {config.REPORTS_DIR}")
