# STORMDESK: Our process (v1, 2026-10-27)

An initial version we can go back to and change. We build in small loops: map, build a little, test, show, adjust.

## The loop

| Step | What we do | Status |
|---|---|---|
| 1. Map the workflow | Storm timeline, who does what, who approves each action | v1 done; updating with the org-chart board (Director / Manager / Employees) |
| 2. Define the agents | 1 Orchestrator + specialists, one clear job each, a human approver for each | v1 done: 7 core agents + 2 sub-agents; Finance, Logistics, Legal proposed |
| 3. Prepare the data | Load class files, fix conflicts between them, create missing data | Done |
| 4. Set rules and scores | Safety rules in code; priority and risk score per flight; decision order | Done |
| 5. Build | Agent tools → agents → Orchestrator + approval gate → dashboard | Next |
| 6. Test | Replay the storm day with and without the system; measure the difference | Later |
| 7. Show and adjust | Present, get feedback, go back to step 1 | Every class |

## Ground rules
- Start small and group small tasks into bigger agents. We add an agent only when a test shows a gap.
- One Orchestrator, next to the COO. It proposes; it never approves.
- Every important action has a named human approver. Flying and airworthiness decisions stay human only.
- Safety rules are code, not AI opinion.
