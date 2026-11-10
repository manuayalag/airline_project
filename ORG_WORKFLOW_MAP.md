# STORMDESK: Organization and workflow map

*Generated from `stormdesk/stormdesk/workflow/catalog.py` by `python -m stormdesk.workflow.render`. Edit the catalog, not this file. Benchmark: [research/06](research/06_airline_irops_process_benchmark.md).*

**12 agents** (2 sub-agents, 3 proposed) · **56 tasks** (T0 19 · T1 8 · T2 23 · T3 6) · **5 escalation levels** · **28 human roles**.

## 0. The workflow: what happens every time something changes
Every event (forecast, FAA program, lightning, an airborne problem, a rumor) runs the same nine stages. The worked example is [CASE_RUN.md](CASE_RUN.md): the MCI storm solved step by step.

```mermaid
flowchart LR
  subgraph SRC["Sources"]
    W["Weather<br/>NWS, METAR/TAF, lightning"]
    F["FAA<br/>NAS Status, ATCSCC, EDCTs"]
    O["Southwest systems<br/>schedule, crew, MX, pax"]
    A["Airport and social<br/>notices, rumors"]
  end
  S1["1. Detect<br/>Event Monitor (code)"]
  S2["2. Classify<br/>Orchestrator"]
  S3["3. Assess<br/>Affected agents, in parallel"]
  S4["4. Plan<br/>Agents, in dependency order"]
  S5["5. Check<br/>Compliance & Safety, Legal, Finance"]
  S6["6. Decide<br/>Orchestrator → COO"]
  S7["7. Execute<br/>Approval Gate → Directors → Managers → employees"]
  S8["8. Communicate<br/>Communications"]
  S9["9. Monitor<br/>Compliance & Safety, Orchestrator"]
  W & F & O & A --> S1
  S1 --> S2 --> S3 --> S4 --> S5
  S5 -->|"BLOCKED: repair, max 2 rounds"| S4
  S5 -->|"clean plan"| S6
  S6 -->|"COO chooses"| S7 --> S8 --> S9
  S9 -->|"next event or heartbeat"| S1
  S6 -.->|"human-only calls"| H["Dispatcher + captain, mechanic,<br/>crew member, FAA"]
  classDef human fill:#FBEADA,stroke:#A9560C,color:#16212C
  classDef code fill:#E5E9F2,stroke:#3C4E74,color:#16212C
  classDef ai fill:#E1F0E8,stroke:#1D7650,color:#16212C
  class H human
  class S1 code
  class S2,S3,S4,S5,S6,S7,S8,S9 ai
```

| Stage | Owner | What happens | Catalog tasks | Done when |
|---|---|---|---|---|
| 1. Detect | Event Monitor (code) | Reads every source, timestamps the event and writes a new state version. | - | Event recorded with its source |
| 2. Classify | Orchestrator | Sets the escalation level, the cycle frequency and who joins the bridge. | OR-01 | Level confirmed |
| 3. Assess | Affected agents, in parallel | Each agent measures what is at risk in its department. | OR-02, MX-01, MX-02, CP-01, SC-01, CS-01, LG-01 | Impact known for aircraft, crews, passengers, supplies |
| 4. Plan | Agents, in dependency order | Maintenance, then aircraft, then crew, then passengers and supplies. | AR-01, AR-02, AR-03, SC-02, SC-04, CS-03, CS-04, LG-02 | Each agent has a proposal |
| 5. Check | Compliance & Safety, Legal, Finance | Score the combined plan, flag legal risk, cost it. A blocked plan goes back to the agents for repair, at most 2 rounds. | CP-02, LE-01, FI-01 | No blocking violation |
| 6. Decide | Orchestrator → COO | 2-3 options with cost, compliance and expiry time. Human-only calls go straight to their owners. | OR-03, OR-04, AR-06 | A named human chose, with a reason |
| 7. Execute | Approval Gate → Directors → Managers → employees | Only approved actions run; crews must acknowledge within 15 min. | SC-03, CS-03, AR-04 | Actions done and acknowledged |
| 8. Communicate | Communications | One message per audience from the approved plan version. | CO-01, CO-02, CO-03, CO-04 | Everyone told, inside the 30-minute rule |
| 9. Monitor | Compliance & Safety, Orchestrator | Watch the clocks and wait for the next event or heartbeat. | CP-04, OR-05 | Next event → back to stage 1 |

**Where events come from**

| Source | Detects | In the prototype |
|---|---|---|
| NWS alerts and forecasts | Severe-thunderstorm watches and warnings, forecast confidence | Live adapter ready (free); keynote forecasts replayed |
| Aviation weather (METAR, TAF, SIGMET) | Conditions and forecasts at MCI and diversion airports | Live adapter ready (free) |
| FAA NAS Status | Ground Delay Programs, ground stops, airport delays | Live adapter ready (free); keynote GDP and ground stop replayed |
| FAA ATCSCC advisories and CDM / EDCTs | Arrival rates, slot times, probability of extension | Synthetic (Southwest's CDM link is not available) |
| Airport lightning detection | Strikes within 3 and 5 miles; ramp all-clear | Synthetic |
| Flight tracking | Airborne flights such as A31: position, fuel, delay | Keynote; FlightAware adapter stub (paid, needs team approval) |
| Southwest operational systems | Schedule, aircraft, crew duty, maintenance, passengers, hotels | Class files + synthetic data in SQLite |
| Airport operations and social media | Airport notices; rumors such as 'the airport is closing' | Synthetic |

## 1. Southwest's organization (the customer)
Green boxes are the published executive team ([leadership page](https://investors.southwest.com/company-information/leadership-team)). Dashed boxes and dashed links are where the department most likely sits; Southwest does not publish this level.

```mermaid
flowchart TD
  CEO["CEO<br/>Bob Jordan"]
  COO["COO<br/>Andrew Watterson<br/>Accountable Executive, safety and security"]
  CFO["CFO<br/>Tom Doxey"]
  CCO["Chief Commercial Officer<br/>Justin Jones"]
  CCB["Chief Customer and Brand Officer<br/>Tony Roach"]
  CIO["CIO<br/>Lauren Woods"]
  CLO["Chief Legal Officer<br/>Jeff Novota"]
  CEO --> COO & CFO & CCO & CCB & CIO & CLO
  NOC["Network Operations Control<br/>dispatch, crew scheduling, MX control,<br/>meteorology, customer service desk"]
  FO["Flight Operations<br/>pilots, training, crew scheduling"]
  IF["Inflight<br/>flight attendants"]
  GO["Ground Operations<br/>ramp, bags, provisioning"]
  TO["Technical Operations<br/>mechanics, engineering"]
  SS["Safety and Security<br/>SMS, SeMS"]
  NP["Network Planning"]
  SC["Supply Chain Management<br/>purchasing, materials, fuel"]
  CSS["Customer Support and Services"]
  PPL["People"]
  COO --> NOC & FO & IF & GO & TO & SS
  COO -.-> NP
  CFO -.-> SC
  CCB -.-> CSS & PPL
  classDef verified fill:#E1F0E8,stroke:#1D7650,color:#16212C
  classDef inferred fill:#FFFFFF,stroke:#56626F,stroke-dasharray:4 3,color:#16212C
  class CEO,COO,CFO,CCO,CCB,CIO,CLO verified
  class NOC,FO,IF,GO,TO,SS,NP,SC,CSS,PPL inferred
```

## 2. STORMDESK on top of that organization
One Orchestrator beside the COO. One agent per department column (Operations has two). Dashed boxes are the proposed agents.

```mermaid
flowchart TD
  CEO["CEO<br/>informed only"]:::human
  COO["COO<br/>decides"]:::human
  EVP["EVP(s)"]:::human
  ORCH["Orchestrator<br/>the only hub, cannot approve"]:::ai
  CEO --> COO & EVP
  COO <-->|options / decision| ORCH
  COMMS["Communications<br/>across all departments"]:::ai
  ORCH --> COMMS
  subgraph Customer_Service["Customer Service"]
    customer_service["Customer Service"]:::ai
    passenger_assistant["Passenger Assistant<br/>sub-agent"]:::sub
    customer_service --> passenger_assistant
  end
  ORCH --> customer_service
  subgraph Maintenance["Maintenance"]
    maintenance["Maintenance"]:::ai
  end
  ORCH --> maintenance
  subgraph Finance["Finance"]
    finance["Finance"]:::new
  end
  ORCH --> finance
  subgraph Logistics["Logistics"]
    logistics["Logistics"]:::new
  end
  ORCH --> logistics
  subgraph Operations["Operations"]
    aircraft_route["Aircraft & Route Planning"]:::ai
    scheduling["Scheduling"]:::ai
    crew_legality["Crew Legality<br/>sub-agent"]:::sub
    scheduling --> crew_legality
  end
  ORCH --> aircraft_route
  ORCH --> scheduling
  subgraph Legal["Legal"]
    legal["Legal"]:::new
  end
  ORCH --> legal
  subgraph Safety_Security["Safety / Security"]
    compliance["Compliance & Safety"]:::ai
  end
  ORCH --> compliance
  classDef human fill:#FBEADA,stroke:#A9560C,color:#16212C
  classDef ai fill:#E1F0E8,stroke:#1D7650,stroke-width:2px,color:#16212C
  classDef sub fill:#FFFFFF,stroke:#1D7650,color:#16212C
  classDef new fill:#FFFFFF,stroke:#1D7650,stroke-width:2px,stroke-dasharray:5 4,color:#16212C
```

## 3. Escalation levels
Like Delta's four-level IROPS playbook, each level is decided in advance: what triggers it, how often the cycle runs and who joins the IROPS bridge (United and Southwest run this as one room; here it is the shared state).

```mermaid
flowchart LR
  watch["Level 0: Watch<br/>Day 2 06:00-11:00<br/>cycle every 30 min"]
  gdp["Level 1: Ground Delay Program<br/>Day 2 11:15<br/>cycle every 15 min"]
  ground_stop["Level 2: Ground Stop<br/>Day 2 12:20<br/>cycle every 15 min"]
  closure_risk["Level 3: Closure risk<br/>Day 2 afternoon<br/>cycle every 15 min"]
  recovery["Level 4: Recovery<br/>Day 2 night - Day 3 05:00<br/>cycle every 30 min"]
  watch -->|"FAA issues a GDP / EDCTs for MCI"| gdp
  gdp -->|"FAA ground stop at MCI; lightning stops the ramp"| ground_stop
  ground_stop -->|"Probability of extension high or a 12-36 h closure is possible"| closure_risk
  closure_risk -->|"Airport reopens; rebuild the network and Thursday's first wave"| recovery
```

| Level | Trigger | Cycle | On the bridge |
|---|---|---|---|
| 0 Watch | Severe-storm forecast for MCI within 12 h | 30 min | Director, Network Operations Control, Director, Maintenance Control |
| 1 Ground Delay Program | FAA issues a GDP / EDCTs for MCI | 15 min | Director, Network Operations Control, Director, Crew Scheduling, Director, Maintenance Control, Director, Customer Support, Southwest at MCI station leadership |
| 2 Ground Stop | FAA ground stop at MCI; lightning stops the ramp | 15 min | COO / Network Operations duty director, Director, Network Operations Control, Director, Crew Scheduling, Director, Maintenance Control, Director, Customer Support, Southwest at MCI station leadership, Communications lead |
| 3 Closure risk | Probability of extension high or a 12-36 h closure is possible | 15 min | COO / Network Operations duty director, EVP (department executives), Director, Network Operations Control, Director, Crew Scheduling, Director, Maintenance Control, Director, Customer Support, Southwest at MCI station leadership, Communications lead, CFO / Finance director, Director, Safety (SMS) |
| 4 Recovery | Airport reopens; rebuild the network and Thursday's first wave | 30 min | COO / Network Operations duty director, Director, Network Operations Control, Director, Crew Scheduling, Director, Maintenance Control, Director, Customer Support, Southwest at MCI station leadership, Communications lead |

## 4. One cycle at Level 2 (Ground Stop), from the FAA to the employee

```mermaid
sequenceDiagram
  autonumber
  participant FAA as FAA / weather
  participant EM as Event Monitor (code)
  participant OR as Orchestrator
  participant AG as Department agents
  participant CP as Compliance & Safety
  participant COO as COO
  participant DIR as Directors
  participant MGR as Managers
  participant EMP as Employees
  participant CO as Communications
  FAA->>EM: Ground stop MCI 12:20, lightning within 5 mi
  EM->>OR: Event, new state version (OR-01)
  OR->>AG: Delegate impact assessment (OR-02)
  Note over AG: Maintenance MX-02 → Aircraft AR-01/AR-03 → Crew SC-01/SC-02 → Customer CS-01/CS-04 → Finance FI-01
  AG-->>OR: Proposals
  OR->>CP: Combined plan
  CP-->>OR: Score 0-100, blocks (CP-02), clocks (CP-04)
  alt plan BLOCKED
    OR->>AG: Critique, fix and resubmit (max 2 rounds)
  end
  OR->>COO: 2-3 options with cost and expiry (OR-04)
  COO-->>OR: Choose option B, reason code
  OR->>DIR: Approval requests (AR-01 NOC, SC-02 crew, CS-05 hotels)
  DIR-->>MGR: Approved actions
  MGR->>EMP: Tasks: crew assignments with ack (SC-03), rebooking (CS-03), gates (AR-04)
  EMP-->>MGR: Acknowledged within 15 min
  OR->>CO: Plan version changed
  CO->>DIR: Drafts for staff, vendors, airport (CO-01, CO-02)
  DIR-->>CO: Comms lead approves (CO-03)
  CO->>EMP: One consistent message
```

## 5. Every task
Tier T0 runs automatically, T1 runs and expires on its own, T2 waits for the named approver, T3 has no tool at all.

### Orchestrator
One shared picture; delegates, merges proposals and ranks 2-3 options for the COO

| ID | Task | Trigger | Tool | Tier | Approver | Deadline | Output | Levels |
|---|---|---|---|---|---|---|---|---|
| OR-01 | Detect a phase change | New event or heartbeat | `state_get_events` | T0 | - | Within 1 min of the event | Phase + what changed | Watch, Ground Delay Program, Ground Stop, Closure risk, Recovery |
| OR-02 | Delegate impact assessment | Phase change or new event | `delegate` | T0 | - | Within 2 min | Delegations to affected agents | Watch, Ground Delay Program, Ground Stop, Closure risk, Recovery |
| OR-03 | Merge proposals into 2-3 options | All proposals and the compliance report in | `whatif_run` | T0 | - | Within 10 min of the event | Options with metrics and expiry times | Watch, Ground Delay Program, Ground Stop, Closure risk, Recovery |
| OR-04 | Ask the COO to choose an option | Options ready | `request_approval` | T2 | COO / Network Operations duty director | Before the earliest option expires | Decision with reason code | Ground Delay Program, Ground Stop, Closure risk, Recovery |
| OR-05 | Publish the sitrep | Every cycle | `brief_publish` | T1 | - | Every heartbeat | 5-line sitrep on the dashboard | Watch, Ground Delay Program, Ground Stop, Closure risk, Recovery |
| OR-06 | Recommend moving to the closure plan | POE high or COO asks | `request_approval` | T2 | COO / Network Operations duty director | Before crews and hotels run out | Closure plan approved or rejected | Ground Stop, Closure risk |
| OR-07 | Declare a ground stop or close the airport | - | none | T3 | FAA (ATC / Command Center) | - | Human only: FAA and airport, COO for Southwest | Ground Stop, Closure risk |
| OR-08 | Write the after-action report | Recovery complete | `brief_publish` | T1 | - | Day 3 | Report from the audit log | Recovery |

### Maintenance
Keeps aircraft airworthy and inside maintenance deadlines

| ID | Task | Trigger | Tool | Tier | Approver | Deadline | Output | Levels |
|---|---|---|---|---|---|---|---|---|
| MX-01 | Publish must-fly-by times | Storm forecast | `mx_deadlines` | T0 | - | Before the storm window opens | Deadline per aircraft | Watch, Ground Delay Program |
| MX-02 | Flag aircraft that would be grounded at MCI | Deadline inside the storm window | `mx_status` | T0 | - | Every cycle | AOG risk list | Watch, Ground Delay Program, Ground Stop, Closure risk, Recovery |
| MX-03 | Queue lightning or hail inspection | Strike or hail report | `mx_work_order_draft` | T1 | - | Before the aircraft's next departure | Draft work order | Ground Stop, Closure risk, Recovery |
| MX-04 | Request a ferry to a hangar base | Deadline at risk | `mx_ferry_request` | T2 | Director, Maintenance Control | Before the deadline minus ferry time | Ferry request | Watch, Ground Delay Program, Recovery |
| MX-05 | Sign off an aircraft as airworthy | - | none | T3 | Certified mechanic | - | Human only | Watch, Ground Delay Program, Ground Stop, Closure risk, Recovery |

### Aircraft & Route Planning
Which flights to protect, hold, consolidate or cancel; aircraft in place for tomorrow

| ID | Task | Trigger | Tool | Tier | Approver | Deadline | Output | Levels |
|---|---|---|---|---|---|---|---|---|
| AR-01 | Propose proactive cancellations and consolidations | Forecast or GDP rate cut | `solver_cancel_consolidate` | T2 | Director, Network Operations Control | Before crews and passengers report | Cancellation set, round trips first | Watch, Ground Delay Program, Ground Stop |
| AR-02 | Rank flights for GDP slot substitution | GDP issued | `solver_slot_substitution` | T2 | Director, Network Operations Control | Before the FAA substitution window | Slot ranking | Ground Delay Program |
| AR-03 | Propose holds, tail swaps and repositioning | Rotation break | `ac_submit_plan` | T2 | Director, Network Operations Control | Before the affected departure | Aircraft plan | Ground Delay Program, Ground Stop, Closure risk, Recovery |
| AR-04 | Recommend gate assignments | Gate conflict or ground stop | `ac_submit_plan` | T2 | Ramp supervisor | Before arrival | Gate plan | Ground Delay Program, Ground Stop, Closure risk, Recovery |
| AR-05 | Rank diversion airports for airborne flights | Inbound flight cannot land | `diversion_options` | T0 | - | Immediately | Ranked diversion list (advisory) | Ground Delay Program, Ground Stop |
| AR-06 | Release, dispatch or divert a flight | - | none | T3 | Dispatcher + captain | - | Human only | Watch, Ground Delay Program, Ground Stop, Closure risk, Recovery |
| AR-07 | Plan Thursday's first wave | Closure risk or recovery | `ac_submit_plan` | T2 | COO / Network Operations duty director | Aircraft at MCI by 05:00 | First-wave aircraft plan | Closure risk, Recovery |

### Crew Legality (sub-agent)
Explains each crew's legal duty countdown from the official calculator

| ID | Task | Trigger | Tool | Tier | Approver | Deadline | Output | Levels |
|---|---|---|---|---|---|---|---|---|
| SC-01 | Count down each crew's legal duty time | Every cycle | `crew_check_legality` | T0 | - | Every cycle | Countdown per crew | Watch, Ground Delay Program, Ground Stop, Closure risk, Recovery |

### Scheduling
A legal, rested workforce on every plan: crews, ground staff, vendor staff

| ID | Task | Trigger | Tool | Tier | Approver | Deadline | Output | Levels |
|---|---|---|---|---|---|---|---|---|
| SC-02 | Position reserve crews | Crew at risk of timing out | `crew_list_reserves` | T2 | Crew scheduling manager | 60 min before the timeout | Reserve plan | Ground Delay Program, Ground Stop, Closure risk, Recovery |
| SC-03 | Send a crew assignment and wait for acknowledgment | Approved crew move | `crew_send_assignment` | T2 | Crew scheduling manager | Acknowledged within 15 min | Assignment + ack status | Ground Delay Program, Ground Stop, Closure risk, Recovery |
| SC-04 | Report crew hotel needs | Crew will overnight at MCI | `crew_hotel_need` | T0 | - | Before passenger rooms are assigned | Crew room count | Ground Stop, Closure risk |
| SC-05 | Change ground or vendor staffing | Plan changes the station workload | `staff_change_request` | T2 | Southwest at MCI station leadership | Before the next shift | Staffing change | Ground Delay Program, Ground Stop, Closure risk, Recovery |
| SC-06 | Call fatigue and stop flying | - | none | T3 | The crew member | - | Human only | Watch, Ground Delay Program, Ground Stop, Closure risk, Recovery |

### Customer Service
A seat, hotel, transport or refund for every passenger, vulnerable first

| ID | Task | Trigger | Tool | Tier | Approver | Deadline | Output | Levels |
|---|---|---|---|---|---|---|---|---|
| CS-01 | List affected passengers by priority group | Flight changed | `pax_list_affected` | T0 | - | Within 10 min | Groups: minors, wheelchair, international, connecting, last flight | Ground Delay Program, Ground Stop, Closure risk, Recovery |
| CS-03 | Rebook a whole flight in bulk | Cancellation approved | `pax_bulk_rebook` | T2 | Customer service supervisor | Within 30 min of the cancellation | Rebooked groups | Ground Delay Program, Ground Stop, Closure risk, Recovery |
| CS-04 | Hold hotel rooms | Overnight risk | `hotel_hold` | T1 | - | Hold expires in 2 h | Room holds, crew first | Ground Stop, Closure risk |
| CS-05 | Confirm hotel spending over the limit | Holds exceed budget | `hotel_confirm` | T2 | COO / Network Operations duty director | Before the hold expires | Confirmed rooms | Ground Stop, Closure risk |
| CS-06 | Book ground transport | No seat available soon | `ground_transport_book` | T2 | Customer service supervisor | Before the last practical departure | Transport booking | Closure risk, Recovery |
| CS-07 | Issue refunds and vouchers | Refund due or requested | `pax_issue_refund` | T2 | Customer service supervisor | Refund within 7 business days | Refund issued | Ground Delay Program, Ground Stop, Closure risk, Recovery |
| CS-08 | Plan custody for unaccompanied minors | Minor on a disrupted flight | `um_custody_check` | T2 | Customer service supervisor | Before the flight is cancelled or diverted | Custody plan per minor | Ground Delay Program, Ground Stop, Closure risk, Recovery |
| CS-09 | Hand a case to a human agent | Complex, medical or upset passenger | `handoff_to_human` | T1 | - | Immediately | Case in the human queue | Ground Delay Program, Ground Stop, Closure risk, Recovery |

### Passenger Assistant (sub-agent)
Chats with passengers; reversible offers only; hands hard cases to people

| ID | Task | Trigger | Tool | Tier | Approver | Deadline | Output | Levels |
|---|---|---|---|---|---|---|---|---|
| CS-02 | Offer rebooking to a passenger | Passenger affected | `pax_offer_rebooking` | T1 | - | Passenger accepts or declines | Offer; the passenger decides | Ground Delay Program, Ground Stop, Closure risk, Recovery |

### Compliance & Safety
Scores every plan 0-100 against the rules; can block, never approve

| ID | Task | Trigger | Tool | Tier | Approver | Deadline | Output | Levels |
|---|---|---|---|---|---|---|---|---|
| CP-01 | Score every flight (priority, risk, quadrant) | Every cycle | `rules_evaluate` | T0 | - | Every cycle | FPS, FRS and quadrant per flight | Watch, Ground Delay Program, Ground Stop, Closure risk, Recovery |
| CP-02 | Score and block plans | Combined plan ready | `rules_evaluate` | T0 | - | Before the COO sees the plan | PCS 0-100; BLOCKED if any rule fails | Watch, Ground Delay Program, Ground Stop, Closure risk, Recovery |
| CP-03 | Classify each delay's cause | Flight delayed or cancelled | `cause_classify` | T0 | - | Before passenger messages go out | Controllable or weather, with evidence | Ground Delay Program, Ground Stop, Closure risk, Recovery |
| CP-04 | Watch the clocks | Every cycle | `clocks_status` | T0 | - | Continuous | Alerts: tarmac 2 h / 3 h, 30-min notice, crew timeout, maintenance deadline | Watch, Ground Delay Program, Ground Stop, Closure risk, Recovery |
| CP-05 | Change a rule or a score weight | - | none | T3 | Director, Safety (SMS) | - | Human only | Watch, Ground Delay Program, Ground Stop, Closure risk, Recovery |

### Communications
One truth for employees, vendors, airport management, CBP and TSA

| ID | Task | Trigger | Tool | Tier | Approver | Deadline | Output | Levels |
|---|---|---|---|---|---|---|---|---|
| CO-01 | Draft messages per audience | Plan version approved | `comms_draft` | T1 | - | Within 10 min of the decision | Drafts for staff, vendors, airport, CBP, TSA | Watch, Ground Delay Program, Ground Stop, Closure risk, Recovery |
| CO-02 | Check every message against the current plan | Drafts ready | `comms_check_consistency` | T0 | - | Before sending | Consistency report | Watch, Ground Delay Program, Ground Stop, Closure risk, Recovery |
| CO-03 | Send mass messages | Drafts consistent | `comms_send` | T2 | Communications lead | Passengers told within 30 min (14 CFR 259.8) | Messages sent | Watch, Ground Delay Program, Ground Stop, Closure risk, Recovery |
| CO-04 | Correct a rumor | Conflicting information spotted | `comms_rumor_check` | T2 | Communications lead | Within 15 min | Correction sent | Ground Delay Program, Ground Stop, Closure risk, Recovery |
| CO-05 | Speak to the media or the public | - | none | T3 | Southwest corporate communications | - | Human only | Watch, Ground Delay Program, Ground Stop, Closure risk, Recovery |

### Finance (proposed)
Puts the cost of each option in front of the COO; flags spending over the limit

| ID | Task | Trigger | Tool | Tier | Approver | Deadline | Output | Levels |
|---|---|---|---|---|---|---|---|---|
| FI-01 | Cost each option | Options being built | `cost_estimate` | T0 | - | Before options go to the COO | Cost per option: block minutes, hotels, meals, refunds | Ground Delay Program, Ground Stop, Closure risk, Recovery |
| FI-02 | Flag spending over the limit | Option or holds exceed the limit | `cost_limit_check` | T0 | - | Immediately | Alert + approval request for the finance director | Ground Stop, Closure risk |
| FI-03 | Approve spending over the limit | Alert from FI-02 | `request_approval` | T2 | CFO / Finance director | Before the hold expires | Spending approved or rejected | Ground Stop, Closure risk |
| FI-04 | Keep the event cost ledger | Every approved action | `cost_ledger_update` | T1 | - | Every cycle | Running cost of the event | Ground Delay Program, Ground Stop, Closure risk, Recovery |

### Logistics (proposed)
Fuel, parts, catering and ground supplies where and when they are needed

| ID | Task | Trigger | Tool | Tier | Approver | Deadline | Output | Levels |
|---|---|---|---|---|---|---|---|---|
| LG-01 | Check fuel supply at MCI and diversion airports | Storm forecast or diversion risk | `fuel_supply_status` | T0 | - | Before the storm window | Fuel availability | Watch, Ground Delay Program |
| LG-02 | Change catering and provisioning schedules | Flights cancelled or retimed | `vendor_schedule_change` | T2 | Materials, fuel and provisioning managers | Before the next vendor cutoff | Vendor change request | Ground Delay Program, Ground Stop, Closure risk, Recovery |
| LG-03 | Source and move parts for maintenance | Maintenance needs a part | `parts_transfer_request` | T2 | Director, Supply Chain | Before the aircraft's deadline | Part shipment | Watch, Ground Stop, Recovery |
| LG-04 | Supply stranded people at the airport | Overnight with passengers in the terminal | `terminal_supply_request` | T2 | Southwest at MCI station leadership | Before midnight | Cots, water, food orders | Closure risk |

### Legal (proposed)
Flags legal risk in gray areas; never lifts a compliance block

| ID | Task | Trigger | Tool | Tier | Approver | Deadline | Output | Levels |
|---|---|---|---|---|---|---|---|---|
| LE-01 | Flag legal risk in a plan | Plan touches refunds, minors, international or labor rules | `legal_risk_scan` | T0 | - | Before the COO sees the plan | Risk notes (cannot lift a block) | Ground Delay Program, Ground Stop, Closure risk, Recovery |
| LE-02 | Review a gray-area case | Flagged case | `request_approval` | T2 | Counsel on duty | Within 30 min | Counsel decision | Ground Delay Program, Ground Stop, Closure risk, Recovery |
| LE-03 | Check labor-contract rules on crew and staff moves | Crew or staff change proposed | `labor_rule_check` | T0 | - | Before the move is approved | Contract issues found | Ground Delay Program, Ground Stop, Closure risk, Recovery |

## 6. Approval matrix: what lands on each person

| Approver | Level | Department | T2 approves | T3 human only |
|---|---|---|---|---|
| COO / Network Operations duty director | Executive | Executive | OR-04 Ask the COO to choose an option, OR-06 Recommend moving to the closure plan, AR-07 Plan Thursday's first wave, CS-05 Confirm hotel spending over the limit | - |
| FAA (ATC / Command Center) | External | External | - | OR-07 Declare a ground stop or close the airport |
| Director, Maintenance Control | Director | Maintenance | MX-04 Request a ferry to a hangar base | - |
| Certified mechanic | Employee | Maintenance | - | MX-05 Sign off an aircraft as airworthy |
| Director, Network Operations Control | Director | Operations | AR-01 Propose proactive cancellations and consolidations, AR-02 Rank flights for GDP slot substitution, AR-03 Propose holds, tail swaps and repositioning | - |
| Ramp supervisor | Manager | Operations | AR-04 Recommend gate assignments | - |
| Dispatcher + captain | Employee | Operations | - | AR-06 Release, dispatch or divert a flight |
| Crew scheduling manager | Manager | Operations | SC-02 Position reserve crews, SC-03 Send a crew assignment and wait for acknowledgment | - |
| Southwest at MCI station leadership | Manager | Operations | SC-05 Change ground or vendor staffing, LG-04 Supply stranded people at the airport | - |
| The crew member | Employee | Operations | - | SC-06 Call fatigue and stop flying |
| Customer service supervisor | Manager | Customer Service | CS-03 Rebook a whole flight in bulk, CS-06 Book ground transport, CS-07 Issue refunds and vouchers, CS-08 Plan custody for unaccompanied minors | - |
| Director, Safety (SMS) | Director | Safety / Security | - | CP-05 Change a rule or a score weight |
| Communications lead | Director | All | CO-03 Send mass messages, CO-04 Correct a rumor | - |
| Southwest corporate communications | Director | All | - | CO-05 Speak to the media or the public |
| CFO / Finance director | Director | Finance | FI-03 Approve spending over the limit | - |
| Materials, fuel and provisioning managers | Manager | Logistics | LG-02 Change catering and provisioning schedules | - |
| Director, Supply Chain | Director | Logistics | LG-03 Source and move parts for maintenance | - |
| Counsel on duty | Manager | Legal | LE-02 Review a gray-area case | - |

## 7. Agent activity by level

| Agent | Watch | Ground Delay Program | Ground Stop | Closure risk | Recovery |
|---|---|---|---|---|---|
| Orchestrator | 4 | 5 | 7 | 7 | 6 |
| Customer Service | 0 | 5 | 7 | 8 | 6 |
| Passenger Assistant | 0 | 1 | 1 | 1 | 1 |
| Maintenance | 4 | 4 | 3 | 3 | 4 |
| Finance | 0 | 2 | 4 | 4 | 2 |
| Logistics | 2 | 2 | 2 | 2 | 2 |
| Aircraft & Route Planning | 2 | 6 | 5 | 4 | 4 |
| Scheduling | 1 | 4 | 5 | 5 | 4 |
| Crew Legality | 1 | 1 | 1 | 1 | 1 |
| Legal | 0 | 3 | 3 | 3 | 3 |
| Compliance & Safety | 4 | 5 | 5 | 5 | 5 |
| Communications | 4 | 5 | 5 | 5 | 5 |

Numbers are how many of the agent's tasks can run at that level.
