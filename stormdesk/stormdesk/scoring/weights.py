"""Scoring weights (AGENT_INTERACTIONS.md §4). Starting values, to be calibrated in M9 simulation.
The dashboard shows these numbers; nothing is ranked by an LLM's opinion."""

FPS_WEIGHTS = {            # Flight Protection Priority Score (how important it is to operate)
    "load": 15,
    "vulnerable": 20,
    "connections": 15,
    "recovery_difficulty": 20,
    "aircraft_network_value": 15,
    "tomorrow_readiness": 15,
}

FRS_WEIGHTS = {            # Flight Operational Risk Score (how likely it fails or causes harm)
    "crew_legality": 30,
    "maintenance": 25,
    "storm_exposure": 25,
    "handling_complexity": 10,
    "hotel_exposure": 10,
}

QUADRANT_THRESHOLD = 50

RECOVERY_RATING = {"Tight": 1.0, "Moderate": 0.5, "Good": 0.0}
LEGALITY_LABEL = {"HIGH": 1.0, "MEDIUM": 0.5, "LOW": 0.0}
MX_STATUS = {"Maintenance critical": 1.0, "Inspection due": 0.5, "Routine": 0.0}

EXPECTED_DELAY_H = {"in_window": 2.0, "edge": 1.0, "outside": 0.25}   # keynote: GDP delay 90-120 min

# Plan Compliance & Safety Score penalties
PCS_WARN_PENALTY = {"R3": 6, "R27": 4, "R21": 8, "R22": 4, "R12": 6, "R14": 5}
PCS_DEFAULT_WARN_PENALTY = 3
PCS_BLOCKED_CAP = 49
