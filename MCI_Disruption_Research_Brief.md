# Southwest @ MCI Severe-Weather Disruption: Research Brief

*ID-701 Airline Project · prepared 2026-10-19 · based on: `AIRLINE PROJECT KEYNOTE(1).pdf`, `Southwest MCI Daily Operating Schedule.docx`, `Southwest_MCI_Disruption_Recovery_Dataset.xlsx`, `Soutwest flights - tiers.xlsx`, `Transportation hotels.xlsx`, plus external research (sources at the end).*

---

## 0. The assignment in one paragraph

A severe thunderstorm system will hit Kansas City International (MCI) on Wednesday, Oct 7, 2026. Forecast confidence rises from 50% to 70% to 90% while the predicted impact window stays 11:00–19:00. Then the event escalates: Ground Delay Program at 11:15, Ground Stop at 12:20, and at 18:00 a "catastrophic" 12–36 hour extension. The final deliverable (keynote p.19) is to **design an Agentic AI Operations System that could have helped the COO and operational teams manage this event**. The keynote's first slides describe the Claude Code agent loop (gather context → call tools → verify → repeat). The design is expected to follow that pattern: agents that continuously sense, recommend and act, with humans accountable where it matters.

> **The core insight the exercise is built around:** *"We no longer have a weather problem. We have an airline system problem."* Every action (cancel, hold, divert, reposition) solves one constraint and creates another somewhere else in the network. Time is the most important variable: **every hour you wait removes options.**

---

## 1. Airport & airline operations: what you need to understand

### 1.1 How a point-to-point airline actually runs a day
- **Aircraft rotations (a "line of flying").** One aircraft flies 4–6 legs a day. In the data, A01 flies MCI→MCO→BWI→DAL→HOU. **Cancelling one leg strands that aircraft's whole downstream chain**, unless you cancel a *round trip* or fill the hole with another aircraft. This is why the docx stresses the "Aircraft's next destination" column.
- **Crew pairings are separate from aircraft.** Crews don't stay with the plane all day (the docx hints this is a variable "revealed later"). A crew can be legal while its plane is broken, or the reverse. Recovery has to fix aircraft, crew and passengers **at the same time**. This three-way coupling is what made Southwest's Dec-2022 meltdown so severe.
- **Southwest is point-to-point, not hub-and-spoke**, though MCI behaves like a mini-hub here (2,206 connecting pax in the dataset). Point-to-point networks spread disruption differently: there are no hub "banks" to reset, so a local failure leaks into many cities at once.
- **Operational control (14 CFR Part 121):** the **dispatcher and captain share legal responsibility** for each flight's release. An AI can recommend, but it **cannot** legally release a flight.

### 1.2 FAA Traffic Management (outside Southwest's control)
| Tool | What it does | Airline's lever |
|---|---|---|
| **Ground Delay Program (GDP)** | Flights *to* MCI still depart but get assigned departure times (EDCTs). Delay is absorbed on the ground at the origin. | Swap and substitute slots between your own flights (via FAA Collaborative Decision Making), cancel to free slots for higher-value flights |
| **Ground Stop (GS)** | No departures toward MCI at all. Airborne flights hold, continue or divert. | Decide which airborne flights divert and where; which origin flights to cancel vs. hold |
| **Reroutes / Airspace Flow Programs** | Push flights around weather | Fuel planning, longer block times, crew duty impact |

### 1.3 Airport-side constraints (the "nothing moves" problem, keynote p.8)
- **Lightning ramp closures.** There is **no universal standard**: each airport sets its own. Common tiered practice is: stop fueling at ~5 mi, stop headset use at ~3 mi, clear the ramp at ≤2 mi, then wait **15 min with no strikes** before resuming. Every new strike resets the clock. **Implication:** you can have legal crews, fueled aircraft and boarded pax, and still nothing moves. Aircraft waiting at gates also start the **tarmac-delay rule** clock.
- **MCI facts.** The new single terminal opened **Feb 28, 2023**, with ~40 gates, expandable to 50. Southwest is the largest carrier at MCI (~45–50% share in 2023). *The keynote's "113 of 118 Apex gates" is simulation data.*
- **Hail and tornado.** Aircraft parked at MCI during hail need **damage inspections before flying**. Maintenance capacity then becomes the bottleneck the next morning. A tornado warning means a **terminal shelter-in-place** with thousands of people, including wheelchair passengers and unaccompanied minors (UMs).

### 1.4 Regulatory rules that turn into hard constraints
| Rule | Constraint | Why it matters here |
|---|---|---|
| **Pilot rest: FAR Part 117** | ≥10 h rest before duty with ≥8 h sleep opportunity; flight-duty limits depend on report time and number of segments; ≥30 h free in any 168 h | Crews "time out" during holds; delayed crews can't fly tomorrow's first wave |
| **Flight-attendant rest: 14 CFR 121.467 (2022 final rule)** | 10 consecutive hours of rest, **no reduction** allowed | Same as pilots: FAs are often the binding constraint (15 crews have <4 h FA duty left) |
| **Tarmac delay** | Deplane option by 3 h (domestic) / 4 h (international); food and water by 2 h | Ground stops with boarded aircraft at gates or diversion airports |
| **DOT automatic refunds (in effect since Oct 28, 2024; core written into the FAA Reauthorization Act 2024)** | Refund if cancelled, or delayed ≥3 h domestic / ≥6 h international, and the passenger declines the rebooking; 7 business days to pay | Cash cost of every cancellation; drives the "rebook vs. refund" decision |
| **Weather = uncontrollable** | DOT's customer-service commitments (meals, hotels) target *controllable* disruptions. Weather hotels are policy and goodwill, not a legal requirement. *(Note: the separate delay-compensation proposal was withdrawn Nov 2025.)* | Hotel spend is a **business decision**, which is exactly why the COO asks about booking now |
| **International (CUN)** | Montreal Convention liability; **CBP** needed to process arrivals, so a diverted international flight can't go to an airport without customs | F06/A06 CUN flight, 435 international pax in the dataset |

---

## 2. What the data actually says (analysis of the provided files)

### 2.1 Headline numbers (Recovery Dataset)
| Metric | Value | So what |
|---|---|---|
| Departures / booked pax | 67 flights / **9,017 pax** (85.5% load on 10,541 seats) | Little spare seat capacity to rebook into |
| Connecting pax | **2,206** | Need network-level rerouting, not just MCI rebooking |
| Unaccompanied minors | **69** | Zero-tolerance group: custody must be continuous |
| Wheelchair / service requests | **291** | Shelter-in-place, deplaning and hotel transport constraints |
| International pax | **435** | CBP and documentation constraints |
| Hotel rooms needed (est.) vs. available | **1,335 vs. 207 → shortfall 1,128** | Hotels are the first hard wall |
| Pax with **no** seat on later same-day flights | **7,096** | Rebooking can't absorb this. Next-day plus extra sections are required |
| Flights in the 11:00–19:00 storm window | **33 flights · 4,503 pax · 1,107 connecting · 38 UMs · 724 rooms** | The core exposed population |
| Crews: HIGH legality risk | **13** (C05, C07, C26, C27, C31, C36, C41, C45, C46, C57, C60, C64, C67) | Will time out in any delay |
| Crews needing a hotel if cancelled | **18 crews ≈ 108 people** | Crew rooms alone use **~half** of the 207 available rooms |
| Maintenance-critical aircraft | **12** (deadlines 10/06 16:00 → 10/07 07:00) | If stuck at MCI they become unflyable. Route them to maintenance first |
| Reserve crews | 5 pilot pairs + 7 FA teams, **all located at MCI** | Reserves sitting at the closed station are the wrong place to have them |

### 2.2 Compound-risk flights in the storm window
These flights stack several problems at once. They should be decided first, either to protect or to consolidate early:
- **F25 MCO (P1)**: maintenance-critical aircraft (deadline 10/06 21:45) on a P1 flight
- **F26 HOU (P2)**: HIGH-risk crew, 125 pax uncovered by later capacity, 3 UMs
- **F36 PHX (P4)**: inspection due, HIGH-risk crew, 127 uncovered. **Strong consolidation candidate**
- **F41 LAS (P4)**: maintenance-critical aircraft and HIGH-risk crew. **Strong cancel/consolidate candidate** (LAS has "Good" later capacity, 180 seats)
- **F43 MCO (P3)**: 143 uncovered, 16 international pax, 43 rooms
- **F50 PHX (P2)**: maintenance-critical aircraft, 148 uncovered, 58 rooms
- **F37 ATL / F38 MDW / F39 DEN**: maintenance-critical aircraft due within hours of the storm

### 2.3 Data-quality problems (important, and probably intentional)
The files **contradict each other**, which is the "single source of truth" problem the keynote asks about on p.11:
- **Aircraft type mismatches: 37 of 67** between the docx and xlsx (e.g., A01 is a 737-800 in the docx and a MAX 8 in the xlsx).
- **Priority mismatches: 53 of 67.** The docx has 23 P1s and the xlsx has 7. The docx's P1 for flight #1 is P3 in the xlsx.
- **Pax counts differ on every flight**: 9,888 (docx) vs. 9,017 (xlsx) vs. "~7,400" and "8,215" on the slides.
- **Departure times differ** (06:05 vs. 06:00, etc.).
- **Dates.** The xlsx says the simulation date is Oct 6, but the storm hits Oct 7. Several maintenance deadlines (A02 10/06 16:00) are already past by Day 2.
- **Aircraft vs. flight priority.** The xlsx carries *both* "Operational Priority" (flight) and "Recovery Priority" (aircraft), and they often disagree. That's realistic: a P4 flight can sit on a P1 aircraft.
- **Later-seat double counting.** Summing per-flight "Seats on Later Flights" gives 1,921, but the destination-level tab shows 1,239. Several flights to the same city compete for the *same* later seats.
- **Hotel rates conflict.** The Hotel Inventory tab shows disruption rates of $109–159, while the Transportation file lists $110–275 by tier.
- **Cabin classes.** The Transportation file assigns hotels by "First/Business Class". **Southwest has no first or business class.** Since Jan 27, 2026 it sells **Basic / Choice / Choice Preferred / Choice Extra** fares with assigned and extra-legroom seats. Map hotel tiers to **fare bundle and Rapid Rewards tier** instead.
- **A31 scenario.** The slide says crew has 4:20 duty left; the xlsx says C31 FA duty is 3.3 h with HIGH risk.

> **Recommendation:** Treat reconciliation as **Step 1 of your solution**. Build one canonical flight-level table, flag every conflict, and state which source wins and why. That is literally the job of the system's data layer.

### 2.4 What's *missing* from the data (you'll need to assume it or ask for it)
- **The inbound schedule** (67 arrivals): needed to know which aircraft and crews are coming *into* the storm
- **Crew pairings** (which flights each crew operates after this one)
- **Seat capacity per flight** (derivable: 737-700 = 143, 737-800 / MAX 8 = 175)
- Baggage volumes, gate assignments, ground-staff rosters, fuel inventory
- Maintenance bases and capacity at each outstation
- Costs: cost per cancellation, per diversion, per crew hotel night, refund exposure, revenue per flight
- Next-day (Thursday) schedule: required to judge "tomorrow morning readiness"

---

## 3. Variables we need to know

Grouped by domain. **Bold** = a variable that changes continuously and must be monitored live.

| Domain | Variables | Source in dataset |
|---|---|---|
| **Weather** | **Forecast probability, impact window, cell location and distance, lightning distance, wind and gusts, hail, tornado watches/warnings**, forecast confidence, possible reopening windows between waves | Slides only |
| **ATC / FAA** | **GDP/GS status, airport arrival rate, EDCTs, expected GS lift time**, reroutes, diversion airport acceptance | Slides only |
| **Airport (MCI)** | **Ramp open/closed (lightning clock)**, gates available, runway status, terminal capacity, concessions, power/IT status, TSA staffing, CBP availability | Slides (gates 113/118) |
| **Aircraft** | ID, type, seats, **current location**, fuel %, **maintenance deadline and status**, next legs 1–4, recovery priority, overnight position, hail exposure | Aircraft tab |
| **Crew** | Base, **current location, pilot and FA duty remaining**, min rest, legality risk, deadhead plan, hotel need, pairing | Crew tab |
| **Reserve crews** | Type, location, available time, duty hours, status, restrictions (international, late night, DEN-qualified) | Reserve Crews tab |
| **Passengers** | Booked, connecting, **UMs, wheelchair/medical, international**, families, loyalty tier/fare bundle, final destination, **reaccommodation status** | Passenger Recovery tab |
| **Recovery capacity** | **Open seats on later flights by destination**, next departure, connection alternatives, capacity rating | Later Flight Capacity tab |
| **Hotels and transport** | **Rooms available**, rate, distance, shuttle, bus capacity per trip, last check-in, crew vs. pax preference; vans (4×16 + 4×8 seats), rental rates ($400 / $325 per hour), Uber XL ($70 per trip) | Hotel Inventory and Transportation files |
| **Network** | Routes by region and tier, frequency (Tier 1: 5–7 per day), alternate stations (DEN, DAL, MDW, BWI, STL) and diversion airports (STL, OMA, DSM, ICT, TUL) and their staffing, gates, maintenance, hotels, onward connectivity | Tiers file, slide p.14 |
| **Financial** | Refund exposure, hotel cost, overtime, diversion cost, revenue at risk, cost of a false alarm | *Missing* |
| **Communications** | **What has been told to whom and when**, misinformation in circulation, notification channel reach | Slide p.11 |
| **Time** | **Time-to-impact, decision deadlines (last moment an option is still available)**, duty clocks, tarmac clocks, hotel last check-in (22:00–24:00), maintenance deadlines | Everywhere |

---

## 4. Stakeholders (customers excluded)

### Internal (Southwest)
| Stakeholder | Role in this event | What they need / own |
|---|---|---|
| **COO** | Final accountable decision-maker | Options plus consequences, fast |
| **Network Operations Control (NOC)**, incl. Southwest's post-2022 "Network Disruption Pod" | Runs the whole-network recovery | One integrated picture |
| **Dispatch** | Legal flight release (shared with captain), fuel, diversion planning | Weather, ATC, fuel, alternates |
| **Crew Scheduling / Crew Tracking** | Legality, reassignments, reserves, deadheads, hotels for crew | Live duty clocks, pairings |
| **Pilots (union: SWAPA) and flight attendants (union: TWU Local 556)** | Fly the plan; fatigue reporting; contract rules | Early, accurate assignments; hotels |
| **Maintenance & Engineering / Maintenance Control** | Deadlines, inspections (hail), aircraft-out-of-service decisions | Where each aircraft will be |
| **MCI Station Ops** (ramp, gate, customer service agents) | Executes everything on the ground; staffing gaps when shifts end | Clear priorities, staffing relief |
| **Ground Ops / Baggage** | Bags follow pax (or don't) | Rebooking decisions in time |
| **Customer Communications / Social Media / Corporate Comms** | Single source of truth; fight misinformation | Approved, consistent messages |
| **Customer Relations / Refunds** | DOT refund compliance, vouchers | Cancellation lists |
| **Network Planning / Revenue Management** | Travel waivers, extra sections, tomorrow's schedule | Recovery plan |
| **Meteorology (in-house)** | Interpret forecasts for ops | Forecast feeds |
| **Safety & Security, Legal/Regulatory, Finance, HR/Labor Relations, IT** | Guardrails, compliance, cost, workforce rules, system uptime | Audit trail, cost data |

### External (outside Southwest's control, keynote p.8)
- **FAA**: ATC System Command Center (national), Kansas City Center (ZKC), MCI Tower/TRACON. They own GDP/GS decisions.
- **National Weather Service / Aviation Weather Center / Storm Prediction Center**
- **Kansas City Aviation Department** (MCI airport operations): ramp lightning policy, gates, runway inspections, airport rescue and firefighting (ARFF), the airport's Emergency Operations Center
- **TSA** (checkpoint staffing) and **CBP** (international arrivals, CUN)
- **Fuel provider, ground-handling contractors, catering, concessions**
- **Hotels and ground transportation companies** (buses, vans, Uber)
- **Diversion and alternate airports** (STL, OMA, DSM, ICT, TUL) and other Southwest stations (DEN, DAL, MDW, BWI)
- **Other airlines**: competitors for the same hotels, gates and ATC slots, and a possible rebooking option (Southwest has limited interline)
- **City/county emergency management, police, media**
- **US DOT** (consumer protection enforcement) and **FAA** (safety oversight)

---

## 5. Scope of the problem

**Problem statement (draft):**
> For a forecastable-but-uncertain severe weather event at MCI (Day 1 18:00 → Day 3 recovery), decide **when and how** to reduce, protect and reposition Southwest's MCI operation. Safety and legality are never compromised, the network can operate the next morning, and passenger harm and total cost are minimized. Decisions are made early enough to keep options open.

| In scope | Out of scope (inputs or constraints only) |
|---|---|
| Southwest flights touching MCI (67 departures and 67 arrivals) **and their downstream rotations** | Other airlines' operations |
| Decisions: **Hold / Delay / Cancel / Divert / Consolidate / Reposition**, crew reassignment, reserve deployment | FAA ATC decisions (we *respond* to GDP/GS) |
| Passenger reaccommodation, hotels, ground transport, special-needs passengers | Airport infrastructure decisions (ramp closure, runway inspection) |
| Communications to employees and customers | Long-term schedule planning, pricing |
| Readiness for **tomorrow's first wave** | Physical maintenance work itself (we schedule *where/when*, not how) |
| The AI system design: agents, data, decision rights, human oversight | Labor contract changes |

**Time horizon:** T-16 h (Day 1 18:00) → impact (Day 2 11:00–19:00) → catastrophic extension (+12–36 h) → return to normal schedule.

**Decision phases** (each has different options, so the system must know which phase it is in):
1. **Pre-event (T-16 h → T-2 h):** proactive cancellations, travel waivers, repositioning aircraft and crews, booking hotels, moving maintenance-critical aircraft
2. **Onset (T-2 h → GS):** hold at origin vs. continue, GDP slot management, last departures out of MCI
3. **Ground stop:** airborne decisions (hold, continue or divert: the A31 case), pax care, tarmac rule
4. **Catastrophic (no hub tomorrow):** operate the network *around* MCI; mass accommodation; employee relief
5. **Recovery:** sequence the reopening (crews legal, aircraft inspected), extra sections, bag reunification, refunds

---

## 6. Processes and software that already exist (don't reinvent them)

**Industry processes**
- **Airline Operations Control Center (OCC/NOC)** with IROPS (irregular operations) playbooks and "pre-cancel" strategies: cancelling the day before is standard practice so crews and aircraft end up in the right place
- **Travel waivers / travel advisories**: free rebooking issued ahead of storms so passengers self-rebook. This is cheap and reduces airport crowding
- **FAA Collaborative Decision Making (CDM)**: airlines and FAA share data; airlines swap slots inside GDPs. Public status at nasstatus.faa.gov
- **Airport Emergency Operations Center / Incident Command System (ICS)**: standard US emergency management structure
- **Airport-CDM (A-CDM)**: shared turnaround milestones between airport, airlines and ground handlers

**Software categories** (real vendors exist in each; verify current products before citing):
| Category | Examples to research |
|---|---|
| Ops control / movement control | Lufthansa Systems NetLine/Ops, CAE (formerly Sabre AirCentre), Jeppesen (Boeing), IBS |
| Crew tracking and crew recovery | Jeppesen Crew Tracking, CAE crew, GE's SkySolver (associated with Southwest's 2022 crew issues; verify) |
| Aircraft / schedule recovery optimizers | Amadeus Schedule Recovery, academic: AIRS (2025), DTU DESCARTES |
| Passenger reaccommodation | Amadeus Altéa (Southwest's reservations platform), Sabre reaccommodation tools |
| Distressed-passenger hotel and transport booking | Specialized distressed-passenger hotel booking platforms |
| Weather and lightning | NWS/Storm Prediction Center, FAA weather tools, commercial lightning detection networks |
| IROPS decision support | stratosX X360, Flightscape, others |

**Known industry gap (worth stating in your presentation):** vendors solve *pieces* (pax, aircraft or crew), and **crew recovery is the hardest part** because of duty and rest rules. Ops applications and recovery tools are historically siloed and hard to integrate. **An agentic orchestration layer across these silos is exactly the opportunity.**

**Southwest-specific lessons (Dec 2022)**
- ~16,700–16,900 cancellations, >2 M passengers affected. **DOT's record $140 M penalty** (Dec 2023).
- Root cause: the storm started it, but **crew-scheduling software was overwhelmed by the volume of changes**, which forced manual phone-based reassignment. Southwest recovered days after other airlines.
- Response: a **$1.3 B tech commitment** in 2023, upgraded crew recovery tools, a **"Network Disruption Pod,"** merged network planning with ops control, real-time dashboards, and AWS as cloud partner.
- **Lesson for your design:** *the system itself must not become the failure point under peak load.* Include scalability, graceful degradation and a manual fallback.

---

## 7. Extreme cases and how to handle them

| Extreme case | Why it's hard | Handling principle |
|---|---|---|
| **Storm misses or arrives late** (false alarm) | Proactive cancels look wasteful; customer anger | Decide using **expected value** (probability × impact), log the reasoning at decision time; prefer **reversible** actions first (waivers, hotel *holds*, crew positioning) |
| **Multiple storm waves** (reopen, then close again) | Restart a bank only to strand it again | Don't refill MCI during short gaps unless the next window is confirmed; keep aircraft at strong stations |
| **Catastrophic 24–36 h closure** | "No hub tomorrow" | Run the network **around** MCI: cancel MCI-touching legs, link rotations directly (e.g., DEN↔DAL), bus passengers to STL/OMA, rebuild tomorrow's schedule without MCI |
| **Airborne aircraft during the GS** (A31: 158 pax, 42 connecting, 3 wheelchair, ~55 min fuel, crew ~4 h) | Fuel and duty clocks run at the same time | Divert to the **airport that best protects pax and network within the fuel limit**, not just the closest one: a staffed Southwest station with gates, onward connectivity and hotels (e.g., STL) is better than a small field. Decide **before** the fuel deadline. Dispatcher and captain own the decision |
| **Diverted international flight (CUN)** | Needs CBP | Only divert to airports with customs capability |
| **Hotel inventory exhausted** (shortfall >1,100) | Crews and pax compete | **Crew rooms first** (no legal rest = no flights tomorrow), then UMs/families/medical, then the rest; expand to the 15-mile radius, other cities via bus, cots and terminal care as a last resort |
| **Unaccompanied minors overnight** | Legal and duty-of-care issue | Zero-tolerance: named escort, guardian contact, never leave in the terminal; flag in the system at T-16 h |
| **Wheelchair / medical passengers during a tornado warning shelter-in-place** | Mobility, medication | Pre-identified list, staff assignment, airport EMS coordination |
| **Hail damage to aircraft at MCI** | Next-morning fleet becomes unflyable until inspected | Fly aircraft out before the storm when possible; pre-stage inspection teams |
| **Maintenance-critical aircraft trapped** | Deadlines expire (12 aircraft) | Route them to maintenance stations *before* the storm, even at the cost of a flight |
| **Mass crew timeouts / crews stranded out of base** | Tomorrow's first wave collapses | Protect rest windows; deploy reserves to *outstations*, not the closed station |
| **Employees can't reach the airport, shifts ending** | Station capacity collapses | Staff relief plan, hotel rooms for staff, borrow staff from nearby stations |
| **Misinformation ("airport is closing")** | Pax flood or desert the airport | One source of truth, rapid correction, same facts to employees *before or with* customers |
| **IT / system outage or overload** (2022 lesson) | Recovery tools fail at peak | Degraded-mode procedures, manual fallback, load-tested systems |
| **Simultaneous disruption elsewhere** (e.g., DEN storms) | Alternate stations no longer safe | The system must re-rank alternates continuously |
| **Tarmac delay limit approaching** | Federal rule, large fines | Automatic alerts at 2 h (food/water) and before 3 h / 4 h deadlines |

---

## 8. What success looks like

### For the operation (the event)
| Dimension | Example KPI and target (set your own numbers) |
|---|---|
| **Safety** | Zero safety incidents; **zero** crew legality violations; zero tarmac-rule violations |
| **Duty of care** | **100%** of UMs supervised and reunited; 100% of wheelchair/medical pax assisted; 0 vulnerable pax unaccounted for overnight |
| **Tomorrow's readiness** | % of Thursday first-wave departures with aircraft **and** legal crew in position by 05:00 |
| **Recovery speed** | Hours from storm clearing to ≥95% schedule completion |
| **Passenger outcome** | % of pax reaccommodated within 24 h; average delay to final destination; % self-rebooked via waiver |
| **Cost** | Total disruption cost (hotels, refunds, overtime, diversions) vs. a baseline/reactive scenario |
| **Communication** | Time from decision to customer and employee notification (target in minutes); zero contradictory messages |
| **Network health** | Number of downstream cities impacted; aircraft and crews out of position at end of day |

### For the AI system
- **Situational awareness:** one live, reconciled picture, not 5 conflicting files
- **Decision latency:** minutes, not hours, from new event (e.g., GS issued) to ranked options with consequences
- **Recommendation quality:** % of recommendations accepted by humans, and the outcomes of accepted vs. overridden ones
- **Option preservation:** the system flags decision deadlines ("after 14:30 you can no longer reposition A50 to maintenance")
- **Trust and accountability:** every recommendation explains *why*; full audit trail; humans can override
- **Resilience:** keeps working under 10× change volume (the 2022 lesson)

---

## 9. Preliminary answers to the COO's Day-1 18:00 questions (starting point)

| Question | Lean | Reasoning |
|---|---|---|
| Operate Wednesday morning normally? | **Yes, before ~10:00** | Pre-storm flights (14 before 9:00) carry aircraft *out* of MCI, which is exactly what we want |
| Cancel selected flights proactively? | **Yes, selectively** | Consolidate P3/P4 flights inside 11:00–19:00 to destinations with "Good" later capacity (DEN, DAL, MDW, LAS, BWI, PHX), esp. F36, F41, F39. Cancel **round trips** so rotations stay intact |
| Move aircraft out of MCI tonight? | **Some** | The 11 overnighters are needed for the morning wave, so keep them. Move maintenance-critical aircraft to maintenance stations; don't bring aircraft *back into* MCI during the window |
| Bring extra reserve crews into MCI? | **No, position them at outstations** | All 12 reserves are already at MCI. Aircraft will be held at DEN/DAL/MDW/BWI, and *that's* where crews will be needed |
| Reserve hotels now at higher cost? | **Yes for crew, hold option for pax** | 207 rooms vs. 1,335 needed; crews alone need ~108. Booking early is cheap insurance; release if the storm misses |
| Begin passenger notifications? | **Yes: issue a travel waiver tonight** | Self-rebooking is the cheapest recovery capacity; it reduces the number of people at the airport tomorrow |
| Protect international (CUN) differently? | **Yes** | No later CUN flight today, CBP constraints, Montreal Convention exposure |
| Position aircraft at DEN/DAL/MDW/BWI instead of MCI? | **Yes, for aircraft that would otherwise arrive at MCI 11:00–19:00** | Large stations have gates, maintenance, crews and onward connectivity |

---

## 10. Toward the Agentic AI Operations System (design seeds)

### Candidate agents
| Agent | Continuously monitors | Recommends / does |
|---|---|---|
| **Orchestrator ("Ops Brain")** | All agents, phase of event, decision deadlines | Builds integrated option sets; routes decisions to the right human; tracks consequences |
| **Weather & ATC Sentinel** | NWS feeds, lightning distance, FAA GDP/GS/EDCTs | Converts forecasts into probability × impact by hour; alerts on phase changes |
| **Network & Aircraft Recovery** | Aircraft positions, rotations, maintenance deadlines | Cancel/consolidate/reposition/divert options with downstream impact |
| **Crew Legality & Recovery** | Duty clocks, rest, pairings, reserves | Predicts timeouts; proposes reassignments and reserve placement |
| **Maintenance** | Deadlines, hail exposure, inspection capacity | Routes critical aircraft; schedules inspections |
| **Passenger Reaccommodation** | Bookings, open seats, special-needs flags | Auto-rebooks to protected options; prioritizes UM, medical and international pax |
| **Hotel & Ground Transport** | Room inventory, rates, shuttles, vans | Holds or books rooms (crew first), plans transport cycles |
| **Communications (Single Source of Truth)** | Decisions, social media, message log | Drafts consistent employee and customer messages; flags misinformation |
| **Compliance & Audit** | Tarmac clocks, refund obligations, decision logs | Alerts on regulatory deadlines; records rationale |

### Decision-rights matrix (keynote p.18–20)
| AI can execute automatically (low risk, reversible) | AI recommends, human approves | Human only (accountable) |
|---|---|---|
| Data reconciliation and alerts | Proactive cancellations and consolidations | Flight release (dispatcher and captain) |
| Duty-clock and tarmac-clock warnings | Crew reassignments and reserve deployment | Diversion final decision |
| Hotel **holds** within a pre-approved budget | Diversions (ranked options) | Shelter-in-place / safety calls |
| Rebooking pax onto **already-open** seats on unaffected flights | Hotel commitments beyond the budget | Large-scale cancellation of the hub (catastrophic mode) |
| Drafting messages; pushing *already-approved* status updates | Public statements | Labor/contract exceptions |
| Travel-waiver eligibility checks | Extra sections / schedule rebuild | Anything with safety, regulatory or major financial consequence |

### Design principles to carry forward
1. **One reconciled data layer**: the files conflict, so the system's first job is the truth.
2. **Time-aware**: every option has an expiry; show the COO *when* each option disappears.
3. **Consequence-aware**: never recommend an action without its downstream effects (aircraft, crew, pax, cost, tomorrow).
4. **Reversible first**: prefer actions that can be undone while uncertainty is high.
5. **Human-in-the-loop by risk tier**, with explanations and audit trail.
6. **Built for peak load and failure**: Southwest's 2022 failure was a *system* failure.
7. **Simulate before acting**: use this exact dataset as a test scenario (a digital twin).

---

## 11. Suggested next steps for the team
1. **Reconcile the datasets** into one master table (flight + aircraft + crew + pax) and document every conflict and assumption.
2. **Ask the instructor** for the missing pieces: inbound schedule, crew pairings, Thursday schedule, cost figures.
3. Build the **phase-by-phase decision timeline** (sections 5 and 9) and a **flight-by-flight recommendation** (protect / delay / consolidate / cancel / reposition) with justification.
4. Solve **A31** explicitly as a worked example of a multi-constraint decision.
5. Draw the **agent architecture** and **decision-rights matrix** (section 10) and map each agent to the data it needs.
6. Define **success KPIs** with target numbers and compare a *reactive* vs. *proactive / AI-assisted* scenario.

---

## Sources
- DOT $140 M Southwest penalty: [NerdWallet](https://www.nerdwallet.com/article/travel/southwest-faces-140-million-penalty-for-2022-holiday-meltdown), [WFAE/NPR](https://www.wfae.org/business/2023-12-18/southwest-will-pay-a-140-million-fine-for-its-meltdown-during-the-2022-holidays)
- Southwest post-meltdown investments: [CIO Dive](https://www.ciodive.com/news/Southwest-tech-crisis-report-remediation-plans/646823/), [AviationPros](https://www.aviationpros.com/ground-support-worldwide/airlines/news/53028377/southwest-airlines-details-plan-to-prevent-another-winter-meltdown), [Travel Market Report](https://travelmarketreport.com/news/articles/southwest-hopes-to-avoid-another-meltdown-with-upgrades-to-equipment-and-staffing)
- DOT automatic refunds: [Frommer's](https://www.frommers.com/blogs/passportable/new-airline-refund-rules-just-went-into-effect-what-you-re-owed-for-canceled-flights/), [The Points Guy](https://thepointsguy.com/news/flight-refund-rules-dot), [DWU Consulting](https://dwuconsulting.com/dwu-ai/dot-consumer-protection-rulemaking)
- Tarmac delay rule: [DOT final rule](https://www.transportation.gov/sites/dot.gov/files/2021-01/Tarmac%20Delay%20Final%20Rule.pdf)
- Pilot rest (Part 117): [ALPA 117.25 extract](https://alpamobile-docs.alpa.org/FTDT/regulatory-extracts/part-117-25-rest-period.html), [FAR117 FAQ](https://far117understanding.com/faq-frequently-asked-questions-concerning-far-117/faq-rest-requirements/)
- Flight-attendant rest (121.467): [Federal Register 2022](https://www.govinfo.gov/content/pkg/FR-2022-10-12/html/2022-21963.htm)
- GDP vs. Ground Stop: [AeroCorner](https://aerocorner.com/blog/atc-ground-stops-flow-control/), [FlightQueue](https://flightqueue.com/glossary/ground-delay-program)
- Lightning ramp procedures: [AviationPros](https://www.aviationpros.com/ground-support-worldwide/ground-handling/ground-handlers-service-providers/article/10960146/know-when-to-leave-the-ramp-before-lightning-strikes), [AMS survey of US airports](https://ams.confex.com/ams/95Annual/webprogram/Paper265940.html)
- MCI terminal and Southwest share: [Aviation Week](https://ngtest.aviationweek.com/air-transport/airports-networks/kansas-city-internationals-new-15b-terminal-opens), [Business Traveller](https://www.businesstraveller.com/news/southwest-airlines-increases-presence-in-kansas-city/)
- Southwest fares and assigned seating 2026: [Southwest investor relations](https://investors.southwest.com/news-events/press-releases/detail/1885/choose-what-you-prefer-new-fare-bundles-extra-legroom-seats-assigned-seating-and-st-thomas-usvi-now-on-sale)
- Disruption-management software landscape: [Amadeus whitepaper](https://amadeus.com/documents/en/blog/pdf/2016/09/airline-disruption-management-whitepaper-2016.pdf), [Wipro](https://WWW.WIPRO.COM/content/dam/nexus/en/industries/travel-transportation-and-hospitality/offerings/from-chaos-to-harmony-the-future-of-airline-disruption-management.pdf), [AIRS arXiv 2025](https://arxiv.org/html/2510.26831v1)
