# STORMDESK: Progress log

## Team decisions (2026-10-26)
- **Deliverable:** a **working prototype** in addition to the design.
- **Source precedence when the class files disagree:**
  - operational fields (crew, aircraft/maintenance status, passenger attributes) come from the xlsx dataset;
  - schedule times and the next destination come from the docx;
  - priority is kept from both files and shown as a conflict;
  - passenger totals are kept per source.
- **LLM mode:** **recorded responses (fixtures) first**: offline, free, deterministic. The design keeps a live Claude API provider and real data adapters (FAA NAS Status, NWS, aviationweather.gov, FlightAware, BTS) ready to switch on later. See AGENT_SPECS.md §0.4.

## M1: Workflow / system mapping ✅
- **Built:** [WORKFLOW_MAP.md](WORKFLOW_MAP.md). It contains:
  - (a) information flow: a core diagram, an agents ↔ stakeholders diagram with touchpoints, and a flows table F1–F17;
  - (b) 5 phase sequence diagrams on the keynote timeline (WATCH, GDP, GROUND STOP with A31, CLOSURE RISK, RECOVERY) plus a timeline table;
  - (c) decision-rights routing flowchart and a table mapping every class green/orange sticky to tiers T0–T3.
- **Verified:** all 8 Mermaid diagrams render with mermaid-cli 11.4.2 (0 errors). The stakeholder diagram and the A31 sequence were checked visually.
- **Open:** the a2 stakeholder diagram is dense. If it is shown in slides, split it per stakeholder group.

## M2: Agent specs ✅
- **Built:**
  - [AGENT_SPECS.md](AGENT_SPECS.md): shared conventions (tiers, output contract, common tools, pluggable LLM provider and data adapters, the passenger-data-is-aggregated limitation) and one page per agent: mission, users, inputs, tools with R/W and tier, output, escalation, KPIs, failure modes.
  - The **Orchestrator decision-making framework**: gate, lexicographic priorities, Pareto set, expiry times, uncertainty handling.
  - Class mapping check.
  - Prompts promoted to [stormdesk/prompts/](stormdesk/prompts/): 7 agent prompts + `policy_customer.md`.
- **Verified:** a script checked that every agent's tool list in AGENT_SPECS.md matches its prompt exactly (7/7 consistent).
- **Answered (team, 2026-10-26):**
  - Scope approved.
  - The score is a numeric score of priorities and risk.
  - Synthesize the missing data, as complete as possible.

## Agent roster analysis ✅ (2026-10-26)
- **Built:** [AGENT_INTERACTIONS.md](AGENT_INTERACTIONS.md). It covers:
  - 7 top-level agents are enough, with 2 sub-agents (Passenger Assistant under Customer Service, Crew Legality under Scheduling) and 5 deterministic services (Event Monitor, Data Steward, Scoring Engine + Safety Kernel, Gate + Audit, Simulator);
  - a RACI for the key decisions;
  - the communication protocol: hub-and-spoke + versioned blackboard, message types, decision cycle, dependency order, conflict rules;
  - the score definition (team decision: a numeric score of priorities and risk): Flight Protection Priority Score, Flight Operational Risk Score, decision quadrant, Plan Compliance & Safety Score, Option Score.

## M3: Repo + data layer + synthetic data ✅
- **Built** (`stormdesk/`):
  - **Package:** `config.py`.
  - **Data:** `data/loaders.py`, `data/reconcile.py`, `data/synth.py`, `data/build_db.py`.
  - **Rules:** `rules/part117.py` (Table A/B).
  - **Adapters:** `adapters/base.py` (ClassFilesAdapter, ScenarioTimelineAdapter), `adapters/live.py` (FAA NAS Status, NWS, aviationweather.gov live; FlightAware stub).
  - **LLM:** `llm/provider.py` (FixtureProvider + switch).
  - **Tests:** 34.
- **Outputs:** `data/stormdesk.db` (23 tables), CSVs in `data/processed/`, `reports/CONFLICTS.md`, `reports/DATA_DICTIONARY.md`.
- **Synthetic data, consistent with the class files:**
  - 9,017 individual passengers in 5,575 PNRs, matching every per-flight count of UMs, wheelchairs, connecting and international passengers;
  - aircraft rotations with 85 MCI arrivals (56 inbound + 29 returns), with A31 inbound from DEN as in the keynote;
  - crew duty timelines solved against Part 117 Table B (mean error 0.11 h, max 0.92 h);
  - 20 hotels (A–G from class, H–V synthetic: 339 rooms available vs. 1,335 needed);
  - 254 MCI staff, 8 vendors, 25 stakeholders from the class board;
  - 20 timeline events;
  - costs with sources;
  - Thursday schedule.
- **Verified:**
  - `python -m pytest`: 33 passed, 1 skipped (the live test).
  - The live test passed with `STORMDESK_LIVE_TESTS=1`: real KMCI METAR fetched, NAS Status reachable.
- **Conflicts found:** 258 rows. The main ones:
  - 37 aircraft types and 53 priorities differ between files;
  - every flight's passenger count differs;
  - the schedule is dated Oct 6 vs. the storm on Oct 7;
  - 6 maintenance deadlines are already past on the storm day;
  - dataset rest minimums are below the 10 h legal minimum;
  - xlsx legs imply 85 MCI arrivals vs. the keynote's 67;
  - **2 UMs on the Cancún flight**, which Southwest policy does not allow;
  - A31 numbers differ between the keynote, docx and xlsx.
- **Open:**
  - The crew model error is up to 0.92 h for a few crews (C18, C16, C20). The dataset's remaining hours are kept as truth.
  - The xlsx legs send 29 aircraft back to MCI. The keynote says 11 overnight.

## M4: Safety kernel + scoring engine ✅
- **Built:**
  - `rules/kernel.py`: deterministic checks with citations for:
    - pilot FDP with extension (R1/R3), FA duty (R6), rest (R4);
    - maintenance deadline / AOG (R27);
    - UM rules (R21/R22);
    - tarmac 2/3/4 h (R11/R12), 30-min notification (R14);
    - refund trigger (R15) and amenities by cause (R17–R20);
    - hotel capacity;
    - lightning ramp ladder (R24/R25).
  - `scoring/`: Flight Protection Priority Score, Flight Operational Risk Score, decision quadrant, and the Plan Compliance & Safety Score (mean per flight; any FAIL blocks). Weights are in one file.
  - `scorecard.py` writes `reports/SCORECARD.md` and the `flight_scores` table.
- **Date basis made explicit:** `config.DATASET_DATE_MODE`.
  - Default `shift_to_storm_day`: the dataset was built for a storm dated Oct 6; the keynote storm is on Oct 7.
  - With `literal` dates, 6 aircraft start the day already past their maintenance deadline. That is implausible as a scenario.
- **Verified:** `python -m pytest` → 44 passed, 1 skipped.
- **First insight (Day 2 07:00, 90% forecast, expected delays from the keynote GDP):**
  - Operating the original schedule is **BLOCKED** (PCS 88): 10 blocking failures and 66 warnings.
  - 9 flight-attendant teams would exceed duty, but only 7 reserve FA teams exist.
  - 2 unaccompanied minors are on the Cancún flight.
  - Quadrants: 18 PROTECT, 12 MITIGATE, 26 MONITOR, 11 CONSOLIDATE/CANCEL.
- **Open:** calibrate the weights and expected delays in M9 (simulation).

## Next: M5, tools + solvers
- Namespaced tools from AGENT_SPECS.md over the database, with the gate tiers.
- Heuristic solvers:
  - cancel/consolidate by quadrant, keeping round trips and rotations;
  - GDP slot substitution ranking;
  - reserve matching (FA teams first);
  - passenger re-accommodation with hotel allocation (crew first).
- Then M6: specialist agents with fixtures.

## Class deliverable (2026-10-27): AI Agent Roles, Tasks, and Restrictions
- Word file: `Agent_Roles_Tasks_Restrictions.docx` (exported from the Claude Doc https://claude.ai/artifact/Jr4ETsiZNWK6JSn3UCSv2G).
- Slides (13, with speaker notes): https://claude.ai/artifact/R5yLgL2JGuC3uWVspY1CX5
- M5 (tools + solvers) is still next.

## Org + workflow mapping (2026-10-27)
- Benchmark of large-airline IROPS process: `research/06_airline_irops_process_benchmark.md`.
- Single source of truth: `stormdesk/stormdesk/workflow/catalog.py` (12 agents incl. 3 proposed, 28 human roles, 5 escalation levels, 56 tasks with tier + approver + deadline).
- Approval Gate + Audit implemented: `stormdesk/stormdesk/workflow/gate.py` (T0 executes, T1 executes + bumps state version, T2 waits for the named approver, T3 refused; stale state rejected; deadlines expire).
- Generated map: `ORG_WORKFLOW_MAP.md` + `stormdesk/reports/workflow_catalog.json` (`python -m stormdesk.workflow.render`); 4 Mermaid diagrams validated with mermaid-cli.
- Visual page: https://claude.ai/artifact/CAq4bhj72s1uoVzcCv3LGM ; system map: https://claude.ai/artifact/QBcvCnDDeDc6hPfsCs6Kc9
- Tests: 52 passed, 1 skipped.
- Open decision: present 7 core agents or 7 + Finance/Logistics/Legal (catalog supports both).
- Next: M5 tools over the database + heuristic solvers, wired through the gate.

## Case run: the storm solved step by step (2026-10-27)
- Workflow defined as 9 stages (Detect, Classify, Assess, Plan, Check, Decide, Execute, Communicate, Monitor) + 8 event sources, in `workflow/catalog.py`; rendered in ORG_WORKFLOW_MAP.md section 0.
- `stormdesk/scenario/case.py` replays the 20 keynote events: 102 steps, 32 simulated human approvals, 1 human-only call (A31 diversion), 34 cancellations, 5 reserve teams; final plan compliance 93.6 OK. Output: `CASE_RUN.md`, `stormdesk/reports/case_run.json`, page https://claude.ai/artifact/KT2NqRmgnSroSdYThkhW2r
- Findings: 7 aircraft return to MCI before their maintenance deadline (caught Day 1); 2 UMs on F06 CUN; at 12:30 "wait it out" is BLOCKED (crew limits on F60, F64, F67); option B affects 123 pax vs 3,245 for C; closure plan at 14:00: 102 crew rooms first, passengers 793 rooms short; Thursday first wave has 1 usable aircraft at MCI, 10 positioned at first light (lesson: cancel round trips earlier).
- Agent logic is deterministic heuristics (M5 solvers in first form); LLM agents (M6) will explain and negotiate the same steps.
- Tests: 56 passed, 1 skipped.
- Next: M6 agents with recorded LLM answers over these steps; M7 dashboard; M9 compare against a no-system baseline.

## Implementation plan (2026-10-28)
- `IMPLEMENTATION_PLAN.md`: Southwest-first on a carrier-agnostic core (core + `carriers/southwest/` pack); phases P0 (class, 4 weeks) to P5; P0 tasks P0.1-P0.8.
- Verified Southwest facts used: Amadeus Altea PSS since 2017; assigned seating since 2026-01-27; bag fees since 2025-05-28.
- Open decisions: strategy, 7 vs 10 agents, Anthropic API key + cap, OR-Tools/Streamlit deps, workstream owners.

## Plan v2 + setup (2026-10-28)
- Decisions (user): core + Southwest pack; 7 + Finance/Logistics/Legal to start, revise with research; Anthropic API key approved; all free deps approved; one builder.
- `IMPLEMENTATION_PLAN.md` v2: roster v2 (proposed Station Operations, Recovery Planner, Advisory Reader with adopt-or-drop tests), LLM vs code per agent, hierarchy for scale, runtime, safety framework, visuals (7 Streamlit pages), sprints S1-S6 mapped to course weeks 9-15, evaluation metrics, cost estimates.
- API key in `stormdesk/.env` only (git-ignored, `.gitignore` added); verified with a free models-list call; `anthropic` SDK 2.3.0 installed; budget guard `STORMDESK_LLM_BUDGET_USD=10`.
- New repo `CLAUDE.md`; global CLAUDE.md gained the Wichita vault section.
- Vault: `Fall 2026 Vault/07 Projects/` (STORMDESK hub, Decision Log, Implementation Plan, Research & Findings), linked from Week 9-14 + Demo Day deliverables, ID701 dashboard, concept note, MAP PROCESS note, README.
- Next: S1 Foundations.

## Build session (2026-10-28): S1-S5 built
- **S1 Foundations:** carrier packs (`carriers/southwest`, `carriers/template`, core reads the active pack); OR-Tools solvers (integrated aircraft + crew recovery, passengers LP vulnerable-first, hotels LP crew-first, first-wave positioning); seat and later-pool capacity now consumed across events; run store (`data/runs.db`: steps, agent messages, snapshots, audit, LLM calls, notes, briefs); live Claude provider (structured output, prompt caching, `fallbacks: "default"`, budget guard, cost accounting, record mode).
- **BLOCKER (needs the user):** the Anthropic account has **no credit** ("credit balance is too low"); the key is valid. All agent notes/briefs run in degraded mode (templates over the same facts) until credit is added. Adding credit costs money: user decision.
- **S2 Agents + safety:** agent runtime (notes per event and agent, COO brief per event, faithfulness check, degraded fallback); Passenger Assistant with policy tools and guardrails; red team 0/30 policy breaks, 13/13 injections flagged, 4/4 care cases to a human; `SAFETY_AUDIT.md` 11/11 checks pass.
- **S3 Interface:** Streamlit app with 9 pages (Control Room, Agent Network graph, Decision Room, Approval Inbox, Insights, Evaluation, Passenger Assistant, Audit, Run); the sidebar "moment" slider replays the storm on every page; screenshots in `stormdesk/reports/screens/`.
- **S4 Proof:** SimPy Monte Carlo, 50 storms, same storms for both policies (`EVALUATION.md`). STORMDESK vs reactive NOC: late cancellations -35%, vulnerable without seat 127 -> 0, crews without room 54 -> 0, Thursday uncovered 8.4 -> 0, delay hours -36%, modeled cost -35% (staged closure, regenerated 2026-10-31); but +20% cancellations, +3% passengers without a seat today, ~12 avoidable cancellations on false-alarm days.
- **Policy changes found by the simulation:** (1) the 07:00 crew plan now only assigns reserves (cancelling on a predicted delay over-cancelled on short storms); (2) the closure plan cancels only flights whose aircraft is held by the stop; (3) risk aversion calibrated on held-out storms; 0.8 kept (pack).
- **S5 Business + scale:** `BUSINESS_MODEL.md` (value, hypotheses, pilot path), `SCALE_DESIGN.md` + `scale/hierarchy.py` (single-writer arbitration: 4 vs 3 flights covered in the two-station demo), `DEMO_SCRIPT.md`.
- Tests: 71 passed, 1 skipped.
- Next: add API credit (user) and record live agent notes; run the red team on the live assistant; user tests (Week 11); demo video (Week 12); P1 real-day replay.

## UI/UX testing and improvements (2026-10-28, evening)
- New: `stormdesk/ui/ux_test.py` (Playwright + axe-core): 9 pages x 3 storm moments x 4 viewports = 54 views, plus 9 scripted user tasks. `UX_TEST_REPORT.md` has before/after and a Nielsen heuristic review; `USER_TEST_KIT.md` is the Week 11 human-test protocol (tasks, SEQ, SUS, trust questions).
- Before -> after: axe colour-contrast nodes 51 -> 0, heading-order 12 -> 0; user tasks 6/7 -> 9/9; 0 app exceptions and 0 horizontal overflow at every viewport.
- Severity-4 fixes: crew clocks showed reserve-covered flights as illegal; COO brief said "no decision needed" while a human-only diversion call was pending.
- Navigation: "Jump to a key moment", Previous/Next, moment kept across pages (real bug: Streamlit dropped it on page change).
- Plain labels, "How to read this page" on every page, tier legend + deadlines in the Inbox, colour-blind-safe crew clocks, theme colour, minimal toolbar.
- System improvements from tests: staged closure plan (false-alarm avoidable cancellations 27.8 -> 11.8, passengers without a seat -5%, delay +7%) now default in the simulation; solvers made deterministic (single worker, fixed seed) after a reproducibility gap; Station Operations adopt-or-drop test: saves 3 of 49 delegations (6%) -> not adopted.
- Tests: pytest + 2 UI smoke tests (AppTest, no server).

### 2026-10-28 (late) — Live Demo page
User feedback: the analysis dashboards were hard to understand; they need to *watch* the storm, the airport and the agents. Added `stormdesk/ui/live.py` and made **Live Demo** the default page: story banner in plain English per event, departures board (departed / cancelled / new crew), agent cards (active vs standing by, with what each did), a "people who must act" panel (T2/T3), autoplay ▶ with speed, restart. Other pages unchanged (Control Room moved to `/control`). `DEMO.bat` starts the app. Smoke tests pass (2); full UX sweep must be re-run on the new default page.

### 2026-10-31 - final UX sweep and numbers
Full sweep on the new default page: 60 views, 0 exceptions, 0 overflow, 0 axe violations, 10/10 user tasks, median load 3.9 s. `EVALUATION.md` regenerated (staged closure); `BUSINESS_MODEL.md` and the vault updated (saving per storm day $145,012; annual $0.7M / $1.5M / $2.9M, HYPOTHESIS). Tests: 73 passed, 1 skipped. Demo script rewritten around Live Demo.

### 2026-11-10 - Airport 3D, stakeholder views, theory and simulator pages, GitHub
- **Airport 3D** (`ui/airport.py`): real MCI geometry from OpenStreetMap (runways, taxiways, aprons, terminal, jet bridges, 40 gates; `data/geo/`, built by `geo/build.py`), Southwest's Concourse B gates (Kansas City Star, Oct 2023), ramp state, 3- and 5-mile lightning rings, storm cell from the event feed, network view with arcs and A31's diversion options, per-area panel (agent in charge, person who decides). Flight-to-gate assignment and storm position are synthetic and labelled. Research: `research/07_mci_airport_layout.md`.
- **Stakeholders** (8 perspectives), **How it thinks** (model read from the catalog, weights and audit), **Simulator** (design a storm; one storm or many; reactive NOC vs STORMDESK with the unchanged SimPy model).
- One dark theme for the whole app (`ui/theme.py`, `.streamlit/config.toml`), navigation in 4 sections, em-dashes removed from agent templates. Skills used: developing-with-streamlit, better-ui, find-animation-opportunities, dataviz, design-taste-frontend.
- Tests: 13/13 browser user tasks pass (3 new); UI smoke tests updated. Found and fixed: deck.gl PathLayer renders wrong in headless Chrome (lines drawn as polygons now); the "Jump to" list is virtualized near the bottom edge (test types to filter).
- Repo pushed to GitHub `manuayalag/airline_project`, made **private** (Manu's decision: class materials stay out of public view). New project vault `C:\Users\infor\Desktop\manu\STORMDESK`. CLAUDE.md (project and global) updated.

### 2026-11-16 - Live MCI data (LIVE_DATA_PLAN.md F1-F8)
- Verified free feeds from this machine (OpenSky anonymous, adsb.lol, FAA NAS Status, METAR/TAF, NWS, IEM NEXRAD radar); airplanes.live now feeder-only (403); OpenSky history needs a free account.
- Built `stormdesk/stormdesk/live/`: feeds, recorder process (`poller`), store (`data/live.db`, git-ignored), picture and movement detection (thresholds marked ASSUMPTION), event monitor, live analyst + "ask the airport" (Claude Sonnet 5.5, Manu's choice), regulatory watch (Claude Opus 5.5 + web search on official domains), coverage report. New page **MCI Live (real data)** with 3D aircraft at real altitude, counters, FAA, weather, radar, replay, Claude panels and a pointer from real MCI events to the matching replay moment. `LIVE.bat` starts recorder + app.
- Tests: 86 passed, 1 skipped (13 new live tests); 14/14 browser tasks. Claude call returned "credit balance is too low": notes fall back to templates until credit is added.
- Waiting on Manu: OpenSky account, FlightAware AeroAPI key (recommended for schedules), Anthropic credit; then record several hours and run `python -m stormdesk.live.report` to close F1/F2.
- 2026-11-16 (evening): OpenSky account connected (30 s updates, history works) and FlightAware AeroAPI key connected: MCI schedules with gates, estimates and status now recorded and shown (verified: Southwest departures leave from B60/B62/B64/B66, matching the 2023 gate list). Analyst facts no longer include system events. Recorder restarted with all feeds. Still pending: Anthropic credit.

- 2026-11-16 (night): Manu added 5 USD. Real Claude verified: analyst 0.009 USD/call, ask 0.006-0.008 USD/question. Regulatory watch cost 1.71 USD in one run (too expensive): automatic runs turned off, caps tightened, per-process cap lowered to 2 USD. Spent so far about 1.75 USD of 5.

- 2026-11-17: Regulatory watch moved to Haiku 5.5 + basic web search: 0.046 USD per run (was 1.71 on Opus), on automatically twice a day. Movement detection gained a track rule after validation against OpenSky found only 27% of departures (aircraft left the low box between 30-60 s updates): now 6 of 11 on the same 50-minute sample, 1 extra. Git rule: no Claude attribution in commits or PRs.

- 2026-11-17: **Login, roles, agents on the map, onboarding.** `stormdesk/auth/` (10 roles, one access table, scrypt, lockout, session cookie), role-scoped menu, page guard, Inbox, map and messages; Users page; 6-step role tour and Guide page; agents above the airport areas with the cycle's messages as arcs and a play control; Detail Simple/Full. Measured: Live Demo Full 630 words, Simple 411; 82% of 206 messages touch the Orchestrator, 0 specialist-to-specialist, only the Orchestrator asks people. Fixed own bug: the Orchestrator counted as a role's own agent, so Crew saw all messages. Analysis: `UX_INFORMATION_ARCHITECTURE.md`. Decisions pending: retire 2D Agent Network, merge Control Room into My view, split MCI Live, test with 3 people per role.
- 2026-11-21: **Final deck and a second kind of event.** 12-slide Demo Day deck (Slides artifact) built from the class feedback (script vs AI vs person, one button, start small, scoped roles). Simulator supports scenarios: thunderstorm (unchanged, regression-checked), systems outage inspired by 13 Nov 2026 (no warning, nationwide stop), snow (draft assumptions, not shown until approved). `python -m stormdesk.sim.scenarios` writes `EVALUATION_SCENARIOS.md`. Finding: without a warning STORMDESK does not reduce late cancellations (6.3 to 7.3) but still protects vulnerable passengers (47 to 0) and covers the first wave. Found, not fixed: the '07:00' reserve step runs at 00:00 (changes EVALUATION.md if fixed; Manu to decide). Plan to Demo Day: `docs/SCENARIOS_PLAN.md`.
- 2026-11-22: **The presentation as a video** (`videos/stormdesk-presentation/`, report `docs/reports/2026-11-22_report_presentation_video.md`). 7 min 24 s, narrated (Kokoro, local), real app captures for every screen (each role, Decision Room, Inbox, Airport 3D, messages, Live, Simulator Nov 13), graphic scenes with sourced numbers; `hyperframes check` ok. Found: with the Southwest dial λ = 0.8 the "Nov 13 ground stop" button gives STORMDESK 10 cancelled / 8 late (the deck notes say 15 / 7, which is λ = 1.0); the live recorder had stopped (data 92.8 h old). Pending: Manu decides the deck numbers, restart `LIVE.bat`.
- 2026-11-22: **UI review and redesign** (`docs/UI_REVIEW_AND_DESIGN_SYSTEM.md`, report `docs/reports/2026-11-22_report_ui_redesign.md`). New default Airport view "Agents at work" (`ui/agent_stage.py`, custom component v2, browser-side playback, frame-exact hook for recordings); top navigation, sidebar = storm clock; approval toast removed; Decision Room as compact cards with the choice under them; flat background; stale feeds labelled; a11y fixes. Tests 132 passed, 1 skipped; ux_test 23/23, 0 exceptions, 0 overflow. Video airport chapter re-recorded with the new stage.
- 2026-11-23: **Snow approved and run; agent ring grouped; pushed** (`docs/reports/2026-11-23_report_snow_and_grouped_ring.md`). Snow is the third scenario in `EVALUATION_SCENARIOS.md` and the Simulator. Finding: the thunderstorm dial cancels too much in snow (8.9 a day could have flown; at dial 0.4 it is 2.5, with more late cancellations), so each event needs its own calibration; vulnerable passengers, crews and the first wave stay protected. Agents at work: ring grouped Operations / Passengers / Control, on-call agents dashed. Deck slide "Three kinds of event". Tests 134 passed, 1 skipped. Commit c1bca4b pushed (no attribution). Still open for Manu: 13 Nov deck numbers (dial 0.8 vs 1.0) and the 07:00 reserve timing bug.
- 2026-11-25: Presentation video re-recorded with the current app (top navigation, Decision Room cards, grouped agent ring, fresh live data) plus a new snow scene; 7 min 57 s, check ok, loudness -16.2 LUFS. File: `videos/stormdesk-presentation/renders/stormdesk-presentation.mp4` (v1 and v2 kept beside it). Rehearsal run-of-show and Q&A drill started.
- 2026-11-30: **Live demo inside the deck, rehearsal video, honest wording** (`docs/reports/2026-11-30_report_demo_slides_and_rehearsal.md`). Deck now 17 slides: slides 8 to 12 are the five demo stops with real captures (slide 9 plays the agents clip), so the talk survives a failed app or network (Plan A live app, Plan B slides). "No minors or wheelchair passengers without a seat" now said as "in the simulation" / "in the model"; source traced: counts from the class xlsx (69 minors, 291 wheelchair, 67 flights), passengers synthetic, 127 to 0 is a simulator output driven by the vulnerable-first solver. Rehearsal video (`videos/stormdesk-rehearsal/`, 17 slides with voice, about 4 min 44 s) re-rendered with the slide label in its own strip. `docs/PRESENTER_NOTES.md` matches the deck. Not committed. Open: Demo Day slot length, 07:00 reserve bug.
- 2026-12-01: **Demo audit and six demo stops** (`docs/reports/2026-12-01_report_demo_audit.md`). Deck 18 slides: new stop "Same storm, other people" (crew 4 pages, no money; customer service, vulnerable first), brief line on 33 minors, blocking rules named (R6 14 CFR 121.467, R1 14 CFR 117). Finding: every stored storm run uses template notes (0 Claude calls), so "AI explains" is not shown in the storm; Claude only appears in live mode (last success Nov 17). Live recorder stopped since Nov 25. Pending Manu: approve a recorded Claude storm run (estimate 1-2 USD), real-time test plan, slot length.
- 2026-12-01 (later): Storm run recorded with Claude (1.24 USD; 41/49 notes, 20/20 briefs; 8 rejected by the number check, mostly clock times). **Finding: the modelled cost does not price cancellations**, so "-35% cost" must be reworded or the model extended before Demo Day (Manu to decide). Demo stop 4 still to be updated for the Claude run.
- 2026-12-01 (evening): number audit. Cost relabelled "delay and crew-hotel, cancellations not priced"; fixed the number check skipping COO briefs; degraded-mode tests isolated from recorded answers (134 passed, 1 skipped; audit 11/11); demo stops 4 and 6 updated; `docs/QA_DEMO_DAY.md` written.
- 2026-12-01 (late): deck v19 and video updated (who it is for, why option B passes). Pending: full `ux_test` sweep after the label changes.
- 2026-12-01 (night): deck v20 (agent diagram and how the counts were measured, six human-only decisions listed, talking points on results); video re-rendered. Open: order of the live airport stop; full `ux_test`.
- 2026-12-01 (before Demo Day): six demo stops walked with one-click accounts (pass); LIVE.bat started, all feeds ok, Claude analyst answering; rehearsal video re-rendered. Full ux_test not run after the label changes.
