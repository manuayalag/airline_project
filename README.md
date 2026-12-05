# STORMDESK

An agentic AI operations desk for an airline storm disruption: a severe thunderstorm at Kansas City International (MCI)
in a Southwest Airlines scenario. It detects the event, has specialist agents plan maintenance, aircraft, crews,
passengers and hotels together, checks every plan against the safety rules in code, and gives the COO two or three
costed options.

**AI proposes, people decide, code checks safety.**

Built for ID701 *Vibe Coding + Agentic AI* (Wichita State University, Fall 2026) by Manuel Ayala, as a Demo Day
prototype. The flights, passengers and crews are synthetic (from the class dataset); human approvals in stored runs are
simulated, and every screen says so.

![Live Demo](docs/img/live_demo.png)

## What is in the app
| Section | Page | What it shows |
|---|---|---|
| Watch | **Live Demo** | The storm told event by event: departures board, agents lighting up as they work, the people who must act. Press *Play* |
| Watch | **Airport 3D** | The real MCI layout (OpenStreetMap) in 3D: Southwest's gates with their aircraft, the ramp closing on lightning, the 3- and 5-mile rings, the storm cell; a network view with every flight and the diverting A31 |
| Decide | **Stakeholders** | Eight perspectives (COO, network operations, crew scheduling, maintenance, customer service, communications, station and ramp, finance and legal), each with only its numbers, decisions and agents |
| Decide | Decision Room, Approval Inbox | The three 12:30 options (one blocked by code) and each person's queue, grouped by decision cycle |
| Understand | **How it thinks** | The model read straight from the code: the 9-stage loop, approval tiers, escalation levels, scoring weights, code vs AI, safety audit |
| Understand | **Simulator** | Design a storm, turn the COO's risk dial, and run the same day under a reactive control center and under STORMDESK |
| Understand | Insights, Evaluation | Priority vs risk, passenger and hotel recovery; 50 simulated storms |
| Operate | Control Room, Agent Network, Passenger Assistant, Audit, Run | Operations board, agent graph, passenger chat with guardrails, audit trail, run the pipeline |

| Airport 3D | Stakeholders |
|---|---|
| ![Airport 3D](docs/img/airport3d.png) | ![Stakeholders](docs/img/stakeholders.png) |
| **Simulator** | **How it thinks** |
| ![Simulator](docs/img/simulator.png) | ![How it thinks](docs/img/how_it_thinks.png) |

## Sign in and roles
The app asks you to sign in. Each person sees only what they must act on: **10 roles** (Administrator, Observer, COO, Network
operations, Crew scheduling, Maintenance control, Customer service, Communications, Station and ramp, Finance and legal) with 3
to 17 pages each, their own approvals, their own area and agents on the map, and no money unless it is theirs. On first
sign-in a six-step tour explains the platform for your role; the Guide page and the Tour button reopen it. Who sees what, and
why: `UX_INFORMATION_ARCHITECTURE.md`.

- **Demo accounts** (class demo): one-click buttons on the sign-in page for every role except the Administrator, or
  username `coo`, `noc`, `crew`, `maint`, `cs`, `comms`, `station`, `finance`, `observer` with the password in
  `STORMDESK_DEMO_PASSWORD` (default `stormdesk-demo`). `STORMDESK_DEMO_LOGIN=off` removes the buttons.
- **Administrator:** username `admin`; its random password is written once to `stormdesk/data/admin_password.txt`
  (git-ignored) on first run, or set `STORMDESK_ADMIN_PASSWORD`. The Users and roles page creates users, changes roles and
  resets passwords.
- Passwords are scrypt hashes, five wrong attempts lock an account for five minutes, a reload keeps you signed in through a
  session cookie. Local class demo security: see the last section of the analysis for what a real deployment would need.

## Agents on the 3D map
Airport 3D draws every AI agent above the airport area it serves and the messages of the selected cycle as arcs. *Play
messages* reveals them one by one. In the stored run 82% of the 206 messages touch the Orchestrator, none goes between two
specialists, and only the Orchestrator asks people, who answer to the Approval Gate. Positions are schematic; messages are
real data.

## Live MCI (real data)
Next to the synthetic storm, **MCI Live (real data)** shows the real airport now: aircraft around Kansas City in 3D at
their real altitude (ADS-B from adsb.lol and the OpenSky Network), airline arrivals and departures counted from those
tracks on the real runways, people on board estimated from the aircraft type, FAA status for MCI and Southwest
stations, METAR/TAF, NWS alerts and NEXRAD radar, FlightAware schedules when a key is set, and Claude explaining what
changed (Sonnet 5.5), answering questions over the live data and watching official sites for regulator news twice a day (Haiku 5.5
with web search limited to FAA, DOT, NTSB, TSA, NWS, the airport and Southwest; about 0.05 USD per run). A separate recorder writes everything
to `data/live.db`, so any recorded period can be replayed.

```bash
cd stormdesk
python -m stormdesk.live.poller          # the recorder (keep it running); --once for a smoke test
python -m stormdesk.live.report          # coverage report of what was recorded
```
On Windows, `LIVE.bat` starts the recorder and the app. Optional keys in `stormdesk/.env`: `OPENSKY_CLIENT_ID` /
`OPENSKY_CLIENT_SECRET` (free account, 30 s updates instead of 4 min), `AEROAPI_KEY` (FlightAware schedules,
`AEROAPI_MAX_PAGES_PER_DAY` caps spend), `ANTHROPIC_API_KEY` (Claude). Plan and sources: `LIVE_DATA_PLAN.md`.

## Run it
Python 3.11+ (developed on 3.13).

```bash
cd stormdesk
pip install -e ".[ui,sim]"            # add ",live" for the Anthropic SDK
python -m stormdesk.data.build_db     # class files -> data/stormdesk.db
python -m stormdesk.agents.run        # the storm case + agent notes -> data/runs.db
streamlit run stormdesk/ui/app.py     # open http://localhost:8501
```

On Windows, `DEMO.bat` starts the app. Without an API key (or without credit) the agents write their notes from
templates (degraded mode); every decision, score and safety check still runs, because those are code.

To use Claude for the agent notes, create `stormdesk/.env` with `ANTHROPIC_API_KEY=...` and
`STORMDESK_LLM_BUDGET_USD=10`, then run `STORMDESK_LLM=record python -m stormdesk.agents.run`. The `.env` file is
git-ignored; never commit a key.

### Other commands (from `stormdesk/`)
| Command | Output |
|---|---|
| `python -m stormdesk.sim.storm_sim --seeds 50` | `EVALUATION.md`: STORMDESK vs a reactive NOC on 50 storms |
| `python -m stormdesk.safety.audit` | `SAFETY_AUDIT.md`: 11 safety checks |
| `python -m stormdesk.workflow.render` | `ORG_WORKFLOW_MAP.md` from the workflow catalog |
| `python -m stormdesk.geo.build` | `data/geo/mci.json` from the OpenStreetMap snapshot |
| `python -m pytest` | Unit, integration and UI smoke tests |
| `python -m stormdesk.ui.ux_test --port 8501` | Browser sweep (axe accessibility) and 13 user tasks; needs Playwright and the app running |

## How it is built
- **Core + carrier pack.** The core fits any US airline; every Southwest fact lives in
  `stormdesk/stormdesk/carriers/southwest/pack.py`.
- **One workflow catalog** (`workflow/catalog.py`) holds the agents, human roles, escalation levels, stages and all 56
  tasks with their approval tier and approver.
- **Approval Gate:** T0 automatic, T1 reversible, T2 a named person approves, T3 human only (the AI has no tool).
  One Orchestrator is the only path to the COO.
- **Solvers:** OR-Tools CP-SAT for integrated aircraft and crew recovery, GLOP for passengers and hotels.
- **Simulation:** SimPy Monte Carlo of the storm day. **App:** Streamlit, Plotly, pydeck (deck.gl).
- **LLM:** Claude (`claude-opus-5-5`) for notes and briefs, recorded mode by default, a spending guard, and a check that
  every number in a note exists in the facts.

Design and results documents: `IMPLEMENTATION_PLAN.md`, `PROGRESS.md`, `CASE_RUN.md`, `EVALUATION.md`,
`SAFETY_AUDIT.md`, `BUSINESS_MODEL.md`, `SCALE_DESIGN.md`, `DEMO_SCRIPT.md`, `UX_TEST_REPORT.md`, and `research/`.

## Results, honestly
On 50 simulated storms (synthetic data, assumed storm behaviour), STORMDESK against a reactive control center:
late cancellations -35%, minors and wheelchair users without a seat 127 to 0, crews without a room 54 to 0, delay hours
-36%, delay and crew-hotel cost -35% (cancellations are not priced, so this is not a total saving). The trade-off: it cancels 20% more flights, earlier, and on false-alarm days it cancels about
12 flights that could have flown. These numbers compare policies; they do not forecast Southwest's results.

## Data and credits
- Airport geometry © OpenStreetMap contributors, [ODbL 1.0](https://opendatacommons.org/licenses/odbl/), via the
  Overpass API (`stormdesk/data/geo/`). Basemap tiles © CARTO.
- Airport coordinates: [OurAirports](https://ourairports.com/data/) (public domain).
- Live data: [adsb.lol](https://adsb.lol) (ODbL), [OpenSky Network](https://opensky-network.org), FAA NAS Status,
  NOAA aviationweather.gov and the National Weather Service, NEXRAD radar via the Iowa Environmental Mesonet,
  FlightAware AeroAPI (when configured; personal or academic use). 3D aircraft model from visgl/deck.gl-data (MIT).
- Southwest's MCI gates: Kansas City Star, 11 October 2023. Sources for every Southwest fact are in `research/`.
- Not affiliated with or endorsed by Southwest Airlines or the Kansas City Aviation Department.
