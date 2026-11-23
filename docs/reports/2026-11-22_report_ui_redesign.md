# STORMDESK report: 2026-11-22, UI review and "Agents at work"

Audience: Manu. Full review and design system: `docs/UI_REVIEW_AND_DESIGN_SYSTEM.md`.

## What changed
| Area | Change | Files |
|---|---|---|
| Airport page | New default view **Agents at work**. It is a 2D plan of MCI from OpenStreetMap with the Orchestrator on the terminal and the specialists on a ring in the order of their real bearing. People are on a top band and code services are diamonds. Each message travels as a packet, the receiver pulses and the sender shows a verb. Playback runs in the browser (custom component v2), so Play, step and scrub do not rerun the page. When you pause, the message detail and "Inside the minds" update under the map. | `ui/agent_stage.py` (new), `ui/airport.py` |
| Airport page | View switch (Agents at work, 3D airport, Network) on its own row. Characters only in 3D. Compare switches to 3D. Title "MCI airport" instead of "MCI airport, live" during a replay. 3D map height 330 to 480 px. | `ui/airport.py`, `ui/app.py` |
| Decision Room | "Your call" moved directly under the three options; the chart went into an expander with readable axis names | `ui/app.py` |
| Approval Inbox | "Approval load so far" chart only when it compares more than one role | `ui/app.py` |
| Live feeds | Chips say "stale" in words; a caption gives the next step (start LIVE.bat) | `ui/live_mci.py` |
| Legibility | Area card text 0.74 to 0.8 rem | `ui/airport.py` |
| Tests | New `tests/test_agent_stage.py`: hub in the middle, people on the top band, no two stations closer than 80 px, every message has both ends, reduced motion and ARIA present. Browser tasks updated for the new default view. | `tests/`, `ui/ux_test.py` |

## Evidence
- `python -m pytest`: 132 passed, 1 skipped (129 before plus 3 new).
- Browser check of the stage: 0 app exceptions. Playback moves the counter (1 / 26 after Play) without a rerun. Labels
  are legible at 1440 px.
- `ux_test`: see `UX_TEST_REPORT.md` for this run.

## Design decisions (and why)
- **2D plan instead of the tilted 3D for the agents.** The question on that page is "who is talking to whom". A flat plan
  with fixed stations answers it with no depth ambiguity, and it renders the same in headless Chrome and in the video.
  The 3D airport stays for gates, ramp and storm.
- **Ring by real bearing, not real position.** Real positions put twelve agents inside 1.5 km, so labels overlapped.
  The ring keeps the "A side stays on the A side" logic and shows the hub-and-spoke rule. It is labelled schematic.
- **Shape plus colour.** Circle for AI, rounded square for people, diamond for code, so meaning survives colour blindness
  and greyscale projectors.

## Open after the first round (all resolved in the second round below)
- Drop the duplicate toast for approvals: done.
- Move page navigation to the top bar: done.
- Re-record the Airport scenes of the presentation video with the new stage: done.

## Second round (same day, Manu: "hacelo")
| Area | Change |
|---|---|
| Navigation | Top bar with the six sections as menus; the sidebar keeps only the storm clock; the role card moved to the bottom (rendered in a `finally`, so Sign out survives a refused page) |
| Notifications | Approval toast removed (`notify.new_count`): the banner on every page and the menu badge carry it |
| Decision Room | Each option is one compact card: status chip, four figures in tabular mono, the blocking rules in red, a red border on the blocked option, "COO chose" as a chip instead of an emoji. The whole task (options, figures, choice) fits a 1440×900 screen |
| Look | Flat background (the two decorative radial glows are gone) |
| Agents at work | Rail labels kept inside the frame; old feed cards dim by colour, not opacity (contrast); idle stations dim their shape, not their name; hover only on fine pointers; tabular counter; long texts clamp; the detail and "Inside the minds" are stacked full width; the minds panel follows the selected message; a frame-exact drawing hook for recordings |
| Live feeds | Stale feeds say "stale" with the next step |
| Simulator | Stop length is hidden (not greyed out) when the stop lasts into the night |
| Accessibility | Heading order fixed; the phone navigation list marked presentational (a Streamlit markup issue) |
| Video | Airport chapter re-recorded with the new stage: a frame-exact clip of messages travelling (event, ask, report, then two rounds of a person asked and answering the gate), the plan with the hub and the people band, Inside the minds and the selected message |

Evidence: `pytest` 132 passed, 1 skipped; `ux_test` 23/23 tasks, 0 exceptions, 0 overflow (see `UX_TEST_REPORT.md`).
