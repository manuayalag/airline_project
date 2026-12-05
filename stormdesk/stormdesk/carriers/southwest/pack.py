"""Southwest Airlines pack. Sources: research/04 (bases, policies), Form 10-K FY2025 (unions, fleet),
research/06 (process). Values marked ASSUMPTION are STORMDESK defaults to validate with Southwest."""

from __future__ import annotations

from stormdesk.carriers.base import CarrierPack, LaborGroup, Playbook, Policies, Station

_CREW = {"ATL", "BWI", "MDW", "DAL", "DEN", "HOU", "LAS", "LAX", "OAK", "MCO", "PHX", "BNA", "AUS"}
_HANGAR = {"ATL", "MDW", "DAL", "DEN", "HOU", "MCO", "PHX", "BWI"}
_STATIONS = sorted(_CREW | _HANGAR | {"MCI"})

PACK = CarrierPack(
    key="southwest",
    name="Southwest Airlines",
    # research/04 §2: 737-700 has 137 seats after the 2026 retrofit, 143 before; the class data books up to 138,
    # so 143 is kept and the 137 case reported.
    fleet_seats={"737-700": 143, "737-800": 175, "737 MAX 8": 175},
    stations={c: Station(c, c in _CREW, c in _HANGAR,
                         ("STL", "OMA", "DSM", "ICT", "TUL", "DEN", "DAL", "MDW", "BWI") if c == "MCI" else ())
              for c in _STATIONS},
    international=frozenset({"CUN", "SJD", "PVR", "MBJ", "PUJ"}),
    policies=Policies(
        um_min_age=5, um_max_age=11, um_allowed_international=False, um_overnight_window=("00:00", "05:00"),
        hotel_owed_if_uncontrollable=False, discounted_hotel_if_uncontrollable=True,
        voucher_controllable_usd=75.0, meal_after_controllable_delay_h=3.0,
        sources=("Southwest Contract of Carriage 09/2026", "Southwest Customer Service Commitment",
                 "DOT consent order 2023 (research/04 §4)"),
    ),
    playbook=Playbook(
        proactive_cancel_confidence=0.7,      # ASSUMPTION
        gdp_expected_delay_min=90,            # keynote: GDP potential 90-120 min
        ground_stop_expected_delay_min=120,   # keynote upper end
        reserve_report_lead_min=60,           # ASSUMPTION
        first_wave_by="05:00",                # first departure 05:45
        crew_ack_timeout_min=15,              # Dec 2022 lesson (research/01 §5)
        risk_aversion=0.8,                    # calibrated in S4 on held-out storms (EVALUATION.md): -33% late cancels, -46% delay hours
    ),
    labor=(
        LaborGroup("Pilots", "SWAPA", ("Contract rules not public: placeholder",)),
        LaborGroup("Flight attendants", "TWU 556", ("Contract rules not public: placeholder",)),
        LaborGroup("Ramp, operations, provisioning, freight", "TWU 555"),
        LaborGroup("Customer service agents", "IAM 142"),
        LaborGroup("Mechanics", "AMFA"),
        LaborGroup("Dispatchers and meteorologists", "TWU 550"),
        LaborGroup("Material specialists", "IBT 19"),
    ),
    costs={
        "block_minute_usd": 100.76,          # A4A 2024 cost per block minute (industry)
        "passenger_time_usd_per_h": 47.0,    # A4A value of passenger time (industry)
        "meal_voucher_usd": 15.0,            # ASSUMPTION
        "consent_order_voucher_usd": 75.0,   # research/04 §4 [UNVERIFIED current status]
        "crew_hotel_usd": 110.0,             # ASSUMPTION: crew contract rate
        "van16_per_h_usd": 400.0,            # Transportation file
        "van8_per_h_usd": 325.0,             # Transportation file
        "uberxl_trip_usd": 70.0,             # Transportation file (up to 10 miles)
        "base_fare_usd": 79.0,               # ASSUMPTION: fare = base + per-mile
        "fare_per_mile_usd": 0.11,           # ASSUMPTION
    },
    cost_sources={
        "block_minute_usd": "A4A 2024 (research/05 §4); A4A 2025 figure is 98.41", "passenger_time_usd_per_h": "A4A (research/05 §4)",
        "meal_voucher_usd": "ASSUMPTION", "consent_order_voucher_usd": "DOT consent order (research/04 §4) [UNVERIFIED current]",
        "crew_hotel_usd": "ASSUMPTION", "van16_per_h_usd": "Transportation file", "van8_per_h_usd": "Transportation file",
        "uberxl_trip_usd": "Transportation file", "base_fare_usd": "ASSUMPTION", "fare_per_mile_usd": "ASSUMPTION",
    },
    fare_bundles={"Basic": 0.30, "Choice": 0.45, "Choice Preferred": 0.15, "Choice Extra": 0.10},   # ASSUMPTION shares
    loyalty_tiers={"None": 0.62, "Member": 0.25, "A-List": 0.09, "A-List Preferred": 0.04},           # ASSUMPTION shares
    role_titles={"coo": "COO / Network Operations duty director"},
    systems={
        "passengers": "Amadeus Altéa (since 2017; automated re-accommodation)",
        "crew": "GE Aerospace Crew Optimization (SkySolver lineage)",
        "operations_control": "Network Operations Control, Dallas",
        "cloud": "AWS (agent-enabled architecture by 2028)",
    },
    notes=(
        "Point-to-point network; 117 destinations; 803 Boeing 737s (10-K FY2025).",
        "Assigned seating since 2026-01-27; checked-bag fees since 2025-05-28.",
        "About 84% of employees unionized (10-K FY2025).",
    ),
)
