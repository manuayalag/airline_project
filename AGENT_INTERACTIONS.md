# STORMDESK: Do we need more agents? How do they talk? How are things scored?

*Analysis after M2 (2026-10-26). Team decisions it builds on:*
- *scope approved;*
- *the "score" is a numeric scoring of priorities and risk;*
- *missing data will be synthesized, as complete as possible.*

---

## 1. Are 7 agents enough?

**Short answer: yes, 7 top-level agents is the right number.** We add **2 sub-agents** and **5 deterministic services** (code, not LLM) around them.

**Why not more agents:**
- A multi-agent system uses about **15× the tokens** of a chat. Coordination cost and failure modes (duplicated work, loops, contradictions) grow with every agent [research/02 §1].
- Anthropic and LangChain advise starting simple and adding agents only when a test shows the need.
- Several "missing" responsibilities are **calculations, not judgment**. They belong in code, which is cheaper, deterministic and testable.

### 1.1 Candidates we evaluated

| Candidate | Do we need it? | Decision | Why |
|---|---|---|---|
| Weather / ATC intelligence | Partly | **Service: Event Monitor** (code). Optional LLM parsing of free-text advisories later | Forecast numbers, GDP/GS, POE and lightning radius are structured. Only NOTAM/advisory free text would need an LLM. |
| Data steward (reconcile files) | Yes, as a function | **Service: Data Steward** (code) | Reconciliation must be deterministic and repeatable. |
| Scoring (priorities, risk, compliance) | Yes | **Service: Scoring Engine** (code), owned by the Compliance/Safety agent | The class asked for a numeric score. Scores must be reproducible. |
| Passenger-facing chatbot | Yes | **Sub-agent of Customer Service: "Passenger Assistant"** | Customer-facing chat has a different risk profile: prompt injection, consent. It needs τ-bench-style rules and only T1 tools [research/05 §2]. The planning agent must not be exposed to raw passenger text. |
| Crew vs. ground staff | Yes, two different jobs | **Sub-agent of Scheduling: "Crew Legality"** (thin LLM wrapper over the legality engine). Ground staff stays in Scheduling. | Crew recovery is the hardest and most regulated part [research/01 §5]. Ground staff and vendor staffing is simpler. |
| Baggage | No new agent | **Owned by Customer Service** (bags follow passengers). Luggage handlers are told through Communications. | Class board: luggage handlers are a stakeholder, not an agent. |
| Gate assignment | No new agent | **Owned by Aircraft/Route** ("recommends gate assignments", class board) | Same data and solver family |
| Finance / cost | No | **Scoring Engine** computes cost; Orchestrator shows it | Cost is a utility dimension, not a separate decision maker. |
| Network planning for tomorrow | No | **Aircraft/Route + Scheduling**, triggered by the Orchestrator in CLOSURE RISK / RECOVERY | Same agents, different time window |
| After-action review | No | **Orchestrator function** in RECOVERY, using the audit log | One report at the end |
| Gate / approvals / audit | Yes | **Service: Gate + Audit** (code) | Tiers must be enforced in code [research/02 §3]. |
| Simulator | Yes (for evaluation) | **Service: Simulator** (SimPy) | Proves value: reactive vs. agentic [research/05 §3] |

### 1.2 Final roster

```
TOP-LEVEL AGENTS (7, class list)            SUB-AGENTS (2)            DETERMINISTIC SERVICES (5)
1 Orchestrator                                                          Event Monitor
2 Customer Service ───────────────────────► Passenger Assistant         Data Steward
3 Aircraft / Route planning                                             Scoring Engine (+ Safety Kernel)
4 Scheduling ─────────────────────────────► Crew Legality               Gate + Audit
5 Communications                                                        Simulator
6 Compliance / Safety (owns the Scoring Engine)
7 Maintenance
```

### 1.3 Who does what (RACI for the key decisions)

R = proposes/does it · A = approves (human) · C = consulted · I = informed

| Decision / task | Orch | CS | AR | SC | CO | CP | MX | Human approver (A) |
|---|---|---|---|---|---|---|---|---|
| Phase change (WATCH→GDP→GS→CLOSURE) | R | I | I | I | I | C | I | COO (closure is T3) |
| Proactive cancellations / consolidations | C | C | **R** | C | I | C | C | NOC duty director |
| GDP slot substitution | C | C | **R** | C | I | C | I | NOC (via CDM) |
| Gate assignment | I | I | **R** | C | I | C | I | Ramp supervisor |
| Airborne diversion options (A31) | C | C | **R** | C | I | C | C | Dispatcher + Captain (T3) |
| Reserve positioning, crew reassignment | C | I | C | **R** | I | C | I | Crew scheduling |
| Ground staff and vendor staffing | I | I | C | **R** | C | I | I | Station leadership |
| Passenger re-accommodation | C | **R** | C | I | C | C | I | CS supervisor (bulk) |
| Hotel rooms (crew + pax) | C | **R** | I | C | I | C | I | COO if over budget |
| Refunds / vouchers | I | **R** | I | I | I | C | I | CS supervisor |
| Baggage reunification | I | **R** | I | I | C | I | I | Station leadership |
| Vendor / airport / CBP / TSA notices | C | I | I | I | **R** | C | I | Comms lead |
| Rumor correction | C | C | I | I | **R** | I | I | Comms lead |
| Maintenance deadline / ferry | C | I | C | I | I | C | **R** | Maintenance control |
| Lightning/hail inspections | I | I | C | I | I | C | **R** | Maintenance control |
| Scores (priority, risk, compliance) | C | I | I | I | I | **R** | I | none (advisory) |
| Thursday first-wave plan | **R** | C | R | R | I | C | C | COO |

---

## 2. What each agent does (one line each)

| Agent | In one line | Main output |
|---|---|---|
| Orchestrator | Watches the picture, runs the cycle, negotiates, presents 2–3 options with expiry times | `OrchestratorBrief` |
| Customer Service | Gets every passenger group a plan and a room or seat, special-needs first; runs the Passenger Assistant | `PaxPlan` |
| Passenger Assistant (sub) | Talks with individual passengers: offers, refund rights, simple changes; hands complex cases to humans | Chat actions (T1) |
| Aircraft / Route | Decides which flights to protect, hold, cancel or swap so aircraft end up where tomorrow needs them | `AircraftPlan` |
| Scheduling | Keeps legal, rested people on every plan; tracks crew acknowledgment; ground and vendor staffing | `CrewPlan` / `StaffPlan` |
| Crew Legality (sub) | Explains the legality engine's results and the countdown per crew | Countdown list |
| Communications | One truth, many audiences: staff, vendors, airport, CBP/TSA; rumor control | `CommsPack` |
| Compliance / Safety | Runs the Scoring Engine: flight priority, flight risk, plan compliance; blocks illegal plans | `ComplianceReport` + `ScoreCard` |
| Maintenance | Keeps aircraft inside maintenance deadlines; inspections; ferries to hangar bases | `MxPlan` |

---

## 3. How the agents communicate

### 3.1 Pattern: hub-and-spoke + shared blackboard
- **Hub-and-spoke.** Specialists never call each other directly. Every request goes through the Orchestrator. That keeps one place that knows the dependencies, avoids loops, and makes the audit trail readable [research/02 §5, PagerDuty pattern].
- **Shared blackboard.** Every agent reads the same **versioned state store** (`state_version`). Agents never write to it directly. They write through tools, and the **Gate** creates the new version. A proposal built on an old `state_version` is rejected and recomputed ("rebase").
- **Event-driven with a heartbeat.** New events (forecast, GDP, GS, lightning, approvals) trigger a cycle. Without events, a heartbeat runs every 30 min in WATCH and every 15 min in GDP / GROUND STOP / CLOSURE RISK.

### 3.2 Message types (all JSON, all logged)

| Type | From → To | Key fields |
|---|---|---|
| `Event` | Event Monitor → Orchestrator | kind (forecast, gdp, ground_stop, lightning, airport_notice, approval), payload, source, observed_at |
| `Delegation` | Orchestrator → specialist | objective, facts, window, output_contract, deadline, max_tokens |
| `Proposal` | specialist → Orchestrator | shared contract: proposals[], utility{}, assumptions, data_conflicts, missing_inputs, confidence |
| `Critique` | Orchestrator → specialist | per-attribute feedback, e.g. `{"crew_legality_margin_h": "too low", "rooms_needed": "exceeds inventory"}`. This is a simplified MASDIMA negotiation [research/03 §2]. |
| `ComplianceReport` | Compliance → Orchestrator | score, status, blocking[], warnings, cause_codes, clocks |
| `Brief` | Orchestrator → COO dashboard | options with metrics and expiry, sitrep |
| `ApprovalRequest` | Gate → human | action_ids, approver_role, deadline, evidence links |
| `Decision` | human → Gate | approved / rejected, decided_by, reason_code, timestamp |
| `Notice` | Communications / CS → stakeholder | audience, channel, body, state_version |

**Common envelope:** `msg_id, type, from, to, phase, state_version, correlation_id, created_at, deadline, tier, payload`.

### 3.3 One decision cycle

```mermaid
sequenceDiagram
  autonumber
  participant EM as Event Monitor
  participant ST as State store
  participant OR as Orchestrator
  participant SP as Specialists (parallel)
  participant CP as Compliance + Scoring
  participant GT as Gate
  participant HU as Human approver
  participant CO as Communications

  EM->>ST: Event recorded, new state_version
  ST->>OR: wake up (event or heartbeat)
  OR->>SP: Delegations (only affected domains)
  SP-->>OR: Proposals (shared contract)
  OR->>CP: combined plan
  CP-->>OR: ComplianceReport + scores
  alt blocking violations
    OR->>SP: Critique per attribute (max 2 rounds)
    SP-->>OR: revised Proposals
  end
  OR->>HU: Brief with 2-3 options and expiry times
  HU->>GT: Decision (approve / reject + reason)
  GT->>ST: execute approved actions, new state_version, audit log
  ST->>CO: plan version changed
  CO->>HU: drafts for mass messages (T2)
  HU->>GT: approve send
```

### 3.4 Dependency order inside a cycle
1. **Maintenance** first. It publishes must-fly-by times, which constrain aircraft.
2. **Aircraft/Route**. It produces the flight and aircraft plan.
3. **Scheduling**. It puts legal crews on the aircraft plan and reports crew room needs.
4. **Customer Service**. It covers passengers on the flight plan and allocates rooms after crew.
5. **Compliance**. It scores the combined plan.
6. **Communications** runs after a human approves.

Steps 1–4 first run **in parallel for impact assessment** (what is at risk), and then **in order for planning**.

### 3.5 Resolving conflicts between agents

| Conflict | Rule |
|---|---|
| Aircraft wants to cancel a flight that CS wants to protect | Use the **Flight Protection Priority Score** and the lexicographic rule: safety > vulnerable passengers > tomorrow's first wave > passengers > cost |
| Crew rooms vs. passenger rooms | Crew first (no rested crew, no recovery), then UMs with escort, then passengers needing assistance, then controllable-cause passengers, then the rest |
| Maintenance deadline vs. protecting a flight | The maintenance deadline wins. The aircraft is swapped or the flight cancelled. |
| Two agents read different data | Data Steward conflict log. The precedence rule decides, and the conflict is shown to the human. |
| A specialist is uncertain (confidence < 0.6) or missing inputs | Escalate in the Brief. The Orchestrator does not guess. |

### 3.6 Humans in the loop

| Who | Role |
|---|---|
| COO / NOC duty director | Approves options, phase decisions, spend over the limit |
| Dispatcher + Captain | Release and diversions (T3, outside the system) |
| Crew scheduling | Crew moves |
| Maintenance control | Ferries, airworthiness |
| Comms lead | Mass messages |
| CS supervisor | Bulk rebooking, refunds |

Every human decision carries a reason code. The dashboard shows acceptance and override rates.

---

## 4. The score (team definition: a numeric score of priorities and risk)

The Compliance/Safety agent owns the **Scoring Engine**. It produces four scores, all 0–100, all computed in code with weights in `config/scoring.yaml`, and all explained on screen.

### 4.1 Flight Protection Priority Score (FPS): how important it is to operate this flight
It **replaces the P1–P4 labels**, which disagree between the class files (53 of 67 differ). Both labels are kept as reference, and a disagreement with the computed score is shown as an insight.

| Component | Weight | Measure |
|---|---|---|
| Passenger load | 15 | booked / seats |
| Vulnerable passengers | 20 | normalized (3×UM + wheelchair/medical + 0.5×international) |
| Connections | 15 | connecting / booked |
| Recovery difficulty | 20 | uncovered by later capacity / booked, plus destination recovery rating (Tight 1, Moderate 0.5, Good 0) |
| Aircraft network value | 15 | downstream legs that depend on this aircraft; next leg away from MCI; international |
| Tomorrow readiness | 15 | aircraft or crew needed at MCI for Thursday's first wave |

### 4.2 Flight Operational Risk Score (FRS): how likely this flight fails or causes harm
| Component | Weight | Measure |
|---|---|---|
| Crew legality risk | 30 | remaining duty vs. expected delay; HIGH/MEDIUM/LOW label |
| Maintenance | 25 | critical / inspection due / routine, and time to deadline |
| Storm exposure | 25 | departure inside the impact window; probability from the forecast/POE |
| Diversion and handling complexity | 10 | international (CBP), UM on board |
| Hotel exposure | 10 | rooms needed if cancelled vs. rooms available |

### 4.3 Decision quadrant (FPS × FRS)

| | Low risk (FRS < 50) | High risk (FRS ≥ 50) |
|---|---|---|
| **High priority (FPS ≥ 50)** | **Protect**: operate, give a GDP slot | **Mitigate**: swap crew or aircraft, hold, pre-position |
| **Low priority (FPS < 50)** | **Monitor** | **Consolidate / cancel first** (round trips) |

### 4.4 Plan Compliance & Safety Score (PCS): how clean a proposed plan is
- Starts at 100, minus weighted penalties for warnings.
- **Any blocking violation caps it at 49 and marks the plan BLOCKED.** Examples: crew FAIL, an aircraft past its maintenance deadline, a UM without custody, the tarmac limit.

### 4.5 Option Score (OS): how good a whole option is
- First apply the lexicographic gate (§3.5).
- Then a weighted utility the COO can change on screen: passengers affected, passenger delay minutes, stranded overnight, cancellations, cost, plan stability, first-wave readiness.

**The weights above are a starting point.** They will be calibrated in M9 against the simulation, and the dashboard always shows the formula. Plans are never ranked by an LLM's opinion.

---

## 5. What changes in the plan
- AGENT_SPECS gains the two sub-agents and the Scoring Engine. They will be implemented in M4 (scores and kernel) and M6 (agents).
- Every service and message type above becomes a module in M3–M7.
