# STORMDESK report: 2026-11-23, snow scenario and the grouped agent ring

Audience: Manu (Demo Day story). Decisions by Manu today: approve the snow assumptions, group the ring, commit and push.

## What changed
| Area | Change | Files |
|---|---|---|
| Snow | Assumptions approved (ASSUMPTION, no source yet). Always included in `python -m stormdesk.sim.scenarios`; the report adds a "What snow shows" line with a second run at a gentler dial (0.4) | `sim/storm_sim.py`, `sim/scenarios.py`, `EVALUATION_SCENARIOS.md` |
| Simulator | Third event "Snow": snow start and length, deicing per departure, plowing closures and length, inbound delay, ground stop, its own forecast-update switches (off by default) | `ui/simulator.py` |
| Simulator | Timeline lists only the rows an event has; comparison numbers wrap instead of pushing the chip out | `ui/simulator.py` |
| Agents at work | Ring grouped by department: Operations (Aircraft & Route, Scheduling, Crew Legality, Maintenance), Passengers (Customer Service, Passenger Assistant, Communications), Control (Compliance, Finance, Legal, Logistics); a labelled arc per group; on-call agents drawn dashed; legend entry "On call" | `ui/agent_stage.py` |
| Tests | Grouping test (`test_agent_stage.py`), Simulator snow day test (`test_scenarios.py`) | `tests/` |

## Results (50 simulated days each, synthetic flights)
| Per day, reactive to STORMDESK | Thunderstorm | Systems outage | Snow |
|---|---|---|---|
| Departures cancelled | 25.8 to 30.9 | 9.8 to 13.0 | 17.7 to 30.0 |
| Late cancellations | 9.4 to 6.1 | 6.3 to 7.3 | 8.7 to 8.4 |
| Cancelled although it could have flown | 3.8 | 2.2 | 8.9 |
| Vulnerable passengers without a seat | 126.8 to 0 | 47.4 to 0 | 95.2 to 0.6 |
| First-wave departures uncovered | 8.5 to 0 | 8.8 to 0 | 6.3 to 0 |
| Modelled cost | -35% | -27% | -28% |

Snow at dial 0.4 (same days): 22.1 cancelled, 2.5 could have flown, 10.1 late cancellations, $908,209.

**Finding:** the dial calibrated on thunderstorms is too aggressive for snow. It protects people and lowers cost but cancels many flights that could have flown. Each kind of event needs its own calibration, and the COO's dial is the lever. Ready-to-say: *"In snow our default dial cancels too much. That is exactly why the COO keeps the dial: each event gets its own setting."*

## Evidence
- `python -m pytest`: 134 passed, 1 skipped.
- Simulator snow page checked in the browser: 0 exceptions. Default snow day: reactive 7 cancelled (7 late) vs STORMDESK 20 (6 late), vulnerable without a seat 45 to 0.
- `ux_test`: see `UX_TEST_REPORT.md`.

## Open
- The 13 November numbers in the deck (15/7 at dial 1.0 vs 10/8 at the default 0.8) and the "07:00 reserves" timing bug still wait for Manu.
