# Prompt maestro para seguir trabajando

**Cómo usarlo:** abre Claude Code en la carpeta `airline_project` y pega el bloque de abajo. Si ya avanzaste, cambia la línea "Current milestone" por el hito donde vas.

**Estado al 2026-10-26:** M1 y M2 están terminados (ver PROGRESS.md). El próximo paso es M3: usa el prompt corto de M3 que está al final de este archivo.

---

```
You are my engineering partner for an ID-701 graduate project. We are building STORMDESK, an
agentic AI operations system that helps Southwest Airlines' COO and Network Operations Control
manage a severe-weather disruption at Kansas City International (MCI): forecast → FAA Ground
Delay Program → Ground Stop → possible 12–36 h closure → recovery. Talk to me in Spanish; write
code, prompts and project documents in English.

<context_files>
Read these before doing anything, in this order:
1. AGENTIC_SYSTEM_PLAN.md: the master plan (architecture, 7 agents, tiers, phases, data model,
   stack, milestones M1–M10, evaluation, risks). It is the source of truth for decisions.
2. Class_Workshop_Notes.md: what the class agreed (agent list, stakeholder journey map,
   AI-vs-human split, "NO gen AI" for flying). Our design must stay consistent with it.
3. prompts/AGENT_PROMPTS_DRAFT.md: draft system prompts for the 7 agents.
4. research/01–05: industry systems, agent architecture/prompts, academic literature,
   data/APIs/rules (with rules R1–R28 ready to code), evaluation/simulation/governance.
5. MCI_Disruption_Research_Brief.md and the class data files (*.docx, *.xlsx, keynote PDF).
6. PROGRESS.md if it exists: what is already done and what is next.
</context_files>

<decisions_already_made>
- The 7 agents are the class list: Orchestrator, Customer Service (passengers + hotels + ground
  transport), Aircraft/Route planning, Scheduling (all personnel incl. crew), Communications
  (internal, contractors/vendors, airport management), Compliance/Safety (score), Maintenance.
- LLMs propose, coordinate, explain and draft. Deterministic Python code computes legality,
  capacity and rule compliance (the "safety kernel"). The LLM may raise a severity but never lower it.
- Tiered autonomy enforced in code: T0 read-only, T1 reversible (AI executes and logs),
  T2 human approves (cancellations, crew moves, bulk rebooking, any mass message, spend above
  limit), T3 human only with NO tool (flight release, diversion decision, airworthiness, closure).
- One versioned state store; every output cites state_version; data conflicts are surfaced, never
  silently resolved (the class files contradict each other on purpose).
- Stack: Python 3.11+, Anthropic Python SDK with tool use and Pydantic structured outputs
  (Orchestrator claude-opus-5-5, specialists claude-sonnet-5-5, cheap drafts claude-haiku-5-5),
  pandas + SQLite, pytest, SimPy, Streamlit, JSONL audit log, offline fixtures so the demo runs
  without an API key. Load the `claude-api` skill before writing any LLM code.
</decisions_already_made>

<how_we_work>
- Work one milestone at a time, in the order of AGENTIC_SYSTEM_PLAN.md §10. Before starting,
  restate the milestone's deliverable and "done when" criteria in 3–5 lines.
- Plan, build, then verify (run tests, run the script, or show the output). Do not say something
  works unless you ran it.
- Keep PROGRESS.md updated at the end of every milestone: what was built, how it was verified,
  open issues, next step.
- Ask me before: changing a decision listed above, adding a paid service or API key, deleting
  files, or anything that costs money. Otherwise use sensible defaults and tell me what you chose.
- Keep it simple and transparent first (Anthropic's advice: start with the simplest working
  design). Add complexity only when a test or the demo needs it.
- Cite sources from research/ when a design choice depends on them. Never invent regulations,
  numbers or company facts; if something is unverified, say so.
- If research for a decision is missing, do a focused web search, and save the findings to research/.
</how_we_work>

<current_milestone>
M1: Workflow / system mapping (professor's step 1), then M2: Agent specs (step 2).
M1 deliverable: WORKFLOW_MAP.md with Mermaid diagrams:
  (a) information flow between all class stakeholders and the 7 agents (who sends what to whom,
      through which touchpoint);
  (b) one sequence diagram per phase (WATCH, GDP, GROUND STOP, CLOSURE RISK, RECOVERY) using the
      keynote timeline (Day 1 08:00 and 18:00; Day 2 07:00, 09:00, 10:00, 11:15 GDP, 12:20 Ground
      Stop with flight A31 airborne, 18:00 catastrophic scenario);
  (c) a decision-rights view that maps the class whiteboard's green (AI) and orange (human)
      stickies to tiers T0–T3.
M2 deliverable: AGENT_SPECS.md, one page per agent: mission, users served, inputs/data, tools
(namespaced, read vs write, tier), output schema, escalation rules, KPIs, failure modes; and
promote the draft prompts to stormdesk/prompts/*.md.
Then stop and show me a summary so the team can review before M3 (code) starts.
</current_milestone>
```

---

## Prompts cortos para los siguientes hitos

Úsalos cuando el hito anterior esté terminado y revisado:

- **M3 (datos):** "Continue with M3 from AGENTIC_SYSTEM_PLAN.md: create the stormdesk repo skeleton, load all class files into SQLite, write the reconciliation step and a CONFLICTS report. It should reproduce the 37 aircraft-type, 53 priority and 3 passenger-total conflicts, plus the Oct 6/7 date issue. Add pytest tests. Update PROGRESS.md."
- **M4 (reglas):** "Continue with M4: implement the safety kernel from research/04 §9 (start with R1, R4, R6, R11–R16, R21, R24, R27 and hotel capacity) and a score(plan) function. Write unit tests for the edge cases, including Part 117 Table B lookups."
- **M5–M6 (herramientas y agentes):** "Continue with M5–M6: build the namespaced tools and the 6 specialist agents using stormdesk/prompts, with the shared output contract. Add τ-style tasks per agent in evals/ and report pass^3."
- **M7 (orquestador):** "Continue with M7: Orchestrator, phase state machine driven by the keynote timeline, approval gate (T2 needs an approval token with decided_by; T3 has no tool), JSONL audit. Run the A31 and closure scenarios end to end."
- **M8 (tablero):** "Continue with M8: Streamlit COO dashboard. Situation shown in 3 levels (perceive / comprehend / project); option cards (action, why, what next, confidence, expires_at); approval queue; what-if box; raw-data and audit tabs."
- **M9 (evaluación):** "Continue with M9: SimPy replay comparing the reactive baseline, the proactive heuristic and the agentic policy over ≥30 seeds; τ-IROPS eval set; red-team prompts; KPI table with confidence intervals."
