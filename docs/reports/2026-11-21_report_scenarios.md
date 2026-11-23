# STORMDESK report: 2026-11-21, more than one kind of disruption

Audience: Manu (and the Demo Day story). Plan: `docs/SCENARIOS_PLAN.md`.

## What changed
| Area | Change | Files |
|---|---|---|
| Simulator model | An event now has a kind and four switches: known the day before, stop blocks departures, storm overhead, deicing minutes. The thunderstorm keeps its exact behaviour | `sim/storm_sim.py` |
| Systems outage | New scenario inspired by the 13 Nov 2026 nationwide FAA ground stop: no warning (no day-before plan, no morning reserve call), nothing departs or arrives while it lasts, no lightning, no inbound delay program. Start 13:00-17:00, length 120-300 min, 10% into the night (ASSUMPTION around 14:54 Central and about 265 min from CNBC and Wikipedia) | `sim/storm_sim.py` (`OUTAGE_PARAMS`, `draw_outage`) |
| Snow | Implemented with DRAFT parameters (deicing, plowing closures, arrival cut). **No results shown until Manu approves the numbers** | `SNOW_PARAMS`, `draw_snow` |
| Comparison report | `python -m stormdesk.sim.scenarios --seeds 50` writes `EVALUATION_SCENARIOS.md` (thunderstorm and outage; `--with-snow` later) | `sim/scenarios.py` |
| Simulator page | Event picker (Thunderstorm, Systems outage). The "Nov 13 ground stop" button now loads the outage scenario at 14:50 for 265 min instead of a storm with weather | `ui/simulator.py` |
| Deck | New slide 9 "Two kinds of event, one system"; demo notes updated with the outage numbers | Slides artifact |

## Results (50 simulated days each, synthetic flights)
| Per day, reactive to STORMDESK | Thunderstorm | Systems outage |
|---|---|---|
| Departures cancelled | 25.8 to 30.9 | 9.8 to 13.0 |
| Late cancellations | 9.4 to 6.1 | 6.3 to 7.3 |
| Vulnerable passengers without a seat | 126.8 to 0 | 47.4 to 0 |
| First-wave departures uncovered | 8.5 to 0 | 8.8 to 0 |
| Modelled cost | $416,817 to $271,805 | $386,548 to $281,230 |

Finding: **acting early needs a warning.** In the outage STORMDESK does not reduce late cancellations (one more per day), but it still protects vulnerable passengers, houses crews and covers tomorrow's first wave. Nov 13 preset (one day): reactive 9 cancelled, all late; STORMDESK 15 cancelled, 7 late; vulnerable without a seat 41 to 0.

## Evidence
- Thunderstorm regression: 6 seeds identical before and after the change; the 50-day thunderstorm numbers equal `EVALUATION.md`.
- New tests `tests/test_scenarios.py`: defaults unchanged, outage blocks departures and has no lightning, no day-before plan without warning, deicing only inside the window, every scenario runs both policies with 0 illegal departures.
- Simulator page checked in the browser: event picker, Nov 13 button, back to the case, 0 exceptions.

## Found, not changed (needs Manu's decision)
- In `stormdesk()` the "07:00 reserves" step waits `_m("07:00")` minutes from a clock that starts at Day 1 17:00 (-420), so it runs at 00:00 on storm day, not 07:00. Fixing it changes the published `EVALUATION.md` numbers, so it is left as it is until Manu decides.

## Open
- Approve or change the snow assumptions (`docs/SCENARIOS_PLAN.md` §2.2).
- User tests (3 per role), full-day OpenSky validation, rehearsals, key rotation (plan §4).
