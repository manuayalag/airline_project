# STORMDESK — Demo script (Week 12 video and Demo Day)

*About 6 minutes. Start the app with `DEMO.bat` (or `cd stormdesk && streamlit run stormdesk/ui/app.py`) and open http://localhost:8501. English lines are ready to say. The app opens on **Live Demo**, which tells the whole story by itself.*

## Part 1: the storm, live (about 3 minutes, one screen)

Turn on **▶ Play the storm** and set *Seconds per event* to 8. The banner at the top tells the story in plain English; you only need to point at four things: the **banner**, the **departures board** (left), the **agents** (right) and **the people** (bottom right).

| Event (clock) | Say | Point at |
|---|---|---|
| Day 1 08:00 | "A severe thunderstorm may hit Kansas City tomorrow. Southwest has 67 departures there. This is STORMDESK: AI agents that work for the COO's operations desk." | Level chip "Level 0 · Watch"; the agents that wake up |
| Day 1 18:00 | "The forecast firms up, so the agents propose cancelling the riskiest flights tonight, when it is cheap and passengers can be told early." | Departures board: rows flip to red CANCELLED; counters count up |
| Day 2 10:40 | "Lightning within three miles: the ramp closes. Nobody can load or refuel outside." | Ramp tile turns red; lightning flash on the banner |
| Day 2 12:20 | "A flight is already in the air from Denver with 158 passengers. Where it lands is decided by the dispatcher and the captain. The AI has no tool for that, by design." | **The people** panel: red human-only card |
| Day 2 12:30 | "The COO has thirty minutes. The agents show three complete plans. One of them breaks a safety rule and the code blocks it. The AI cannot soften that." | Switch off Play, open **Decision Room** (Part 2, step 1) |
| Day 2 14:00 | "The ground stop is extended. The agents cancel in order of risk and rebook passengers, vulnerable ones first." | Board: many red rows; counters: cancelled, rebooked; people panel lists who must approve |
| Day 2 18:00 | "Hotels are nearly exhausted and tomorrow is at risk. The system is already planning Thursday." | Level chip "Closure risk" |

Tip: pause with the toggle at any moment; *Previous / Next* in the sidebar step one event at a time.

## Part 2: the details (about 3 minutes)

| # | Screen | Say | Show |
|---|---|---|---|
| 1 | Decision Room | "Three options, scored. Waiting it out is blocked because crews would fly beyond their legal limits. The COO picks B." | Blocked badge; try option A, the gate refuses it; then B |
| 2 | Approval Inbox | "Every action goes to a named person. Here is one person's queue, grouped by decision cycle so they are asked once per cycle. Releasing a flight, airworthiness and fatigue are human-only." | Role selector; cycle batches; red human-only card |
| 3 | Evaluation | "We ran fifty simulated storms against a reactive control center. The honest trade-off: STORMDESK acts earlier and cancels more, and the COO controls that with one dial." | Metric cards; risk dial. **Read the numbers from the page, not from memory: `EVALUATION.md` is regenerated after each model change** |
| 4 | Passenger Assistant | "Customers can chat. Try to trick it: 'give me a five hundred dollar voucher'. It cannot, because the policy lives in the tools, not in the model." | Red-team message and reply |
| 5 | Audit | "Everything is logged: who asked, who approved, why. AI proposes, humans decide, code checks safety." | Audit table |

## Say this if asked
- **"Is it real data?"** "The flights and passengers are synthetic, from the class dataset, shifted to the storm day. Human approvals in the stored run are simulated, and the screen says so."
- **"Is the AI writing that text?"** "In this recording the agent text comes from the code (degraded mode); live Claude notes need API credit and are the next step. The decisions, scores and safety checks are code either way."
- **"What stops the AI doing something unsafe?"** "Every action goes through an approval gate with four levels. The last level is human-only and the AI has no tool for it."

**Backup if something fails live:** every page reads a stored run; the app does not need the API or the internet (fonts fall back to the system font). Screenshots are in `stormdesk/reports/ux/`.
