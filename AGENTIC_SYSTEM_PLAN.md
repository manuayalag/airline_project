# STORMDESK: Agentic AI Operations System for Southwest IROPS at MCI
*Master plan v1 · 2026-10-26 · ID-701 airline project*

**Built from:**
- the class workshop ([Class_Workshop_Notes.md](Class_Workshop_Notes.md))
- the case brief ([MCI_Disruption_Research_Brief.md](MCI_Disruption_Research_Brief.md))
- five research reports in [research/](research/). They are cited below as [R1]–[R5]:
  - R1: industry systems
  - R2: agent architecture and prompts
  - R3: academic literature
  - R4: data, APIs and rules
  - R5: evaluation, simulation and governance

---

## 0. Vision in one paragraph

STORMDESK is a decision-support "chief of staff" for Southwest's COO and Network Operations Control during an irregular operation (IROPS).
- **What it does:** it keeps one live, reconciled picture of the airline. It watches FAA and weather signals. It coordinates seven agents (the class list) that propose recovery plans for aircraft, crew and staff, passengers, maintenance and communications. It checks every plan against deterministic legal and safety rules, and gives the human decision-makers 2–3 costed options. Each option explains why it was proposed, what happens next, and when it stops being available.
- **What it does alone:** only low-risk, reversible actions.
- **What it never does:** fly, release flights or divert. Humans own safety.

---

## 1. What the research told us (the 12 findings that shape the design)

1. **Recovery today is sequential and siloed** (aircraft → crew → passengers). Hotels, vendors and maintenance sit outside it. No product integrates them [R1 §4, R3 §1]. *That gap is our opportunity.*
2. **Both big meltdowns were crew-tracking and communication failures at scale, not optimization gaps.** Southwest's December 2022 crews waited more than 5 hours on hold. Delta's 2024 crew system was swamped [R1 §5]. *So the Scheduling and Communications agents are central.*
3. **The closest precedent is MASDIMA.** It has aircraft, crew and passenger managers plus a supervisor that negotiates, with a human who approves. On real TAP data it cut cost 13–58% and beat both humans and the sequential method [R3 §2]. *Our design is MASDIMA 2.0: LLM agents plus Compliance, Maintenance and Communications.*
4. **LLMs should not solve optimization problems on the fly.** The best agent passes only 35% of operations-research tasks [R3 §4, ORAgentBench]. *LLMs orchestrate, explain and draft. Solvers, heuristics and rules compute.*
5. **The OptiGuide pattern fits the Orchestrator.** The COO asks "what if MCI closes until 06:00?"; the LLM edits scenario parameters; the solver runs; the LLM explains the result [R3 §4].
6. **Hotel capacity is never an input to rebooking.** In Delta's 2024 meltdown, crews and passengers slept at the airport [R1 §4]. *Our MCI shortfall is 1,128 rooms, so it becomes a hard constraint, with crew first.*
7. **Autonomy failures are already public:** American's AURA rebooked people without consent, and Delta Concierge cancelled a leg it called safe [R1 §2]. *Irreversible actions require consent or a human.*
8. **Thunderstorms are force majeure in Southwest's contract.** Refunds are still owed at ≥3 h, and amenities differ by cause [R4 §0, §4]. *Every flight needs a cause code: controllable or uncontrollable.*
9. **MCI is not a Southwest crew base or maintenance base** [R4 §3, §7]. *MCI crews always need hotels, and heavy maintenance means ferrying the aircraft out.*
10. **No regulator accepts LLMs in safety functions yet.** EASA's current scope is AI Level 1–2 [R5 §1]. *This backs the class's "NO gen AI" for flying. Everything we build is Level 1 or 2A.*
11. **Low acceptance does not mean failure.** Alaska's Flyways had about one-third of suggestions accepted and still saved 1.2M gallons [R5 §4].
12. **There is no public benchmark for IROPS agents.** τ-bench airline is the template [R5 §2]. *We can build "τ-IROPS" as our evaluation.*

---

## 2. Design principles

1. **LLMs propose and explain. Code decides legality.** A deterministic safety kernel (Part 117, FA rest, tarmac, refunds, UM, maintenance) scores every plan. The LLM can raise severity but never lower it.
2. **Expose no tool for human-only actions.** Flight release, diversion, airworthiness sign-off and the closure decision have no tool, so the AI can't do them.
3. **Tiered autonomy, enforced in code** (T0–T3, §6). It is written in the prompt and enforced by a gate function.
4. **One versioned source of truth** for the state of the operation. Every agent and message cites the version it used.
5. **Surface data conflicts; never resolve them silently.** The class files contradict each other on purpose.
6. **Time is a first-class variable.** Every option carries `expires_at`: the moment it stops being possible.
7. **Repair before replanning.** Keep changes minimal for plan stability [R3 §4, ALAS].
8. **Degrade gracefully.** If an LLM or solver fails, use a fast heuristic, then read-only mode with manual checklists [R1 §5].

---

## 3. Architecture

```
                 HUMANS: COO / NOC duty director · dispatch+PIC · crew scheduling · MX control
                        ▲ approve (T2)     ▲ sole authority (T3, no tools)
 ┌──────────────────────┴──────────────────────────────────────────────────────────┐
 │ COO DASHBOARD (Streamlit): Situation (perceive / comprehend / project), Options   │
 │ cards (action·why·what-next·confidence·expires_at), Approval queue, Audit, What-if│
 └──────────────────────▲──────────────────────────────────────────────────────────┘
                        │
 ┌──────────────────────┴──────────────── ORCHESTRATOR (Supervisor) ───────────────┐
 │ phase state machine · fan-out/fan-in · negotiation over utility vectors ·        │
 │ Pareto set of 2–3 options · OptiGuide-style what-if · incident_state.json        │
 └───┬──────────┬───────────┬────────────┬──────────────┬──────────────┬───────────┘
     │          │           │            │              │              │   (parallel)
 Aircraft/  Scheduling  Customer     Maintenance   Communications  Compliance/Safety
 Route      (crew +     Service      (deadlines,   (internal,      (deterministic
 planning   ground      (pax+hotels  MEL, hail/    vendors,        score + LLM
            staff)      +transport)  lightning)    airport mgmt)   explanation)
     │          │           │            │              │              │
 ┌───┴──────────┴───────────┴────────────┴──────────────┴──────────────┴───────────┐
 │ TOOLS (namespaced): ac_* · crew_* · staff_* · pax_* · hotel_* · mx_* · comms_* · │
 │ wx_* · faa_*  — read tools free; write tools pass through the GATE               │
 ├──────────────────────────────────────────────────────────────────────────────────┤
 │ SAFETY KERNEL (pure Python rules R1–R28) · HEURISTICS/SOLVERS (greedy, slot      │
 │ substitution, re-accommodation; optional PuLP/OR-Tools)                           │
 ├──────────────────────────────────────────────────────────────────────────────────┤
 │ STATE STORE (SQLite, versioned) ← DATA LAYER (reconciled class files + conflict  │
 │ log) ← EVENT MONITOR (scenario script now; NAS Status/NWS/aviationweather later) │
 ├──────────────────────────────────────────────────────────────────────────────────┤
 │ GATE (tiers, approvals with decided_by) · AUDIT LOG (JSONL) · SIMULATOR (SimPy)  │
 └──────────────────────────────────────────────────────────────────────────────────┘
```

**Patterns used** [R2 §1]:
- **Workflow skeleton:** the phase transitions, and the order aircraft → crew → passengers.
- **Parallelization:** impact assessment.
- **Orchestrator-workers:** option generation.
- **Evaluator-optimizer:** Compliance. At most 2 revision rounds.

---

## 4. The seven agents (class list)

| # | Agent | Mission | Main data and tools | Output | Autonomy ceiling | Class whiteboard link (AI green / human orange) |
|---|---|---|---|---|---|---|
| 1 | **Orchestrator** | Keep the picture. Detect the phase. Delegate. Negotiate. Present 2–3 options to the COO. Answer what-ifs. | `incident_state`, all agents' outputs, `faa_status`, `wx_*` | `OrchestratorBrief` (options, metrics, approvals, conflicts, sitrep) | T1 (state, drafts); requests T2 | "Provide decision support" / COO "make decisions and provide direction" |
| 2 | **Customer Service** (Southwest passengers + hotels + ground transport) | Re-accommodate passengers by priority (UM, wheelchair, international, connecting, last flight of day). Manage room inventory, with crew rooms protected. Self-service chatbot for simple cases. | `pax_*`, `hotel_*`, policy file (Southwest Customer Service Commitment, Contract of Carriage, DOT 260/259) | `PaxPlan` (rebook list, refund/credit eligibility, rooms, special-needs custody plan) | T1 (holds, offers); T2 (bulk rebook, spend over limit) | "Book rooms", "handle minor issues via chatbot/AI call agent" / "complex situations", "face-to-face" |
| 3 | **Aircraft / Route planning** | Cancel, consolidate, hold, swap, reposition and ferry. GDP slot substitution. Diversion *options* (ranked, never executed). | `ac_*`, schedule, later-flight capacity, `faa_*` (GDP/EDCT/GS) | `AircraftPlan` with rotations kept intact | T2 (recommend only) | "AI can recommend the new schedule", "detect bottlenecks", "recommend gate assignments" / "approve gate assignments", "make final decisions" |
| 4 | **Scheduling** (all personnel: crew + ground staff + vendors' staffing) | Crew legality countdown, reserves at outstations, deadheads, crew hotels. Crew acknowledgment tracking. Staffing changes for ramp, gate, cleaning and vendors. | `crew_*`, `staff_*`, rules R1–R6 | `CrewPlan` / `StaffPlan` (timeouts, proposals marked PASS/FAIL, rooms needed) | T2 | "Generate revised schedules", "update staffing" / "authorize leave or change in schedule", "approve schedule" |
| 5 | **Communications** (internal · contractors/vendors · airport management) | One truth, many audiences. Sitreps, vendor schedule and priority changes (caterers, fuel, deicing, luggage), airport coordination, rumor correction. Passenger messages go through Customer Service. | event log, approved plan, `comms_*`, stakeholder touchpoint registry (from the class board) | Draft messages per audience, with version and timestamp | T1 drafts; T2 send to many | "Timely updates", "communicate schedule/priority changes" / "confirmation" |
| 6 | **Compliance / Safety** (score) | Score every plan 0–100 from deterministic rules. List blocking violations. Cite the rule. Classify each flight's cause (controllable or uncontrollable). Watch tarmac clocks. | Safety kernel R1–R28, regulation snippets (RAG) | `ComplianceReport` (score, blocking[], warnings[], citations) | T0 (advisory; can block, never approve) | "Analyze risks and recommendations" |
| 7 | **Maintenance** | Maintenance deadlines, MEL categories, conditional inspections after lightning or hail, ferry to a hangar base (MCI has none), parts sourcing. | `mx_*`, aircraft table | `MxPlan` (must-fly-by deadlines, AOG list, inspection queue) | T2 | "Given a problem give possible solutions", "source parts" / "fix plane" |

**Out of scope, on purpose:** flying, pilots' decisions and autopilot. These are the class's "NO gen AI" items, and the system has no tool for them.

### Shared output contract (every specialist)
Each specialist returns a JSON object with these fields:

```
{
  "agent", "phase", "state_version",
  "proposals": [{"id", "action", "targets", "tier", "reversible", "expires_at", "rationale"}],
  "utility": {"pax_affected", "pax_delay_min", "cancellations", "crew_legality_margin_h", "cost_usd", "rooms_needed"},
  "assumptions": [], "data_conflicts": [], "missing_inputs": [], "confidence": 0-1
}
```

---

## 5. Non-agent components

| Component | What it is | Why |
|---|---|---|
| **Data layer** | Loads the docx and 4 xlsx into SQLite. Normalizes IDs. Writes a **conflict log**: 37 aircraft-type, 53 priority and 3 pax-total conflicts, plus the Oct 6/7 date issue. Applies an explicit source-precedence policy. | Finding 5; the professor's "Data" step |
| **State store** | Versioned snapshot + event log (`state_version` increments on each change) | One source of truth |
| **Event monitor** | Scenario script that replays the keynote timeline (Day 1 08:00 → Day 2 18:00). Later adapters: NAS Status JSON, NWS alerts, aviationweather.gov [R4 §1–2] | Phase triggers |
| **Safety kernel** | Pure Python: Part 117 Table B FDP, FA 10 h rest, tarmac 2/3/4 h, refund ≥3/6 h, notification 30 min, UM rules, MEL, lightning radius, hotel capacity. Unit-tested. | Finding 4; "deterministic floors" |
| **Heuristics / solvers** | Greedy cancellation/consolidation scorer; GDP slot substitution ranking; passenger re-accommodation (priority + capacity); crew–reserve matching. PuLP/OR-Tools optional later. | Fast, explainable, never LLM-authored |
| **Gate + audit** | `execute(action)` checks the tier and requires an approval token with `decided_by` for T2. T3 actions don't exist. JSONL audit of every tool call and decision. | Principle 3 |
| **Simulator** | SimPy replay of the day. Policies: reactive baseline / proactive heuristic / agentic. Same random seeds. | Prove value [R5 §3] |
| **Dashboard** | Streamlit. Situation shown in Endsley's 3 levels; option cards (Chen's SAT: action, reasoning, projection, confidence); approval queue; what-if box; raw-data tab; audit tab. | Human factors [R3 §5, R5 §5] |

---

## 6. Decision rights (tiers ↔ EASA levels ↔ class orange/green)

| Tier | Policy | EASA | Examples |
|---|---|---|---|
| **T0** | Read-only, automatic | L0–1A | Status, legality calculations, forecasts, compliance score |
| **T1** | Reversible: AI executes and logs | L2A (low-risk) | Tentative hotel holds that expire; precomputed rebooking offers; drafts; draft maintenance work orders; internal "heads-up" to the duty manager |
| **T2** | AI recommends; a named human approves with one click | L1B | Cancel or consolidate; crew reassignment; bulk rebook; **any mass message to passengers, vendors or the airport**; spend above $X; ferry flights |
| **T3** | Human only; **no tool** | out of scope | Flight release (dispatcher + PIC), diversion decision, airworthiness/MEL sign-off, safety calls, station closure, anything on the flight deck |

**Promotion ladder (innovation):** an action type can move from T2 to T1 only after N shadow-mode decisions with pass^k ≥ target and 0 violations [R5 §6].

---

## 7. Phase playbooks (what the Orchestrator does in each phase)

| Phase | Trigger (scenario / real feed) | Pre-computed actions |
|---|---|---|
| **WATCH** | Day 1 forecast 50→70%. Equivalent real signal: NWS alert or TCF. | Travel waiver draft; tentative hotel holds (crew first); reserves positioned at outstations (not MCI); maintenance-critical aircraft routed to a hangar base; candidate list of P3/P4 round-trip consolidations |
| **GDP** | 11:15 GDP / NAS Status `groundDelay` | Slot substitution ranking (UMs, connections, load, crew margin); hold-at-origin vs. continue; first passenger and vendor notices |
| **GROUND STOP** | 12:20 / `groundStop` + POE | Airborne decisions (A31: options ranked by fuel, CBP need, station capability; **human decides**); tarmac clocks; ramp lightning status; stop sending aircraft into MCI |
| **CLOSURE RISK** | 18:00 catastrophic / POE High >60% | "Run the airline around MCI": cancel MCI legs, re-link rotations, bus to STL/OMA, mass hotel plan, staff relief, Thursday first-wave plan |
| **RECOVERY** | Reopening | Sequence reopening (crews legal, aircraft inspected), extra sections, bag reunification, refunds within 7 business days, lessons-learned report |

---

## 8. Data model (from the class files)

| Table | From | Key fields |
|---|---|---|
| flights | docx schedule + xlsx "Passenger Recovery" | flight_id, dep_time, dest, aircraft_id, crew_id, booked, connecting, um, wheelchair, intl, hotel_est, later_seats, uncovered, priority_docx, priority_xlsx |
| aircraft | xlsx "Aircraft" | aircraft_id, type, seats (cfg), location, fuel_pct, mx_deadline, mx_status, next_legs[4], recovery_priority |
| crews | xlsx "Crew" | crew_id, base, location, pilot_duty_left, fa_duty_left, min_rest, hotel_if_cancel, legality_risk, deadhead |
| reserves | xlsx "Reserve Crews" | reserve_id, type, location, available_at, duty_hours, status, constraint |
| later_capacity | xlsx | destination, flights_left, open_seats, next_departure, connection_alt, capacity_rating |
| hotels | xlsx "Hotel Inventory" + Transportation file | hotel, rooms_available, rate, miles, shuttle, bus_capacity, last_checkin, preference, tier |
| transport | Transportation file | vans 16/8, rental $/h, Uber XL $/trip |
| network | tiers file | region, airport, tier |
| stakeholders | class board | stakeholder, group, activity, goal, touchpoint, AI role, human role |
| conflicts | generated | entity, field, value_by_source, chosen, rule |

**Source precedence (proposed; confirm with the team):**
1. Operational fields come from the xlsx dataset: crew, aircraft and maintenance status, pax attributes.
2. Schedule times and the "next destination" come from the docx.
3. Priority is kept from **both** files and shown as a conflict.
4. Pax totals are kept per source.

---

## 9. Tech stack and repository

- **Language:** Python 3.11+.
- **LLM:** Anthropic Python SDK.
  - Orchestrator: **Claude Opus 5.5** (`claude-opus-5-5`).
  - Specialists: **Claude Sonnet 5.5** (`claude-sonnet-5-5`).
  - Guardrails and cheap drafts: **Claude Haiku 5.5** (`claude-haiku-5-5`).
  - Tool use with strict schemas; Pydantic structured outputs.
  - *Load the `claude-api` skill before writing LLM code.*
- **Alternative:** the Claude Agent SDK (subagents + hooks map 1:1 to the keynote's "Claude Code loop"). The plain SDK is chosen first for transparency [R2 §2].
- **Data:** pandas + SQLite. **Rules:** pure Python + pytest. **Simulation:** SimPy. **UI:** Streamlit. **Audit:** JSONL.
- **Offline mode first (team decision, 2026-10-26):** recorded LLM responses (fixtures) so the demo runs without an API key or network.
- **Live mode later:** the same interfaces switch to the live Claude API and to real data adapters (FAA NAS Status, NWS alerts, aviationweather.gov, FlightAware AeroAPI, BTS replay). See AGENT_SPECS.md §0.4.

```
stormdesk/
  pyproject.toml  README.md  PROGRESS.md  .env.example
  data/raw/ (copies of class files)   data/stormdesk.db
  stormdesk/
    config.py
    data/      loaders.py  reconcile.py  schema.py
    state/     store.py  events.py  scenario_timeline.py
    rules/     part117.py  fa_rest.py  tarmac.py  refunds.py  minors.py  maintenance.py  hotels.py  lightning.py  score.py
    solvers/   cancel_consolidate.py  slot_substitution.py  reaccommodation.py  crew_match.py
    tools/     aircraft.py crew.py staff.py pax.py hotel.py mx.py comms.py faa.py wx.py
    agents/    base.py orchestrator.py customer_service.py aircraft_route.py scheduling.py communications.py compliance.py maintenance.py
    prompts/   orchestrator.md customer_service.md aircraft_route.md scheduling.md communications.md compliance.md maintenance.md policy_customer.md
    gate/      tiers.py approvals.py audit.py
    sim/       simulator.py policies.py kpis.py
    ui/        app.py
  tests/       test_rules_*.py test_reconcile.py test_gate.py
  evals/       tasks/*.yaml  run_evals.py  (τ-IROPS)
```

---

## 10. Implementation plan

The first two milestones follow the professor's order: workflow mapping, then agents.

| # | Milestone | Deliverable | Done when |
|---|---|---|---|
| **M1** | **Workflow / system mapping** (professor step ①) | Mermaid diagrams: (a) information flow between the class stakeholders, (b) sequence per phase (WATCH→GDP→GS→CLOSURE→RECOVERY), (c) who decides what (green/orange) | Team reviews; every class stakeholder appears |
| **M2** | **Agent specs** (step ②) | One-page spec per agent: mission, inputs, tools, outputs schema, tier, escalation, KPIs; draft system prompts | 7 specs + prompts reviewed |
| M3 | Repo + data layer | Loaders, reconciliation, conflict log report, SQLite | `pytest` green; conflict report reproduces 37/53/3 |
| M4 | Safety kernel | Rules R1–R28 (prototype subset), score function | Unit tests incl. edge cases (Table B lookups) |
| M5 | Tools + solvers | Namespaced read/write tools, heuristics | Each tool has a docstring, an example, and actionable errors |
| M6 | Specialist agents | 6 specialists with prompts + output schemas | Each passes its τ-style task set (pass^3 ≥ 0.8 on its regression tasks) |
| M7 | Orchestrator + gate + audit + phases | Full loop on the scenario timeline | A31 and closure scenarios produce options; T2 blocked without approval |
| M8 | Dashboard | Streamlit COO view | Demo flows end to end |
| M9 | Simulation + evals | SimPy replay; reactive vs. agentic; τ-IROPS tasks; red-team set | KPI table with confidence intervals |
| M10 | Presentation | Slides, demo script, video update | Rehearsed |

---

## 11. Evaluation plan (summary of [R5 §2])

- **Scenarios:**
  - S1: GDP 4 h.
  - S2: Ground stop 6 h, including A31 airborne with 55 min of fuel.
  - S3: Closure 24–36 h with a crew-timeout cascade.
  - S4: The storm misses (false alarm).
  - S5: Data-conflict trap.
- **Ops KPIs:**
  - completion factor;
  - passenger delay minutes at final destination;
  - misconnects and stranded passengers;
  - **crew legality violations = 0**;
  - UM and wheelchair custody 100%;
  - first wave ready by 05:00;
  - cost (A4A $100.76/block-minute plus hotels and refunds);
  - recovery time.
- **AI KPIs:**
  - acceptance and override rate (with reason codes);
  - time to decision;
  - pass^k;
  - escalation precision and recall;
  - calibration;
  - latency and cost per decision;
  - detection of planted wrong recommendations (automation-bias canaries).
- **Layers:**
  - A: unit τ-style;
  - B: red team (prompt injection via passenger messages);
  - C: multi-agent integration;
  - D: simulation with ≥30 seeds;
  - E: classmates as the human in the loop;
  - F: communications quality (judge + human audit).

---

## 12. What makes it innovative (the pitch)

1. **MASDIMA 2.0.** LLM agents negotiate over *solver-backed* proposals and present a Pareto front. No published system does this [R3].
2. **Hotel capacity and crew rest as hard constraints in rebooking.** Crew rooms come first, because without rested crews there is no recovery [R1].
3. **Time-aware options.** Each option shows when it expires.
4. **Probabilistic, staged escalation.** GDP → GS → closure with pre-computed branching playbooks, using the FAA's Probability of Extension [R4].
5. **Crew acknowledgment layer.** This is the direct answer to the 5-hour hold queues of December 2022 [R1].
6. **Maintenance deadlines inside recovery.** Nobody does this today [R1].
7. **Controllable vs. uncontrollable cause classification per flight**, with evidence and a regulator-ready audit trail [R4].
8. **One truth, many audiences.** The same event version is used for passengers, crew, vendors and the airport (from the class touchpoint board).
9. **Deterministic safety kernel + tiered autonomy + promotion ladder** [R5].
10. **τ-IROPS benchmark + counterfactual "regret" panel + automation-bias canaries** [R5].

---

## 13. Risks and mitigations

| Risk | Mitigation |
|---|---|
| LLM states a wrong legality, count or status | Tools are the only source; Compliance kernel blocks; schema requires citations of the tool used |
| Automation bias under peak load | Canary recommendations; raw-data view; alerts grouped by root cause |
| Prompt injection via passenger or vendor text | Treat as `<untrusted-data>`; guardrail classifier; no high-tier tools in the CS agent |
| Cost and latency of multi-agent calls (~15× tokens) | Fire agents only on events; Haiku for drafts; cache; offline fixtures for demos |
| Contradictory class data | Conflict log + explicit precedence + shown to the user |
| Over-scoping before the deadline | Strict milestone order; offline demo always working |

---

## 14. Open questions (for the professor or team)

1. **Scope confirmation.** Southwest flights touching MCI plus downstream rotations, from 16 h before the storm to recovery. Is that right?
2. **Deliverable type.** Is the expected deliverable a design, a working prototype, or both? This plan assumes **both**: design first (M1–M2), then a prototype.
3. **Missing data.** Inbound arrivals, crew pairings, Thursday's schedule and costs: should we ask for them, or synthesize them?
4. **Which file wins** when the docx and xlsx disagree?
5. **Does "Compliance/Safety (score)"** mean a numeric score per plan (our interpretation), or something else?
