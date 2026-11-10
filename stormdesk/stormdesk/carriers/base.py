"""The shape of a carrier pack. Federal rules (FAA, DOT) stay in the core; airline policy, labor,
network, fleet, org titles and playbook thresholds come from the pack."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Station:
    code: str
    is_crew_base: bool
    is_hangar_base: bool
    diversion_candidates: tuple[str, ...] = ()


@dataclass(frozen=True)
class Policies:
    """Customer policy from the carrier's contract of carriage and service commitment."""
    um_min_age: int
    um_max_age: int
    um_allowed_international: bool
    um_overnight_window: tuple[str, str]          # minors may not connect overnight in this window
    hotel_owed_if_uncontrollable: bool            # weather = force majeure at most US carriers
    discounted_hotel_if_uncontrollable: bool
    voucher_controllable_usd: float
    meal_after_controllable_delay_h: float
    sources: tuple[str, ...] = ()


@dataclass(frozen=True)
class Playbook:
    """When the airline acts. STORMDESK design defaults until validated with the carrier."""
    proactive_cancel_confidence: float            # forecast confidence that triggers next-day cancellations
    gdp_expected_delay_min: int
    ground_stop_expected_delay_min: int
    reserve_report_lead_min: int
    first_wave_by: str                             # HH:MM next morning
    crew_ack_timeout_min: int
    risk_aversion: float                           # weight of flight risk vs passenger value in the aircraft solver


@dataclass(frozen=True)
class LaborGroup:
    group: str
    union: str
    rules: tuple[str, ...] = ()                    # contract rules; placeholders until validated with the carrier


@dataclass(frozen=True)
class CarrierPack:
    key: str
    name: str
    fleet_seats: dict[str, int]
    stations: dict[str, Station]
    international: frozenset[str]
    policies: Policies
    playbook: Playbook
    labor: tuple[LaborGroup, ...]
    costs: dict[str, float]
    cost_sources: dict[str, str]
    fare_bundles: dict[str, float]                 # name -> share of passengers (synthesis)
    loyalty_tiers: dict[str, float]
    role_titles: dict[str, str] = field(default_factory=dict)   # overrides for catalog role titles
    systems: dict[str, str] = field(default_factory=dict)       # system of record per domain
    notes: tuple[str, ...] = ()

    @property
    def crew_bases(self) -> list[str]:
        return sorted(c for c, s in self.stations.items() if s.is_crew_base)

    @property
    def hangar_bases(self) -> list[str]:
        return sorted(c for c, s in self.stations.items() if s.is_hangar_base)

    def diversion_candidates(self, station: str) -> list[str]:
        return list(self.stations[station].diversion_candidates) if station in self.stations else []

    def validate(self) -> list[str]:
        problems = []
        if not self.fleet_seats:
            problems.append("fleet_seats is empty")
        if not 0 < self.playbook.proactive_cancel_confidence <= 1:
            problems.append("proactive_cancel_confidence must be in (0, 1]")
        for code, st in self.stations.items():
            if code != st.code:
                problems.append(f"station key {code} != {st.code}")
        if abs(sum(self.fare_bundles.values()) - 1) > 1e-6:
            problems.append("fare_bundles shares must sum to 1")
        if abs(sum(self.loyalty_tiers.values()) - 1) > 1e-6:
            problems.append("loyalty_tiers shares must sum to 1")
        for k in ("block_minute_usd", "crew_hotel_usd"):
            if k not in self.costs:
                problems.append(f"costs missing {k}")
        return problems
