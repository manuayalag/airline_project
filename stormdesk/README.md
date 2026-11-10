# STORMDESK prototype

STORMDESK is an agentic AI operations system for Southwest IROPS at MCI, built for the ID-701 class project. Design documents live one folder up: `IMPLEMENTATION_PLAN.md`, `ORG_WORKFLOW_MAP.md`, `AGENT_SPECS.md`, `AGENT_INTERACTIONS.md`; results in `CASE_RUN.md`, `SAFETY_AUDIT.md`, `EVALUATION.md`.

## Run it

```bash
cd stormdesk
pip install -e .[dev,live,sim,ui]               # pandas, ortools, simpy, streamlit, plotly, pyvis, anthropic, pytest
python -m stormdesk.data.build_db               # class files -> reconcile -> synthesize -> data/stormdesk.db
python -m stormdesk.agents.run                  # the storm: agents + solvers + gate + notes/briefs -> data/runs.db, ../CASE_RUN.md
streamlit run stormdesk/ui/app.py               # the app (Control Room, Agent Network, Decision Room, Inbox, Insights, ...)
python -m stormdesk.sim.storm_sim --seeds 50    # STORMDESK vs. reactive NOC -> ../EVALUATION.md, reports/evaluation.csv
python -m stormdesk.safety.audit                # safety and reliability audit -> ../SAFETY_AUDIT.md
python -m stormdesk.workflow.render             # workflow catalog -> ../ORG_WORKFLOW_MAP.md
python -m pytest                                # 71 tests (+1 live-network test: STORMDESK_LIVE_TESTS=1)
```

Live Claude for the agent notes: put `ANTHROPIC_API_KEY` in `stormdesk/.env` (git-ignored) and run
`STORMDESK_LLM=record python -m stormdesk.agents.run`. Every answer is saved as a fixture; `STORMDESK_LLM_BUDGET_USD`
caps the spend per process. Without credit or network the system runs in degraded mode (notes from the code).

## What is where

| Path | What |
|---|---|
| `stormdesk/carriers/` | Carrier packs. `southwest/pack.py`: fleet, bases, policies, playbook thresholds, unions, costs, systems. `template/`: a fictional second airline |
| `stormdesk/config.py` | Paths and calendar; reads the active pack (`STORMDESK_CARRIER`, default `southwest`) |
| `stormdesk/data/` | Class-file loaders, reconciliation (conflict log), synthetic data, database build |
| `stormdesk/rules/` | Part 117 tables and the safety kernel (crew, maintenance, minors, tarmac, notification, refunds, hotels, lightning) |
| `stormdesk/scoring/` | Flight priority (FPS), risk (FRS), quadrant, plan compliance (PCS) |
| `stormdesk/solvers/` | OR-Tools: integrated aircraft + crew recovery, passenger re-accommodation, hotel allocation, Thursday first wave |
| `stormdesk/workflow/` | Catalog (agents, roles, levels, stages, 56 tasks), Approval Gate + Audit, map renderer |
| `stormdesk/scenario/case.py` | The keynote storm replayed through the workflow and the gate (human approvals simulated) |
| `stormdesk/agents/` | Agent runtime (notes, COO briefs, faithfulness check, degraded mode), Passenger Assistant + red team, run CLI |
| `stormdesk/llm/provider.py` | Recorded / live Claude (structured output, caching, refusal fallback, budget guard, cost accounting) |
| `stormdesk/core/store.py` | Run store: steps, agent messages, snapshots, audit, LLM calls, notes, briefs |
| `stormdesk/sim/storm_sim.py` | SimPy Monte Carlo: STORMDESK vs. reactive NOC, risk-aversion calibration |
| `stormdesk/safety/audit.py` | The Week 10 audit (11 checks) |
| `stormdesk/scale/hierarchy.py` | Network + station orchestrators, single-writer arbitration (Week 14) |
| `stormdesk/ui/` | Streamlit app, agent graph, screenshot tool (`python -m stormdesk.ui.snap`) |
| `prompts/` | System prompts for the 7 agents + the customer policy file |
| `reports/` | Generated: scorecard, conflicts, data dictionary, evaluation CSVs, screenshots |

## Modes
- **Degraded (default without credit):** decisions by code; agent notes and briefs from templates over the same facts.
- **Recorded:** agent notes replayed from `fixtures/llm/` (free, deterministic).
- **Live / record:** Claude Opus 5.5 writes the notes and briefs; every number is checked against the facts.
- **Date basis:** `config.DATASET_DATE_MODE` controls how the dataset's dates are read (`shift_to_storm_day` default).
