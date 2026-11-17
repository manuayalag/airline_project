# STORMDESK status report: 2026-11-16 (prep for the Nov 17 check-in)

Author: Manu Ayala (built with an AI assistant). Course: ID701. Audience: instructor and guests Carlos and Lili Solorzano (Instant Bits).

## 1. Changes since the last report (commit e8dfd3c, local, not pushed)
| Area | Change | Evidence |
|---|---|---|
| Access | Sign-in with 10 roles; each role sees only its pages, approvals, map areas and messages | `auth/access.py`; 18 auth tests |
| Security | scrypt hashes, 5-attempt lockout, session cookie holding a random token (hash stored), last-admin protection | `auth/store.py` |
| Agents on 3D map | Agents float over the area they serve; messages are arcs; play-by-message control | `ui/agent_map.py`; `tests/test_agent_map.py` |
| Simplification | Detail Simple/Full; Live Demo 630 to 411 words (-35%); role menus (3 to 17 pages) | `UX_INFORMATION_ARCHITECTURE.md` |
| Onboarding | 6-step tour per role, Guide page with glossary | `ui/onboarding.py` |
| Live data | MCI recorder, FAA, weather, radar, FlightAware, Claude analyst (Sonnet 5.5), regulatory watch (Haiku 5.5) | `LIVE_DATA_PLAN.md` |

Verification: 117 tests passed, 1 skipped; 20 of 20 browser tasks; 0 app exceptions; 0 horizontal overflow; only the known Streamlit navigation axe finding remains.

## 2. Measured findings (206 messages in the stored run)
- 82% of messages touch the Orchestrator; 0 go specialist to specialist; 0 go specialist to a person.
- Only the Orchestrator asks people (29 approval requests); people answer to the Approval Gate (29 decisions). Decisions in scenario runs are simulated and labelled so.
- Own bug found by tests: Crew scheduling saw 21 of 21 messages because the Orchestrator counted as its own agent. Fixed, with a test.
- Movement detection vs OpenSky: 6 of 11 departures on a 50-minute sample (small sample, not tuned). Full-day validation pending.

## 3. Known limits
Local-demo security only (no HTTPS, SSO, MFA, email reset). Recorder stops when the session closes. Plane-to-gate assignment and storm position are synthetic and labelled. Three old GitHub commits still carry a Claude trailer.

## 4. Open decisions
Retire 2D Agent Network; fold Control Room into My view; split MCI Live; test with 3 people per role.

## 5. Check-in plan (Nov 17)
See section "What to show" in the chat answer; summary: 6-minute demo (live data, agents on map, roles, Approval Gate, cost and faithfulness controls), then ask the guests 4 questions.

## 6. Guest research (public sources only)
- Carlos Solorzano: LinkedIn lists him as software developer and owner of InstantBits since Nov 2011, Wichita KS; earlier VP Product Development at Applianz Technologies.
- InstantBits Inc: publisher of the app Web Video Cast (browser to TV, Chromecast/DLNA), Android and iOS. Download figures differ by source (AppBrain: about 86 million on Google Play; AppGoblin: 4.5M on iOS).
- Lili Solorzano: only a RocketReach page listing a COO at Instantbits LLC (Wichita). Not confirmed to be the same person; verify before naming a role.
- Nothing public was found about their AI work. The claim "leading AI expert" comes from the course announcement, not from a source I verified.
