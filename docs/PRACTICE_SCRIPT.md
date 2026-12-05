# STORMDESK: practice script

Deck: https://claude.ai/artifact/VKpM5nKPLs5i27NapdjvnX (18 slides). Say the quoted lines; **Click** lines are what you do.

## 1. STORMDESK

> Hi, I'm Manu. This is STORMDESK: a desk of AI agents that helps an airline operations center get through a thunderstorm.

> Three rules: code decides what is legal, AI explains, and people approve. One button instead of many tasks.

> The airport is Kansas City, but the user is the airline. Airline data is private, so flights and passengers are class and synthetic data. What I show is how the decisions would work.

## 2. A storm is a chain

> A storm is not one problem, it is a chain. The forecast arrives the day before. At 12:20, the FAA stops arrivals. By 6 p.m., Thursday's first wave is at risk.

> And this is not only a class case. On November 13, an FAA ground stop of about four and a half hours disrupted more than ten thousand flights.

## 3. One button instead of many tasks

> Today each of these is a separate task for a different person. STORMDESK prepares the whole plan, and the COO sees three options with cost and a rules check.

> Option A is blocked by the safety rules, so it cannot be approved. It is like a suggested reply in Gmail: the system drafts, the person decides.

## 4. Script, AI, person

> Everything that can be a script is a script. The solvers and safety rules decide what is legal, the same way every time, for free.

> The AI only explains and drafts, and every number it writes is checked against the data. Six decisions are human only, like releasing a flight or signing off an aircraft: the AI has no tool for them.

## 5. Agents work through one hub

> One Orchestrator is the hub, and it is the only voice to the COO. Around it, eleven specialists in three groups: operations, passengers and control.

> Specialists never talk to each other, and approvals go through the Approval Gate.

> We counted it in one storm run. Of 206 messages, 169 go to or from the Orchestrator, that is 82 percent. The others are human decisions and public notices. None go from one specialist to another.

## 6. Each person sees only what they need

> A crew scheduler does not need to see money, and customer service does not need to see crews. Ten roles, one permission table. What you cannot use is hidden, not greyed out.

## 7. Live demo

> Now, the live demo. Six stops, on the real app.

**Plan:** switch to the app tab and do the six stops below. When you finish, come back to the deck and press → until slide 14.

**Plan:** stay in the deck and press →. Slides 8 to 13 show the same stops.

## 8. Demo stop 1: the airport, live

**Click:** Watch › MCI airport. Data: Live (now).

> First, the airport, live. These planes, the FAA status and the weather are real, right now. People on board are an estimate.

## 9. Demo stop 2: agents at work, 12:30 replay

**Click:** Data: Replay. Jump to a key moment: Day 2 12:30. Press Play, then pause on an orange Approval request.

> Now the storm replay, at twelve thirty. Each message travels from the sender to the receiver. Only the Orchestrator asks people, and people answer to the Approval Gate.

## 10. Demo stop 3: Decision Room

**Click:** Decide › Decision Room. Click A: it is refused. Click B.

> In the Decision Room, option A breaks a safety rule, so the gate refuses it. Option B is recorded, and goes to the gate.

> Option A assumes one hundred and twenty minutes of delay. Option B assumes ninety, cancels one flight, and uses the pilot extension for two crews.

## 11. Demo stop 4: signed in as the COO

**Click:** Sign out, then the one-click COO button. Jump to Day 2 18:00.

> Signed in as the COO at six p.m., there is an amber strip. And only the COO's own approvals: Thursday's first wave, and the closure plan.

> This brief was written by Claude from the agents' notes, and code checks its numbers. It says custody is approved for all thirty three unaccompanied minors.

## 12. Demo stop 5: same storm, other people

**Click:** Sign out, one-click Crew scheduling. Then sign out, one-click Customer service.

> Same storm, other people. The crew scheduler sees only crews: who runs out of legal duty time, and who covers them. Four pages, not nine, and no money at all.

> Customer service sees who has no seat yet, vulnerable passengers first. Same data, each person sees only their part.

## 13. Demo stop 6: simulator, 13 November

**Click:** Sign out, then the one-click Observer button (the COO and crew roles have no Simulator). Understand › Simulator. Press Nov 13 ground stop. Then Event: Snow.

> Last stop: the simulator, with November thirteenth. The reactive center cancels nine flights, all of them late. STORMDESK cancels ten, and eight are late.

> And in the model, no vulnerable passenger is left without a seat, against forty one. It is a model, not what happened to Southwest.

## 14. 50 simulated storms

> We ran the same 50 simulated storms through a reactive control center and through STORMDESK.

> Late cancellations, less than two hours before departure, drop 35 percent: from about nine a day to six.

> In the simulation, no minors or wheelchair passengers are left without a seat, against 127, because we seat them first.

> Tomorrow morning is always covered, and passenger delay hours drop 36 percent.

> Delay and crew hotel costs drop about a third. That does not include the cost of the extra cancellations.

> The price: 20 percent more cancellations, decided earlier. False alarms cost flights, and the COO can turn a dial.

## 15. Three kinds of event

> We tested three events with the same system. In a systems outage like November 13 there is no warning, so late cancellations do not drop.

> In snow, our thunderstorm dial cancels too much: almost nine flights a day that could have flown. That is why the COO keeps the dial. In all three, vulnerable passengers, crews and the first wave stay protected.

## 16. Real data, always labelled

> Every screen says what is real, what is an estimate and what is synthetic. Aircraft, FAA status and weather are real. People on board are an estimate. The storm day is synthetic.

## 17. What comes next

> Next: the smallest useful version at one station. Then three real users per role, watching what they actually do. Then plug it into the airline's own sign-in and systems.

## 18. Code decides. AI explains. People approve.

> Code decides. AI explains. People approve. One button instead of many tasks.

> My question for you: what would you need to see before you trusted it?

