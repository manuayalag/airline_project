# STORMDESK UI: design system and usability review (2026-11-22)

Design read: an operations console for airline duty staff and a Demo Day audience, dark and calm, with medium-high
density. It follows the honest-console family (Linear or Datadog without the decoration), not a marketing page. Dials:
variance 3, motion 4, density 7.

Sources: real captures of every role and page, taken with the Playwright capture script on 2026-11-22. Rules come from the
`developing-with-streamlit`, `design-taste-frontend` (anti-slop rules only; it excludes dashboards) and
`find-animation-opportunities` skills, plus WCAG 2.2 AA.

---

## Part 1. Design system

### 1.1 Structure and navigation
| Layer | What it holds | Rule |
|---|---|---|
| Navigation (sidebar, top) | Pages by section: Watch, Decide, Understand, Operate, Admin, Help | A role sees only its own pages. Hide, do not grey out (unchanged). |
| Storm clock (sidebar, below nav) | Jump to a key moment, Previous / Next, Moment, level chip | One clock for the whole app; every page reads the same moment. |
| Page header | Title (sentence case) + one primary control row | At most one row of controls above the content. |
| Situation banner | Level + the moment's headline | Once per page, never repeated in toasts. |
| Content | The page's one job | Primary action within the first screen. |
| Footnotes | Sources, synthetic labels | `foot` style, never in the way of the action. |

### 1.2 Colour with a purpose (one meaning per colour, app and film alike)
| Token | Hex | Means | Never used for |
|---|---|---|---|
| `--code` | #60A5FA | code, rules, real data feeds, Approval Gate | decoration |
| `--ai` (accent) | #34D399 | AI agents; also the single interactive accent (primary buttons, focus ring, selection) | warnings |
| `--human` | #F59E0B | people: approvals, decisions, waiting for you | AI output |
| `--bad` | #F87171 | blocked, refused, ramp closed, human-only | emphasis |
| Ink / dim / muted | #EAF0F8 / #A9B6C9 / #7E8BA0 | text levels (muted only for footnotes, ≥ 4.5:1 on #070B14) | body text in muted |
| Surface / panel / line | #070B14 / #0F1626 / #22304A | grounds and hairlines | |
| Chart series | STORMDESK #3987e5, reactive #d95926 | validated dataviz order | |

Colour never carries meaning alone: shape does too (agent = circle, person = rounded square, code = diamond), and every
status chip has a text label.

### 1.3 Type
- Plus Jakarta Sans for UI (already loaded), JetBrains Mono for numbers that change (counters, times, tabular figures).
- Scale (rem): 0.8 footnote · 0.875 body small · 1 body · 1.1 section · 1.35 page subhead · 2 page title. Nothing readable
  below 0.8 rem (12.8 px); card text was 0.72-0.74 rem and is now 0.8.
- Sentence case everywhere; no em-dashes in visible text (project rule).

### 1.4 Space, shape, elevation
- 4-point grid: 4, 8, 12, 16, 24, 32. Card padding 14-16, section gap 24.
- Radius lock: cards 16, controls 10, chips and pills full. No other radii.
- Elevation only for overlays (dialogs, the stage's side panel); cards are borders plus surface tint, not shadows.

### 1.5 Motion (tokens in `theme.py`, extended)
- Ease out `cubic-bezier(0.23, 1, 0.32, 1)`; press 140-160 ms `scale(.96)`; enter 240-300 ms; message travel 950 ms
  (explanatory, rare).
- Motion must explain a change: a message travelling, a station receiving, a number moving. Off or instant under
  `prefers-reduced-motion`.

### 1.6 States every component must have
| State | Pattern | Example in the app |
|---|---|---|
| Empty | Say why and how to fill it | Inbox: "Nothing is waiting for you at this moment. Move the moment forward…" |
| Loading | Skeleton in the final shape (Streamlit default); slow work last on the page | Simulator, Decision Room |
| Error | Inline, with the next step | Live feeds: "error, 92.8 h ago" must add "Start LIVE.bat" (to do) |
| Stale | Show age plus an amber label, not just colour | Live chips (to do: say "stale") |
| Refused | Red alert that names the rule | Decision Room option A |

---

## Part 2. Usability review: the 5 biggest points of friction

Scale: severity 1-4 (Nielsen). Rated on the captures before the changes.

### F1. The Airport page buries its subject (severity 4)
**Seen:** 9 controls in two rows before the map; the map is 330 px tall, the smallest block on its own page. The title
said "MCI airport, live" while showing a replay. The agents floated at different heights in a tilted 3D view, so who was
where and who talked to whom did not read. Playing the messages reran the whole page every 1.3 s, which was slow and
choppy (Manu's own feedback).
**Evaluation:** visual hierarchy inverted (controls above the content), high cognitive load (two playback systems: the
storm and the messages), title contradicts the data mode, and motion was hindered by reruns.
**Changes (done):**
- New default view **Agents at work**: a 2D plan of MCI from OpenStreetMap, the Orchestrator on the terminal, specialists
  on a ring around it in the order of their real bearing, people on a top band, code services as diamonds.
- Each message travels as a packet from sender to receiver, the receiver pulses, and the sender shows a verb ("asks",
  "reports", "asks for approval").
- Playback runs in the browser (custom component v2): Play, step and scrub never rerun the page. The detail panel updates
  when you pause.
- 3D airport and Network stay one click away. The view switch got its own row, Characters lives only in 3D, and the title
  is "MCI airport".
**Why:** the page answers one question ("what are the agents doing right now?"). The plan plus travelling messages shows
the hub-and-spoke rule and the Approval Gate without reading anything.

### F2. The Decision Room hides the decision (severity 4)
**Seen:** the only action on the page ("Your call") was about 900 px below the options, after a grouped bar chart with
raw column names (`pax_on_cancelled`).
**Evaluation:** the primary CTA was out of view on a 900 px screen, and the chart repeated the numbers already shown in the
three columns (redundant load).
**Changes (done):** "Your call" moved directly under the three options, in a bordered block. The chart went into
"Compare the options in a chart", with readable axis names.
**Why:** proximity (Gestalt). The choice sits next to the thing chosen, and the first screen now holds the whole task.

### F3. One approval, announced three times (severity 3)
**Seen:** an amber banner, a menu badge "(1 new)" and a toast "1 new approval for you" say the same thing at once, and the
toast covers the banner. The Inbox then opened with a 400 px chart, "Approval load so far", showing a single bar for a
person with 3 requests.
**Evaluation:** notification redundancy raises noise and teaches people to ignore alerts, and a chart with one bar carries
no information.
**Changes:**
- Done: the load chart now appears only when it compares more than one role.
- Proposed: keep the banner (persistent) and the badge (navigation); drop the toast, or show it only on pages that have
  no banner.

### F4. The sidebar mixes navigation and the storm clock (severity 3)
**Seen:** for wide roles, 18 pages collapse into "View 8 more", while 9 replay controls (Jump, Previous, Next, Detail,
Moment, event text, level, disclaimer, run) sit under them, plus the role card and Tour/Sign out.
**Evaluation:** primary navigation is truncated and secondary controls compete with it (Hick's law, scanning cost).
**Changes (proposed, needs a decision because tests and muscle memory depend on it):**
- Move page navigation to the top bar (`st.navigation(position="top")`, sections as menus) and leave the sidebar to the
  storm clock.
- Show "Detail: Simple / Full" only on pages that use it.

### F5. Small text and colour-only states (severity 2)
**Seen:**
- Area card text was 11.8 px and message cards were 12-13 px.
- Live feed chips turn amber when stale but only say "ok, 5.1 h ago".
- The message detail shows raw JSON.

**Evaluation:**
- Text under about 12.8 px fails legibility on projectors and laptops.
- State shown only by colour fails WCAG 1.4.1.
- Raw JSON adds cognitive load for non-engineers.

**Changes:**
- Done:
  - Area card text raised to 12.8 px (0.8 rem).
  - The new stage uses 13-14 px text, shapes as well as colours, labels on every control, `aria-live` on the message
    feed, keyboard arrows and focus rings.
- Proposed:
  - Chips should say "stale" and give the next step.
  - Numbers in message details should become a small key-value table.

---

## Part 3. Motion: what was added and what was refused

| # | Where | Purpose | Frequency | Motion |
|---|---|---|---|---|
| 1 | Agents at work, message travel | Explanation (who talks to whom) | Occasional | Path draws and packet travels in 950 ms, cubic ease-out; receiver ring scales 1 to 2.2 and fades over 620 ms |
| 2 | Agents at work, sender verb | State indication | Occasional | Label fades in over 160 ms during travel |
| 3 | Stage controls | Feedback | Tens per session | Press `scale(.96)`, 140 ms |
| 4 | Stations not yet involved | State indication | Occasional | Opacity 0.42 to 1 over 240 ms when first reached |

All four respect `prefers-reduced-motion`: travel and pulses become instant.

Refused:
- Sidebar navigation hover motion (used hundreds of times a day).
- Line-drawing on the Evaluation charts (people are reading data).
- Animating the moment slider (frequent, and it reruns the page).
- Glow or particles on the map (decoration; the "AI slop" tell).

## Part 4. Next, in order of value
1. Run `ux_test` after each change. Re-record the Airport scenes of the video with the new stage.
2. F3 toast decision and F4 top navigation (needs Manu: it changes muscle memory and the test selectors).
3. Stale and error states for the live feeds with the next step ("Start LIVE.bat").
4. Message numbers as a small table instead of JSON.
