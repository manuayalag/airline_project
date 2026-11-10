# 06: How the large airlines run a disruption, and what it means for Southwest

*Research note, 2026-10-27. Builds on [01](01_industry_existing_systems.md), which covers the tools. This note covers the **process and organization** around them. **[vendor]** = consultant or vendor self-report, not independently verified.*

## 1. Bottom line
1. **The big carriers run disruptions from one co-located control center with a written, leveled playbook.** Delta's playbook has four escalation levels by event size [vendor]. United opens a dedicated IROPS room with representatives from dispatch, crew scheduling, media relations and other departments. The research trend is from phone-coordinated, stand-alone centers to co-located integrated centers (IOCC).
2. **Decisions are still mostly human judgment under time pressure.** Studies say objective decision support could cut the cost of resolving IROPS. Controllers tend to accept the first feasible plan.
3. **Southwest's 2022 failure was organizational and informational, not only software.** The NOC, stations and crew scheduling did not share one picture, and crews could not reach scheduling. Southwest's own fix list includes putting Network Planning and NOC teams under one senior leader and "better integrated aircraft and crew recovery".
4. **Southwest is moving to an AI- and agent-enabled architecture by 2028 (AWS deal) and its crew system replacement is reported for 2028.** A product that works with today's process and tools fits that window.

## 2. What the large carriers do

| Carrier | Process and organization | Source |
|---|---|---|
| **Delta** | Operations and Customer Center (OCC). IROPS playbook with **four escalation levels** scaled to the weather event. "Representatives of different disciplines work closely together." Recovery from a level-4 event cut from about 5 days to 24 hours [vendor]. | [Porsche Consulting](https://www.porsche-consulting.com/france/fr/nos-succes/back-schedule-record-time) |
| **United** | NOC in Chicago staffed 24/7. A separate conference room is **activated during irregular operations**, with seats for dispatch, crew scheduling, media relations and others. ConnectionSaver decides marginal holds (see 01). | [AirlineReporter](https://www.airlinereporter.com/?p=41779) |
| **American** | HEAT re-times hub banks before storms; can **ask the FAA for a ground stop** to protect gate capacity (DFW, DCA). | [01](01_industry_existing_systems.md), [Yahoo/Reuters](https://www.yahoo.com/news/articles/winter-storm-snarls-us-travel-102351655.html) |
| **Southwest (NOC, Dallas)** | 48,600 sq ft center, up to 256 people. Dispatch, crew scheduling, maintenance, ATC specialists, meteorologists, chief pilots and customer service in one room; meteorologists give **four daily shift briefings** and are "decision support, not decision-makers". | [AirlineRatings](https://www.airlineratings.com/articles/star-trek-control-centre), [NWS deck](https://www.weather.gov/media/grr/GLOM2015/Presentations/1_Curtis-SouthWestAirlinesOperations.pdf) |
| **Industry (IOCC research)** | Shift to co-located integrated centers; the dominant approach still relies on human judgment of consequences. | [NNW 2025](https://www.nnw.cz/doi/2025/NNW.2025.35.005.pdf) |

## 3. Southwest after December 2022 (its own commitments)
From the [March 2023 resiliency plan](https://investors.southwest.com/news-events/press-releases/detail/172/southwest-airlines-plans-to-boost-operational-resiliency-to-enhance-support-for-employees-and-customers):
- More than $1.3B for IT in 2023; Crew Optimization software upgraded to close the gap found in December.
- Surge protection for the crew scheduling and customer phone systems.
- Winter operations: de-icing trucks, pads and fluid, engine covers, winter staffing, a crew weather app.
- **Cross-team collaboration: Network Planning and NOC teams under one senior leader; better early-indicator dashboards; better integrated aircraft and crew recovery.**
- External review by Oliver Wyman.

Still open, per later reporting: the legacy crew scheduling system is reported to be replaced by 2028 ([Simple Flying](https://simpleflying.com/aging-software-canceled-16700-southwest-airlines-flights-finally-replaced-2028/)); outages at outside providers still force manual processing ([Simple Flying](https://simpleflying.com/southwest-airlines-gate-agents-process-passengers-manually-system-outage/)).

## 4. What works and what fails

| Works | Fails |
|---|---|
| A leveled playbook decided **before** the storm (Delta) | Sequential recovery: aircraft, then crew, then passengers, each in its own tool (01 §4) |
| One room, all disciplines, during IROPS (United, Southwest NOC) | Departments that do not share one picture (Southwest 2022, Senate testimony in 01) |
| Advisory tools where the human decides (aiOCC, Flyways, Storytellers) | Crews and passengers unable to reach the airline (Southwest 2022: >5 h holds) |
| Proactive cancellations and bank re-timing before the storm (HEAT) | Customer actions taken without consent (AURA, Delta Concierge) |
| Meteorology as decision support with fixed briefing times | Hotels, vendors and maintenance handled outside the recovery plan |
| Self-service rebooking with vouchers | Single IT points of failure with no degraded mode |

## 5. What STORMDESK takes from this (Southwest-specific)
1. **Escalation levels, like Delta's playbook, mapped to the MCI storm phases.** Each level names who joins the bridge and how often the cycle runs. See [ORG_WORKFLOW_MAP.md](../ORG_WORKFLOW_MAP.md) §3.
2. **A virtual IROPS room.** The Orchestrator is the shared picture United and Southwest build physically in one room. Every department agent reads the same versioned state.
3. **Integrated recovery in one cycle:** maintenance → aircraft → crew → passengers → compliance, in order. This is the gap Southwest itself named.
4. **Crew contact with acknowledgment and escalation**, the 2022 lesson.
5. **Consent and approval tiers** for every customer-facing or irreversible action, the AURA and Concierge lesson.
6. **A degraded mode**: if a vendor system fails, the agents keep a read-only picture and the humans keep checklists.

**Why a Southwest-specific pitch:** the meltdown, the resiliency plan and the 2028 AI architecture give a concrete buyer, a concrete gap ("integrated aircraft and crew recovery") and a concrete window. Testing on one carrier's real network, at MCI, is also what lets us measure the result.
