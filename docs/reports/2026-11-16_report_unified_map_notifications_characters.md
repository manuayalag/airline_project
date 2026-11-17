# STORMDESK report: 2026-11-16, unified map, approval notifications, workflow page, characters

Audience: Manu, instructor, guests at the Nov 17 check-in.

## Changes
| Area | Change | Files |
|---|---|---|
| Unified map | Airport page has a Data switch: Replay (storm), Live (now), Compare. Live shows real aircraft, FAA, weather, radar and only the 3 agents that work on real data (code detector, Claude Sonnet analyst, Claude Haiku regulatory watch). Compare draws real aircraft within 12 NM over the replay with a fixed notice that the two are different times | `ui/airport.py`, `ui/live_mci.py` |
| Notifications | Amber strip on every page ("N approvals waiting for you", deadline, human-only count), menu badge "Approval Inbox (N new)", one toast per new cycle. Only for roles that own approvals | `ui/notify.py`, `ui/app.py` |
| Workflow page | The 9 catalog stages, lit when they ran in the selected cycle, with agents and tier counts. Admin, observer, COO | `ui/workflow_page.py`, `auth/access.py` |
| Characters | "Characters" toggle: agents, people and services stand in the airport as figures, speakers get a ring and a thought bubble. Below the map, "Inside the minds": pick a character to read its note (headline, detail, risks, asks, source), tasks done and messages; next to it the shared state with a measured diff against the previous version | `ui/characters.py` |
| Bug fixed | `StreamlitWidgetAlreadyInstantiatedError` on `play_map` (and the same pattern in Live Demo and in message playback): widget values were set after the widget was drawn. Now a stop flag is read before the widget is created | `ui/app.py`, `ui/agent_map.py` |

## Evidence
- Unit tests: 122 passed, 1 skipped (5 new in `tests/test_characters.py`).
- Browser tasks: 23 of 23 (3 new: map modes, workflow page, approval banner and badge). Earlier failures were my own: the test expected the exact title "Approval Inbox" (now has a badge) and the server had stale modules.
- Browser check of Characters mode at 12:30: 0 exceptions, minds panel and shared state drawn (screenshot `stormdesk/reports/ux/characters2.png`).

## Limits (say them in class)
- Characters are schematic positions, not where agents "are". A thought is the note the agent wrote (Claude when recorded, otherwise a code template; the source is shown), not a hidden chain of thought.
- Notifications are driven by the stored run; they appear when the moment moves. No email, Slack or SMS.
- The 12 storm agents only run on the replay; in Live mode only 3 agents work on real data.
- Browser sweep of all pages (axe, viewports) was not re-run after these changes; only the user tasks were.
- Not committed or pushed.
