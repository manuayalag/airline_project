# STORMDESK: more scenarios and the final presentation (plan, 2026-11-21)

Two weeks to Demo Day. Goal: show that the same system handles more than one kind of disruption, test it with people, and rehearse a simple story. Every number in a scenario is an ASSUMPTION and every flight, crew and passenger is synthetic unless a line says otherwise.

## 1. Why
At the 17 Nov check-in Manu told the guests he would test other scenarios (snow, or "anything else"). The guests also asked whether real data changes what comes next and recommended starting small and watching users. Today the simulator models one thing: a thunderstorm with lightning and a ground stop at MCI. A second and a third kind of event show that the core (solvers, rules, Approval Gate, one Orchestrator) is not built for one case.

## 2. The scenarios
| | Thunderstorm (exists) | Systems outage (new) | Snow (new, approved 2026-11-23) |
|---|---|---|---|
| Inspired by | Class keynote, MCI | 13 Nov 2026 nationwide FAA ground stop (real) | A winter storm at MCI (no real case chosen) |
| Known the day before | Yes (forecast) | **No** | Yes (forecast) |
| What stops traffic | Ground stop for arrivals; ramp closed while the storm is overhead and for lightning | **Nationwide ground stop: no departures and no arrivals while it lasts** | Runway closures for plowing; deicing adds time to every departure; arrival rate cut |
| Typical length | Hours, sometimes into the night | About 4 h 25 min on 13 Nov | Morning to midday |
| What STORMDESK loses | Nothing | The day-before plan and the 07:00 reserve call (no warning) | Nothing |
| Source of the numbers | Keynote, ASSUMPTION | Start and length from CNBC and Wikipedia; spread is ASSUMPTION | All ASSUMPTION, to be approved by Manu |

Optional fourth, if time allows: two stations at once (MCI storm plus a DEN event), which the plan already lists for Week 14 (`SCALE_DESIGN.md`).

### 2.1 Systems outage parameters (ASSUMPTION unless cited)
- Stop starts between 13:00 and 17:00 local (13 Nov: 20:54 UTC, 14:54 Central; CNBC and Wikipedia).
- It lasts 120 to 300 minutes (13 Nov: about 265 minutes); 10% of days it lasts into the night.
- No inbound delay program before it, no lightning, no storm overhead.
- The "extension likely" signal uses the same rates as the storm (85% right, 15% false alarm), so the only differences are the event itself and the missing warning.

### 2.2 Snow parameters (ASSUMPTIONS approved by Manu on 2026-11-23, no source yet)
| Parameter | Proposed value | Why |
|---|---|---|
| Snow window | 05:00 to 13:00, shifted up to 60 min | A morning snow event |
| Deicing time added to each departure in the window | 15 to 40 min | Deicing queues |
| Runway closures for plowing | 2 to 4, each 30 to 60 min | Closures to clear the runway |
| Inbound delay (arrival rate cut) | 45 to 150 min | Fewer arrivals per hour |
| Ground stop | Starts 07:00 to 11:00; 25% of days into the night; else 60 to 180 min | Heavy snow can stop arrivals |
None of these come from a source yet. If Manu wants sourced numbers, the next step is research (FAA deicing guidance, MCI winter operations) before running.

## 3. What changes in the code
- `stormdesk/sim/storm_sim.py`: a `kind` on the event plus four switches (known the day before, stop blocks departures, storm overhead, deicing minutes). The thunderstorm keeps its exact behaviour: a test checks that its results do not change.
- `simulate(..., scenario=...)` and `python -m stormdesk.sim.storm_sim --scenario outage`.
- STORMDESK's policy reads the switches: no day-before plan and no 07:00 reserve call when the event was not forecast.
- `python -m stormdesk.sim.scenarios` writes `EVALUATION_SCENARIOS.md`: the same metrics for each scenario, 50 days each.
- Simulator page: a scenario picker; the "Nov 13 ground stop" button moves to the outage scenario.
- Tests: thunderstorm unchanged, outage has no day-before cancellations, snow adds deicing delay, every scenario runs both policies.

## 4. Timeline
| Days | Work | Done when |
|---|---|---|
| 21-22 Nov | Scenario switches, outage scenario, tests | Tests pass; storm results identical |
| 23 Nov | `EVALUATION_SCENARIOS.md`, Simulator picker | Page works in the browser |
| 24 Nov | Snow: Manu approves or changes the draft numbers; run it | Done 23 Nov: approved, run, report has three scenarios, Simulator has a Snow event |
| 25-26 Nov | Slide "three events, one system"; dated report | Deck updated |
| 27 Nov-1 Dec | User tests: 3 people per role with `USER_TEST_KIT.md`; full-day OpenSky validation | Results in `UX_TEST_REPORT.md` |
| 2-5 Dec | Rehearsals with a timer (10 and 5 minute versions), failure drills (no network, no API credit) | Demo runs twice in a row |
| 6-8 Dec | Freeze; rotate the Anthropic key and the OpenSky secret; set a monthly spend limit | Demo Day |

## 5. Presentation rehearsal
- One sentence to remember: "One button instead of many tasks. Code decides, AI explains, people approve."
- 10-minute version: slides 1-6 (4 min), live demo (4 min), slides 8-11 (2 min). 5-minute version: slides 1, 3, 4, demo stops 2 and 3, slides 8 and 11.
- Practise the honest lines: the price of acting early (+20% cancellations in the storm), what is synthetic, the 6 of 11 validation.
- Failure drills: network off (skip the live stop, use the stored run), API credit off (notes fall back to templates; say so).

## 6. Risks
- Snow may need more than switches (crews stuck, hotels full). If the draft model shows nothing interesting, say so instead of tuning it until it does.
- Scenario numbers are model results, not forecasts; the outage is "inspired by" 13 Nov, not a reconstruction.
- Uncommitted work from earlier sessions should be committed first so the scenario work is reviewable on its own.

## Snow result (2026-11-23)
50 days each, same seeds. At the thunderstorm dial (0.8) STORMDESK cancels 69% more flights, 8.9 a day could have flown, late
cancellations 8.7 to 8.4, modelled cost -28%. At a dial of 0.4: 22.1 cancelled a day, 2.5 could have flown, 10.1 late.
Vulnerable passengers (95 to under 1), crews and the first wave stay protected. Reading: deicing makes the trade-off
steeper than in a thunderstorm, so each kind of event needs its own calibration; the COO's dial is the lever. This is the
honest finding the risk section anticipated: snow did show something, but not "STORMDESK wins everything".
