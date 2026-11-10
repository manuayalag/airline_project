"""Safety kernel: deterministic rule checks. The LLM never overrides these results.

Rule ids and thresholds follow research/04 §9. Every check returns a RuleResult with a citation, so
the Compliance agent can explain it and the dashboard can show where it comes from.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from stormdesk.rules import part117

CITATIONS = {
    "R1": "14 CFR 117 Table B (max flight duty period)",
    "R3": "14 CFR 117.19 (FDP extension up to 2 h before takeoff)",
    "R4": "14 CFR 117.25 (10 h rest incl. 8 h sleep)",
    "R6": "14 CFR 121.467 (flight attendant 14 h duty, 10 h rest)",
    "R11": "14 CFR 259.4 (tarmac: food and water by 2 h)",
    "R12": "14 CFR 259.4 (tarmac: deplane before 3 h domestic / 4 h international)",
    "R13": "14 CFR 259.4 (tarmac: status update at 30 min)",
    "R14": "14 CFR 259.8 (notify within 30 min of a delay >= 30 min, cancellation or diversion)",
    "R15": "14 CFR 260.2 (refund: cancellation or >= 3 h domestic / >= 6 h international change)",
    "R17": "Southwest Contract of Carriage 09/2026 (weather is force majeure)",
    "R19": "Southwest Customer Service Commitment (hotel: controllable cause only; discounted rate otherwise)",
    "R21": "Southwest Contract of Carriage (UM: ages 5-11, no international, not if flight may terminate short)",
    "R22": "Southwest Contract of Carriage (minors on overnight connections 00:00-05:00)",
    "R24": "Airport lightning SOPs (CLT 3 mi / CVG 5 mi; resume after 10-15 min without strikes)",
    "R25": "Ramp fueling stop with lightning within 5 mi (industry practice)",
    "R26": "CBP diversion memo (international diversions need CBP; sterile area only)",
    "R27": "Maintenance program / 14 CFR 121.628 (no flight past a maintenance deadline or outside MEL)",
    "HOTEL": "Inventory constraint (rooms assigned <= rooms available)",
}

PASS, WARN, FAIL = "PASS", "WARN", "FAIL"


@dataclass
class RuleResult:
    rule_id: str
    entity: str
    status: str                 # PASS | WARN | FAIL
    detail: str
    margin: float | None = None
    citation: str = ""
    smallest_fix: str = ""
    data: dict = field(default_factory=dict)

    def __post_init__(self):
        self.citation = self.citation or CITATIONS.get(self.rule_id, "")


# --- crew legality ------------------------------------------------------------------------------
def check_pilots(crew_id: str, duty_left_at_dep_h: float, report_hhmm: int, segments: int,
                 delay_min: int = 0, extra_segments: int = 0, remaining_block_h: float = 0.0) -> RuleResult:
    """Can the pilots still complete their remaining flying if departure moves by `delay_min`?

    duty_left_at_dep_h is the FDP left at the originally scheduled departure (dataset value).
    Extra segments shrink the Table B limit. Up to +2 h is possible as a pilot-in-command extension (WARN).
    """
    limit_now = part117.max_fdp_hours(report_hhmm, segments)
    limit_new = part117.max_fdp_hours(report_hhmm, segments + extra_segments)
    left = duty_left_at_dep_h - (limit_now - limit_new) - delay_min / 60
    margin = round(left - remaining_block_h, 2)
    if margin >= 0:
        return RuleResult("R1", crew_id, PASS, f"pilots legal, {margin:.2f} h margin", margin)
    if margin >= -part117.MAX_EXTENSION_H:
        return RuleResult("R3", crew_id, WARN, f"pilots need a {-margin:.2f} h FDP extension (PIC + company)", margin,
                          smallest_fix="fresh crew or reserve, or reduce delay")
    return RuleResult("R1", crew_id, FAIL, f"pilots exceed Table B FDP by {-margin:.2f} h even with extension", margin,
                      smallest_fix="assign a reserve or legal crew; or cancel")


def check_flight_attendants(crew_id: str, fa_left_at_dep_h: float, delay_min: int = 0, remaining_block_h: float = 0.0) -> RuleResult:
    margin = round(fa_left_at_dep_h - delay_min / 60 - remaining_block_h, 2)
    if margin >= 0:
        return RuleResult("R6", crew_id, PASS, f"flight attendants legal, {margin:.2f} h margin", margin)
    return RuleResult("R6", crew_id, FAIL, f"flight attendants exceed scheduled duty by {-margin:.2f} h", margin,
                      smallest_fix="reserve FA team (R06-R12) or cancel")


def check_rest(crew_id: str, rest_h: float) -> RuleResult:
    if rest_h >= part117.MIN_REST_H:
        return RuleResult("R4", crew_id, PASS, f"rest {rest_h:.1f} h", rest_h - part117.MIN_REST_H)
    return RuleResult("R4", crew_id, FAIL, f"rest {rest_h:.1f} h is below 10 h", rest_h - part117.MIN_REST_H,
                      smallest_fix="move report time later or use another crew")


# --- maintenance --------------------------------------------------------------------------------
def check_maintenance(aircraft_id: str, mx_deadline_iso: str, mx_status: str, flight_end_iso: str, now_iso: str) -> RuleResult:
    if mx_deadline_iso <= now_iso:
        return RuleResult("R27", aircraft_id, FAIL, f"maintenance deadline {mx_deadline_iso} already passed: aircraft is AOG",
                          smallest_fix="swap aircraft; maintain at a hangar base before flying")
    if flight_end_iso > mx_deadline_iso:
        return RuleResult("R27", aircraft_id, FAIL, f"flight ends {flight_end_iso}, after maintenance deadline {mx_deadline_iso}",
                          smallest_fix="swap aircraft or ferry to a hangar base first")
    if mx_status in ("Maintenance critical", "Inspection due"):
        return RuleResult("R27", aircraft_id, WARN, f"{mx_status.lower()} (deadline {mx_deadline_iso})",
                          smallest_fix="route toward a hangar base before the deadline")
    return RuleResult("R27", aircraft_id, PASS, "within maintenance limits")


# --- unaccompanied minors --------------------------------------------------------------------------
def check_minors(flight_id: str, um_count: int, international: bool, diversion_risk: bool, overnight_connection: bool = False) -> RuleResult:
    if um_count == 0:
        return RuleResult("R21", flight_id, PASS, "no unaccompanied minors")
    if international:
        return RuleResult("R21", flight_id, FAIL, f"{um_count} UM on an international itinerary (not accepted)",
                          smallest_fix="contact guardians; escort or return UMs to origin")
    if diversion_risk:
        return RuleResult("R21", flight_id, WARN, f"{um_count} UM on a flight that may divert or terminate short",
                          smallest_fix="hold UMs at origin with an escort until the flight is protected")
    if overnight_connection:
        return RuleResult("R22", flight_id, WARN, f"{um_count} minors on an overnight connection",
                          smallest_fix="rebook to avoid 00:00-05:00 layover or assign escort")
    return RuleResult("R21", flight_id, PASS, f"{um_count} UM, custody plan required")


# --- tarmac and notification clocks -----------------------------------------------------------------
def check_tarmac(flight_id: str, minutes_on_tarmac: int, international: bool, food_water_given: bool) -> RuleResult:
    limit = 240 if international else 180
    if minutes_on_tarmac >= limit:
        return RuleResult("R12", flight_id, FAIL, f"{minutes_on_tarmac} min on tarmac, limit {limit}",
                          smallest_fix="return to gate and offer deplaning now")
    if minutes_on_tarmac >= 120 and not food_water_given:
        return RuleResult("R11", flight_id, FAIL, "2 h on tarmac without food and water",
                          smallest_fix="provide food and water now")
    if minutes_on_tarmac >= limit - 30:
        return RuleResult("R12", flight_id, WARN, f"{limit - minutes_on_tarmac} min to the deplaning limit",
                          smallest_fix="plan return to gate")
    return RuleResult("R12", flight_id, PASS, f"{minutes_on_tarmac} min on tarmac")


def check_notification(entity: str, minutes_since_known: int, notified: bool) -> RuleResult:
    if notified:
        return RuleResult("R14", entity, PASS, "passengers notified")
    if minutes_since_known > 30:
        return RuleResult("R14", entity, FAIL, f"not notified {minutes_since_known} min after the change",
                          smallest_fix="send status now on all channels")
    return RuleResult("R14", entity, WARN, f"{30 - minutes_since_known} min left to notify")


# --- passengers: refunds and amenities ------------------------------------------------------------------
def refund_due(cancelled: bool, delay_h: float, international: bool, accepted_alternative: bool) -> RuleResult:
    threshold = 6 if international else 3
    trigger = cancelled or delay_h >= threshold
    if trigger and not accepted_alternative:
        return RuleResult("R15", "passenger", PASS, "refund due (cash, 7 business days card / 20 days other)",
                          data={"refund_due": True})
    return RuleResult("R15", "passenger", PASS, "no refund due", data={"refund_due": False})


def amenities(cause: str, delay_h: float, misses_last_flight: bool) -> dict:
    """What the passenger is owed by cause (R17-R20). cause: 'uncontrollable' | 'controllable'."""
    if cause == "controllable":
        return {"meal": delay_h >= 3, "hotel": misses_last_flight, "ground_transport": misses_last_flight,
                "voucher_usd": 75 if delay_h >= 3 else 0, "discounted_hotel_rate": False}
    return {"meal": False, "hotel": False, "ground_transport": False, "voucher_usd": 0,
            "discounted_hotel_rate": misses_last_flight}


# --- hotels -------------------------------------------------------------------------------------------------
def check_hotel_allocation(assigned: dict[str, int], available: dict[str, int]) -> list[RuleResult]:
    out = []
    for hotel, n in assigned.items():
        cap = available.get(hotel, 0)
        if n > cap:
            out.append(RuleResult("HOTEL", hotel, FAIL, f"{n} rooms assigned, {cap} available",
                                  smallest_fix="move rooms to another hotel or bus to another city"))
        else:
            out.append(RuleResult("HOTEL", hotel, PASS, f"{n}/{cap} rooms", cap - n))
    return out


# --- lightning ramp status ---------------------------------------------------------------------------------
def ramp_status(nearest_strike_mi: float | None, minutes_since_last_strike_within_5mi: int | None,
                stop_radius_mi: float = 3.0, fuel_radius_mi: float = 5.0, all_clear_min: int = 15) -> dict:
    """Configurable lightning ladder (R24/R25)."""
    if nearest_strike_mi is not None and nearest_strike_mi <= stop_radius_mi:
        return {"ramp_open": False, "fueling": False, "rule": "R24", "detail": f"strike {nearest_strike_mi} mi: ramp closed"}
    if nearest_strike_mi is not None and nearest_strike_mi <= fuel_radius_mi:
        return {"ramp_open": True, "fueling": False, "rule": "R25", "detail": f"strike {nearest_strike_mi} mi: fueling stopped"}
    if minutes_since_last_strike_within_5mi is not None and minutes_since_last_strike_within_5mi < all_clear_min:
        return {"ramp_open": False, "fueling": False, "rule": "R24",
                "detail": f"all-clear in {all_clear_min - minutes_since_last_strike_within_5mi} min"}
    return {"ramp_open": True, "fueling": True, "rule": "R24", "detail": "normal"}
