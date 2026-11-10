# 01: What already exists: airline disruption (IROPS) tools and AI deployments

*Research subagent report, 2026-10-26. Vendor metrics are self-reported unless stated. **[unverified]** / **[secondary]** = only aggregator or secondary sources.*

## 1. Bottom line
1. **Narrow, single-domain tools are in production and have evidence behind them.** Examples: connection holds, hub de-banking, gate assignment, crew-recovery solvers, passenger re-accommodation, GenAI delay messages. Almost all are **recommendation engines with a human controller in the loop.**
2. **Recovery is still sequential and siloed.** The order is aircraft, then crew, then passengers. Hotels, vendors and maintenance are handled manually or by separate third parties.
3. **Both mega-meltdowns were crew-tracking and communication failures at scale, not optimisation gaps.** That is Southwest in Dec 2022 and Delta/CrowdStrike in Jul 2024.
4. **Customer-facing GenAI and agentic systems are going live (2024–2026), and the first autonomy failures are already public:** American's AURA auto-rebooking and a Delta Concierge cancellation bug.

## 2. Airline-built tools

| Tool / airline | What it does | Maps to our agent(s) | Evidence | Limits | Source |
|---|---|---|---|---|---|
| **United ConnectionSaver** (2019→) | Automatically decides whether to hold a departure for late connecting passengers. Weighs gate-to-gate time against the impact on passengers already on board. Replaced the NOC's manual connection planners. | Aircraft/Route, Customer Service, Orchestrator | 14,400 connections saved in the 2019 ORD/DEN trial; >3.3M since 2019 [secondary] | Marginal holds only; no network re-plan | [Cranky Flier](https://crankyflier.com/2019/06/20/a-more-detailed-look-at-uniteds-connectionsaver/), [TravelPulse](https://www.travelpulse.com/news/airlines-airports/united-to-roll-out-connectionsaver-app-to-more-airports) |
| **United connecting-traveller app** (2025) | Countdown, turn-by-turn directions to the gate, and an alert when the plane is being held | Customer Service, Comms | 350k beta users, 98% made their connection [secondary] | Hubs only | [FTE](https://www.futuretravelexperience.com/2025/07/united-launches-new-personalised-mobile-app-features-to-enhance-experience-of-connecting-travellers/) |
| **United "Every Flight Has a Story"** | Ops tag the cause, AI drafts the delay explanation, and human "Storytellers" review it. Delays over 1h get human-written messages. | Communications, CS | CIO says it is "hard to tell the difference" from human writing; goal is to raise custom-message coverage from 15% to 50% | Stops at partner connections; human review in 2024; 2026 removal of review [unverified] | [TechCrunch](https://techcrunch.com/2024/04/21/how-united-airlines-uses-ai-to-make-flying-the-friendly-skies-a-bit-easier), [Runway Girl](https://runwaygirlnetwork.com/2024/02/united-airlines-explains-every-flight-has-a-story-initiative/) |
| **United GenAI chat / "Get Me Close"** | Fully AI chat grounded in a knowledge base. Rebooks to nearby airports. Humans confirm crew legality. | CS | None published | Status [unverified] | [TechCrunch](https://techcrunch.com/2024/04/21/how-united-airlines-uses-ai-to-make-flying-the-friendly-skies-a-bit-easier) |
| **American HEAT** (2023) | Re-times hub arrivals and departures before storms using weather, loads, connections, gates, ATC and crew | Aircraft/Route, Orchestrator | About 1,000 cancellations avoided (self-reported) | Hub-specific; counterfactual disputed | [AA](https://news.aa.com/news/news-details/2023/Meet-HEAT-Americans-tool-to-manage-through-summer-storms-OPS-OTH-07/), [OMAAT](https://onemileatatime.com/news/american-airlines-heat-tool-flight-cancellations/) |
| **American Smart Gating** (2021) | Auto-assigns the nearest open gate | Aircraft/Route (ground) | DFW taxi time −20%; 1.4M gal fuel/yr | Normal operations only | [AA](https://news.aa.com/news/news-details/2024/Team-members-leverage-technology-to-support-customers-this-summer-OPS-OTH-05/default.aspx) |
| **American self-rebooking + AURA auto-reaccommodation** | Self-rebooking with vouchers on one screen; AURA predicts misconnects and rebooks automatically | CS | 200k self-rebooked in 2025 storms [secondary] | **Aug 2026 backlash:** rebooked passengers without consent and gave away seats of people who had arrived on time | [OAG](https://www.oag.com/blog/three-smart-ways-airlines-are-using-ai-to-improve-operations-in-august-2025), [InsideFlyer](https://www.insideflyer.com/posts/american-airlines-ai-rebooks-passengers-without-consent/), [Quartz](https://qz.com/american-airlines-ai-aura-rebooking-passengers-connecting-flights-081226) |
| **Delta Concierge** (CES 2025 → 2026) | In-app AI for rebooking, refunds/eCredits and bag tracking | CS | NPS +25 in IROPS [secondary, earnings call] | A bug **cancelled a return leg** after telling the passenger it was safe | [TechCrunch](https://techcrunch.com/2025/01/07/delta-air-lines-announces-an-ai-powered-assistant-in-its-mobile-app-and-free-onboard-youtube-premium-and-music-at-ces-2025), [View from the Wing](https://viewfromthewing.com/deltas-ai-told-a-passenger-her-flight-home-was-safe-then-canceled-it-and-demanded-double-to-rebook/) |
| **Southwest post-2022** | SkySolver rebranded "Crew Optimization" and upgraded with GE; early-indicator dashboards; Network Planning and NOC under one leader; "better integrated aircraft & crew recovery"; surge-protected phones; crew weather app | Scheduling, Orchestrator, Comms | Not public | Still sequential | [Southwest IR 2023](https://investors.southwest.com/news-events/press-releases/detail/172/southwest-airlines-plans-to-boost-operational-resiliency-to-enhance-support-for-employees-and-customers), [CNN](https://www.cnn.com/travel/article/southwest-airlines-meltdown-closer-look) |
| **Southwest + AWS** (Jun 17 2026) | Move to a "cloud-based, AI- and agent-enabled architecture" by 2028; AI agents across CX, ops and development; Kiro used by >2,700 devs | All | Some dev tasks "hours to minutes" | Crew-system replacement [secondary] | [PR Newswire](https://www.prnewswire.com/news-releases/southwest-airlines-partners-with-amazon-web-services-aws-to-accelerate-ai-capabilities-and-technology-modernization-302803222.html) |
| **Southwest ChatGPT plugin** (Oct 6 2026) | Shopping and booking inside ChatGPT | CS (future) | — | No rebooking | [Southwest IR](https://investors.southwest.com/news-events/press-releases/detail/1945/southwest-airlines-launches-first-of-its-kind-u-s-airline-plugin-in-chatgpt) |
| **Alaska + Airspace Intelligence "Flyways"** | AI route suggestions for dispatchers | Aircraft/Route | Dispatchers accepted about one-third; 5.3 min saved on 63% of flights; 480k gal fuel | Pilot ran in the COVID low-demand period | [Alaska](https://news.alaskaair.com/alaska-airlines/revolutionizing-more-efficient-sustainable-ways-to-fly-flywaysai/), [Fortune](https://fortune.com/2021/07/27/alaska-airlines-ai-flight-dispatch-airspace-intelligence) |
| **Lufthansa/Fraport/zeroG "seer"** (2025) | Computer-vision timestamps for every turnaround step | Ground ops, Orchestrator | Early stage | — | [Fraport](https://www.fraport.com/en/newsroom/press-releases/2025/q3/ai-supported-ground-processes--lufthansa--fraport--and-zerog-dri.html) |
| **Air France-KLM GenAI factory** | RAG assistants for aircraft damage, ground ops and CS | Maintenance | Dev 35% faster | No disruption metrics | [RCR](https://rcrwireless.com/20250728/industry-4-0/air-france-klm-ai-accenture-google-cloud) |
| **Air India AI.g** (Azure OpenAI) | GenAI virtual assistant | CS | 97% of sessions automated; ~4M queries | Not IROPS-specific | [Microsoft](https://www.microsoft.com/customers/story/19768-air-india-azure-open-ai-service) |
| **Emirates + OpenAI** (Nov 2025), **Ryanair + Google Cloud** (Aug 2026) | LLM agents for aircraft and crew assignment in disruptions; WeatherNext; dual-cloud failover | Orchestrator, Scheduling | Plans only | — | [eplaneai](https://www.eplaneai.com/news/emirates-collaborates-with-openai-to-integrate-ai-into-airline-operations), [Google](https://www.googlecloudpresscorner.com/2026-08-12-Ryanair-and-Google-Cloud-Announce-Five-Year-Data-and-AI-Partnership) |

## 3. Vendors

| Vendor / product | What it does | Maps to | Evidence | Source |
|---|---|---|---|---|
| **GE Aerospace Crew Optimization** (SkySolver lineage, used by Southwest) | Detects crew issues (legality, open pairings, misconnects). Generates multiple what-if solutions, **including full station closures**, weighing crew pay, hotels and meals. Side-by-side comparison. | Scheduling | Datasheet only; failed at Dec 2022 scale | [GE datasheet](https://www.geaerospace.com/sites/default/files/2024-02/network-operations-crew-operations-from-ge-aerospace-datasheet.pdf) |
| **Jeppesen Crew Tracking / Ops Control** | Alert monitor, rules engine, roster repair, MILP aircraft recovery solver, scenario manager with KPIs | Scheduling, Aircraft | SWISS case study | [Jeppesen](https://ww2.jeppesen.com/airline-crew-optimization-solutions/airline-crew-tracking/) |
| **Lufthansa Systems NetLine/Ops++ aiOCC** (2024) | Reinforcement-learning assistant that predicts delay risk across aircraft, rotation, passengers and crew. Each suggestion shows its resilience, buffer and propagated-delay impact. The controller decides. | Orchestrator, Aircraft | Live at Eurowings and THAI | [LH Systems](https://www.lhsystems.com/solutions/ai-other-services/netlineops-aiocc) |
| **Amadeus Schedule Recovery + Passenger Recovery** | Recommends delays, cancellations, swaps and slot changes; bulk re-accommodation with policy enforcement and simulation | Aircraft, CS | Air Canada case study | [Amadeus](https://amadeus.com/en/portfolio/airlines/passenger-recovery) |
| **Amadeus + Microsoft agentic AI report** (Jun 2026) | Voice rebooking agent "ready for production"; **Southwest and Icelandair "exploring AI decision support for operational planning"** | CS, Orchestrator | Amadeus-tested | [AFRAA](https://www.afraa.org/amadeus-report-identifies-opportunities-for-airlines-with-agentic-ai-and-recommends-first-steps-for-adoption/) |
| **Sabre IROPS Reaccommodation (+Plan3)** | ML re-protection by passenger priority | CS | 2× faster (2019 vendor claim) | [Sabre](https://www.sabre.com/?p=19024) |
| **CAE Crew Management** | AI-assisted crew candidate selection and legality (optimizer "up to 80% faster") | Scheduling | Conference abstract | [Halldale](https://www.halldale.com/articles/22826-cat-cae-equips-wizz-air-with-crew-management-software) |
| **IBS iFlight** | OCC early warnings; ">60% of disruption cost is crew-driven" [unverified] | Orchestrator, Scheduling | — | [IBS](https://www2.ibsplc.com/iflight-ai-virtual-launch-event-on-demand.html) |
| **Assaia ApronAI** | Computer-vision turnaround tracking | Ground ops | No delay numbers | [NVIDIA](https://developer.nvidia.com/blog/inception-spotlight-assaia-ai-ready-for-takeoff-at-kentucky-airport/) |
| **TA Connections StormX, API Global, Travelport Resolve, Switchfly** | Distressed-passenger and crew hotel portals; hotels adjust blocks and rates live; digital vouchers. **Southwest reportedly uses direct hard blocks.** | CS, Comms, Scheduling | Used by UA/AA/DL/AS [secondary] | [View from the Wing](https://viewfromthewing.com/how-airlines-book-hotels-for-distressed-passengers) |
| **FAA CDM / FSM / TFDM** | GDP slots, EDCTs, slot credit substitution; airlines feed schedule changes | Aircraft, Compliance | Institutional | [FAA JO 7210.655](https://www.faa.gov/documentLibrary/media/Notice/ND/N%20JO%207210.655.pdf) |

## 4. The integration gap (what nobody does well)
1. **Joint aircraft, crew, passenger, hotel and maintenance recovery.** Sequential recovery "misses dependencies"; under time pressure controllers accept the first feasible plan ([arXiv 2510.26831](https://arxiv.org/html/2510.26831v1)). Each vendor owns one slice. Southwest's own 2023 plan lists "better integrated aircraft and crew recovery" as unfinished.
2. **Hotel capacity is not an input to rebooking or crew recovery.** In Delta 2024, crews and passengers slept in airports because Atlanta hotels were full ([Wikipedia](https://en.wikipedia.org/wiki/2024_Delta_Air_Lines_disruption)). Our MCI shortfall is 1,128 rooms.
3. **No communication fabric.** Nothing produces consistent messages for passengers, crew, vendors and the airport from one operational truth. Senate testimony on Southwest 2022 cited NOC, stations and crew scheduling not talking to each other ([Senate](https://www.commerce.senate.gov/services/files/AA8C8107-7E17-43BB-80EA-42D8AA9C4E60)).
4. **Compliance is checked after the fact.** No product turns DOT refund and commitment rules into live constraints with an audit trail. The $140M penalty was for notification, refund and customer-service failures ([DOT](https://www.transportation.gov/briefing-room/dot-penalizes-southwest-airlines-140-million-2022-holiday-meltdown)).
5. **Maintenance deadlines are not inside the recovery solver** [no source found showing it].
6. **No branching plan for escalation (GDP → GS → 12–36h closure).** GE only offers a station-closure what-if for crew.

## 5. Lessons learned and failure modes
- **Southwest Dec 2022.**
  - 16,900 flights cancelled and >2M passengers affected.
  - Crews waited **>5 h on hold** to reach scheduling, and some were assigned to flights already cancelled ([Wikipedia](https://en.wikipedia.org/wiki/2022_Southwest_Airlines_scheduling_crisis)).
  - The COO called crew scheduling "the last domino."
  - Losses were >$1.1B plus a $140M fine.
  - *Lesson:* the bottleneck was knowing where crew were and confirming it with them.
- **Delta/CrowdStrike Jul 2024.**
  - ~7,000 cancellations, 1.3M passengers, ~$550M cost.
  - The crew tracker was swamped by queued changes, and crews kept hitting legal limits.
  - *Lesson:* degrade gracefully, and be able to rebuild state from scratch.
- **Repeated IT single points of failure.** Alaska's data center failed in Oct 2025 ([ADN](https://www.adn.com/alaska-news/aviation/2025/10/23/alaska-airlines-says-an-it-outage-is-grounding-its-flights/)). An Amadeus outage forced Southwest into manual processing on Oct 9 2026, with >1,200 flights delayed ([Airways](https://airwaysmag.com/new-post/southwest-amadeus-outage)).
- **Over-autonomous customer actions.** AURA and Delta Concierge (see above). *Lesson:* irreversible actions need consent or human sign-off.
- **Overstated claims.** HEAT, ConnectionSaver and Concierge numbers are self-reported.
- **What works.** Advisory tools where the human decides (aiOCC; Flyways ~1/3 acceptance; Storytellers); narrow automations; self-service with vouchers.

## 6. Innovation opportunities
1. A shared operational state ("digital twin") owned by the Orchestrator.
2. Branching playbooks by stage (GDP → GS → closure) with trigger thresholds, applying HEAT's idea to a whole station.
3. A crew contact layer: push assignment, require acknowledgment, escalate when not acknowledged, and show a legality countdown.
4. Hotels as a hard constraint in rebooking. Rooms go to crew first, then vulnerable passengers. Use ground transport to nearby airports ("Get Me Close").
5. Autonomy tiers set by how reversible an action is. Avoid the AURA and Concierge failures.
6. One truth, many audiences: passengers, crew, vendors and the airport.
7. A Compliance agent that scores continuously, including a controllable vs. uncontrollable classification with evidence.
8. Maintenance "must-fly-by" deadlines fed into aircraft recovery.
9. A degraded mode: read-only operation from cached state, and manual checklists.
10. Show 2–3 costed options plus a plain-language rationale. Measure acceptance rate. Replay Dec 2022 as a benchmark.
