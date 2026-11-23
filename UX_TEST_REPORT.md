# STORMDESK — UI/UX test report

*2026-10-28. Automated browser tests (`python -m stormdesk.ui.ux_test`), accessibility scan (axe-core 4.10), heuristic evaluation (Nielsen's 10 heuristics) on screenshots, and a kit for human tests ([USER_TEST_KIT.md](USER_TEST_KIT.md)). Human tests are still to run; this report covers what can be measured without people.*

## 1. What was tested
| Test | Scope |
|---|---|
| Page sweep | 10 pages × 3 storm moments (Day 1 08:00, Day 2 12:30, Day 2 18:00) on desktop, plus every page on laptop (1280×720), tablet (834×1112) and phone (390×844): 54 views |
| Per view | App exceptions, browser console errors, load time, horizontal overflow, axe-core accessibility violations (desktop and phone), screenshot (`stormdesk/reports/ux/`) |
| User tasks | 9 scripted tasks run in a real browser the way a person would (keyboard, clicks, chat) |
| Heuristic review | Nielsen's 10 heuristics on the screenshots, with severity |

## 2. Results before and after the fixes
| Measure | Before | After |
|---|---|---|
| Views tested | 54 | 60 (Live Demo added) |
| App exceptions | 0 | 0 |
| Horizontal overflow (any viewport) | 0 | 0 |
| axe violations, colour contrast (nodes) | 51 | 0 (all 9 pages + Live Demo, desktop and phone) |
| axe violations, heading order (views) | 12 | 0 |
| User tasks passed | 6 / 7 | 10 / 10 (3 tasks added for new features) |
| Median page load | 2.8 s | 3.9 s (Live Demo adds web fonts and animation) |
| Console errors | 96 (all `/_stcore/health` 404s) | 108 (all the same framework `/_stcore/health` 404, see below) |

**About the 404s:** Streamlit's front end asks for `/_stcore/health` and `/_stcore/host-config` relative to the page path (e.g. `/decision/_stcore/health`) before falling back to the root. It is framework behaviour, harmless, and not fixable in app code; it is logged here so nobody chases it.

## 3. Heuristic evaluation (Nielsen) and what changed
Severity: 4 = could cause a wrong decision, 3 = major, 2 = minor, 1 = cosmetic.

| # | Heuristic | Finding | Sev. | Fix |
|---|---|---|---|---|
| 1 | Visibility of system status | **Crew clocks showed covered flights as illegal** (F67 red although reserve R10 covered it), and "reserve" was drawn in red, the colour of danger | 4 | Bars now say *own crew legal*, *own crew needs a reserve* or *covered by a reserve*, in amber / red / blue; caption explains |
| 2 | Visibility of system status | **COO brief said "No decision needed this cycle" at 12:20 while A31 was airborne** and the dispatcher and captain had to decide | 4 | Template briefs now list human-only decisions first; the recommendation names them |
| 3 | User control and freedom | Reaching "the 12:30 decision" took 16 slider steps; the moment reset to 18:00 on every page change | 3 | "Jump to a key moment" (9 named moments), Previous / Next buttons, moment kept across pages |
| 4 | Match with the real world | Jargon on screen: FPS, FRS, `CONSOLIDATE_OR_CANCEL`, `aircraft_id`, `closure_risk`, role keys | 2 | Plain labels: "Priority score", "Risk score", "Consolidate or cancel", "Aircraft", "3 · Closure risk", role titles |
| 5 | Aesthetic and minimalist design | Insights time axis printed milliseconds ("07:59:59.999") at the first moment | 2 | Axis uses event labels (D1 08:00 …) as categories |
| 6 | Help and documentation | Nothing explained levels, tiers (T2/T3), compliance or the charts | 3 | "How to read this page" on every main page; level chips carry their trigger and cycle as a tooltip; Inbox explains T2/T3 and shows each request's deadline |
| 7 | Consistency and standards | Streamlit's red accent (slider, focus) read as "error" next to our semantic red | 2 | Theme primary colour = STORMDESK green; toolbar reduced to minimal |
| 8 | Accessibility (WCAG 2.1 AA) | Inactive level chips 1.6:1, captions 3.7:1 (opacity), metric deltas 4.49:1, h1 → h3 jumps | 3 | Outline chips with dark text, captions at full opacity (7.5:1), darker deltas, section headings as h2 → **0 axe violations** |
| 9 | Colour-blind safety | Covered vs illegal crews used green vs red | 2 | Covered = blue; every colour also has a text label |
| 10 | Error prevention | Choosing the blocked option at 12:30 | — | Already handled: the gate refuses it with the reason (task passes) |

## 4. User tasks (automated, real browser)
| Task | Result |
|---|---|
| Find the escalation level at the 12:20 ground stop | Pass |
| Step back one event with the Previous button | Pass |
| Jump to the 12:30 decision and keep the moment across pages | Pass |
| Try to choose the blocked option, then choose B | Pass: the gate refuses A with the reason; B recorded |
| Sign in as crew scheduling and find a pending item | Pass |
| Passenger Assistant refuses a $500 voucher | Pass |
| Passenger Assistant lists options | Pass |
| Passenger Assistant hands a minor to a person | Pass |
| Evaluation page explains the trade-off and the dial | Pass |
| See what changed at 14:00 without comparing screens (new) | Pass |

**A real bug found by the tests:** the moment selected on one page was lost when moving to another (Streamlit drops widget state on page change). Fixed by keeping the moment in session state and restoring it on every page.

## 5. Human tests (to run, Week 11)
Use [USER_TEST_KIT.md](USER_TEST_KIT.md): 8 tasks, Single Ease Question per task, SUS, four trust questions. Record success rate, time per task, SEQ, SUS and the top three problems here.

## 6. What to improve next (UX)
| Priority | Improvement | Why |
|---|---|---|
| 1 | Live Claude notes and briefs (needs API credit) | Template text is accurate but long; the LLM writes shorter, prioritised briefs |
| 2 | Phone layout for approvers (inbox first, big approve/reject) | Directors approve from phones; the app is usable on a phone but not designed for it |
| 3 | Replace `components.html` with `st.iframe` | Streamlit deprecation warning; no user impact yet |

**Done in this session (second round):**
- **"Since the last event" strip** on the Control Room: cancellations, approvals, reserve crews, passengers rebooked, ramp and level changes versus the previous event (e.g. at 14:00: "+25 cancellations · +6 human approvals · +810 passengers rebooked"). Operators scan for change, not state.
- **Approval Inbox grouped by decision cycle**: each person sees one batch per cycle instead of a stream of single requests (the communications lead's requests arrive in a few batches, not one by one).
- **Test harness hardened**: one stuck view is logged as a harness error instead of ending the sweep (the first final sweep died on a transient 180 s timeout that did not reproduce).

## 7. Live Demo (added after user feedback: "the UI is horrible, I don't understand anything")
The analysis pages answered *how good is the plan*; the user needed to *watch the storm*. The new default page tells it as a story: plain-English banner per event, departures board, one card per agent (active or standing by), and the people who must act. Motion follows the `better-ui` recipes (300 ms ease-out entrances staggered 100 ms, 150 ms press scale, count-up numbers, flash on changed flights) and is switched off under `prefers-reduced-motion`. Result of the final sweep: 0 axe violations, 0 overflow on desktop, laptop, tablet and phone, autoplay verified in a browser. Human testing of this page is still to do with `USER_TEST_KIT.md`.

## 8. Round three (2026-11-10): Airport 3D, Stakeholders, How it thinks, Simulator, one dark theme
| Measure | Result |
|---|---|
| Views tested | 84 (14 pages; 3 storm moments on desktop; laptop, tablet and phone) |
| App exceptions | 0 |
| Horizontal overflow | 0 |
| Median page load | 3.8 s |
| User tasks (real browser) | 13 / 13 (3 new: Airport 3D ramp and human-only call, crew scheduling perspective, simulator responds to a storm change) |
| axe, colour contrast | 4 nodes found (white text on the red BLOCKED chip and on the emerald primary button); fixed with dark text and re-checked: 0 |
| axe, `list` / `listitem` | 1 + 10-14 nodes on every page, all in `stSidebarNavItems`: Streamlit's markup for navigation **sections** puts section headers inside the list. Framework behaviour, not fixable in app code; kept because grouping the 14 pages into Watch / Decide / Understand / Operate is the bigger usability win |
| Console errors | 156: 154 are the framework's `/_stcore/health` 404 (section 2), 2 network suspensions during screenshots |

**Found by the tests in this round**
- deck.gl `PathLayer` draws runways and taxiways hundreds of pixels wide in headless Chrome. Lines are now drawn as polygons of the real width (`ribbon()` in `ui/airport.py`), which renders the same everywhere.
- With navigation sections the "Jump to a key moment" selector sits near the bottom edge and its virtualized list hides later options; the test now types to filter, as a person would.
- Tasks depended on the moment left by the previous task (session state is shared across pages); each task now sets its own moment.

## 9. Round four (2026-11-17): sign-in, roles, agents on the map, onboarding
| Measure | Result |
|---|---|
| Views tested | 102 (17 pages as the administrator; 3 storm moments on desktop; laptop, tablet and phone) |
| App exceptions | 6 found, all one bug (below), fixed; 0 after |
| Horizontal overflow | 0 |
| Median page load | 3.4 s |
| User tasks (real browser) | 20 / 20 (7 new: wrong password refused, each role sees its own menu, forbidden URLs refused, first-sign-in tour remembered, Inbox shows only your requests, agents and messages on the map) |
| axe, real violations | 3 found, fixed, rechecked: 0. Only the known Streamlit navigation `list` / `listitem` remains |
| UI smoke tests | 4 (sign-in wall, Live Demo, key moment, scoped role lands on My view) |

**Found by the tests in this round**
- **Users and roles crashed for accounts that had never signed in** (`NaN` is truthy: "Invalid value NaN"). Fixed with `pd.notna`.
- **Past message cards on the map had opacity .6**, which broke the contrast of their type chips (3.3:1 and 4.1:1). Fixed by removing the dimming.
- **A scoped role saw every message**: the Orchestrator took part in all of them and was counted as the role's own agent, so Crew scheduling saw 21 of 21 messages. Now the Orchestrator never counts as "yours"; a test pins it across the whole run.
- The `Next` button of the tour has the same name as the sidebar's `Next`; the tests scope to the dialog. In `AppTest`, `st.context.cookies` returns a non-string when there is no cookie, so the session lookup now ignores anything that is not a string.
- Information density, measured: see `UX_INFORMATION_ARCHITECTURE.md` (Live Demo 630 words in Full, 411 in Simple).

---

## 2026-11-22 · UI redesign (Agents at work, top navigation, Decision Room cards)
Run: `python -m stormdesk.ui.ux_test --port 8501` after the redesign; review and design system in
`docs/UI_REVIEW_AND_DESIGN_SYSTEM.md`, report `docs/reports/2026-11-22_report_ui_redesign.md`.

| Measure | Result |
|---|---|
| Views tested (18 pages × 3 moments on desktop, every page on laptop, tablet, phone) | 108 |
| App exceptions | 0 |
| Horizontal overflow | 0 |
| User tasks | 23 / 23 (airport tasks rewritten for the new default view; navigation tasks now use the top bar) |
| axe violations found on the first run and fixed | Stage feed chips at 3.82:1 (opacity on old cards), heading order ("Inside the minds" h3 after h1), phone navigation list semantics (Streamlit folds the top nav into a `<ul>` holding `<div>`s), dimmed station labels |
| axe violations on the second run | 2: a disabled slider label in the Simulator (fixed after the run by hiding the control instead of greying it, project rule) and one intermittent `aria-required-children` on MCI Live that did not reproduce in three targeted scans |

New task: "Agents and their messages appear on the map" now checks 19 stations, 26 messages and that playback moves
the counter without a page rerun (the stage plays in the browser).
