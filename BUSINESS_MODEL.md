# STORMDESK — Business model, operational plan and monetization (Week 13)

*Draft v1, 2026-10-28. Numbers from the simulation are model results on class and synthetic data; everything marked HYPOTHESIS must be validated with Southwest before it is quoted. Sources: [EVALUATION.md](EVALUATION.md), [research/06](research/06_airline_irops_process_benchmark.md), [IMPLEMENTATION_PLAN.md](IMPLEMENTATION_PLAN.md).*

## 1. The offer in one paragraph
STORMDESK is a decision layer for the airline's operations control center. When weather or an FAA program hits a station, it plans maintenance, aircraft, crews, passengers and hotels in one cycle, checks every plan against the safety and customer rules, and gives the COO two or three costed options with the time each one expires. People approve every action that matters; flight release, airworthiness and fatigue stay human-only. It works with the systems the airline already runs (for Southwest: Amadeus Altéa for passengers, GE Crew Optimization for crews) instead of replacing them.

## 2. Customer and problem
| | |
|---|---|
| **First customer** | Southwest Airlines (core + Southwest pack) |
| **Buyer** | COO organization (the COO is Accountable Executive for safety and security) |
| **Daily user** | NOC duty director; directors who approve (crew scheduling, maintenance control, customer support) |
| **Pain, in their own words** | "Better integrated aircraft and crew recovery" is still on Southwest's 2023 resiliency list |
| **Cost of the pain** | Dec 2022: over $1.1B in losses plus a $140M DOT penalty for notification, refund and customer-service failures (research/01) |
| **Timing** | Southwest is moving to an AI- and agent-enabled architecture with AWS by 2028 |

## 3. Value, measured in the simulation
50 simulated storm days at MCI, same storms for both policies (EVALUATION.md):

| Per storm day at one station | Reactive NOC | STORMDESK | Change |
|---|---|---|---|
| Late cancellations (passengers at the airport) | 9.4 | 6.1 | −35% |
| Minors and wheelchair passengers without a seat | 126.8 | 0 | −100% |
| Crew members without a room | 53.6 | 0 | −100% |
| Thursday first-wave departures uncovered | 8.5 | 0 | −100% |
| Passenger delay hours | 4,515 | 2,880 | −36% |
| Delay and crew-hotel cost, **cancellations not priced** (delay minutes at the A4A block-minute rate, crew hotels, passenger time) | $416,817 | $271,805 | −$145,012 |
| Departures cancelled | 25.8 | 30.9 | **+20%** |
| Passengers without a seat the same day | 3,490 | 3,579 | **+3%** |

**What we can honestly claim:** fewer late cancellations, vulnerable passengers and crews always covered, tomorrow protected, fewer delay hours, lower delay and crew-hotel cost. **What we must say up front:** STORMDESK cancels more, earlier, and a false "extension likely" signal costs flights. The risk-aversion dial lets the COO choose the point.

> **Warning (2026-12-01).** The $145,012 is not a total saving: the model prices no cancellation (refunds, rebooking, lost revenue) and STORMDESK cancels 20% more. It disappears if each extra cancellation costs more than about $28,300; with every fare on the extra cancellations refunded (synthetic fares, ASSUMPTION), about $21,400 a day would remain. Do not quote the annual value below until a cancellation cost is added.

### Annual value (illustrative)
| Assumption (HYPOTHESIS) | Low | Mid | High |
|---|---|---|---|
| Severe disruption days per year at one large station | 5 | 10 | 20 |
| Modeled saving per day (from the simulation) | $145,012 | $145,012 | $145,012 |
| **Modeled saving per station per year** | **$0.7M** | **$1.5M** | **$2.9M** |

The disruption-day count and the transfer of a one-station model to real operations are the two biggest unknowns; P1 (replay real Southwest days from public BTS data) exists to replace them with measured numbers.

## 4. Monetization (HYPOTHESES to test with the buyer)
| Model | How it works | Why it might fit Southwest | Risk |
|---|---|---|---|
| **Paid pilot, value share** | Fixed pilot fee for shadow mode + advisory pilot at MCI; a share of the measured savings (e.g. 10-20%) if targets are met | Low risk for the buyer; aligns price with proof | Measuring savings needs agreed baselines |
| **Per-station subscription** | Annual fee per station in IROPS scope | Simple to budget; grows with coverage | Price anchoring without market data |
| **Network license** | Annual license for all stations + carrier pack maintenance | Fits a large carrier after the pilot | Long sales cycle |

Recommended path: paid pilot with a value-share option, then a network license. No price is quoted until P2 discovery.

## 5. Costs to run
| Item | Basis |
|---|---|
| Language model | Estimated $3-6 per full storm run on Claude Opus 5.5 (plan §10; to be measured once API credit is available). Recorded and degraded modes cost nothing. |
| Compute | Solvers run in seconds on one machine; the simulation of 50 storm days runs in minutes |
| People (startup) | Founder now (product + engineering); then an operations-research engineer, an integration engineer and an airline-operations advisor for the pilot |
| Compliance work expected by airline IT (HYPOTHESIS) | Security review, data-handling agreement, audit trail (exists), degraded mode (exists) |

## 6. Operational plan
| Phase | What we deliver | Exit criterion |
|---|---|---|
| P0 (now – Demo Day) | Working prototype, safety audit, simulation | Demo Day |
| P1 (6-8 weeks) | Replay of real Southwest MCI storm days from public data (BTS, FAA advisories, NWS archives) | Same direction of results on 5+ real days |
| P2 (2-3 months) | NDA, anonymized ops data, contracts; NOC interviews; validated playbook thresholds and approvers | Signed data access |
| P3 (3 months) | Shadow mode in the NOC: recommends, nobody acts | Reviewers judge recommendations useful in an agreed share of cycles |
| P4 (3-6 months) | Advisory pilot at MCI with approvals in the dashboard; read-only integrations, few low-risk writes | Measured gain vs. the same months without the system |
| P5 | Network-wide; second carrier pack | Contract |

**Support model during IROPS (HYPOTHESIS):** on-call engineer during declared disruption levels 1-4; degraded mode means an outage of the language model never stops the decision cycle.

## 7. Competition and differentiation
Vendors each own one slice (crew recovery, passenger re-accommodation, schedule recovery); airlines built point tools (United ConnectionSaver, American HEAT). STORMDESK's difference is the integration: one cycle over maintenance, aircraft, crew, passengers and hotels, rules checked in code before a human sees a plan, and an approval layer with an audit trail. Customer-facing AI that acted without consent (American's AURA, Delta Concierge) is the failure we design against.

## 8. Risks
| Risk | Mitigation |
|---|---|
| Results do not transfer from the model to real operations | P1 real-day replays before any sales claim |
| Integration with Altéa / crew tool is slow | Read-only first; the decision layer works on exports |
| Over-cancellation hurts passengers | Risk-aversion dial; false-alarm cost shown on every recommendation |
| Labor relations | Crew moves stay human-approved; unions consulted in P2 |
