# STORMDESK: who sees what, how much, and how the agents relate on the map

*Analysis of 2026-11-17. Numbers are measured on the running app (administrator view, the 12:30 decision moment) and on the stored run (206 messages). The measurement scripts are in `stormdesk/reports/ux/density.json` and `tests/test_agent_map.py`.*

## 1. Was there too much information? Yes, in two ways

**Too many pages for everyone.** Before this work, every visitor saw all 16 pages and there was no sign-in. A crew scheduler could open the Audit trail, the Decision Room, the simulator and the passenger chat.

**Some pages are too dense for a first read.** Measured on screen (words, cards, plots):

| Page | Words | Cards | Verdict |
|---|---|---|---|
| MCI Live | 817 | 10 | Dense, but it is a dashboard people keep open; keep, group by role |
| Agent Network (2D graph) | 673 | 0 | Too dense and now redundant: the 3D map shows the same relations |
| Live Demo, Full detail | 630 | 20 | Too dense for a story page |
| Live Demo, Simple detail | 411 | 15 | **-35% words, -25% cards**: the pipeline strip, idle agents and 53 of 67 flights are hidden |
| Airport 3D | 438 | 13 | Fine, because the map carries the information |
| Approval Inbox | 430 | 0 | Fine for the one person it is for |
| My view | 351 | 9 | Good: one screen |
| Insights | 173 words, 10 plots, 45 controls | 0 | Plot-heavy; for analysts, not operators |

Two further findings: the Approval Inbox showed everyone's workload (a bar chart of every role) to every viewer, and the Control Room, Insights and My view overlap (cancellations, passengers, crews appear in all three).

## 2. What each person should see

The rule: **a person sees what they must act on, plus the context to act, and nothing else. Hidden, not greyed out.** One table in code (`stormdesk/auth/access.py`) drives the menu, the page guard, the Inbox, the map and the tests.

| Role | The question they ask | Pages | Sees on the map | Does not see (and why) |
|---|---|---|---|---|
| Administrator | Is the platform healthy, who has access? | all 17 | everything | n/a. Owns no approvals |
| Observer (instructor, guest) | What does this system do? | 8: Live Demo, Airport 3D, MCI Live, All perspectives, How it thinks, Simulator, Evaluation, Guide | everything | Cannot approve; no Decision Room, Inbox, Audit, Users |
| COO | What must I decide now? | 8: Live Demo, My view, Airport 3D, Decision Room, Inbox, MCI Live, How it thinks, Guide | everything | Audit, Users, Passenger chat, Run |
| Network operations | Which flights go, wait, divert? | 5 | airspace, runways, ramp; Aircraft, Compliance agents | Money, passenger detail |
| Crew scheduling | Whose duty time runs out? | 4 | crews area; Crew Legality and Scheduling agents | Everyone else's approvals and messages |
| Maintenance control | Which aircraft could be stuck? | 3 | maintenance; Maintenance agent | Map, money, passengers |
| Customer service | Who has no seat? | 5 | Concourse B gates, passenger messages; Customer Service agents | Money, crews |
| Communications | What do we announce, when? | 4 | public messages; Communications agent | Money, operations detail |
| Station and ramp | What is happening on the ground? | 5 | ramp, gates, hotels; Compliance, Logistics | Money |
| Finance and legal | What have we committed? | 4 | the Money area; Finance and Legal agents | Crews, flights |

Page counts per role: 17, 8, 8, 5, 4, 3, 5, 4, 5, 4. The role with the fewest pages is the one with the narrowest job, on purpose.

**Beyond pages (data scope, enforced in code):** the Inbox lists only the requests whose approver is that role; only wide roles see the "approval load" chart of everyone; money tiles are for Finance and legal, the COO, the Observer and the Administrator; the run picker is for the Administrator, everyone else sees the latest run; messages on the map are filtered to the ones that touch the role's own agents or people.

## 3. How the agents relate on the 3D map

Every agent floats above the airport area it is responsible for; people stand near their agents; messages are arcs. **The positions are schematic** (agents have no physical place); the messages are real data from the run.

| Where | Who | Why there |
|---|---|---|
| Highest, above the terminal | Orchestrator | The hub |
| Beside it | Approval Gate (code), Event Monitor (code) | The checked path and the entry point |
| Above the runways | Aircraft and Route Planning | Which flights operate and where they divert |
| Above the passenger apron | Compliance and Safety | The ramp, and the rules check |
| Above Concourse B (Southwest gates) | Customer Service, Passenger Assistant | Passengers at the gates |
| Above Concourse A | Crew Legality, Scheduling | Crews |
| South of the apron | Maintenance | The hangar side |
| East of the terminal | Logistics | Hotels and transport |
| Ring above the terminal | Communications, Finance, Legal | Back-office |
| Lower, beside their agent | the people (amber) | They approve what their agent proposes |

**What the 206 messages of the stored run show** (measured):

- **82%** of messages touch the Orchestrator: it is a real hub.
- **0** messages go from one specialist to another.
- **0** messages go from a specialist directly to a person. Only the Orchestrator asks people (29 approval requests) and every person answers to the Approval Gate (29 decisions, one per request).
- The shape of one cycle (12:30, 26 messages): *Event, then the Orchestrator delegates to Finance and Compliance, they report back, three plans are scored, an approval request goes out, a human decision comes back through the gate, then communications are delegated.*
- Busiest cycles: 18:00 closure risk (32 messages), 14:00 stop extended (29), 12:30 COO decision (26).

These are the design rules ("one orchestrator is the only path to the COO", "every action goes through the gate"), and `tests/test_agent_map.py` now checks them against the data, so the map cannot drift from the system.

**Behaviour you can watch:** open Airport 3D, jump to 12:30 and press *Play messages*. You see the Orchestrator reach out like a hand to each specialist, the specialists answer back to the centre, one orange arc travel from the centre to a person, and a white arc return to the gate.

## 4. What was simplified

- Menu by role (17 pages for the administrator down to 3 for maintenance).
- **Detail: Simple or Full** in the sidebar (default Simple): Live Demo shows only agents that work in the cycle and the 14 flights that matter; Airport 3D shows only the areas that need attention and labels only the agents that are speaking.
- The Inbox shows only your requests; the run picker is hidden for non-administrators; money is hidden where it is not needed.
- A guided tour on first sign-in (6 steps, role-specific) and a Guide page (first mission, your pages, glossary, real or synthetic).

## 5. Recommendations not done (need a decision)

1. **Retire the 2D Agent Network graph.** The 3D map shows the same relations with the real messages, and the graph is the second densest page.
2. **Fold Control Room into My view for the COO** and keep Insights only for the Observer and the Administrator: they overlap.
3. **Split MCI Live** into a one-screen operator view (counters, FAA, weather) and an analyst view (tables, schedules, regulators).
4. **Test with real people**: three users per role with `USER_TEST_KIT.md`. The role design is a hypothesis until a crew scheduler tries it.

## 6. Security notes (honest limits)

- Passwords are hashed with scrypt and a salt per user; five wrong attempts lock the account for five minutes; the sign-in error never says whether the username exists; the last administrator cannot be removed or disabled; disabling a user ends their sessions.
- A page reload keeps you signed in through a cookie holding a random token; only the token's hash is stored. The cookie is set from the page (not HttpOnly), which is acceptable for a local class demo and not for production.
- The one-click **demo accounts** share a password and exist for the class demo (`STORMDESK_DEMO_LOGIN=off` removes the buttons). The administrator password is random, written once to `stormdesk/data/admin_password.txt` (git-ignored).
- Not done, and needed before any real deployment: HTTPS, single sign-on, password-reset by email, per-request audit of page views, and multi-factor sign-in.
