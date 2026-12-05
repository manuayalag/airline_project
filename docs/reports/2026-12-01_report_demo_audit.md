# Report 2026-12-01: what the live demo really shows (audit), six demo stops

## What changed
- **Deck version 16:** 18 slides, with a demo of six stops.
  - New stop 5, "Same storm, other people": the Crew scheduling and Customer service views, side by side.
  - Stop 4 now points at the brief line on the 33 unaccompanied minors.
  - Stop 3 notes name the blocking rules:
    - R6: flight attendants' 14-hour duty limit, 14 CFR 121.467.
    - R1: pilots' maximum flight duty period, 14 CFR 117 Table B.
- **Rehearsal video:** 18 slides, about 5 min 13 s, with the new stop.
  - When the app capture swaps, the image underneath is now hidden, so a shorter screen never shows the previous one below it.
- **`docs/PRESENTER_NOTES.md`** matches the deck.

## Audit: each demo claim against what the app does
| Claim on stage | Verified | Evidence |
|---|---|---|
| Option A is blocked by code | Yes | Compliance 86.9 BLOCKED, rules R6 and R1 in `rules/kernel.py` |
| Only the Orchestrator asks people; people answer to the gate | Yes | Pinned by `tests/test_agent_map.py`, `tests/test_agent_stage.py` |
| Each role sees only its part | Yes | `auth/access.py`: crew has 4 pages and `money=False`; COO has 9 pages and `money=True` |
| Vulnerable passengers first | Yes (in the model) | Customer service view: 0 minors or wheelchair users without a seat; passenger solver |
| Nov 13: 9 vs 10 cancelled, 9 vs 8 late, 41 vs 0 | Yes, at dial 0.8 | Simulator capture |
| **"AI explains" in the storm** | **No** | All 49 notes in every stored run (`data/runs.db`) have `source = template`, and `llm_calls` is empty. The agents' text is the code's template, not Claude. |
| The AI's numbers are checked | Yes in code, not visible in the storm | `agents/runtime.py` `faithful()`: every number in a note must exist in the facts, otherwise the template is used |
| Claude on live data | Yes, but old | `data/live.db`: 17 analyst notes and 6 answers by Sonnet 5.5 (Nov 16-17), 3 regulatory runs. Since Nov 17 the notes are templates (connection error). |
| Live feeds running | **No** | Last poll 2026-11-25 21:39 UTC; `LIVE.bat` must run before Demo Day |

## Limits
- The deck no longer says the AI wrote the brief. A presenter note warns against it.

## Open decisions (Manu)
- **Record a storm run with Claude.** Command: `STORMDESK_LLM=record python -m stormdesk.agents.run`.
  - About 60 calls on Opus 5.5 at low effort. ESTIMATE: 1 to 2 USD, capped by `STORMDESK_LLM_BUDGET_USD`.
  - The app would then show "Claude wrote this" on real notes, and slide 4 would be proven on stage.
  - Needs approval: it costs money.
- **Real-time test plan:** next session.
- **Still open:** the length of the Demo Day slot, and the 07:00 reserve bug.

## Update: storm run recorded with Claude (approved by Manu)
- Run `20261201T143114Z-record`: 41 of 49 agent notes and all 20 COO briefs written by `claude-opus-5-5`; 69 calls; 1.241 USD measured.
- 69 recorded answers saved in `stormdesk/fixtures/llm/` (replay is free; a search for key patterns found none). Not committed.
- 8 notes were rejected by the number check and replaced with templates. Replayed offline: 5 on clock times (for example "11:15"), 1 on "out of 100", 2 on numbers the model worked out itself (941 = 1190 - 249; 116 = 158 - 42). The check is strict.
- The app now shows this run by default. NOT yet done: check the COO view with Claude's brief, and update demo stop 4 (captures and the "do not say the AI wrote it" note describe the old template run).

## Finding: the modelled cost does not price cancellations
- Formula (`sim/storm_sim.py`): delay minutes of flown flights x 100.76 USD (A4A 2024, industry) + crew hotel rooms x 110 USD (ASSUMPTION) + passenger delay hours of flown flights x 47 USD (A4A).
- A cancelled flight adds nothing. STORMDESK cancels more (30.9 vs 25.8 per day), so it has fewer delayed flights.
- Saving 145,012 USD per day = 76,861 passenger time + 68,152 delay minutes and crew hotels.
- Break-even: the saving disappears if each extra cancellation costs more than about 28,300 USD.
- Sensitivity (synthetic fares, ASSUMPTION): fares booked on cancelled flights are 123,575 USD per day higher with STORMDESK. If every one of them were refunded, about 21,400 USD of saving would remain. This is an upper bound on refunds only.
- Affects: deck slide 14 ("-35% modelled cost"), the spoken line, the Nov 13 "modelled saving", and the annual value in `BUSINESS_MODEL.md` (0.7 to 2.9 M USD, HYPOTHESIS). Decision Room "Delay cost" is correctly labelled but excludes cancellations.
- Open decision (Manu): reword the claim, or add a cancellation cost to the model.

## Second review (same day): number audit and fixes
- Cost claim reworded everywhere it is shown: "delay and crew-hotel cost, cancellations not priced" (app Simulator labels, generated evaluation reports, `BUSINESS_MODEL.md` warning, README, deck slides 3, 14, 15 and 13, notes, video script). Numbers are unchanged (`evaluation.csv` identical apart from an added `scenario` column).
- **Bug fixed:** the number check did not read the COO briefs (it only read agent-note keys), so any number passed. It now reads every text field, with a regression test. The 20 stored briefs were re-checked offline: 6 hold a number not in the facts (wording like "2-3 options", a clock time), none an invented figure; the 18:00 brief passes. The stored run was recorded before the fix and was not regenerated.
- Tests assumed no recorded answers existed. Degraded-mode test and audit check now use an empty folder; the audit now requires that no shown AI note holds an unmatched number. `pytest` 134 passed, 1 skipped; safety audit 11/11.
- External sources checked: Southwest 2025 load factor 77.4% (Q4 77.2%), SEC EX-99.1; A4A page now shows 98.41 USD per block minute for 2025 (model keeps the 2024 value, 100.76) and 47 USD per passenger hour; CNBC and Wikipedia match the 13 November figures on the deck.
- Deck stop 4 now shows Claude's brief; stop 6 shows the new cost label.
- New: `docs/QA_DEMO_DAY.md`, 30 likely questions with answers and sources.
- Limits found while answering: the approval gate rejects late decisions, but nothing calls its expiry or escalates automatically; the red-team set ran only on the template assistant.
- Option B checked: no new reserves; it passes mainly because it uses the 90-minute delay assumption (A uses 120), cancels F46, and relies on pilot extensions on F60 (0.78 h) and F67 (1.87 h). F50 passes with 0.00 h margin. Open weakness: nothing in the model shows why option B shortens the delay.
- Deck version 19 and rehearsal video (about 5 min 41 s): cover says the user is the airline's operations center and why data is synthetic; stop 3 explains why option B passes. Browser UX sweep was stopped to render the video and still has to be run after the Simulator label changes.
- Deck version 20: slide 5 now draws the agents (11 specialists in Operations, Passengers and Control around the Orchestrator, gate and people above) and states how the counts were made (206 messages, 169 with the Orchestrator, 0 specialist to specialist, 29 approvals; the other 37 are 29 decisions, 7 notices, 1 referral). Slide 4 lists the six human-only decisions. Slide 14 shows one talking point per number. Stop 6 needs the Observer or Administrator account.
- Open (Manu): keep the live airport as demo stop 1, or move it after the storm replay as a short closing proof.
