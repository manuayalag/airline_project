# STORMDESK: Workflow and system map (M1)

*Professor's step ①: workflow mapping. Built from the class board ([Class_Workshop_Notes.md](Class_Workshop_Notes.md)), the keynote timeline, and [AGENTIC_SYSTEM_PLAN.md](AGENTIC_SYSTEM_PLAN.md). The diagrams are Mermaid; they render on GitHub, in VS Code (Markdown Preview Mermaid) and in Obsidian.*

The map has three views:
- **(a) Information flow:** who sends what to whom, through which touchpoint.
- **(b) Phase sequences:** what happens at each moment of the keynote timeline.
- **(c) Decision rights:** the class's green and orange stickies mapped to tiers T0–T3.

---

## (a) Information flow

### a1. The system core: humans, agents, data

```mermaid
flowchart LR
  subgraph FEEDS["Signals (scenario script now, live feeds later)"]
    WX["Weather: forecast, cells, lightning"]
    FAA["FAA / ATC: GDP, EDCT, Ground Stop, POE"]
    APT["Airport ops notices: ramp closure, gates"]
  end
  subgraph DATA["Data layer"]
    FILES["Class files: schedule, aircraft, crew, pax, reserves, hotels, transport, tiers"]
    REC["Reconciliation + conflict log"]
    STATE[("Versioned state store")]
  end
  subgraph AGENTS["STORMDESK agents"]
    ORC{{"Orchestrator"}}
    AR["Aircraft / Route planning"]
    SC["Scheduling: crew + staff"]
    CS["Customer Service: pax + hotels + transport"]
    MX["Maintenance"]
    CO["Communications"]
    CP["Compliance / Safety: score"]
  end
  subgraph KERNEL["Deterministic layer"]
    RULES["Safety kernel: rules R1-R28"]
    SOLV["Heuristics / solvers"]
    GATE["Gate: tiers + approvals + audit log"]
  end
  subgraph HUMANS["Humans who decide"]
    COO["COO / NOC duty director"]
    DISP["Dispatcher + Captain"]
    CREWSCH["Crew scheduling"]
    MXC["Maintenance control"]
  end

  WX --> STATE
  FAA --> STATE
  APT --> STATE
  FILES --> REC --> STATE
  STATE --> ORC
  ORC <--> AR
  ORC <--> SC
  ORC <--> CS
  ORC <--> MX
  ORC <--> CO
  ORC <--> CP
  AR --> SOLV
  CS --> SOLV
  SC --> RULES
  CP --> RULES
  MX --> RULES
  ORC -- "options + sitrep" --> COO
  COO -- "approve / reject (T2)" --> GATE
  CREWSCH -- "approve crew moves" --> GATE
  MXC -- "approve ferry / airworthiness" --> GATE
  AR -. "diversion options only" .-> DISP
  GATE -- "execute approved actions" --> STATE
```

### a2. Agents to stakeholders: who each agent serves and through which touchpoint

The touchpoints come from the class board's "How to communicate" row. The numbers are the class stakeholder groups: 1E = Southwest employees, 1C = Southwest customers, 3 = Operations control / airfield, 4 = Airport services, 5 = Compliance / regulation and contracted ops.

```mermaid
flowchart LR
  ORC{{"Orchestrator"}}
  CS["Customer Service"]
  CO["Communications"]
  SC["Scheduling"]
  AR["Aircraft / Route"]
  MX["Maintenance"]

  subgraph G1E["1E Southwest employees"]
    COO["COO / HQ: call, email, DM"]
    SWMCI["Southwest @ MCI leadership: call, email, DM"]
    CABIN["Cabin crew: direct call / DM"]
    PIL["Pilots: radio, call, DM"]
    MECH["Mechanics: radio, ticket system"]
    GATEAG["Gate agents: gate announcements"]
    CSAG["Customer service agents MCI: chat, phone, in person"]
  end
  subgraph G1C["1C Customers by type"]
    PAX["UM, wheelchair, medical, intl, connecting, last flight, loyalty, originating, terminating: email / text / app, announcements, chatbot"]
  end
  subgraph G3["3 Operations control / airfield"]
    ATC["ATC: radio"]
    APTM["Airport management: email, phone, messaging"]
    EMS["Emergency services: phone, emergency radio"]
    RAMP["Ramp and airfield ops: phone, radio"]
    OTH["Other carriers: digital system, email"]
  end
  subgraph G4["4 Airport services"]
    CAT["Caterers: contract POC call / email"]
    CONC["Concession vendors"]
    HOT["Hotels and transport: call, text, email, web"]
    CLEAN["Cleaning personnel: contract POC"]
  end
  subgraph G5["5 Compliance / regulation and contracted ops"]
    FAAX["FAA"]
    TSA["TSA"]
    CBP["Customs and Border Protection"]
    LUG["Luggage handlers: call, radio"]
    DEICE["Deice vendor: radio"]
    FUEL["Fuel consortium: radio"]
  end

  ORC -- "options, sitrep, decisions needed" --> COO
  CO -- "internal sitrep, single source of truth" --> SWMCI
  CO -- "internal sitrep" --> GATEAG
  CO -- "schedule and priority changes" --> CAT
  CO -- "schedule and priority changes" --> LUG
  CO -- "aircraft and schedule changes" --> DEICE
  CO -- "fuel and schedule changes" --> FUEL
  CO -- "staffing outlook" --> TSA
  CO -- "intl arrival changes, diversions" --> CBP
  CO -- "status, gate and ramp coordination" --> APTM
  CO -- "status, restock outlook" --> CONC
  CO -. "rumor correction" .-> PAX
  CS -- "rebooking offers, refund info, hotel and transport" --> PAX
  CS -- "room blocks, shuttles" --> HOT
  CS -- "case handoff for complex situations" --> CSAG
  SC -- "assignments with acknowledgment" --> CABIN
  SC -- "assignments with acknowledgment" --> PIL
  SC -- "revised staffing" --> RAMP
  SC -- "revised staffing" --> CLEAN
  AR -- "slot substitution, cancellations" --> FAAX
  AR -. "flow restrictions in" .-> ATC
  MX -- "work orders, parts, inspections" --> MECH
  ORC -. "incident awareness" .-> EMS
  OTH -. "not used: no same-day interline from MCI" .-> CS
```

### a3. Information flows table

| # | From → To | Information | Touchpoint | When | Owner agent | Tier to send |
|---|---|---|---|---|---|---|
| F1 | FAA / ATC → state | GDP, EDCT, Ground Stop, probability of extension | NAS Status (future), scenario script (now) | each minute / event | Orchestrator (event monitor) | T0 |
| F2 | Weather → state | Forecast confidence, cell distance, lightning radius | NWS, aviationweather.gov (future), script (now) | event | Orchestrator | T0 |
| F3 | Airport mgmt → state | Ramp closure, gates available, terminal status | Email/phone, ingested as an event | event | Communications | T0 |
| F4 | Orchestrator → COO | 2–3 options, sitrep, decisions needed with deadlines | Dashboard + call/email/DM | each cycle | Orchestrator | T1 |
| F5 | COO → Gate | Approve or reject each T2 action | Dashboard approval queue | per decision | (human) | — |
| F6 | Scheduling → crew | New assignment, report time, hotel | App/DM with acknowledgment | per change | Scheduling | T2 |
| F7 | Crew → Scheduling | Acknowledgment, location, fatigue call | App/DM | per assignment | Scheduling | T0 |
| F8 | Customer Service → passengers | Rebooking offer, refund rights, hotel/transport info | Email/text/app, chatbot | per group | Customer Service | T1 offer / T2 bulk |
| F9 | Customer Service → hotels/transport | Room holds, confirmations, shuttles | Call/text/email/web | as needed | Customer Service | T1 hold / T2 confirm over limit |
| F10 | Communications → vendors | Schedule and priority changes, staffing outlook | Contract POC, radio | per plan version | Communications | T2 |
| F11 | Communications → airport management | Station status, gate needs, ramp coordination | Email, phone, messaging | per plan version | Communications | T2 |
| F12 | Communications → CBP/TSA | International arrival changes, volume outlook | Official channels | per plan version | Communications | T2 |
| F13 | Aircraft/Route → FAA (via NOC) | Slot substitution, cancellations in the GDP | CDM / FSM (NOC staff) | during GDP | Aircraft/Route | T2 |
| F14 | Aircraft/Route → Dispatcher + Captain | Ranked diversion options (fuel, CBP, station capability) | Dispatch channel | airborne flights in a GS | Aircraft/Route | T0 advisory; decision T3 |
| F15 | Maintenance → mechanics / MX control | Deadlines, inspection queue, ferry requests, parts | Ticket system, radio | per event | Maintenance | T1 draft / T2 ferry |
| F16 | Compliance → everyone | Score, blocking violations, cause codes, clocks | Dashboard | each plan | Compliance | T0 |
| F17 | Any agent → Orchestrator | Proposals + utility vector + conflicts + missing inputs | Internal JSON | each delegation | each | T0 |

---

## (b) Phase sequences on the keynote timeline

### b1. WATCH: Day 1, 08:00 to 18:00 (Tuesday)

```mermaid
sequenceDiagram
  autonumber
  participant EV as Event monitor
  participant ORC as Orchestrator
  participant MX as Maintenance
  participant AR as Aircraft-Route
  participant SC as Scheduling
  participant CS as Customer Service
  participant CO as Communications
  participant CP as Compliance
  participant COO as COO (human)

  Note over EV,COO: Day 1 08:00, normal ops, forecast 50 pct storms tomorrow 11:00-19:00
  EV->>ORC: forecast event (confidence 50 pct)
  ORC->>ORC: phase NORMAL to WATCH, open incident_state
  par impact assessment
    ORC->>MX: which aircraft have deadlines inside the window
    ORC->>SC: crew and reserve exposure tomorrow
    ORC->>CS: pax, special needs and hotel exposure tomorrow
  end
  MX-->>ORC: 12 maintenance-critical aircraft, must-fly-by times
  SC-->>ORC: 13 high-risk crews, all 12 reserves sit at MCI
  CS-->>ORC: 4,503 pax in window, 1,128 room shortfall
  Note over EV,COO: Day 1 18:00, confidence 70 pct, winds 60-70 mph, closure possible
  EV->>ORC: forecast update (70 pct)
  ORC->>AR: candidate round-trip consolidations P3-P4, keep morning wave
  AR-->>ORC: consolidation list with rotation impact
  ORC->>CP: score the combined WATCH plan
  CP-->>ORC: score, blocking issues, cause code storm equals uncontrollable
  ORC->>CS: place tentative hotel holds, crew first (T1)
  ORC->>CO: draft travel waiver and staff heads-up (T1 drafts)
  ORC->>COO: options A/B/C with expiry times and sitrep
  COO-->>ORC: approve option (T2 items), e.g. waiver, reserves to outstations
```

### b2. GDP: Day 2, 07:00 to 12:20 (Wednesday)

```mermaid
sequenceDiagram
  autonumber
  participant EV as Event monitor
  participant ORC as Orchestrator
  participant AR as Aircraft-Route
  participant SC as Scheduling
  participant CS as Customer Service
  participant CO as Communications
  participant CP as Compliance
  participant COO as COO (human)

  Note over EV,COO: 07:00, 90 pct impact, multiple waves possible, 14 flights before 09:00
  EV->>ORC: forecast 90 pct, ATC discussing initiatives
  ORC->>AR: protect pre-09:00 departures, stop sending aircraft into MCI after 11:00
  Note over EV,COO: 09:00, cells 170 mi west, 8,600 connecting pax 11:00-19:00
  ORC->>CS: proactive reroute candidates for connecting pax
  CS-->>ORC: groups by priority, offers ready (T1)
  Note over EV,COO: 10:00, lightning near airport, rumor that the airport is closing
  EV->>ORC: lightning radius, ATC arrival restrictions
  ORC->>CO: rumor correction with verified status
  CO-->>ORC: drafts per audience citing state_version
  ORC->>COO: approve mass messages (T2)
  Note over EV,COO: 11:15, FAA issues GDP for MCI
  EV->>ORC: GDP, EDCTs, avg delay 47 min rising
  ORC->>AR: slot substitution ranking
  AR-->>ORC: ranking by UM, connections, load, crew margin
  ORC->>SC: crew timeouts under the new EDCTs
  SC-->>ORC: countdowns, reserve proposals PASS or FAIL
  ORC->>CP: score GDP plan
  CP-->>ORC: score and blocking violations
  ORC->>COO: options with expiry
```

### b3. GROUND STOP: Day 2, 12:20 to 18:00 (flight A31 airborne)

```mermaid
sequenceDiagram
  autonumber
  participant EV as Event monitor
  participant ORC as Orchestrator
  participant AR as Aircraft-Route
  participant SC as Scheduling
  participant CS as Customer Service
  participant CP as Compliance
  participant DISP as Dispatcher + Captain (human)
  participant COO as COO (human)

  Note over EV,COO: 12:20, GDP becomes Ground Stop, no departures toward MCI
  EV->>ORC: Ground Stop, probability of extension
  ORC->>AR: airborne flights options, hold at origin list
  AR-->>ORC: A31 158 pax, 55 min fuel, options ranked by fuel, CBP, station
  ORC->>CP: check A31 options against rules
  CP-->>ORC: crew duty margin, tarmac clocks, no CBP need
  ORC->>DISP: ranked diversion options for A31 (advisory, T0)
  DISP-->>ORC: decision taken by humans (T3, no AI tool)
  ORC->>SC: crews on held and diverted flights
  SC-->>ORC: timeouts, hotel needs
  ORC->>CS: pax at diversion station and held aircraft
  CS-->>ORC: rebooking, rooms, special-needs custody plan
  ORC->>COO: sitrep plus decisions needed
  Note over ORC,COO: 12:30 COO directive: what we know, what we do not know, what needs action now
```

### b4. CLOSURE RISK: Day 2, 18:00 (catastrophic scenario)

```mermaid
sequenceDiagram
  autonumber
  participant EV as Event monitor
  participant ORC as Orchestrator
  participant AR as Aircraft-Route
  participant SC as Scheduling
  participant CS as Customer Service
  participant MX as Maintenance
  participant CO as Communications
  participant CP as Compliance
  participant COO as COO (human)

  Note over EV,COO: 18:00, slow storm complex, 12-36 h more, hotels nearly exhausted
  EV->>ORC: closure risk HIGH
  ORC->>ORC: phase CLOSURE_RISK, plan to run the airline around MCI
  par what-if 24 h closure
    ORC->>AR: cancel MCI legs, re-link rotations, Thursday first wave
    ORC->>SC: crew rest plan, staff relief, reserves
    ORC->>CS: overnight plan, buses to STL or OMA, rooms by priority
    ORC->>MX: hail and lightning inspections, ferry to hangar bases
  end
  AR-->>ORC: around-MCI plan
  SC-->>ORC: legal crews for first wave, rooms needed
  CS-->>ORC: rooms gap, transport, custody plan
  MX-->>ORC: inspection queue, AOG list
  ORC->>CP: score the combined plan
  CP-->>ORC: blocking items to revise (max 2 rounds)
  ORC->>CO: messages for staff, vendors, airport, rumor control
  ORC->>COO: options A/B/C with expiry, closure decision stays human (T3)
```

### b5. RECOVERY: reopening

```mermaid
sequenceDiagram
  autonumber
  participant EV as Event monitor
  participant ORC as Orchestrator
  participant MX as Maintenance
  participant SC as Scheduling
  participant AR as Aircraft-Route
  participant CS as Customer Service
  participant CO as Communications
  participant COO as COO (human)

  EV->>ORC: storm clears, FAA lifts restrictions
  ORC->>MX: which aircraft are released after inspection
  ORC->>SC: which crews are legal and rested
  MX-->>ORC: released aircraft list
  SC-->>ORC: legal crews list
  ORC->>AR: reopening sequence, extra sections
  AR-->>ORC: sequence plan
  ORC->>CS: bag reunification, refunds within 7 business days
  ORC->>CO: all-clear messages per audience
  ORC->>COO: recovery sitrep and lessons-learned report
```

### b6. Timeline at a glance

| Keynote time | Phase | Trigger | First system moves |
|---|---|---|---|
| Day 1 08:00 | WATCH | Forecast 50% for tomorrow 11:00–19:00 | Exposure analysis (maintenance, crew, pax, hotels) |
| Day 1 18:00 | WATCH | 70%, closure possible | Consolidation candidates, tentative hotel holds, waiver draft, reserves to outstations |
| Day 2 07:00 | WATCH → GDP prep | 90%, multi-wave | Protect pre-09:00 flights, stop inbound after 11:00 |
| Day 2 09:00 | GDP prep | Cells 170 mi, 8,600 connecting pax | Proactive reroute offers |
| Day 2 10:00 | GDP prep | Lightning near the airport, rumor spreading | Rumor correction (T2 send), ramp status |
| Day 2 11:15 | GDP | FAA GDP | Slot substitution, crew countdowns |
| Day 2 12:20 | GROUND STOP | FAA GS, A31 airborne | Ranked diversion options to dispatch + captain |
| Day 2 12:30 | GROUND STOP | COO 30-minute directive | Know / don't know / act now / can wait |
| Day 2 18:00 | CLOSURE RISK | 12–36 h more | Run around MCI, mass overnight plan |
| Reopening | RECOVERY | Restrictions lifted | Reopening sequence, refunds, lessons learned |

---

## (c) Decision rights: class stickies to tiers

### c1. How every action is routed

```mermaid
flowchart TD
  A["Agent proposes an action"] --> K{"Safety kernel: any blocking violation?"}
  K -- "yes" --> R["Back to agent: revise (max 2 rounds) or drop"]
  K -- "no" --> T{"Tier of the action"}
  T -- "T0 read-only" --> X0["Run automatically, log"]
  T -- "T1 reversible" --> X1["AI executes, logs, auto-expires"]
  T -- "T2 needs approval" --> Q["Approval queue on dashboard"]
  Q --> H{"Named human decides"}
  H -- "approve" --> X2["Execute with decided_by, log"]
  H -- "reject" --> L["Log reason code, agent learns preference"]
  T -- "T3 human only" --> N["No tool exists: advice only, human acts outside the system"]
```

### c2. Class whiteboard to tier mapping

| Stakeholder | Class sticky | Color | Tier | Owner agent | Note |
|---|---|---|---|---|---|
| Cabin crew | Book rooms as needed | green | T1 (hold) / T2 (confirm over limit) | Customer Service + Scheduling | Crew rooms protected first |
| Cabin crew | Provide revised schedule recommendation | green | T0 | Scheduling | Recommendation only |
| Cabin crew | Authorize leave or change in schedule | orange | T2 approver | Crew scheduling (human) | |
| Cleaning personnel | Generate revised schedules | green | T0 draft / T2 send | Scheduling | |
| Cleaning personnel | Verify reports and schedules | orange | T2 approver | Station leadership | |
| ATC | Recommend new schedule, detect bottlenecks | green | T0 | Aircraft/Route | ATC itself is external |
| ATC | Make final decisions | orange | external | FAA / ATC | Not ours |
| Airport management | Analyze risks and recommendations | green | T0 | Orchestrator + Compliance | |
| Pilots | NO gen AI | green "NO" | out of scope | none | No tool |
| Pilots | Enable autopilot | orange | T3 | Captain | Never in the system |
| Emergency services | Recommend strategic point for an incident | green | T0 advisory | Orchestrator | |
| Ramp and airfield ops | Recommends gate assignments | green | T0 | Aircraft/Route | |
| Ramp and airfield ops | Approve the gate assignments | orange | T2 approver | Ramp supervisor | |
| Mechanics | Given a problem, give possible solutions; source parts | green | T0 / T1 (draft work order, parts search) | Maintenance | |
| Mechanics | Fix plane | orange | T3 | Mechanics | Airworthiness |
| Customer service MCI | Handle small/minor issues (chatbot, AI call agent) | green | T1 within policy | Customer Service | τ-bench-style rules |
| Customer service MCI | Complex situations | orange | human handoff | CS agents | |
| COO | Provide decision support | green | T0/T1 | Orchestrator | |
| COO | Make decisions and provide direction | orange | T2/T3 | COO | |
| Gate agents | Provide info about passengers and possible solutions | green | T0 | Customer Service | |
| Gate agents | Communicate with passengers | orange | human | Gate agents | Face to face |
| Caterers | Generate revised schedules | green | T0 draft | Communications | |
| Caterers | Approve schedule | orange | T2 approver | Vendor POC | |
| Other carriers | Find seats/routes within partner network | green | T0 | Customer Service | Southwest has no same-day domestic interline at MCI [research/04] |
| Other carriers | Confirm booking | orange | T2 | Human | |
| CBP / TSA / FAA | Generate revised schedules | green | T0 draft / T2 send | Communications | |
| CBP / TSA / FAA | Approve schedule changes | orange | external | Agencies | |
| Luggage handlers | Clarify/confirm changes in luggage process; update staffing | green | T0 draft / T2 send | Communications + Scheduling | |
| Deice vendor | Schedule and state-of-aircraft updates | green | T0 | Communications | |
| Deice vendor | Confirmation | orange | external | Vendor | |
| Customer service SW | Handle minor issues via chatbot/AI | green | T1 | Customer Service | |
| Customer service SW | Complex situations | orange | human | CS agents | |
| Hotels and transport | See available hotels and rooms; booking rooms | green | T1 hold / T2 confirm over limit | Customer Service | |
| Passengers | Simple redirection workflow/support | green | T1 | Customer Service | |
| Passengers | Face-to-face contact | orange | human | Agents | |

**Rule:** green stickies are T0 or T1, except mass or external sends, which are T2. Orange stickies are T2 approvers or T3 human-only. No orange sticky has an AI tool.
