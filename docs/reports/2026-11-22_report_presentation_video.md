# STORMDESK report: 2026-11-22, the presentation as a video

Audience: Manu, for rehearsal and as a backup for Demo Day. Project: `videos/stormdesk-presentation/`.

## What was made
A narrated 7 min 24 s video (1920x1080, 30 fps) that tells the full presentation:
1. the problem (a storm is a chain; November 13 already happened);
2. the idea and the rules (one button; code decides, AI explains, people approve; 56 tasks by tier; the hub);
3. signing in and the tour;
4. the airport (3D map, agents, Inside the minds, shared state, messages newest first, one message opened, Live data, Workflow);
5. who decides what: COO, Decision Room (A blocked, B chosen), Inbox at 18:00, network operations, crew scheduling,
   maintenance control, customer service, Passenger Assistant, communications, station, finance and legal, ten views;
6. November 13 in the Simulator (systems outage) and the 50-day lesson;
7. the evidence, the price, real vs synthetic, what comes next, the close.

Every app image is a real capture of the running app (Playwright, 2x). Graphic scenes (domino, 56 tasks, hub, charts)
use only numbers from `EVALUATION.md`, `EVALUATION_SCENARIOS.md`, the catalog and the deck, with the source on screen.

| Piece | File |
|---|---|
| Script, one line per scene, phrases split by `|` | `videos/stormdesk-presentation/SCRIPT.md` |
| Visual rules (colours by meaning: blue code, green AI, amber people) | `SPEC.md` |
| Screen capture (roles, moments, message stepping) | `capture/capture_app.py` |
| Voice (Kokoro `am_michael`, local and free; one wav per phrase) | `build/voice.py` -> `build/timing.json` |
| Scenes and callout positions | `build/scenes.py`, `build/graphics.py` |
| Generator (writes `index.html` and `compositions/*.html`) | `build/build.py` |
| Render | `renders/stormdesk-presentation.mp4` (git-ignored) |

Rebuild: `python build/voice.py` (only changed phrases are re-spoken), `python build/build.py`, `npx hyperframes@0.9.77 render`.

## Evidence
- `hyperframes check`: ok, 0 errors (lint, runtime, layout, contrast, audio). Remaining infos are intended (camera plate larger
  than the frame) or transient (text scaling during a move).
- Every scene was looked at in snapshots; fixes applied: overlapping labels, a domino off the frame, a cut label in Workflow,
  a cursor left on screen, the Decision Room captured while still loading.
- Sound: narration plus 28 effects on visible actions (clicks, the refused option, the approval banner, chapter cuts).
  No music: the free music catalog needs a HeyGen sign-in. The mix was measured, not listened to.

## Found while making it (needs Manu)
- **November 13 numbers in the deck are out of date.** The Simulator's risk dial starts at λ = 0.8 (the Southwest pack value
  calibrated in S4). With it, the "Nov 13 ground stop" button gives: reactive 9 cancelled, all 9 late; STORMDESK 10 cancelled,
  8 late; vulnerable passengers without a seat 41 to 0; first wave uncovered 7 to 0; modelled cost $505,144 to $470,480.
  The deck's demo notes say 15 cancelled and 7 late, which is the result at λ = 1.0. The video uses the 0.8 numbers (what
  the button shows). Decide: update the deck notes, or move the dial to 1.0 during the demo and say so.
- **The live recorder was not running** (last data 92.8 h old, every source marked as error). It was run once without AI
  notes for the capture. Start `LIVE.bat` again before Demo Day.
- ffmpeg was missing on this PC; installed for the user in `C:\Users\infor\tools\ffmpeg` (npm packages `ffmpeg-static`,
  `ffprobe-static`). Not part of the repo.

## Limits
- The voice is synthetic (Kokoro). The film is a rehearsal and backup, not a replacement for presenting live.
- Callout positions are fixed to today's captures; if a page layout changes, re-capture and re-check `build/scenes.py`.
- The storm day, its flights, crews and passengers are synthetic, and the human decisions in stored runs are simulated;
  the film says so on screen.
- `assets/shots` (58 MB of PNG) and `assets/voice` (38 MB) are large; consider git-ignoring them (both are regenerable).
