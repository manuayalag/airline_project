# 07 · MCI airport layout for the 3D map

*Researched 2026-11-10. Used by `stormdesk/stormdesk/ui/airport.py` and `stormdesk/stormdesk/geo/build.py`.*

## Verified facts
| Fact | Value | Source |
|---|---|---|
| New single terminal opened | 28 February 2023; first departure a Southwest flight to Chicago Midway | flykc.com/new-terminal-project; Wikipedia (Kansas City International Airport) |
| Gates | 40, expandable to 50 | flykc.com ("40" under GATES); Wikipedia |
| Garage | 6,200 spaces, adjacent to the terminal | flykc.com; Wikipedia |
| Concourses | A (nearer to security) and B, joined by a 630-foot connector with moving walkways | Kansas City Star, 11 Oct 2023 (via Yahoo News, J. Hernandez) |
| Southwest gates | B54, B56, B58, B60, B62, B63, B64, B65, B66, B68 (B67 and B69 to replace B63 and B65 later) | Kansas City Star, 11 Oct 2023 |
| International gates | A12-A20 (incl. Southwest's Montego Bay and San José del Cabo flights) | Kansas City Star, 11 Oct 2023 |
| Southwest market share at MCI | nearly 50%, largest carrier | aviation press at the opening (search summary) |
| Runways | 01L/19R (3,292 m), 01R/19L (2,896 m), 09/27 (2,896 m), 46 m wide | OpenStreetMap tags; FAA/AirportGuide list 10,801 ft, 9,500 ft, 9,501 ft |

## Geometry
OpenStreetMap via the Overpass API (query in `geo/build.py`, snapshot `data/geo/raw/mci_osm.json`, OSM base timestamp in
`data/geo/mci.json`): 3 runways, 290 taxiway ways, 6 aprons (passenger plus UPS, FedEx, USPS and joint cargo), 1 terminal
polygon, 40 jet bridges, 40 gate nodes (A1-A20 and B40-B69). © OpenStreetMap contributors, ODbL 1.0.

Destination coordinates: OurAirports `airports.csv` (public domain), reduced to the 24 airports the case uses.

## Conflicts and limits
- The KC Star counts 13 gates in A and 26 in B (39); the airport and OSM say 40. The map uses OSM's 40 positions.
- Gate assignments are a 2023 snapshot and change over time.
- The case's flights are synthetic. **Which flight stands at which gate is SYNTHETIC**: a greedy assignment by departure
  time onto Southwest's published gates (international flights onto A12-A20), with the aircraft at the gate from
  60 minutes before departure (ASSUMPTION).
- **The storm cell's position is drawn from the event feed** (170 mi west at 09:00, 25 mi west at 10:00, inside 3 mi when
  the ramp closes, just outside 5 mi when it reopens). Direction west as the feed says; the exact track is not known.
- Terminal height in the 3D view (18 m) is a visual ASSUMPTION.
