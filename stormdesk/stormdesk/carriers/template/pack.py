"""Template pack: a fictional carrier that proves the core runs without Southwest. Copy it to start a
new airline. Every value here is a placeholder."""

from __future__ import annotations

from stormdesk.carriers.base import CarrierPack, LaborGroup, Playbook, Policies, Station

PACK = CarrierPack(
    key="template",
    name="Template Air (fictional)",
    fleet_seats={"A320": 180, "A321neo": 220},
    stations={"MCI": Station("MCI", False, False, ("STL", "OMA")), "ORD": Station("ORD", True, True)},
    international=frozenset({"YYZ"}),
    policies=Policies(um_min_age=5, um_max_age=14, um_allowed_international=True, um_overnight_window=("22:00", "06:00"),
                      hotel_owed_if_uncontrollable=False, discounted_hotel_if_uncontrollable=False,
                      voucher_controllable_usd=50.0, meal_after_controllable_delay_h=2.0),
    playbook=Playbook(proactive_cancel_confidence=0.8, gdp_expected_delay_min=60, ground_stop_expected_delay_min=90,
                      reserve_report_lead_min=90, first_wave_by="06:00", crew_ack_timeout_min=20, risk_aversion=0.5),
    labor=(LaborGroup("Pilots", "Placeholder union"),),
    costs={"block_minute_usd": 100.76, "crew_hotel_usd": 130.0},
    cost_sources={"block_minute_usd": "A4A 2024", "crew_hotel_usd": "placeholder"},
    fare_bundles={"Economy": 0.8, "Premium": 0.2},
    loyalty_tiers={"None": 0.7, "Member": 0.3},
)
