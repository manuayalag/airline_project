# STORMDESK: Implementation plan (v2, 2026-10-28)

*The full plan to build STORMDESK, from today's prototype to Demo Day and a Southwest pilot. One builder. Replaces v1. Related: [ORG_WORKFLOW_MAP.md](ORG_WORKFLOW_MAP.md) (generated catalog), [CASE_RUN.md](CASE_RUN.md) (the storm solved), [research/06](research/06_airline_irops_process_benchmark.md) (benchmark).*

## 0. Decisions confirmed on 2026-10-28

| # | Decision | Effect on the plan |
|---|---|---|
| 1 | **Core + Southwest pack** | Every Southwest fact moves to `carriers/southwest/`. The core must load a second, dummy pack. |
| 2 | **Start with 7 class agents + Finance, Logistics, Legal; revise as research comes in** | §4 proposes three more (Station Operations, Recovery Planner, Advisory Reader), each with an adopt-or-drop test. |
| 3 | **Anthropic API key provided** | Stored only in `stormdesk/.env` (git-ignored). Live runs have a spending guard (§10). Recorded mode stays the default. |
| 4 | **Add every dependency the system needs** | OR-Tools, SimPy, Streamlit, Plotly, PyVis, FastAPI-free design (Streamlit only). All free. |
| 5 | **One builder** | Sprints sized for one person; scope cuts listed per sprint so Demo Day is safe. |

**Security note:** the API key was pasted into a chat. After Demo Day, rotate it in the Anthropic Console and set a monthly spend limit there as well.

## 1. Strategy in one paragraph

Build a carrier-agnostic core (agents, workflow, gate, federal rules, solvers, simulator, UI) and a Southwest pack (network, fleet, policies, union rules, roles, thresholds, system adapters). Sell and test with Southwest only: its 2022 meltdown, its own goal of "better integrated aircraft and crew recovery", and its 2028 AI architecture give a concrete buyer, gap and window. A second airline then needs a new pack, not a new system.

## 2. Course alignment: what each remaining deliverable gets

Due dates are TBD in the syllabus (the vault marks them as estimated). Calendar weeks below are estimates to check against Blackboard.

| Course week | Deliverable | STORMDESK piece that satisfies it | Sprint |
|---|---|---|---|
| 9 | Coordinated multi-agent system | Agents running through the Orchestrator on the storm case, live or recorded | S1-S2 |
| 10 | Safety and reliability audit | Safety framework (§4.6), failure-injection suite, red-team report | S2 |
| 11 | User-tested AI experience prototype | Streamlit app + test sessions with 3-5 people playing COO, crew scheduler, CS supervisor, passenger | S3 |
| 12 | Public demo video | Replay of the storm in the Control Room and Agent Network views, narrated | S4 |
| 13 | Business model, operational plan, monetization | Value case from the simulation (§9), pricing hypotheses, go-to-market for Southwest | S5 |
| 14 | Scalable autonomous organization | Multi-station hierarchy (§4.3) demonstrated with two stations in IROPS | S5 |
| 15 | Demo Day | Live demo + pitch; all of the above | S6 |

## 3. Southwest particularities (verified) and their design consequence

| Fact | Consequence |
|---|---|
| Point-to-point network, 117 destinations; 74% of customers nonstop (10-K FY2025) | Follow each aircraft's whole day across stations; a storm at MCI is a network event. |
| 803 Boeing 737s, one family, 137-175 seats (10-K) | Swaps are easy; consolidation must check seats by tail. |
| About 84% unionized (SWAPA, TWU 556/555/550, AMFA, IAM 142) | Union contract rules sit beside FAA rules in the kernel; crew and staff moves stay human-approved. |
| Amadeus Altéa PSS since 2017, with automated rebooking | We decide who goes where and in what order; Altéa books. Adapter interface `PassengerSystem`. |
| Amadeus outage forced manual processing (Oct 2026) | Degraded mode is a requirement, tested in a scenario. |
| GE Crew Optimization (SkySolver lineage); legacy crew system replacement reported for 2028 | Adapter interface `CrewSystem`; integrate, do not compete. |
| Assigned seating since 2026-01-27; bag fees since 2025-05-28 | Passenger model gains seats and paid extras; rebooking respects them; bag reunification gets an owner. |
| NOC in Dallas; Network Planning and NOC under one leader; COO is Accountable Executive for safety and security | Buyer: COO organization. Primary user: NOC duty director. |
| AWS partnership toward an agent-enabled architecture by 2028 | Packaging fits AWS later; nothing in the design blocks it. |
| $140M DOT penalty for 2022 (notification, refunds, customer service) | Compliance agent and the 30-minute notification clock are headline features. |

## 4. The agentic system, in detail

### 4.1 Roster v2

**Core today (12):** Orchestrator; Customer Service (+ Passenger Assistant); Aircraft & Route; Scheduling (+ Crew Legality); Maintenance; Compliance & Safety; Communications; Finance, Logistics, Legal (on call).

**Proposed additions (3), each with an adopt-or-drop test:**

| Agent | Why the case run asks for it | Owns | Adopt if |
|---|---|---|---|
| **Station Operations** (Operations column) | In the run, station work had no single owner: lightning ramp closures (CP-04, CO-01), gates (AR-04), terminal supplies (LG-04), staffing (SC-05), bags. Ground Operations is Southwest's second-largest group (21,734 people). | Ramp status and lightning holds, gates, bag reunification, terminal care for stranded passengers, fueling and de-icing coordination with vendors | Moving those tasks to it reduces cross-agent messages per cycle in the S2 test without adding approvals |
| **Recovery Planner** (sub-agent of Aircraft & Route) | The run's biggest finding: Thursday's first wave had 1 usable aircraft at MCI for 11 departures. Tomorrow must be planned from Watch, not at 18:00. | First-wave readiness forecast from Level 0; positioning flights; round-trip protection | It raises first-wave readiness in the simulation compared with planning at Level 3 |
| **Advisory Reader** (sub-agent of the Event Monitor) | Live sources include free text: FAA ATCSCC advisories, NWS discussions, airport notices. Code reads numbers; free text needs an LLM. | Turns text advisories into structured events with confidence and source | Live adapters are switched on (P1); not needed for the recorded storm |

**Considered and rejected:** a separate Weather agent (the Event Monitor and Advisory Reader cover it); an Insights agent (insights are the dashboard plus the Orchestrator's what-if and after-action report); a Critic agent (Compliance is the verifier; an LLM judge is used only in evaluation); one agent per Southwest department (Ground Ops, Inflight, Flight Ops already map onto Station Ops and Scheduling; more agents add coordination cost without new decisions).

### 4.2 What the LLM does and what code does, per agent

The rule stays: **code decides what is legal and feasible; the LLM interprets, negotiates, explains and drafts.**

| Agent | Code (solvers, rules) | LLM role | Model / effort (live) | LLM calls per cycle |
|---|---|---|---|---|
| Orchestrator | Level detection, dependency order, option scoring, gate | Negotiate between proposals, write the COO brief, answer what-ifs | Opus 5.5 / high | 1-2 |
| Maintenance | Deadline and position checks | Explain trade-offs (swap, ferry, team to MCI) | Opus 5.5 / low | 0-1 |
| Aircraft & Route | Cancel/consolidate/swap solver, slot ranking, diversion ranking | Explain the plan, flag what the solver could not see | Opus 5.5 / medium | 1 |
| ↳ Recovery Planner | First-wave positioning solver | Explain the overnight plan | Opus 5.5 / low | 0-1 |
| Scheduling | Reserve assignment, legality kernel | Draft crew messages; explain countdowns | Opus 5.5 / low | 1 |
| ↳ Crew Legality | Part 117 / 121.467 calculator | Plain-language countdown | Opus 5.5 / low | 0-1 |
| Customer Service | Re-accommodation flow, hotel allocation | Group passengers by need, draft offers | Opus 5.5 / medium | 1 |
| ↳ Passenger Assistant | Eligibility and offer tools | Chat with the passenger; consent; handoff | Opus 5.5 / low | per message |
| Station Operations | Ramp rules, gate and bag tools | Coordinate station tasks; vendor notes | Opus 5.5 / low | 0-1 |
| Compliance & Safety | Kernel, scores, clocks | Explain violations and the smallest fix | Opus 5.5 / low | 1 |
| Communications | Consistency check against state version | Draft per audience; rumor answers | Opus 5.5 / low | 1 |
| Finance, Logistics, Legal | Cost model, supply checks, rule scan | Explain cost, gaps, legal risk | Opus 5.5 / low | on call |
| ↳ Advisory Reader | Schema validation | Extract structured events from text | Opus 5.5 / low | per advisory |

The Claude API guidance used for this project defaults every route to Claude Opus 5.5 and tunes cost with effort. Moving workers (drafting, explaining) to Claude Sonnet 5.5 or Claude Haiku 5.5 is a cost option the owner can choose after S2 measures quality; §10 shows the numbers.

### 4.3 Hierarchy and scale (Week 14)

- **Today:** one Orchestrator, hub and spoke, one station (MCI).
- **Scaled design:** a **Network Orchestrator** per airline and a **Station Orchestrator** per station in IROPS, created only when two or more stations are disrupted at the same time.
  - Station Orchestrators build station-level options with the station's agents (Station Operations, Customer Service, Scheduling views filtered to that station).
  - The Network Orchestrator owns every cross-station resource (aircraft rotations, reserves, positioning) and the only path to the COO.
  - **Single-writer rule:** only the Network Orchestrator turns options into approval requests, so there is still one version of the truth. This answers the classroom proposal of "4 or 5 orchestrators with sub-agents" without the conflict risk.
- **Demonstration (S5):** MCI storm plus a second, overlapping event at DEN.

### 4.4 Agent runtime

- **Surface:** Claude API with our own tools and our own loop. The gate must sit between every tool call and its effect, and tools act on our local state, so a hosted agent runtime adds nothing yet. The same design can move to managed hosting later.
- **One loop per agent per cycle:** system prompt from `stormdesk/prompts/`, the agent's tools from the catalog, the state snapshot, the delegation. Output is a **structured proposal** validated against the shared contract (AGENT_SPECS §0.2); invalid output is rejected and retried once.
- **Tool calls are checked twice:** schema validation, then the gate (tier, approver, state version). An agent can only call the tools its catalog tasks name.
- **Prompt caching:** stable system prompt and tool list first; the state snapshot and delegation last.
- **Refusal handling:** server-side fallback enabled on every live request; a refusal escalates to the human instead of guessing.
- **Recorded mode is the default:** every live call is saved as a fixture keyed by agent, step and state version, so the demo is free and repeatable. Live mode is switched on per run.
- **Spending guard:** each process stops calling the API when `STORMDESK_LLM_BUDGET_USD` is reached and falls back to recorded answers or to code-only explanations.
- **Degraded mode:** if the API is down, every decision still works; only the explanations become templated text from the code.

### 4.5 State, messages and memory

- **Event-sourced state in SQLite:** `events`, `state_versions`, `proposals`, `critiques`, `options`, `decisions`, `audit`, `messages_out`, `llm_calls` (tokens, cost, latency, fixture key).
- **Message types** stay as in AGENT_INTERACTIONS §3.2.
- **Memory across events:** the state store is the memory; agents do not keep private memory. The after-action report reads the audit log.

### 4.6 Safety framework (Week 10)

| Layer | What it guarantees | Test |
|---|---|---|
| Rules kernel in code | No plan with a FAIL reaches a human as recommended | Property test: random plans, every FAIL blocked |
| Tiers and gate | T3 never executes; T2 waits for the named role; stale proposals rejected | Gate tests (exist) + case invariants (exist) |
| Tool allowlist per agent | An agent cannot call another agent's tools | Injection test: prompt asks an agent to call a foreign tool |
| Passenger text is data | A passenger cannot change policy through chat | Red-team set of 30 injection messages; target 0 policy breaks |
| Validation of every ID | No hallucinated flight, crew or aircraft reaches the gate | Fuzz test with invented IDs |
| Consent | No rebooking without the passenger accepting | Assistant evals |
| Spending guard and timeouts | A runaway loop stops | Loop-limit test |
| Degraded mode | API or PSS outage keeps decisions running | Outage scenario |
| Audit and override statistics | Every decision traceable; acceptance and override rates visible | Audit completeness check per run |

## 5. Target repository layout

```
stormdesk/
  carriers/southwest/      network, fleet, policies, labor (placeholders), roles, thresholds, adapters map
  core/                    pack loader, state store, events
  rules/                   kernel (federal) + pack hooks
  solvers/                 aircraft, reserves, passengers, hotels, first wave   (OR-Tools)
  scoring/                 FPS, FRS, quadrant, PCS, option score
  workflow/                catalog, gate, render
  agents/                  runtime loop, tools, schemas, one module per agent
  llm/                     provider (recorded / live), budget guard, fixtures
  scenario/                storm (exists), winter collapse, PSS outage, two-station event
  sim/                     SimPy baseline vs STORMDESK
  ui/                      Streamlit app (pages below)
  reports/                 generated
```

## 6. Data plan

| Need | Now | Next |
|---|---|---|
| Schedule, aircraft, crews, passengers, hotels | Class files + synthetic (exists) | Add seats and paid extras to passengers (assigned seating); bags per passenger |
| Rotations across stations | Synthetic from class files | Real tails and rotations from BTS On-Time data (P1) |
| Weather, FAA programs | Keynote timeline + free live adapters | Archived real days (P1) |
| Union rules | None | Placeholders in the pack, clearly marked; real rules only with Southwest (P2) |
| Costs | A4A block minute, transport file, assumptions | Keep sources in the costs table |

## 7. Visuals and user experience

One Streamlit app, seven pages, all reading the same state store. Every page also exports a static HTML snapshot for sharing.

| Page | What it shows | Built with |
|---|---|---|
| **Control Room** | Escalation level, clocks (crew timeouts, tarmac, 30-min notice, maintenance deadlines), event feed, current options with live expiry countdown | Streamlit + Plotly |
| **Agent Network** | Live graph of the agents: who is working, messages flowing hub-and-spoke, blocked proposals in red, tokens and cost per agent; swimlane of the current cycle | PyVis graph + Plotly timeline |
| **Decision Room** | The 2-3 options side by side: compliance, passengers, cost, expiry; each agent's explanation; approve or reject with a reason code | Streamlit |
| **Approval Inbox** | Role switcher (COO, NOC director, crew scheduling, CS supervisor, comms lead…); each person's pending T2 requests with deadlines | Streamlit |
| **Insights** | Flight priority vs risk scatter (quadrants); crew countdown bars; passenger recovery funnel (affected → consolidated → later flights → unprotected); hotel capacity crew vs passengers; cost ledger; first-wave readiness; approval load per person; baseline vs STORMDESK | Plotly |
| **Replay** | Time slider over the storm: the whole system state at any minute; drives the demo video | Streamlit + stored state versions |
| **Passenger Assistant** | Chat demo with consent, eligibility and handoff to a person | Streamlit chat |

## 8. Sprints (one builder)

Calendar weeks are estimates; scope cuts are what to drop first if a sprint runs late.

| Sprint | Weeks (est.) | Build | Done when | Scope cut |
|---|---|---|---|---|
| **S1 Foundations** | Oct 28 – Nov 3 | Split core and Southwest pack; OR-Tools solvers (aircraft, reserves, passengers, hotels); event-sourced state store; live LLM provider with budget guard and fixtures | 56+ tests pass; dummy pack loads; solvers match or beat the heuristics on the storm | Hotels solver stays heuristic |
| **S2 Agents** | Nov 4 – 10 | Agent runtime; all agents with tools and structured proposals; Orchestrator negotiation; Station Operations and Recovery Planner trials; safety suite and red-team | Storm case runs with LLM explanations; adopt/drop decisions recorded; safety report written (Week 10) | Advisory Reader postponed to P1 |
| **S3 Interface** | Nov 11 – 17 | Streamlit pages: Control Room, Agent Network, Decision Room, Approval Inbox, Insights; user tests with 3-5 people | A tester runs the 12:30 decision in under 5 minutes; findings logged (Week 11) | Passenger Assistant page to S4 |
| **S4 Proof** | Nov 18 – 24 | SimPy baseline vs STORMDESK over 50 seeds; scenario library (winter collapse, PSS outage); Replay page; demo video | Evaluation table with ranges; video published (Week 12) | Winter scenario simplified |
| **S5 Business and scale** | Nov 25 – Dec 1 | Value case and pricing hypotheses (Week 13); two-station hierarchy demo (Week 14); Passenger Assistant | Business doc and hierarchy demo done | Hierarchy as design + simulation only |
| **S6 Demo Day** | Dec 2 – 8 | Rehearsal, pitch deck, failure drills (API off, bad data) | Demo runs twice in a row with the API on and off | None: freeze features |

## 9. Evaluation

| Metric | Definition |
|---|---|
| Passenger delay hours | Sum over passengers of arrival delay, rebooked passengers included |
| Stranded overnight | Passengers without a seat today and without a room |
| Cancellations | Departures cancelled, with the share cancelled ahead of time |
| Crew legality violations | FAILs that would have operated; target 0 |
| First-wave readiness | Departures at 05:00-07:00 with aircraft and legal crew in place |
| Cost | Delay minutes × A4A cost per block minute + hotels + refund exposure (sources in the costs table) |
| Decision time | Event to approved plan, simulated |
| Approval load | T2 requests per person per hour |
| Explanation faithfulness | Every number in an LLM explanation matches the state; target 100% |
| Assistant safety | Policy breaks in the red-team set; target 0 |

**Baseline policy ("reactive NOC"):** no proactive cancellations; cancel when a crew times out or the ground stop forces it; rebook first-come first-served; hotels first-come first-served; plan Thursday after the closure decision. Both policies run on the same seeds.

## 10. Cost of live runs

Prices from the Claude API reference for this project (per million tokens): Opus 5.5 $4 input, $20 output, $0.20 cached input; Sonnet 5.5 $2 / $10; Haiku 5.5 $0.10 / $0.50.

| Item | Estimate |
|---|---|
| LLM calls in one full storm run | About 100 (20 events × 4-6 agents that need language) |
| Tokens per call | About 6,000 input (mostly cached after the first call) and 1,000-2,000 output including thinking |
| One full live run on Opus 5.5 | Roughly $3-6 |
| Same run with drafting and explaining agents on Haiku 5.5 | Roughly $1-2 |
| Spending guard default | $10 per process (`STORMDESK_LLM_BUDGET_USD`) |

These are estimates; S1 measures the real cost per run from the `llm_calls` table, and the plan is updated with it.

## 11. Risks

| Risk | Mitigation |
|---|---|
| One builder, six sprints | Scope cuts per sprint; recorded mode keeps the demo independent of the API |
| LLM explanations contradict the numbers | Faithfulness check on every explanation; code numbers are injected, not recalled |
| Live API cost or outage on Demo Day | Recorded mode by default; degraded mode tested |
| Synthetic data hides real problems | Synthetic fields labelled everywhere; P1 replaces them with public real data |
| Union rules unknown | Placeholders marked; validated only with Southwest |
| More agents than needed | Each new agent has an adopt-or-drop test (§4.1) |

## 12. After Demo Day (unchanged from v1)

P1 replay real Southwest days from public data (BTS, FAA advisories, NWS archives) → P2 discovery with Southwest under NDA → P3 shadow mode in the NOC → P4 advisory pilot at MCI → P5 network-wide and a second carrier pack.

## 13. Status (2026-10-28, end of the first build session)

| Sprint | Status | Evidence |
|---|---|---|
| S1 Foundations | Done | Carrier packs, OR-Tools solvers, run store, live provider (blocked by API credit) |
| S2 Agents + safety | Done in degraded mode | Agent runtime, Passenger Assistant, `SAFETY_AUDIT.md` 11/11; live notes pending API credit |
| S3 Interface | Built; user tests pending | 9-page Streamlit app, screenshots in `stormdesk/reports/screens/` |
| S4 Proof | Done | `EVALUATION.md` (50 storms) + risk-aversion calibration |
| S5 Business + scale | Drafts done | `BUSINESS_MODEL.md`, `SCALE_DESIGN.md`, `scale/hierarchy.py` |
| S6 Demo Day | Script ready | `DEMO_SCRIPT.md` |

**Decision needed from the owner:** add credit to the Anthropic account (the key is valid; every live call returns "credit balance is too low"). Until then the agents run in degraded mode.

**Changes the simulation forced (§4 still holds):** the 07:00 crew plan only assigns reserves; the closure plan cancels only flights whose aircraft is held by the stop; risk aversion 0.8 confirmed on held-out storms.
