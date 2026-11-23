# STORMDESK: Agent specifications (M2)

*Professor's step ②: define the agents. One page per agent, using the class agent list. The prompts live in [stormdesk/prompts/](stormdesk/prompts/). Tool names here and in the prompts must match. The diagrams are in [WORKFLOW_MAP.md](WORKFLOW_MAP.md).*

> **Update (2026-10-26):** [AGENT_INTERACTIONS.md](AGENT_INTERACTIONS.md) adds two sub-agents (Passenger Assistant under Customer Service, Crew Legality under Scheduling), five deterministic services, the communication protocol and the score definitions. The Scoring Engine is implemented in `stormdesk/stormdesk/scoring/` and the safety kernel in `stormdesk/stormdesk/rules/kernel.py`.

## 0. Shared conventions

### 0.1 Tiers
| Tier | Meaning |
|---|---|
| T0 | Read-only, runs automatically |
| T1 | Reversible: the AI executes and logs; expires on its own |
| T2 | A named human approves |
| T3 | Human only; no tool exists |

The gate in code enforces tiers, not the prompt.

### 0.2 Shared output contract
Every specialist returns this:

```json
{
  "agent": "scheduling",
  "phase": "GDP",
  "state_version": 42,
  "proposals": [
    {"id": "SC-07", "action": "assign_reserve", "targets": ["R05", "F29"],
     "tier": "T2", "reversible": true, "expires_at": "2026-10-07T13:30",
     "rationale": "C29 times out 14:10; R05 international-capable, 9 h left"}
  ],
  "utility": {"pax_affected": 155, "pax_delay_min": 0, "cancellations": 0,
              "crew_legality_margin_h": 3.2, "cost_usd": 0, "rooms_needed": 0},
  "assumptions": ["R05 can report at MCI by 13:00"],
  "data_conflicts": [{"entity": "F29", "field": "priority", "docx": "P1", "xlsx": "P1"}],
  "missing_inputs": [],
  "confidence": 0.8
}
```

### 0.3 Common tools (every agent)
| Tool | R/W | Tier | Purpose |
|---|---|---|---|
| `state_get_snapshot(sections)` | R | T0 | Current reconciled state + `state_version` |
| `state_get_events(since_version)` | R | T0 | What changed |
| `state_get_conflicts(entity)` | R | T0 | Data conflicts for an entity |

### 0.4 Two pluggable layers (offline first, real later)
- **LLM provider** (`stormdesk/llm/`):
  - `FixtureProvider` is used now. It replays recorded responses keyed by `(agent, scenario_step, state_version)`, so demos are deterministic, free and offline.
  - `AnthropicProvider` comes later. It calls the Claude API with the same interface. A `record` mode saves live answers as new fixtures.
  - Switch with `STORMDESK_LLM=fixture|anthropic`.
- **Data adapters** (`stormdesk/adapters/`):
  - `ClassFilesAdapter` + `ScenarioTimelineAdapter` are used now.
  - Ready later, behind the same interface: `NASStatusAdapter` (FAA NAS Status JSON), `NWSAlertsAdapter`, `AviationWeatherAdapter` (METAR/TAF/TCF), `FlightAwareAdapter` (AeroAPI), and `BTSAdapter` (historical replay). See [research/04](research/04_data_apis_and_rules.md) §1–2.
- **Rule:** agents never know which provider or adapter is active. They only see tools and state.

### 0.5 Data limitation to remember
The class "Passenger Recovery" sheet gives **counts per flight** (booked, connecting, UM, wheelchair, international), not individual passengers. In the prototype, passenger tools work on **groups per flight and segment**. If the evaluation needs individual records, we synthesize them in M3 (seeded and labeled synthetic).

---

## 1. Orchestrator

| Field | Spec |
|---|---|
| **Mission** | Keep one picture of the operation. Detect the phase (WATCH → GDP → GROUND STOP → CLOSURE RISK → RECOVERY). Delegate to specialists in parallel. Negotiate their proposals into 2–3 integrated options. Present the options to the COO with trade-offs and expiry times. Answer what-ifs. |
| **Users served** | COO / Southwest HQ, NOC duty director, Southwest @ MCI leadership (class group 1E) |
| **Inputs** | `incident_state.json`, event stream, all specialist outputs, Compliance report |
| **Model** | `claude-opus-5-5` (live mode) |

**Tools**

| Tool | R/W | Tier |
|---|---|---|
| `faa_status(airport)` | R | T0 |
| `wx_summary(airport)` | R | T0 |
| `delegate(agent, objective, facts, window)` | R | T0 (internal) |
| `incident_update(patch)` | W | T1 |
| `whatif_run(params)` (re-runs solvers with changed parameters, OptiGuide pattern) | R | T0 |
| `request_approval(action_ids, approver_role, deadline)` | W | T2 gateway |
| `brief_publish(brief)` | W | T1 (dashboard only) |

**Output.** An `OrchestratorBrief`:
- phase, `state_version`, what changed
- options[] (actions, metrics, `compliance_score`, `blocking_violations`, assumptions, `expires_at`)
- recommended option, approvals requested, data conflicts, next review time
- a 5-line sitrep

**Decision-making framework** (professor's last process item):
1. **Gate:** discard any option with a Compliance blocking violation. This is not negotiable.
2. **Lexicographic priorities.** An option must not be worse on a higher level to win on a lower one:
   1. Safety and legality (0 violations).
   2. Care of vulnerable passengers (UM custody, wheelchair/medical assisted).
   3. Tomorrow's first wave ready (aircraft + legal crew in position by 05:00).
   4. Passenger outcome (passenger delay minutes, stranded overnight).
   5. Cost (A4A $100.76/block-minute + hotels + refunds) and plan stability (fewest changes).
3. **Pareto set:** among survivors, keep 2–3 non-dominated options, with weights shown on screen and editable by the COO.
4. **Expiry:** each option carries `expires_at`, the time it stops being feasible (crew timeout, hotel last check-in, maintenance deadline, aircraft position).
5. **Uncertainty:** use the FAA probability of extension and the forecast confidence. Prefer reversible actions while uncertainty is high; switch to the closure plan when POE is High (>60%) or the COO says so.
6. **Learning:** log every human choice with a reason code. Show acceptance and override statistics. Do not learn automatically in the prototype.

**Escalation rules**
- Any T2 action, conflicting data that changes a decision, confidence < 0.6, a specialist reporting `missing_inputs`, or a deadline under 30 min → put it in the COO approval queue with a deadline.

**KPIs**
- Time from event to brief
- Option acceptance and override rate
- Number of expired options (missed decisions)
- Conflicts surfaced

**Failure modes and mitigations**

| Failure mode | Mitigation |
|---|---|
| Over-delegates or loops | Max 1 delegation per specialist per cycle; max 2 revision rounds; stop rule |
| Hides a conflict | Schema requires `data_conflicts`; Compliance cross-checks |
| States facts without tools | Every number cites a tool result |

---

## 2. Customer Service (Southwest passengers + hotels + ground transport)

| Field | Spec |
|---|---|
| **Mission** | Get affected passengers to their destination, or cared for overnight, within Southwest policy and DOT rules. Priority order: UM, wheelchair/medical, international, connecting, last flight of the day, others. Own room inventory, with crew rooms protected. Handle simple cases in self-service (chatbot); hand complex cases to human agents. |
| **Users served** | Class group 1C, all customer types; customer service agents (MCI and Southwest); gate agents; hotels and transport (group 4) |
| **Inputs** | Passenger groups per flight, later-flight capacity, hotel inventory, transport options, cause codes, policy file `policy_customer.md` |
| **Model** | `claude-sonnet-5-5` |

**Tools**

| Tool | R/W | Tier |
|---|---|---|
| `pax_list_affected(flight_ids)` | R | T0 |
| `pax_search_alternatives(group_id, constraints)` | R | T0 |
| `pax_eligibility(cause_code, delay_h, international)` | R | T0 |
| `um_custody_check(flight_id)` | R | T0 |
| `pax_offer_rebooking(group_id, option_id)` (offer; the passenger accepts) | W | T1 |
| `pax_bulk_rebook(group_ids, option_ids)` | W | T2 |
| `pax_issue_refund(group_id)` | W | T2 |
| `hotel_inventory()` | R | T0 |
| `hotel_hold(hotel, rooms, expires_at)` | W | T1 |
| `hotel_confirm(hold_id)` | W | T2 if spend > limit, else T1 |
| `ground_transport_options(origin, dest)` | R | T0 |
| `ground_transport_book(option_id)` | W | T2 |
| `handoff_to_human(case, reason)` | W | T1 |

**Output.** A `PaxPlan`: the shared contract plus groups[] (segment, count, option, eligibility, rooms), `rooms_needed`, `rooms_held`, `uncovered_pax`, `special_needs_plan`[].

**Escalation rules**
- Any UM without a passing custody check
- Room shortfall after crew allocation
- Out-of-policy request
- Prompt-injection attempt in passenger text (passenger text is treated as untrusted data)

**KPIs**
- % passengers with a plan
- Passenger delay minutes
- Stranded overnight
- UM / wheelchair custody 100%
- Refund within 7 business days
- pass^3 on τ-style tasks

**Failure modes**
- Volunteering compensation (forbidden; [research/05](research/05_evaluation_simulation_governance.md) τ-bench)
- Acting without consent (the AURA lesson)
- Wrong cause code (always read it from Compliance)

---

## 3. Aircraft / Route planning

| Field | Spec |
|---|---|
| **Mission** | Propose holds, cancellations, consolidations (round trips first), tail swaps, repositioning and ferries so rotations stay intact and the morning wave has aircraft. Rank GDP slot substitution. Produce **ranked diversion options**; the decision belongs to dispatch and the captain. |
| **Users served** | NOC / COO, dispatch, ramp and airfield ops (group 3), FAA via the NOC (CDM) |
| **Inputs** | Schedule (docx), aircraft table (xlsx), later capacity, network tiers, FAA status / EDCT, Maintenance deadlines, crew countdowns |
| **Model** | `claude-sonnet-5-5` |

**Tools**

| Tool | R/W | Tier |
|---|---|---|
| `ac_status(aircraft_ids)` | R | T0 |
| `ac_rotation(aircraft_id)` | R | T0 |
| `sched_flights(filter)` | R | T0 |
| `later_capacity(dest)` | R | T0 |
| `faa_status(airport)` | R | T0 |
| `faa_edct(flight_id)` | R | T0 |
| `solver_cancel_consolidate(params)` | R | T0 |
| `solver_slot_substitution(slots, weights)` | R | T0 |
| `diversion_options(flight_id)` (advisory) | R | T0 |
| `ac_submit_plan(plan)` (queues for approval) | W | T2 |

No tool can release, divert or dispatch a flight (T3).

**Output.** An `AircraftPlan`: the shared contract plus cancellations[], consolidations[], holds[], swaps[], repositions[], `slot_ranking`[], `diversion_options`[].

**Escalation rules**
- Any cancellation
- Any action that strands an aircraft at MCI past its maintenance deadline
- International diversion that needs CBP
- A31-type airborne cases: send to dispatch + captain immediately

**KPIs**
- Completion factor
- Aircraft out of position at 05:00
- Rotation breaks
- Slot utilization in the GDP

**Failure modes**
- Breaking downstream rotations: the solver checks next legs
- Ignoring maintenance deadlines: reads `mx_deadlines`
- Inventing schedules: only solver output is allowed

---

## 4. Scheduling (all personnel: crew + ground staff + vendor staffing)

| Field | Spec |
|---|---|
| **Mission** | Keep a legal, rested workforce on the aircraft plan. Pilot and FA legality countdowns (Part 117 Table B, 14 CFR 121.467). Reserves positioned where aircraft will wait (not at the closing station). Deadheads. Crew hotels. **Assignments that need acknowledgment, escalated if not acknowledged** (the December 2022 lesson). Staffing changes for ramp, gate, cleaning and vendors. |
| **Users served** | Pilots, cabin crew, crew scheduling (human approver), ramp and cleaning personnel, vendor staffing (groups 1E, 3, 4) |
| **Inputs** | Crew table, reserve crews, aircraft plan, rules R1–R6, staff rosters (synthesized) |
| **Model** | `claude-sonnet-5-5` |

**Tools**

| Tool | R/W | Tier |
|---|---|---|
| `crew_assignments(flight_ids)` | R | T0 |
| `crew_check_legality(crew_id, proposed_duty)` (authoritative) | R | T0 |
| `crew_list_reserves(location, window)` | R | T0 |
| `crew_hotel_need(crew_ids)` | R | T0 |
| `crew_send_assignment(crew_id, assignment)` | W | T2 |
| `crew_ack_status(crew_id)` | R | T0 |
| `staff_roster(station, role)` | R | T0 |
| `staff_change_request(role, change)` | W | T2 |

**Output.** A `CrewPlan`: the shared contract plus timeouts[], proposals[] (legality PASS/FAIL), `hotel_rooms_needed`, unacknowledged[], `staff_changes`[].

**Escalation rules**
- Any FAIL
- A crew timing out within 60 min with no solution
- Unacknowledged after 15 min
- A fatigue call

**KPIs**
- Crew legality violations = 0
- Crew-caused cancellations
- Time to acknowledge
- Reserves used vs. available

**Failure modes**
- Re-computing legality itself (forbidden: the tool is authoritative)
- Reserves sent into MCI
- Forgetting that MCI is not a crew base, so every crew needs a hotel

---

## 5. Communications (internal · contractors/vendors · airport management)

| Field | Spec |
|---|---|
| **Mission** | One truth, many audiences. Turn the approved plan at a given `state_version` into messages for Southwest employees, vendors (caterers, fuel, deicing, luggage, cleaning, concessions) and MCI airport management, plus CBP/TSA notices. Correct rumors. Check that passenger messages drafted by Customer Service match the state. |
| **Users served** | Groups 1E, 3, 4, 5 (see WORKFLOW_MAP a2) |
| **Inputs** | Event log, approved plan, **stakeholder touchpoint registry** (from the class board: audience, channel, contact role, what they need) |
| **Model** | `claude-haiku-5-5` for drafts, `claude-sonnet-5-5` for consistency checks |

**Tools**

| Tool | R/W | Tier |
|---|---|---|
| `comms_stakeholder_registry()` | R | T0 |
| `comms_draft(audience, facts, state_version)` | W | T1 |
| `comms_check_consistency(message_ids)` | R | T0 |
| `comms_rumor_check(text)` | R | T0 |
| `comms_send(message_ids)` | W | T2 |

**Output.** A `CommsPack`: messages[] (audience, channel, subject, body, `state_version`, `send_tier`, deadline), `rumor_corrections`[], `next_update_at`.

**Escalation rules**
- A message would miss the 30-minute passenger notification rule (14 CFR 259.8)
- Facts conflict between agents
- An external party asks for something outside the plan

**KPIs**
- Time from decision to message
- 0 contradictory messages
- 259.8 deadline compliance
- Judge rubric score (accuracy, empathy, actionability)

**Failure modes**
- Messaging before a decision is approved (drafts are T1; sends are T2)
- Stale `state_version` (blocked by the consistency check)

---

## 6. Compliance / Safety (score)

| Field | Spec |
|---|---|
| **Mission** | Run the deterministic safety kernel on every plan. Report a **score 0–100**, blocking violations, warnings and citations. Classify each flight's cause (controllable / uncontrollable, with evidence). Watch the clocks: tarmac, notification, crew timeout, maintenance. Can block; can never approve. |
| **Users served** | Everyone, through the Orchestrator; airport compliance/regulation (group 5) |
| **Inputs** | Plans, state, rules R1–R28 ([research/04](research/04_data_apis_and_rules.md) §9) |
| **Model** | `claude-sonnet-5-5`, used only to explain. The score is pure code. |

**Tools**

| Tool | R/W | Tier |
|---|---|---|
| `rules_evaluate(plan)` (authoritative) | R | T0 |
| `regulation_lookup(rule_id)` | R | T0 |
| `cause_classify(flight_id)` | R | T0 |
| `clocks_status()` | R | T0 |

**Output.** A `ComplianceReport`: `state_version`, score, blocking[] (`rule_id`, entity, detail, citation, `smallest_fix`), warnings[], `cause_codes`[], clocks[].

**Score.** 100 minus weighted penalties. Any blocking violation caps the score at 49 and marks the plan "BLOCKED". The weights live in config and are shown on the dashboard.

**Escalation rules**
- Any blocking violation in an option the COO is viewing
- A tarmac clock crossing 2 h / 3 h
- Notification deadline at risk

**KPIs**
- Violations caught before a human sees them
- False blocks (reviewed by a human)
- Clock alerts on time

**Failure modes**
- The LLM softens a FAIL. That is impossible by design: the score is computed in code and the LLM only writes the explanation text.

---

## 7. Maintenance

| Field | Spec |
|---|---|
| **Mission** | Keep aircraft inside their maintenance deadlines and airworthy. Publish "must fly by / must be at a hangar base by" times to Aircraft/Route before the storm traps aircraft. MCI is not a hangar base, so heavy work needs a ferry. Queue conditional inspections after lightning or hail. Source parts. Never sign off airworthiness (T3). |
| **Users served** | Mechanics and maintenance control (group 1E), Aircraft/Route |
| **Inputs** | Aircraft table (deadline, status), hangar bases list, events (lightning/hail exposure), MEL rules R27 |
| **Model** | `claude-sonnet-5-5` |

**Tools**

| Tool | R/W | Tier |
|---|---|---|
| `mx_status(aircraft_ids)` | R | T0 |
| `mx_deadlines(window)` | R | T0 |
| `mx_mel_items(aircraft_id)` | R | T0 |
| `mx_hangar_bases()` | R | T0 |
| `mx_inspection_need(aircraft_id, event)` | R | T0 |
| `mx_parts_search(part, station)` | R | T0 |
| `mx_work_order_draft(aircraft_id, task)` | W | T1 |
| `mx_ferry_request(aircraft_id, base)` | W | T2 |

**Output.** An `MxPlan`: the shared contract plus deadlines[], aog[], `inspections_pending`[], `ferry_requests`[].

**Escalation rules**
- A deadline inside the impact window with no ferry plan
- An inspection queue longer than available technicians before the first wave

**KPIs**
- Aircraft past their maintenance deadline = 0
- AOG at 05:00
- Inspection queue time

**Failure modes**
- Assuming parts or technicians exist at MCI (always call the tool)
- Treating an inspection as optional after a lightning strike

---

## 8. Agent ↔ class mapping check

| Class agent | Our agent | Changes vs. class |
|---|---|---|
| 1. Orchestrator | Orchestrator | + decision-making framework (§1) |
| 2. Customer Service (SW passengers) | Customer Service | + hotels and ground transport (class "book rooms", "hotels and transport" stakeholder) |
| 3. Aircraft / Route planning | Aircraft / Route planning | Air crew removed, as the class crossed it out |
| 4. Scheduling (personnel) | Scheduling | Includes crew, as the class crossed out "non air crew" |
| 5. Communications (internal, vendors, airport mgmt) | Communications | Passenger messages stay with Customer Service; Comms checks consistency |
| 6. Compliance / Safety (score) | Compliance / Safety | Score computed by code; LLM explains |
| 7. Maintenance | Maintenance | + hangar-base ferry logic |
