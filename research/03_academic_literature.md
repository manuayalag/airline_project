# 03: Academic and operations-research literature

*Research subagent report, 2026-10-26. Tags: **[V]** = verified on the cited page; **[V-abs]** = verified from the abstract or catalog only; **[UNVERIFIED]** = check before citing.*

## 1. Airline disruption management and integrated recovery
- **Clausen, Larsen, Larsen & Rezanova (2010)**, "Disruption management in the airline industry", *Computers & OR* 37:809–821. https://orbit.dtu.dk/en/publications/disruption-management-in-the-airline-industry-concepts-models-and/
  - The standard survey of aircraft, crew, passenger and integrated recovery.
  - No single tool integrates all three, and commercial tools lag behind what OCCs need.
  - *Use:* justify separate agents plus an orchestrator to reconcile them.
- **Kohl et al. (2007)**, "Airline disruption management—Perspectives, experiences and outlook", *JATM* 13(3). https://ideas.repec.org/a/eee/jaitra/v13y2007i3p149-162.html
  - OCC roles and the first multi-resource decision-support prototype (DESCARTES [UNVERIFIED]).
  - *Use:* each OCC desk maps to one of our agents.
- **Petersen et al. (2012)**, "An optimization approach to airline integrated recovery", *Transportation Science* 46(4). https://ideas.repec.org/a/inm/ortrsc/v46y2012i4p482-500.html
  - The first fully integrated computational study (flights, aircraft, crew, passengers) using Benders decomposition on about 800 daily flights.
  - Integrated beats sequential. Larger instances struggle to finish within 30 minutes.
- **Bratu & Barnhart (2006)**, *J. Scheduling* 9. https://iaorifors.com/paper/58034
  - Minimizes operating cost plus passenger delay cost in an OCC simulator.
  - Cuts passenger delay without raising operating cost.
  - *Use:* passenger cost gets a vote in the Orchestrator's objective.
- **Su et al. (2021)**, "Airline Disruption Management: A Review of Models and Solution Methods", *Engineering* 7(4). https://www.engineering.org.cn/engi/EN/10.1016/j.eng.2020.08.021 [V]
  - Models: arc-based time-space MIPs suit airport closures; crew problems use set partitioning with column generation.
  - Runtimes: 1,434 flights with a 10-hour closure took about 1,838 s; Vink's heuristic takes about 22 s with a 6% gap; Abdelghany's greedy takes about 36 s for 1,100 flights; **Maher's point-to-point model (262 flights) takes 427 s**. Point-to-point networks like Southwest's are the relevant case.
- **Hassan, Santos & Vink (2021)**, *C&OR* 127:105137 (open access). https://research.tudelft.nl/en/publications/airline-disruption-management-a-literature-review-and-practical-c
  - Practical challenges: data latency, time pressure, and whether controllers accept the output.
- **Hu et al. (2024)**, *Digital Transportation and Safety* 3(4). https://www.maxapress.com/article/doi/10.48130/dts-0024-0022
  - Integrated recovery grew from under 10% to over 40% of studies.
- **Wu et al. (2024)**, arXiv:2401.04866. https://arxiv.org/abs/2401.04866
  - Recovery strategies: cruise speed, flexible maintenance, multimodal transport, passenger-centric recovery.
  - Open gaps: real-time recovery and human factors.
- **AIRS: Rodrigues et al. (2025)**, arXiv:2510.26831. https://arxiv.org/abs/2510.26831 [V]
  - A time-space MILP covering aircraft and crew, with crew legality, maintenance windows and slots built in. A companion **AIRS.PaxR** module re-accommodates passengers (greedy plus evolutionary search).
  - Tested on 35 airports, 85 aircraft and 608 flights. Solves in about 552–568 s against a 10-minute target. PaxR cuts cost by 12–52%.
  - **It has no LLM.** It is the blueprint for our solver tool.
- **de Bruin et al. (2025, with KLM)**, arXiv:2505.04274. https://arxiv.org/abs/2505.04274
  - Simulated annealing recovers fleet and crew together in **under 30 s**, with 40% lower cost than naive delay propagation.
  - *Use:* the fast fallback heuristic.
- **Lin et al. (2026)**, arXiv:2606.19332. Sparse-dense flight-copy recovery with Benders decomposition.
- **Large-scale crew recovery with MIP + ML (*Transportation Science* 2026)**, DOI 10.1287/trsc.2025.0105. https://pubsonline.informs.org/doi/fpi/10.1287/trsc.2025.0105
  - ML learned from past disruptions shrinks the MIP. Tested at more than 2,800 daily flights, with "tens of millions $/yr" in savings.
  - *Use:* template for the Scheduling agent.
- **Southwest, Dec 2022.** SkySolver was overwhelmed (https://www.texasstandard.org/stories/southwest-airlines-breakdown-technology-skysolver-software/).
  - *Use:* design for graceful degradation, with a fallback heuristic when the solver times out.

## 2. Multi-agent systems for airline operations control (most relevant)

**MASDIMA: Castro, Rocha & Oliveira**, *A New Approach for Disruption Management in Airline Operations Control*, Springer 2014. Links: https://liacc.fe.up.pt/project/masdima-multi-agent-system-for-disruption-management ; summary https://masdima.pt/home/2020/04/19/a-new-approach-to-disruption-management-in-airline-operations-control-summary/

**Problem it addresses:** disruptions hit three dimensions: aircraft, crew and passengers. The passenger dimension is usually neglected.

**Architecture:**
- **A/C Manager, Crew Manager and Pax Manager** each find their best local solution and cooperate.
- **Two negotiation levels:**
  - between the managers, to reach an integrated solution;
  - between each manager and its specialist solver agents (heuristic, AI and OR), which compete.
- A **Supervisor** picks the integrated solution "according to the global interest" through **Generic Q-Negotiation (GQN)**.
- GQN: multi-attribute, multi-round, with qualitative per-attribute feedback and Q-learning [mechanics UNVERIFIED].

**Utility and human role:**
- Cost includes **passenger "quality costs"**, a dissatisfaction proxy.
- The Supervisor interacts with the **human, who approves**. The system learns the human's preferences.

**Results:**
- One month of TAP Portugal data: costs fell **17–58%** (aircraft and crew) and **13–48%** (with passengers).
- It beat both the human operators and the sequential approach (ITSC 2012, https://trid.trb.org/View/1353813).
- Irregular operations cost 2–3% of annual revenue, and better recovery could save at least 20%.

**Mapping to our system:**
- A/C Manager → Aircraft/Route
- Crew Manager → Scheduling
- Pax Manager → Customer Service
- Supervisor → Orchestrator (plus a human)
- Specialists → tools
- **We add** Compliance/Safety, Maintenance, Communications and LLM reasoning.

**Bouarfa, Müller & Blom (2018)**, *JATM* 71. https://research.tudelft.nl/en/publications/evaluation-of-a-multi-agent-system-approach-to-airline-disruption/
- MASDIMA found the optimum **significantly faster** than the human-run policies.
- Two risks: **loss of experience**, and **higher workload for the remaining staff**, who become less practised in exceptional situations.
- *Use:* the human-factors argument for human-in-the-loop.

**Reis, Rocha & Castro.** A multi-agent market in which airlines lease aircraft and crew from each other (https://repositorio-aberto.up.pt/handle/10216/76287). This is the future "interline partner" tool.

## 3. Reinforcement learning and ML
- **Ding et al. (2023)**, *TR-E* 179:103295. https://buaa.globalimpact.cn/en/publications/towards-efficient-airline-disruption-recovery-with-reinforcement-/
  - A PPO agent picks the VNS moves and stays **within 1.5% of CPLEX** while running much faster.
  - *Use:* a hybrid where RL guides the search and the optimizer guarantees feasibility.
- **Wang et al. (2025)**, *Transport Policy* 160. End-to-end attention-based deep RL for integrated recovery; the instances are synthetic.
- Q-learning and DDQN for aircraft recovery: Lee 2022 and RLEM 2024. **No MARL work recovers aircraft, crew and passengers jointly. That is a research gap.**
- **GDP prediction: Mukherjee, Grabbe & Sridhar (2014)**, AIAA 2014-2713. https://ntrs.nasa.gov/citations/20180004217
  - Logistic regression predicts GDP hours from weather plus scheduled demand.
  - *Use:* P(GDP) and P(GS) per hour at MCI.
- **MIT Lincoln Lab CIWS and RAPT.** https://archive.ll.mit.edu/publications/technotes/RAPT.html
  - RAPT rates each departure route **red, yellow, dark green or green** up to about 30 minutes ahead.
  - *Use:* a probabilistic, color-coded route status.
- **Delay propagation:**
  - Pyrgiotis, Malone & Odoni (2013), the AND model (https://trid.trb.org/view/1245698).
  - The STPN graph neural network (https://arxiv.org/abs/2207.06959).
  - **FlightSense (2026)**, arXiv:2605.07364 (https://arxiv.org/abs/2605.07364): adding **tail-rotation chain** features raised AUC from 0.732 to 0.875; adding weather raised it to 0.879.
  - *Use:* the rotation chain is the most useful single feature.

## 4. LLM agents for operations and decision support
- **No peer-reviewed paper has LLM agents *solving* airline recovery.** Where LLMs appear, they wrap solvers.
- **CHATATC (2024)**, arXiv:2402.14850. https://arxiv.org/abs/2402.14850
  - An LLM trained on more than 80,000 GDP records explains GDP history. It **fails on superlative questions**, and it is deliberately limited to non-safety uses.
- **LeRAAT (2025)**, arXiv:2503.16477. https://arxiv.org/abs/2503.16477
  - RAG over manuals, FAA directives and SOPs, plus live data.
  - *Use:* the Compliance agent cites the regulation behind each finding.
- **OptiGuide (Microsoft 2023)**, arXiv:2307.03875. https://arxiv.org/abs/2307.03875
  - The LLM turns a what-if question into changes to the optimization model, runs the solver and explains the result. Proprietary data never reaches the LLM.
  - **Core pattern for our Orchestrator:** "what if MCI closes until 06:00?"
- **OptiMUS**, arXiv:2310.06116. An LLM formulates and debugs MILPs.
- **ORAgentBench (2026)**, arXiv:2606.19787. https://arxiv.org/abs/2606.19787
  - The best agent passes only **35.5%** of end-to-end operations-research tasks (20.6% of the hard ones). Failures come from missed operational rules and weak feasibility checks.
  - **So: no LLM-written models at runtime.** Use pre-validated solver templates plus an external feasibility check.
- **τ-bench (2024)**, arXiv:2406.12045. An airline customer-service domain with policies and tools. gpt-4o scored pass^1 = 35.2% on airline tasks.
  - *Use:* τ-style tests and pass^k for the Customer Service agent.
- **ALAS (2025)**, arXiv:2505.12501. Role agents with persistent state and **local compensation instead of global replanning**.
- **"Replan, Repair, or Edit?" (2026)**, arXiv:2609.19654. An LLM plus the Z3 solver does best; hierarchical repair keeps the plan stable.
- **Emergency response:**
  - WildfireGPT, arXiv:2504.17200.
  - DisasTeller, arXiv:2411.01511.
  - Multi-agent beat single-agent in 348 IT incident trials (arXiv:2511.15755).
- **Supply chain:**
  - LLM consensus to dampen the bullwhip effect (arXiv:2411.10184).
  - LLM detection of disruption signals, F1 0.96–0.99 (arXiv:2601.09680).

## 5. CDM and human–automation teaming
- **FAA CDM for GDPs (Ball, Vossen; NEXTOR).** https://nextor.umd.edu/files/2019/02/2001_AAC_Ball-22s0et2.pdf
  - Three steps: Ration-by-Schedule, then **airline substitution and cancellation** within its slots, then compression.
  - **Our GDP lever:** give slots to the flights that matter most for crew legality, connections and load, and release unused slots early.
- **EUROCONTROL A-CDM manual v5.0.** TOBT and TSAT milestones, built on shared information. *Use:* a single source of truth.
- **Parasuraman, Sheridan & Wickens (2000).** Four functions (acquisition, analysis, decision, action), each with its own level of automation.
- **Endsley (1995).** Situation awareness at three levels: perception, comprehension, projection. It shapes the dashboard.
- **Lee & See (2004).** Trust calibration: show confidence and track whether overrides turned out right.
- **Human–AI teaming preprint (2025).** Always offer an unfiltered raw-data view (https://www.preprints.org/manuscript/202501.0974).

## 6. Recommended hybrid architecture (from the literature)
1. **Event and state layer (deterministic).** Weather in RAPT-style probabilities, FAA advisories, and airline data in **one versioned state store**.
2. **Prediction services (ML, not LLM).** P(GDP), P(GS) and P(closure) per hour, plus delay propagation using rotation-chain features.
3. **Optimization tools.** Pre-validated templates only; agents never author models at runtime.
   - Aircraft: time-space MILP (AIRS-style), with simulated annealing as a fast fallback.
   - Crew: set partitioning with ML-reduced search.
   - Passengers: PaxR-style heuristic plus a policy engine.
   - Maintenance: constraint checks.
   - Time budgets: about 10 minutes for an integrated plan, under 30 s for a what-if.
4. **Rules layer (hard gate).** Crew legality, maintenance limits and the tarmac rule. The Compliance **score** is computed from these deterministic checks; the LLM explains it with citations (LeRAAT). Plans that violate a rule are rejected before any human sees them.
5. **LLM agent layer.**
   - Specialists act as MASDIMA "managers": each turns solver output into a proposal with a **utility vector**.
   - The Orchestrator acts as the "Supervisor": it negotiates with per-attribute feedback, keeps a **Pareto set of 2–4 options**, and runs OptiGuide-style what-ifs.
   - Communications drafts messages from the approved plan only.
6. **Human-in-the-loop layer.**
   - Automation by function (Parasuraman): info is automatic, decisions are recommended, and cancellations, holds and diversions need human approval.
   - The dashboard follows Endsley's three SA levels and shows confidence.
   - The system learns human preferences.
7. **Escalation by phase:**
   - GDP: slot substitution.
   - GS: hold or swap.
   - Closure: proactive pre-cancellation and repositioning once P(closure) passes a threshold the human sets.

## 7. Metrics in the literature
- Delay minutes, per aircraft and per passenger arrival.
- Cancellations.
- Disrupted passengers.
- Total cost including passenger "quality cost".
- Time to solution.
- Optimality gap.
- Recovery time.
- Infeasibilities (crew legality, maintenance).
- Slot utilization.
- **Plan stability** (number of changes).
- Utility per dimension.
- pass^k.
- AUC and MAE for predictions.
- Human factors: decision time, workload, SA, over- or under-reliance.
- Regulatory exposure.

## 8. Innovation ideas grounded in research
1. **MASDIMA 2.0.** LLM negotiation over solver-backed proposals, presented as a Pareto front. No published work does this.
2. **Probabilistic, proactive escalation.** Hourly P(GDP), P(GS) and P(closure) plus RAPT colors trigger pre-cancellation.
3. **Crew recovery that learns from past storms.** ML-reduced MIP with warm starts, and an automatic fallback to the <30 s heuristic. This answers SkySolver's December 2022 overload.
4. **GDP slot-substitution copilot.** Ranks flights by rotation-chain delay, crew-legality margin and connection value.
5. **Calibrated adaptive automation.** Levels set per function, an SA dashboard, pass^k stress tests, and scheduled "human practice" approvals to counter skill loss.
