# 02: Agent architecture, frameworks and prompt patterns

*Research subagent report, 2026-10-26. **[unverified]** = secondary or from memory.*

## 1. Anthropic guidance

### "Building effective agents"
Source: https://www.anthropic.com/engineering/building-effective-agents

**Workflows vs. agents.** A workflow follows predefined code paths. An agent lets the LLM steer itself. Start simple.

| Pattern | Use in our system |
|---|---|
| Prompt chaining | Phase pipeline: detect → assess → plan → approve |
| Routing | Event types: crew timeout, hotel shortfall, maintenance deadline |
| Parallelization | Specialists assess impact at the same time |
| **Orchestrator-workers** | Our core pattern |
| Evaluator-optimizer | Compliance scores the plan and sends it back for revision |

- Make planning visible.
- Invest in the agent-computer interface: tool docs with examples and boundaries.
- Poka-yoke tool arguments so mistakes are hard to make.
- Frameworks can hide prompts, so understand what they do underneath.

### "How we built our multi-agent research system"
Source: https://www.anthropic.com/engineering/multi-agent-research-system

**What it is.**
- The lead agent plans, saves the plan to memory, spawns parallel subagents and synthesizes their results.
- Opus lead + Sonnet subagents beat single-agent Opus by 90.2%.
- Token cost: about 4× chat, multi-agent about **15×**. That is justified only for high-value work.

**How to delegate and scale.**
- Each subagent needs an objective, an output format, its tools and sources, and clear boundaries.
- Scale effort to complexity with numeric rules.

**Failure modes they saw.**
- 50 subagents spawned for a simple query.
- Endless searching.
- Duplicated work.
- Not stopping when done.

**Reliability.** Resume from checkpoints and trace everything.

**Evaluation.** About 20 queries are enough to start. Use an LLM-judge rubric (0–1 plus pass/fail) and grade the end state.

**Lead prompt.** The published lead prompt (https://github.com/anthropics/claude-cookbooks/blob/main/patterns/agents/prompts/research_lead_agent.md) has these sections:
- an untagged role line
- `<research_process>`
- `<subagent_count_guidelines>`
- `<delegation_instructions>`
- `<answer_formatting>`
- `<use_parallel_tool_calls>`
- `<important_guidelines>`

Lines worth borrowing:
- "Never create more than 20 subagents unless strictly necessary."
- "STOP FURTHER RESEARCH" when returns diminish.
- "NEVER create a subagent to generate the final report."

### Context engineering
Source: https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents
- Aim for the "smallest set of high-signal tokens".
- Write the system prompt at the right altitude.
- Use XML or Markdown sections.
- Start minimal and add rules only after you see a failure.
- Bloated tool sets are a common failure.
- Use diverse canonical examples.
- Retrieve just in time: keep IDs in context and fetch details with tools.
- For long tasks, use compaction, structured notes (an external memory file) and subagents with clean contexts.

### Writing tools for agents
Source: https://www.anthropic.com/engineering/writing-tools-for-agents
- Few purpose-built tools, not one wrapper per endpoint. Example: `crew_check_legality`.
- Namespaces: `crew_*`, `pax_*`, `mx_*`.
- Return high-signal output with human-readable names and concise/detailed modes.
- Paginate, filter or truncate large results.
- Write actionable error messages.
- Use unambiguous parameter names and strict data models.
- Evaluate and iterate.

### Claude prompting best practices
Source: https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices
- Write for a "brilliant new employee" who doesn't know your context.
- Give the reason behind every rule. Claude generalizes from the reason.
- Include 3–5 examples in `<example>` tags.
- Use XML tags to separate parts of the prompt.
- Add a one-line role.
- Put long data first and the question last (up to 30% better).
- Keep structured state as JSON and progress notes as text.
- `<do_not_act_before_instructions>` suits decision support.
- Reversibility rule: take local, reversible actions; ask before actions that are hard to reverse, shared, or visible to others ("sending messages"). **So mass passenger messages are not low-risk.**
- Add a line that damps subagent overuse.
- Drop "CRITICAL/MUST" shouting.
- Grounding: never assert something you have not checked with a tool.
- Don't scaffold `<thinking>` by hand on new models.

### Claude Agent SDK (the "Claude Code loop" as a library)
- **Loop:** gather context → act → verify → repeat. Verification is ranked: rules-based checks first, then visual, then LLM-judge as the least robust. (https://claude.com/blog/building-agents-with-the-claude-agent-sdk)
- **Subagents** (https://code.claude.com/docs/en/agent-sdk/subagents):
  - `AgentDefinition(description, prompt, tools, model, maxTurns, permissionMode)`.
  - Each gets an isolated context, restricted tools and runs in parallel.
  - A subagent sees only its own prompt plus the Agent tool string.
  - Caps: spawn depth, concurrency, `max_budget_usd`.
- **Custom tools** (https://code.claude.com/docs/en/agent-sdk/custom-tools):
  - Defined with `@tool` + `create_sdk_mcp_server` (in-process MCP); names look like `mcp__server__tool`.
  - `readOnlyHint` and `destructiveHint` are metadata only; they enforce nothing.
  - Return `is_error` on failure.
- **Hooks** (https://code.claude.com/docs/en/agent-sdk/hooks):
  - `PreToolUse` can return allow, deny, ask or defer. Defer ends the turn so the call can be resumed later, which fits a slow human approval.
  - `PostToolUse` is the place for the audit log.
  - When several hooks apply, the most restrictive one wins.
- **Permission order:** hooks → deny → ask → mode → allow → `can_use_tool` callback. Tools that are auto-approved never reach `canUseTool`, and a hook deny applies even in bypass mode. **Put safety checks in hooks.**
- **Cookbook SRE incident responder** (https://platform.claude.com/cookbook/managed-agents-sre-incident-responder):
  - Read tools are always allowed.
  - Reversible actions run without approval.
  - `request_approval` blocks until a human decides.
  - "Never call merge_pull_request unless request_approval returned 'approved'."
  - The authors themselves warn to **enforce this in code** too.

## 2. Frameworks

| Framework | Multi-agent model | Human-in-the-loop and safety | Notes |
|---|---|---|---|
| **Claude Agent SDK** (Python) | Orchestrator + `AgentDefinition` subagents | Hooks, permission modes, `can_use_tool`, allowlists, spend caps | Same loop as the course keynote; Claude only |
| **OpenAI Agents SDK** | Handoffs or agents-as-tools | Input, output and tool guardrails; `needs_approval=True` → interruptions → `state.approve()`; serializable RunState (https://developers.openai.com/api/docs/guides/agents/guardrails-approvals) | Has an **airline** customer-service demo |
| **LangGraph** | `StateGraph`; supervisor, handoff and router patterns | `interrupt()` + `Command(resume=…)` with a checkpointer; **the node re-runs on resume**, so side effects must come after the interrupt (https://docs.langchain.com/oss/python/langgraph/interrupts) | Durable, inspectable state machines; model-agnostic |
| CrewAI | Sequential or hierarchical (manager LLM) | `human_input` [unverified] | Fast to sketch, less control |
| Microsoft Agent Framework | Sequential, concurrent, handoff, group chat | 1.0 in Apr 2026 [unverified] | Azure-centric |
| Google ADK + A2A | `sub_agents`; Agent Cards | A2A under the Linux Foundation | Only relevant for cross-company agents |
| **MCP** | Standard tool and data layer | Donated to the Agentic AI Foundation, Dec 9 2025 (https://www.anthropic.com/news/donating-the-model-context-protocol-and-establishing-of-the-agentic-ai-foundation) | Expose simulated airline systems as tools |

**Recommendation for the class prototype**
1. **Claude Agent SDK** maps one-to-one onto the keynote loop:
   - the Orchestrator is the main agent;
   - the 6 specialists are `AgentDefinition`s;
   - the tools run in an MCP server;
   - `PreToolUse` hooks are the gates;
   - `PostToolUse` writes JSONL audit records;
   - `can_use_tool` is the human approval.
2. **LangGraph** if we want a visible, deterministic phase graph (Normal → GDP → GS → Closure) with checkpointed approvals.
3. **Simplest:** the plain Anthropic SDK + Pydantic structured outputs (`client.messages.parse`, strict tools) and a hand-written orchestrator loop. This is the most transparent option, which is what Anthropic recommends as a starting point.

## 3. Human-in-the-loop and safety patterns
1. **Rate each tool's risk** (low, medium, high) by read vs. write, reversibility, permissions and financial impact. Escalate to a human on high-risk actions or repeated failures (OpenAI guide, https://cdn.openai.com/business-guides-and-resources/a-practical-guide-to-building-agents.pdf).
2. **Enforce approval gates in code**, not only in the prompt.
3. **Set deterministic floors the LLM cannot lower.** The incident-commander-ai project (https://github.com/bharatkumar00797/incident-commander-ai) shows the idea:
   - severity is computed by rules;
   - the agent only has read-only tools;
   - remediation comes from allowlisted runbooks, with preconditions re-checked;
   - every approval is stamped with `decided_by`;
   - tool output is wrapped in `<untrusted-data>`.
4. **Graduated autonomy.** Azure SRE Agent has ReadOnly, Review and Autonomous modes, and recommends starting in Review (https://learn.microsoft.com/azure/sre-agent/run-modes).
5. **Guardrail classifiers.** In the OpenAI airline demo they return `{reasoning, is_relevant}` (https://raw.githubusercontent.com/openai/openai-cs-agents-demo/main/python-backend/airline/guardrails.py).
6. **Structured outputs everywhere.** https://platform.claude.com/docs/en/build-with-claude/structured-outputs
7. **Audit log and checkpoints.**
8. **Confidence thresholds and surfaced conflicts.** Every recommendation carries `confidence`, `assumptions` and `data_conflicts`.
9. **Prompt-injection hygiene.** Treat all tool and vendor data as data, never as instructions.

**Proposed risk tiers**

| Tier | Policy | Examples |
|---|---|---|
| T0 | Read-only; runs automatically | Status, legality, forecasts |
| T1 | Reversible; AI executes and logs | Tentative hotel holds that expire, precomputed rebooking options, drafts, draft maintenance work orders |
| T2 | AI recommends; human approves with one click | Cancellations and consolidations, crew reassignment, **sending mass passenger or vendor messages**, spending above a threshold |
| T3 | Human only; **no tool exposed** | Flight release, diversion, airworthiness and MEL sign-off, safety calls, the closure decision |

## 4. Prompt examples worth studying
- **Anthropic research lead.** Role → process → numeric scaling → delegation contract → output format → stop rules.
- **Claude SRE responder.** Short persona, a numbered workflow, a hard gate sentence, and "Keep the fix minimal."
- **OpenAI airline customer-service demo** (https://raw.githubusercontent.com/openai/openai-cs-agents-demo/main/python-backend/airline/agents.py):
  - Triage: "Never emit more than one handoff per message."
  - Refunds: "first consult policy using the FAQ agent or faq_lookup_tool."
  - Each handoff has a one-line `handoff_description`.
- **OpenAI guide.** Turn SOPs and policies into routines; every step maps to an action or output, and missing information is anticipated.
- **What the good prompts share:**
  - role and mission with success criteria;
  - tagged context;
  - tools with when-to-use guidance;
  - a numbered procedure;
  - constraints with reasons;
  - autonomy tied to tiers;
  - an output schema;
  - stop rules;
  - 1–3 examples.

## 5. Analogous systems
- **PagerDuty SRE Agent** (https://www.pagerduty.com/eng/inside-pagerdutys-sre-agent-how-we-built-deep-incident-investigation/):
  - A single agent hit "context rot, instruction overload".
  - They moved to a coordinator plus sub-agents that each test one hypothesis, with parallel fan-out and fan-in.
  - The checkpointed supervisor is the single source of truth; sub-agents are stateless.
  - **Human input is a top-priority event.**
- PagerDuty Scribe drafts status updates. That is the model for our Communications sitreps.
- **Supply-chain control towers** move from alerts to proposing and executing within parameters that humans set, with financial thresholds (https://dev.to/omnithium/architecting-agentic-ai-for-autonomous-supply-chain-resilience-1e42).
- **Disaster response.**
  - LLM-CRF treats the operator as a strategic supervisor who validates actions (https://arxiv.org/abs/2511.04042v1).
  - DisasTeller uses 4 agents: assessment, alerts, resources, recovery (https://export.arxiv.org/abs/2411.01511).
- **Airline recovery** is classically decomposed as flights → aircraft → crew → passengers (https://arxiv.org/pdf/2606.19332). That creates dependencies between the agents.

## 6. Recommended architecture (summary)
- **Overall shape:**
  - a workflow skeleton for the phase transitions and the aircraft → crew → passenger order;
  - parallel impact assessment;
  - orchestrator-workers to generate options;
  - Compliance as the evaluator-optimizer, capped at 2 revision rounds.
- **Compliance** is a deterministic rule engine that gives pass/fail. The LLM only explains the result and suggests fixes.
- **State.** `incident_state.json` plus a progress log, re-read every cycle.
- **Every proposed action is a typed object:** `tier`, `reversible`, `expires_at`, `cost`, `affected_pax/crew`. **Code, not the LLM, decides whether it executes.**
- **Data conflicts** are surfaced, never resolved silently.

## 7. Prompt-engineering rules (15)
1. One role, one objective and a success test per agent. Start minimal.
2. Use XML sections. Put long data first and the question last.
3. Give the reason behind every rule.
4. Write numbered procedures based on real SOPs.
5. Use a delegation contract: objective, facts, schema, tools, boundaries.
6. Make delegation explicit and bounded: a maximum number of subagents and rounds, and stop conditions.
7. Give every agent a structured output schema, including `assumptions`, `data_conflicts`, `missing_inputs` and `confidence`.
8. Ground every claim in a tool call.
9. Put the autonomy tiers in the prompt and enforce them in code.
10. Expose no tool for T3 actions.
11. Keep deterministic checks outside the LLM. The LLM can raise severity but never lower it.
12. Use calm language, no shouting.
13. Include 1–3 canonical examples.
14. Design tools for agents: namespaced, few, high-signal, with actionable errors.
15. Persist state externally, log every tool call, and evaluate the end state on about 20 scenarios.
