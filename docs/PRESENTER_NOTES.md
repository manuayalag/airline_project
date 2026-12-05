# STORMDESK: presenter notes (Demo Day)

Deck: https://claude.ai/artifact/VKpM5nKPLs5i27NapdjvnX (open Present, then the presenter view). 18 slides, about 11 minutes.
Questions and answers to study: `docs/QA_DEMO_DAY.md`.
Before you start: run LIVE.bat 15 minutes early, open the app in a second tab signed in as Administrator.
The live demo: Plan A is the real app (slide 7). Plan B is slides 8 to 13, the same six stops with real captures; slide 9 plays a short clip of the agents by itself.
Rehearsal video (all 18 slides with a voice): `videos/stormdesk-rehearsal/renders/stormdesk-rehearsal.mp4`.

## 1. STORMDESK
- TIME: 0:30
- IDEA (ES): Presentate y decí en una frase qué es. No expliques nada todavía.
- SAY: "Hi, I'm Manu. This is STORMDESK: a desk of AI agents that helps an airline operations center get through a thunderstorm."
- SAY: "Three rules: code decides what is legal, AI explains, and people approve. One button instead of many tasks."
- SAY: "The airport is Kansas City, but the user is the airline. Airline data is private, so flights and passengers are class and synthetic data. What I show is how the decisions would work."

## 2. A storm is a chain
- TIME: 0:50
- IDEA (ES): Una tormenta no es un problema, es una cadena. Y ya pasó de verdad el 13 de noviembre.
- SAY: "A storm is not one problem, it is a chain. The forecast arrives the day before. At 12:20, the FAA stops arrivals. By 6 p.m., Thursday's first wave is at risk."
- SAY: "And this is not only a class case. On November 13, an FAA ground stop of about four and a half hours disrupted more than ten thousand flights."
- IF ASKED (source): CNBC and FlightAware via Wikipedia. Sources differ, so say "more than ten thousand".

## 3. One button instead of many tasks
- TIME: 0:50
- IDEA (ES): Hoy son 6 tareas de 6 personas. STORMDESK arma todo y el COO elige entre 3 opciones. La A está bloqueada.
- SAY: "Today each of these is a separate task for a different person. STORMDESK prepares the whole plan, and the COO sees three options with cost and a rules check."
- SAY: "Option A is blocked by the safety rules, so it cannot be approved. It is like a suggested reply in Gmail: the system drafts, the person decides."

## 4. Script, AI, person
- TIME: 0:50
- IDEA (ES): Cada parte tiene un solo trabajo. Lo que puede ser código, es código.
- SAY: "Everything that can be a script is a script. The solvers and safety rules decide what is legal, the same way every time, for free."
- SAY: "The AI only explains and drafts, and every number it writes is checked against the data. Six decisions are human only, like releasing a flight or signing off an aircraft: the AI has no tool for them."
- IF ASKED (which six?): "Declaring a ground stop or closing the airport, signing off an aircraft as airworthy, releasing or diverting a flight, calling fatigue, changing a safety rule or a score weight, and speaking to the media."
- IF ASKED (cost): "About one cent per AI note. The regulatory watch costs 4.6 cents a run on a small model; on the largest it was 1.71 dollars, so we measured and switched."

## 5. Agents work through one hub
- TIME: 0:50
- IDEA (ES): Un solo Orquestador y 11 especialistas en tres grupos. Los números se contaron en la tabla de mensajes de una corrida.
- SAY: "One Orchestrator is the hub, and it is the only voice to the COO. Around it, eleven specialists in three groups: operations, passengers and control."
- SAY: "Specialists never talk to each other, and approvals go through the Approval Gate."
- SAY: "We counted it in one storm run. Of 206 messages, 169 go to or from the Orchestrator, that is 82 percent. The others are human decisions and public notices. None go from one specialist to another."
- IF ASKED (how did you measure it?): "Every message is saved with a sender and a receiver. We count them, and automated tests fail if a specialist messages another."
- IF ASKED (more orchestrators?): "Only if two stations are hit at once: a station orchestrator joins, but only the network one talks to the COO."

## 6. Each person sees only what they need
- TIME: 0:30
- IDEA (ES): Cada rol ve solo lo suyo. Lo que no te sirve, no aparece.
- SAY: "A crew scheduler does not need to see money, and customer service does not need to see crews. Ten roles, one permission table. What you cannot use is hidden, not greyed out."
- IF ASKED (security): "This is a demo sign-in. The real version plugs into the airline's own sign-in."

## 7. Live demo
- TIME: 0:15, then about 4 minutes in the app.
- SAY: "Now, the live demo. Six stops, on the real app."
- PLAN A: switch to the app tab and do the six stops below. When you finish, come back to the deck and press → until slide 14.
- PLAN B (no network or the app fails): stay in the deck and press →. Slides 8 to 13 show the same stops.

## 8. Demo stop 1: the airport, live
- CLICK: Watch › MCI airport. Data: Live (now).
- SAY: "First, the airport, live. These planes, the FAA status and the weather are real, right now. People on board are an estimate."
- IF THE NETWORK FAILS: show slide 8 and say "This is a capture of the live view."

## 9. Demo stop 2: agents at work, 12:30 replay
- CLICK: Data: Replay. Jump to a key moment: Day 2 12:30. Press Play, then pause on an orange Approval request.
- SAY: "Now the storm replay, at twelve thirty. Each message travels from the sender to the receiver. Only the Orchestrator asks people, and people answer to the Approval Gate."

## 10. Demo stop 3: Decision Room
- CLICK: Decide › Decision Room. Click A: it is refused. Click B.
- SAY: "In the Decision Room, option A breaks a safety rule, so the gate refuses it. Option B is recorded, and goes to the gate."
- SAY: "Option A assumes one hundred and twenty minutes of delay. Option B assumes ninety, cancels one flight, and uses the pilot extension for two crews."
- IF ASKED (does B use reserves?): "No new reserves. Its legality depends mostly on the shorter delay, which is an assumption from the class case."
- WHICH RULES (the screen says Blocking: F50 R6 ... F67 R1): R6 is the flight attendants' 14-hour duty limit, 14 CFR 121.467; R1 is the pilots' maximum flight duty period, 14 CFR 117 Table B.
- IF ASKED: "The rules check is code, the same every time. The AI explains the options but cannot change a FAIL."

## 11. Demo stop 4: signed in as the COO
- CLICK: Sign out, then the one-click COO button. Jump to Day 2 18:00.
- SAY: "Signed in as the COO at six p.m., there is an amber strip. And only the COO's own approvals: Thursday's first wave, and the closure plan."
- POINT AT the brief. SAY: "This brief was written by Claude from the agents' notes, and code checks its numbers. It says custody is approved for all thirty three unaccompanied minors."
- IF ASKED (did a person approve that?): "In this stored run the approvals are simulated, and labelled so."

## 12. Demo stop 5: same storm, other people
- CLICK: Sign out, one-click Crew scheduling. Then sign out, one-click Customer service.
- SAY: "Same storm, other people. The crew scheduler sees only crews: who runs out of legal duty time, and who covers them. Four pages, not nine, and no money at all."
- SAY: "Customer service sees who has no seat yet, vulnerable passengers first. Same data, each person sees only their part."
- IF SHORT ON TIME: show only the crew scheduler.

## 13. Demo stop 6: simulator, 13 November
- CLICK: Sign out, then the one-click Observer button (the COO and crew roles have no Simulator). Understand › Simulator. Press Nov 13 ground stop. Then Event: Snow.
- SAY: "Last stop: the simulator, with November thirteenth. The reactive center cancels nine flights, all of them late. STORMDESK cancels ten, and eight are late."
- SAY: "And in the model, no vulnerable passenger is left without a seat, against forty one. It is a model, not what happened to Southwest."

## 14. 50 simulated storms
- TIME: 1:00
- IDEA (ES): Un número, una frase. El precio, dicho de frente.
- SAY: "We ran the same 50 simulated storms through a reactive control center and through STORMDESK."
- SAY: "Late cancellations, less than two hours before departure, drop 35 percent: from about nine a day to six."
- SAY: "In the simulation, no minors or wheelchair passengers are left without a seat, against 127, because we seat them first."
- SAY: "Tomorrow morning is always covered, and passenger delay hours drop 36 percent."
- SAY: "Delay and crew hotel costs drop about a third. That does not include the cost of the extra cancellations."
- SAY: "The price: 20 percent more cancellations, decided earlier. False alarms cost flights, and the COO can turn a dial."
- IF ASKED (how is late defined?): "Decided less than two hours before departure, when passengers are already at the airport."
- IF ASKED (where the 127 comes from): "The counts of minors and wheelchair passengers come from the class dataset; the storms are simulated. The zero is there because our solver protects those passengers first. It shows the rule works, not what Southwest would get."
- IF ASKED (cost of cancellations): "We have not priced it yet. If each extra cancellation costs more than about twenty eight thousand dollars, the saving is gone."
- IF ASKED (where the costs come from): "100.76 dollars per delay minute and 47 dollars per passenger hour, from A4A industry figures. The 110 dollar crew hotel rate is our assumption."
- IF ASKED (honest gap): passengers without a seat the same day did not improve (3,490 to 3,579).

## 15. Three kinds of event
- TIME: 0:50
- IDEA (ES): Probamos tres eventos. Sin aviso no se puede anticipar. En nieve el dial cancela de más.
- SAY: "We tested three events with the same system. In a systems outage like November 13 there is no warning, so late cancellations do not drop."
- SAY: "In snow, our thunderstorm dial cancels too much: almost nine flights a day that could have flown. That is why the COO keeps the dial. In all three, vulnerable passengers, crews and the first wave stay protected."
- IF ASKED (snow numbers): "Snow parameters are assumptions, approved for the demo, with no source yet."

## 16. Real data, always labelled
- TIME: 0:30
- IDEA (ES): Siempre decimos qué es real, qué es estimado y qué es sintético.
- SAY: "Every screen says what is real, what is an estimate and what is synthetic. Aircraft, FAA status and weather are real. People on board are an estimate. The storm day is synthetic."
- IF ASKED (validation): "In a 50-minute sample, 6 of 11 departures matched OpenSky. A full-day check is still to do."

## 17. What comes next
- TIME: 0:30
- IDEA (ES): Empezar chico, mirar usuarios, enchufarlo a lo que ya tienen.
- SAY: "Next: the smallest useful version at one station. Then three real users per role, watching what they actually do. Then plug it into the airline's own sign-in and systems."

## 18. Code decides. AI explains. People approve.
- TIME: 0:30
- IDEA (ES): Cerrá con la frase y hacé la pregunta. Después, silencio y escuchá.
- SAY: "Code decides. AI explains. People approve. One button instead of many tasks."
- SAY: "My question for you: what would you need to see before you trusted it?" Then stop and listen.
