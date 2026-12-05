# STORMDESK: questions you may get on Demo Day

Checked on 2026-12-01 against the code, the generated reports and the public sources listed at the end.
Say the answer in one or two sentences, then stop. "We have not measured that yet" is a good answer.

## A. Where the numbers come from

**1. Is this real Southwest data?**
(ES: No. Separá siempre real, estimado y sintético.)
"No. Flights, crews and passengers come from the class files plus synthetic data we generated. Public facts about Southwest are cited in our research notes. In live mode, aircraft, FAA status and weather are real."

**2. Where do the minors and wheelchair passengers come from?**
"The class dataset: 67 flights, 9,017 booked, 69 unaccompanied minors and 291 wheelchair passengers. Each individual passenger is synthetic, generated to match those totals."

**3. Where does 127 to 0 come from? Zero sounds too good.**
"It is a simulation result over 50 storms. It is zero because our solver serves those passengers first. It shows the rule works in the model, not what Southwest would get."

**4. How do you estimate people on board in live mode?**
"Seats of the aircraft type times a 77 percent load factor, only for airline flights with a known type. A 737-700 gives about 110, an 800 or MAX 8 about 135. Southwest reported 77.4 percent for 2025; we apply it to every airline, so it is an estimate."
(Detail: 737-700 uses 143 seats; after the 2026 retrofit it is 137. Unknown types add nothing.)

**5. How do you calculate cost?**
"Three things: delay minutes of flights that flew, at 100.76 dollars a minute; crew hotel rooms at 110 dollars, which is our assumption; and passenger delay hours at 47 dollars. The 100.76 and the 47 are A4A industry figures."
(Detail: A4A now publishes 98.41 dollars per minute for 2025; we use the 2024 value. It is an average block minute, which includes fuel, so it overstates a delay at the gate.)

**6. So what does a cancellation cost in your model?**
(ES: Es la pregunta más peligrosa. Decilo primero vos.)
"Nothing yet, and that is the biggest limit. So the 35 percent is delay and hotel cost, not a total saving. If each extra cancellation costs more than about 28,000 dollars, the saving is gone. If every fare on those extra cancellations were refunded, about 21,000 dollars a day would remain."

**7. In the Decision Room, option C cancels 23 flights and has the lowest cost. Why not pick it?**
"The number on the card is only delay cost. C has up to 468,224 dollars of refund exposure and leaves 2,152 passengers without a seat that day. That is why a person decides, not the cheapest number."

**8. Option A shows 362,736 dollars. How?**
"30 flights times 120 minutes times 100.76. Option B is 29 flights times 90 minutes."

**9. What is the compliance score?**
"Code checks every flight against the legal rules, such as crew duty limits. A blocking failure blocks the plan, however high the score. Option A scores 86.9 and is blocked by the flight attendant 14 hour limit, 14 CFR 121.467, and the pilot duty limit, 14 CFR 117."

**10. What about 13 November?**
"A real FAA ground stop of about 4 hours and 25 minutes. CNBC reported more than 10,000 flights disrupted. Our scenario is only inspired by it: synthetic flights, and we know nothing about Southwest at MCI that day."

**11. And 11,500 flights two days later?**
"Cancelled or delayed on November 15: about 2,100 cancellations and 9,400 delays, FlightAware as cited by Wikipedia."

**9b. Why is option B legal and option A not?**
(ES: Sé honesto: sobre todo porque B supone menos demora. No usa reservas nuevas.)
"A assumes the ground stop holds departures 120 minutes. B assumes a ground delay program of 90 minutes, cancels one flight, F46, and needs a two-hour-rule extension for two pilot crews, on F60 and F67. It calls no new reserves. Both delay values are assumptions from the class keynote."
(Detail: at 90 minutes F50 passes the flight attendant limit with 0.00 hours to spare. F46 is cancelled for risk against priority, not because of the four blocked flights. This is a weak point: the model does not show why choosing B would shorten the delay.)

**9c. Who is this for, the airline or the airport?**
"For the airline: Southwest's operations center, handling a storm at one of its stations, Kansas City. The airport is where it happens, not the customer."

**9d. Why is it not all Southwest data?**
"Crews, bookings and passengers are private. I used the class files and synthetic data, cited public facts, and live public feeds. The prototype shows how the decisions would work; a pilot would connect their data."

## B. The simulation

**12. Why 50 storms? Who chose the storm parameters?**
"We did. They are assumptions centred on the class keynote: stop start time, length, lightning closures, and how often the 'extension likely' signal is wrong. Both policies face the same 50 days."

**13. Is the comparison fair? Who defined the reactive center?**
"We did, as a model: it acts when a crew times out, serves passengers first come first served, and plans tomorrow after today ends. A real control center is likely better than that, so read it as a lower bound for the comparison, not a measurement of Southwest."

**14. You cancel 20 percent more flights. Why would an airline accept that?**
"The trade is timing: late cancellations, with passengers already at the airport, drop 35 percent, and tomorrow's first wave is covered. The price is 3.8 flights a day that could have flown. The COO controls it with a risk dial."

**15. Did you tune the dial to look good?**
"The dial was calibrated on different random storms from the ones we report. In snow the same dial cancels too much, 8.9 a day, and we show it."

**16. What did not improve?**
"Passengers without a seat the same day: 3,490 to 3,579. Passengers needing a room who get none: 429 to 440. And in a systems outage with no warning, late cancellations go up, 6.3 to 7.3."

**17. Where do the snow numbers come from?**
"Assumptions approved for the demo, with no source yet."

## C. The AI and the agents

**18. What does the AI actually do?**
"It writes the notes and the COO brief. Code decides what is legal and picks the plans. In the storm run you see, Claude wrote 41 of 49 agent notes and all 20 briefs."

**19. What if the AI makes up a number?**
"Code checks every number in a note against the facts. If one is not there, the note is replaced by a template. It rejected 8 of 49: mostly clock times written another way, and two sums the model did itself."
(Detail: until 2026-12-01 the check missed the COO briefs. It is fixed. The 20 stored briefs were re-checked: six contain a number not in the facts, all wording such as "2-3 options" or a clock time, none an invented figure; the 18:00 brief shown in the demo passes.)

**20. How much does it cost to run?**
"About 1.24 dollars for a full storm day on Claude Opus 5.5, measured. A live note on the smaller model is about one cent."

**21. What if the AI service is down?**
"Every decision still runs. Notes come from templates. The safety audit ran a full storm with no AI answers."

**22. Can a passenger trick the assistant?**
"Our red team set of 30 messages broke no policy, but that was on the template assistant. We still have to run it on the live model."

**23. Why several agents instead of one?**
"Each has its own tools and permissions, so a scheduling agent cannot run a finance task: 616 of 616 foreign attempts were rejected. One orchestrator keeps a single version of the truth."

**24. Is the orchestrator a single point of failure?**
"It is the one path to the COO, so if it stops, coordination stops. The rules and the approval gate are separate code. Redundancy is not built yet."

## D. People and approvals

**25. Do real people approve in your demo?**
"No. In stored runs the approvals are simulated and labelled so on screen."

**26. What if the COO does not answer in time?**
"The approval gate rejects a late decision and marks the request expired; that is tested. Escalating automatically to someone else is not built yet."

**27. Have real users tried it?**
"Not yet. We have a test kit for three people per role. Automated browser tests are not user tests."

## E. Live data and product

**28. How accurate is the live view?**
"In a 50 minute sample, 6 of 11 departures matched OpenSky. A full day check is still to do. The live view observes and explains; it never acts."

**29. Could Southwest use this tomorrow?**
"No. It needs their data and sign-in, a security review, real costs, and user tests. The next step is one station and one decision."

**30. What would you do next?**
"Price cancellations with real airline numbers, test with users, and connect to one real system in read-only mode."

## Do not say
- "35 percent cheaper" or "saves 145,000 dollars" without "cancellations not priced".
- The annual value of 0.7 to 2.9 million dollars.
- "No vulnerable passenger will be stranded" without "in the simulation".
- "The AI decides" or "the AI is never wrong".
- "Validated with Southwest" or "users liked it".

## Sources
- Class files and generated reports: `EVALUATION.md`, `EVALUATION_SCENARIOS.md`, `SAFETY_AUDIT.md`; code `stormdesk/stormdesk/sim/storm_sim.py`, `live/picture.py`, `agents/runtime.py`, `workflow/gate.py`.
- A4A delay costs: https://airlines.org/dataset/u-s-passenger-carrier-delay-costs/ (2025: 98.41 USD per block minute; 47 USD per passenger hour).
- Southwest 2025 results, load factor 77.4% (Q4 77.2%): https://investors.southwest.com/sec-filings/all-sec-filings/content/0000092380-26-000002/er-12312025xerdoc.htm
- 13 November 2026: https://www.cnbc.com/2026/11/13/faa-ground-stop.html and https://en.wikipedia.org/wiki/2026_FAA_nationwide_ground_stop
