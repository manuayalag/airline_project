"""Static configuration: paths, simulation calendar, fleet, stations and synthesis parameters.

Every value that is an assumption (not taken from the class files or a cited source) is marked
ASSUMPTION so it can be reviewed and calibrated.
"""

from __future__ import annotations

from datetime import date
from pathlib import Path

# --- paths -----------------------------------------------------------------------------------
REPO_ROOT = Path(__file__).resolve().parents[1]          # .../airline_project/stormdesk
PROJECT_ROOT = REPO_ROOT.parent                           # .../airline_project
RAW_DIR = PROJECT_ROOT                                    # class files live in the project root
PROCESSED_DIR = REPO_ROOT / "data" / "processed"
DB_PATH = REPO_ROOT / "data" / "stormdesk.db"
REPORTS_DIR = REPO_ROOT / "reports"

RAW_FILES = {
    "schedule_docx": "Southwest MCI Daily Operating Schedule.docx",
    "dataset_xlsx": "Southwest_MCI_Disruption_Recovery_Dataset.xlsx",
    "tiers_xlsx": "Soutwest flights - tiers.xlsx",
    "transport_xlsx": "Transportation hotels.xlsx",
}

# --- calendar ---------------------------------------------------------------------------------
# The keynote runs Day 1 = Tuesday Oct 6 2026 (forecast) and Day 2 = Wednesday Oct 7 2026 (storm).
# The schedule document is titled for Oct 6; we apply the same daily schedule to Day 2 (storm day)
# and repeat it for Day 3 (Thursday, first wave). Logged as a data conflict.
DAY1 = date(2026, 10, 6)
DAY2 = date(2026, 10, 7)
DAY3 = date(2026, 10, 8)
STORM_WINDOW = ("11:00", "19:00")      # keynote forecast window on Day 2
# The xlsx dataset was built for a storm day dated Oct 6 (its README); the keynote puts the storm on
# Oct 7. "shift_to_storm_day" moves every dataset date by +1 day so "10/06 16:00" means 16:00 on the
# storm day. "literal" keeps the printed dates (then 6 aircraft are already past their deadline).
DATASET_DATE = date(2026, 10, 6)
DATASET_DATE_MODE = "shift_to_storm_day"   # or "literal"
HUB = "MCI"

SEED = 701                             # deterministic synthesis

# --- carrier pack -----------------------------------------------------------------------------
# Airline-specific values (fleet, bases, policies, playbook, costs, labor) come from the active
# carrier pack (stormdesk/carriers/<key>/pack.py). The names below are kept for the existing code.
from stormdesk.carriers import load_pack  # noqa: E402

PACK = load_pack()
PLAYBOOK = PACK.playbook
POLICIES = PACK.policies

SEATS = dict(PACK.fleet_seats)
SEATS_737_700_RETROFIT = 137           # research/04 §2: 737-700 after the 2026 retrofit (Southwest-specific report)

# The class dataset lists MCI as a crew base for 13 crews; that conflicts with reality and is logged,
# but the simulation keeps the dataset value.
REAL_CREW_BASES = PACK.crew_bases
HANGAR_BASES = PACK.hangar_bases
DIVERSION_CANDIDATES = PACK.diversion_candidates(HUB)
INTERNATIONAL = set(PACK.international)

# Approximate airport coordinates (lat, lon) for block-time synthesis.
AIRPORTS = {
    "MCI": (39.297, -94.714), "MCO": (28.429, -81.309), "LGA": (40.777, -73.872), "DAL": (32.847, -96.852),
    "HOU": (29.645, -95.279), "BWI": (39.177, -76.668), "PHX": (33.434, -112.012), "CUN": (21.037, -86.877),
    "MDW": (41.786, -87.752), "DEN": (39.856, -104.674), "LAS": (36.084, -115.154), "STL": (38.749, -90.370),
    "ATL": (33.637, -84.428), "AUS": (30.197, -97.666), "TPA": (27.976, -82.533), "BNA": (36.124, -86.678),
    "MSY": (29.993, -90.258), "LAX": (33.942, -118.408), "SAN": (32.734, -117.190), "OAK": (37.721, -122.221),
    "SMF": (38.695, -121.591), "BOS": (42.366, -71.010), "SEA": (47.450, -122.309), "FLL": (26.072, -80.153),
    "DTW": (42.212, -83.353), "PVD": (41.724, -71.428), "SLC": (40.790, -111.978), "PDX": (45.589, -122.597),
    "HRL": (26.229, -97.654), "SJC": (37.363, -121.929), "BUF": (42.940, -78.732), "BOI": (43.564, -116.223),
    "SAT": (29.534, -98.470), "BUR": (34.201, -118.359), "OMA": (41.303, -95.894), "DSM": (41.534, -93.663),
    "ICT": (37.650, -97.433), "TUL": (36.198, -95.888), "MSP": (44.885, -93.222), "MKE": (42.947, -87.897),
    "IND": (39.717, -86.294), "CMH": (39.998, -82.892), "ABQ": (35.040, -106.609), "SFO": (37.619, -122.375),
    "DCA": (38.852, -77.038), "ORF": (36.895, -76.201), "MIA": (25.796, -80.287), "JAX": (30.494, -81.688),
    "SAV": (32.127, -81.202), "SJD": (23.152, -109.721), "PVR": (20.680, -105.254), "MBJ": (18.504, -77.913),
    "PUJ": (18.567, -68.363),
}

# --- synthesis parameters (ASSUMPTIONS unless a source is given) ------------------------------
TURN_MIN = 40                          # ASSUMPTION: Southwest-style turn at MCI
BLOCK_FIXED_MIN = 30                   # ASSUMPTION: taxi + climb/descent allowance
BLOCK_SPEED_KT = 450                   # ASSUMPTION: average block speed
OVERNIGHT_AIRCRAFT = 11                # keynote Day 1: 11 aircraft scheduled to overnight at MCI
REPORT_BEFORE_FIRST_DEP_MIN = 60       # ASSUMPTION: crew report 60 min before first departure

PARTY_SIZE_DIST = {1: 0.60, 2: 0.25, 3: 0.08, 4: 0.07}           # ASSUMPTION
FARE_BUNDLE_DIST = dict(PACK.fare_bundles)
RR_TIER_DIST = dict(PACK.loyalty_tiers)
CHANNEL_DIST = {"app": 0.50, "text": 0.30, "email": 0.20}          # ASSUMPTION

# --- costs (sources in the carrier pack) -------------------------------------------------------
COSTS = dict(PACK.costs)
