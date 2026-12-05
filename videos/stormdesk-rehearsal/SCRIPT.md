# SCRIPT: STORMDESK Demo Day rehearsal

The talk as Manu gives it: the 12 deck slides in order, each with its SAY lines from the speaker notes
(`docs/PRESENTER_NOTES.md`), and the six demo stops on the real app (slides 8 to 13). Voice: Kokoro `am_michael` (local).
`|` splits a line into phrases (one audio file each). Numbers come from the app, EVALUATION.md and EVALUATION_SCENARIOS.md.

## Slides 1 to 6
- **cover**: Hi, I'm Manu. | This is STORMDESK: a desk of AI agents that helps an airline operations center get through a thunderstorm. | Three rules: code decides what is legal, AI explains, and people approve. | One button instead of many tasks. | The airport is Kansas City, but the user is the airline. | Airline data is private, so flights and passengers are class and synthetic data. | What I show is how the decisions would work.
- **domino**: A storm is not one problem, it is a chain. | The forecast arrives the day before. | At twelve twenty, the FAA stops arrivals. | By six p.m., Thursday's first wave is at risk. | And this is not only a class case. | On November thirteenth, an FAA ground stop of about four and a half hours disrupted more than ten thousand flights.
- **button**: Today each of these is a separate task for a different person. | STORMDESK prepares the whole plan, and the COO sees three options with cost and a rules check. | Option A is blocked by the safety rules, so it cannot be approved. | It is like a suggested reply in Gmail: the system drafts, the person decides.
- **roles3**: Everything that can be a script is a script. | The solvers and safety rules decide what is legal, the same way every time, for free. | The AI only explains and drafts, and every number it writes is checked against the data. | Six decisions are human only, like releasing a flight or signing off an aircraft: the AI has no tool for them.
- **hub**: One Orchestrator is the hub, and it is the only voice to the COO. | Around it, eleven specialists in three groups: operations, passengers and control. | Specialists never talk to each other, and approvals go through the Approval Gate. | We counted it in one storm run. | Of 206 messages, 169 go to or from the Orchestrator, that is 82 percent. | The others are human decisions and public notices. | None go from one specialist to another.
- **scoped**: A crew scheduler does not need to see money, and customer service does not need to see crews. | Ten roles, one permission table. | What you cannot use is hidden, not greyed out.

## Slides 7 to 13: the live demo
- **demo**: Now, the live demo. | Six stops, on the real app.
- **d1**: First, the airport, live. | These planes, the FAA status and the weather are real, right now. | People on board are an estimate.
- **d2**: Now the storm replay, at twelve thirty. | Each message travels from the sender to the receiver. | Only the Orchestrator asks people, and people answer to the Approval Gate.
- **d3**: In the Decision Room, option A breaks a safety rule, so the gate refuses it. | Option B is recorded, and goes to the gate. | Option A assumes one hundred and twenty minutes of delay. | Option B assumes ninety, cancels one flight, and uses the pilot extension for two crews.
- **d4**: Signed in as the COO at six p.m., there is an amber strip. | And only the COO's own approvals: Thursday's first wave, and the closure plan. | This brief was written by Claude, and code checks its numbers. | It says custody is approved for all thirty three unaccompanied minors.
- **d5**: Same storm, other people. | The crew scheduler sees only crews: who runs out of legal duty time, and who covers them. | Four pages, not nine, and no money at all. | Customer service sees who has no seat yet, vulnerable passengers first. | Same data, each person sees only their part.
- **d6**: Last stop: the simulator, with November thirteenth. | The reactive center cancels nine flights, all of them late. | STORMDESK cancels ten, and eight are late. | And in the model, no vulnerable passenger is left without a seat, against forty one. | It is a model, not what happened to Southwest.

## Slides 14 to 18
- **proof**: We ran the same 50 simulated storms through a reactive control center and through STORMDESK. | Late cancellations, less than two hours before departure, drop 35 percent: from about nine a day to six. | In the simulation, no minors or wheelchair passengers are left without a seat, against 127, because we seat them first. | Tomorrow morning is always covered, and passenger delay hours drop 36 percent. | Delay and crew hotel costs drop about a third. | That does not include the cost of the extra cancellations. | The price: 20 percent more cancellations, decided earlier. | False alarms cost flights, and the COO can turn a dial.
- **events**: We tested three events with the same system. | In a systems outage like November thirteenth there is no warning, so late cancellations do not drop. | In snow, our thunderstorm dial cancels too much: almost nine flights a day that could have flown. | That is why the COO keeps the dial. | In all three, vulnerable passengers, crews and the first wave stay protected.
- **real**: Every screen says what is real, what is an estimate, and what is synthetic. | Aircraft, FAA status and weather are real. | People on board are an estimate. | The storm day is synthetic.
- **next**: Next: the smallest useful version, at one station. | Then three real users per role, watching what they actually do. | Then plug it into the airline's own sign-in and systems.
- **close**: Code decides. AI explains. People approve. | One button instead of many tasks. | My question for you: what would you need to see before you trusted it?
