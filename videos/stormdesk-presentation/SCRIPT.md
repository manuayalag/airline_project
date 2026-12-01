# SCRIPT: STORMDESK, the presentation as a film

Voice: Kokoro `am_michael` (local, free), speed 1.0. Each `|` splits the line into phrases; each phrase is one audio
file, so on-screen cues land on the phrase that names them. Facts come from the app screens, `EVALUATION.md`,
`EVALUATION_SCENARIOS.md`, the catalog (`workflow/catalog.py`), the permission table (`auth/access.py`) and the
deck. The storm day, its flights, crews and passengers are synthetic; human decisions in stored runs are simulated.

## 1. The problem
- **hook** (Live Demo, 12:20): Kansas City, storm day, twelve twenty. | The FAA stops every arrival. | Flight A31 is already in the air, | and the operations center has thirty minutes to decide.
- **title**: This is STORMDESK. | A desk of AI agents that helps an airline operations center get through a thunderstorm.
- **domino**: A storm is not one problem. It is a chain. | The forecast arrives the day before. | At twelve twenty, the ground stop. | At two, it is extended. | By six p.m., Thursday's first wave of flights is at risk.
- **nov13**: And this already happened. | On November thirteenth, an FAA ground stop of about four hours and twenty five minutes | disrupted more than ten thousand flights.

## 2. The idea and the rules
- **tasks**: Today, each piece is a separate task for a different person. | Check every crew's duty time. Find reserves. Rank diversions. | Rebook passengers, minors first. Book hotels. Draft the notices. | STORMDESK prepares all of it as one button.
- **rules**: Three rules. | Code decides what is legal. | AI explains and drafts. | People approve.
- **tiers**: The catalog has fifty six tasks. | Nineteen run on their own. Eight can be undone. | Twenty three need a named person. | And six only a person can do. The AI has no tool for them.
- **hub**: The agents never talk to each other. | They work through one hub, the Orchestrator, the only voice to the COO. | In one storm run, eighty two percent of two hundred and six messages passed through it, | and not one went from one specialist to another.

## 3. Signing in
- **login**: Ten roles sign in. | Each person sees only what they must act on. | Everything else is hidden, not greyed out.
- **tour**: The first sign in opens a short tour, | and it ends with a first mission.

## 4. The airport
- **airport**: Here is the whole picture: Kansas City airport, drawn from OpenStreetMap. | The Orchestrator sits on the terminal, with the agents around it in three groups: operations, passengers and control. | People sit on the band at the top.
- **characters**: Under the map, Inside the minds shows what each agent is doing, and what it asks a person for. | Every agent reads the same shared state, | and this cycle's changes are in amber.
- **messages**: Press Play. | Each of the twenty six messages travels from the sender to the receiver, and the receiver lights up. | Only the Orchestrator asks people, and people answer to the Approval Gate.
- **detail**: Pause, and the message opens below the map: | its full text, the reply, the action, who must approve it, and the numbers behind it.
- **live**: Switch Data to Live, | and the same map shows the real aircraft around Kansas City right now, | with FAA status and weather. | The number of people on board is an estimate.
- **workflow**: Every event goes through the same nine stages, from detect to monitor. | This page lights the stages this cycle ran.

## 5. Who decides what
- **coo_view**: Now, each person. | The COO gets one brief, | and only the decisions the COO can make.
- **decision**: At twelve thirty, three options. | Option A, wait it out, is blocked: four safety rule violations. | The AI cannot soften that.
- **decision_ab**: Try to choose A, and the system refuses. | Option B, targeted cancellations, passes the rules check. | The COO chooses B, and the plan goes through the approval gate.
- **coo_inbox**: At six p.m., an amber strip and a badge: | requests waiting for the COO, | like moving to the closure plan, and Thursday's first wave.
- **network**: Network operations sees which flights go, which wait and which divert. | Releasing, dispatching or diverting a flight is human only: | the dispatcher and the captain decide.
- **crew**: Crew scheduling sees who runs out of legal duty time. | Positioning reserve crews needs the scheduler's approval. | Calling fatigue belongs to the crew member alone.
- **maintenance**: Maintenance control watches aircraft close to a maintenance deadline. | It approves a ferry to a hangar. | Only a certified mechanic signs an aircraft as airworthy.
- **customer**: Customer service sees who has no seat yet, vulnerable passengers first. | It approves bulk rebooking, vouchers, | and custody plans for children flying alone.
- **assistant**: Passengers can chat with an assistant. | Ask it to ignore its rules for a five hundred dollar voucher, and it refuses. | A nine year old flying alone is handed to a person.
- **comms**: Communications approves every draft. | Passengers must be told within thirty minutes. | Speaking to the media stays human.
- **station**: The station sees the ramp, the gates and the hotel rooms, | and approves staffing and supplies for people stranded at the airport.
- **finance**: Finance and legal sees the money committed, | approves spending over the limit, | and reviews gray area cases.
- **scoped**: Same storm, ten views. | A crew scheduler never sees money. | Customer service never sees crews.

## 6. Beyond one storm
- **sim_intro**: Then we asked: what if it is not a storm? | The Simulator rebuilds November thirteenth as a systems outage: | no warning, and a nationwide stop at two fifty p.m. for about two hundred sixty five minutes.
- **sim_result**: The reactive control center cancels nine flights, all of them late. | STORMDESK cancels ten, and eight are late. | No vulnerable passenger is left without a seat, against forty one, | and tomorrow's first wave is covered.
- **sim_lesson**: Over fifty simulated outage days, the lesson is honest. | Acting early needs a warning. | Without one, late cancellations do not drop. | But vulnerable passengers, crews and tomorrow's first wave are still protected.
- **snow**: We also tried snow: deicing on every departure, and runways closed for plowing. | With the thunderstorm setting, STORMDESK cancels too much: nearly nine flights a day that could have flown. | So the COO keeps a dial, and each kind of event gets its own setting. | Vulnerable passengers, crews and the first wave stay protected in all three events.

## 7. The evidence and the limits
- **proof**: Over fifty simulated storms, | late cancellations drop thirty five percent. | No minor or wheelchair passenger is left without a seat. | Every first wave departure is covered. | And the modelled cost drops from four hundred seventeen thousand to two hundred seventy two thousand dollars a day.
- **price**: The price: twenty percent more cancellations, decided earlier. | False alarms cost flights, | and the COO can turn that dial.
- **labels**: Real, estimated or synthetic: every screen says which. | The storm day is synthetic. | The live feed only observes and explains. It never acts.
- **next**: Next, the smallest useful version at one station. | Then three real users per role. | Then plug it into the airline's own sign in and systems.
- **close**: Code decides. | AI explains. | People approve. | One button instead of many tasks.
