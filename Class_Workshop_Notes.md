# Class workshop notes (transcribed from whiteboard photos)

*Source: photos of the class whiteboard and flip charts, transcribed 2026-10-26. Handwriting was hard to read in places; uncertain words are marked with (?).*

## 1. Agents the class agreed on

1. **Orchestrator**
2. **Customer Service** (Southwest passengers)
3. **Aircraft / Route planning.** "Passenger" was crossed out, and so was "inc. air crew": crew is NOT inside this agent.
4. **Scheduling: personnel.** "Non air crew" was crossed out, so this covers all personnel, crew included.
5. **Communications**
   - internal
   - contractors / vendors
   - airport management
6. **Compliance / Safety** (produces a **score**)
7. **Maintenance**

## 2. Stakeholder groups (flip chart)

1. **Southwest direct contact**, split as *Employees by role* / *Customers by type*
2. ~~Airport direct contact~~ (crossed out)
3. **Operations control: airfield ops**
4. **Airport services:** food, customer service
5. **Airport compliance / regulation**

On the whiteboard each stakeholder sticky carries a group number (1 to 5). "1E" means Southwest employee and "1C" means Southwest customer.

## 3. Stakeholder journey map (whiteboard)

Rows: **Stakeholders/Users → User activity → User goals → How to communicate ("touchpoints") → What if? (needs / impact / actions) → AI + Human in the loop.** Green stickies are what AI does. Orange stickies are what a human does.

| Stakeholder (group) | Activity | Goal | Touchpoint | What if? (need/impact) | AI does (green) | Human does (orange) |
|---|---|---|---|---|---|---|
| Cabin crew (1E) | Assist the passengers | Keep them safe and satisfied | Internal direct call/DM | Schedule disrupted: reschedule, accommodate | Book rooms as needed; provide revised schedule recommendation | Authorize leave or change in schedule |
| Cleaning personnel (1E) | Clean | Maintain a clean and safe environment | External contact, contract POC (call/DM/email) | Schedule/priority changes | Generate revised schedules | Verify reports and schedules |
| ATC (3) | Keep track of flights; prioritize and coordinate take-off and landing | Optimize air traffic and ensure flight safety | Internal comms via radio | Restrict aircraft movements | AI can recommend the new schedule given a problem; detect bottlenecks in the schedule | Make final decisions |
| Airport management (3) | Operate facilities | Ensure smooth airport operations | Email, phone calls, internal messaging | Coordinate decisions about opening and closure of the airport | Analyze risks and recommendations | (none noted) |
| Pilots (3) | Flying aircraft | Arrive safely | Internal via radio call/DM | Follow communication procedures | **NO gen AI** | Enable autopilot |
| Emergency services (3) | Manage incident | Rapid response and protect passengers/crew | Phone calls, emergency radio, internal | Proceed with emergency procedures and be alert | Recommend the strategic point to be given an incident, or possible ones | (none noted) |
| Operations control: ramp and airfield operations (3) | Coordinate supporting services | On-time schedule | Phone calls, radio, internal | Re-route aircraft and reassign crew | Recommend gate assignments | Approve the gate assignments |
| Mechanics (1E) | Fix aircraft mechanical issues | Ensure maximum safety/usability of aircraft | Radio, ticket system, phone call (internal) | Prioritize the safety of the aircraft and check for any damages | Given a problem, give a set of possible solutions; source parts | Fix plane |
| Customer service at MCI (4) | Provide passenger info to customers | Improve experience, reduce stress | Chatbot, phone calls, in person (external) | Inform passengers about delays | Handle small/minor issues (chatbot, AI call agent) | Complex situations |
| Southwest at MCI (4) | Support SW priorities, communicate/facilitate locally | Provide local leadership to SW ops | Internal call, email, DM | Continuous updates | (none noted) | (none noted) |
| Southwest HQ: COO (1E) | BIG decision making | Improve/maintain operations of Southwest Airlines; maintain operation throughout the whole system | Call, email, DM (internal) | Timely updates; build a plan to manage the issue | Provide decision support | Make decisions and provide direction |
| Gate agents (1E) | Support ticketing and boarding, limited customer support | Get passengers safely on the plane (incl. luggage) | External: gate announcements through speakers | Broadcast gate updates, direct people | Provide info about passengers and possible solutions | Communicate with passengers |
| Caterers (4) | Provide food and drinks aboard flights | Keep customers satisfied | Contract POC, call/email (ext) | Schedule/priority changes | Generate revised schedules | Approve schedule |
| Other carriers (3) | Finding seats/routes for passengers | Get all passengers to destination | Digital system, email, call (ext) | Coordinate routes/rebooking with partners | Find available routes/seats within partner network | Confirm booking |
| Customs and Border Patrol (5) | Inspecting goods, interviewing inbound passengers | Ensure laws are followed for people/goods entering the U.S. | (line) | Schedule changes: lag between flights, surge of arrivals; adjust staffing | Generate revised schedules | Approve schedule changes |
| TSA (5) | Oversee security checkpoints | Keep all stakeholders safe | (line) | Schedule changes, lags/surges in passenger volume; adjust staffing | Generate revised schedules | (shared approval line) |
| FAA (5) | Monitor situation, provide guidance and resources as needed | Federal oversight and support for national airspace | (line) | Adjust staffing (reduce when flights suspended) | Generate revised schedules | (shared approval line) |
| Luggage handlers (5) | Move luggage, store as needed, weight and balance | Accurately sort luggage to proper locations | Call, radio (ext) | Communicate route changes, adjust priorities, update staffing plan | Clarify/confirm changes in luggage process; update staffing | (shared approval line) |
| Deice vendor (5) | Fill trucks, spray wings before takeoff | Maintain safe-to-fly aircraft | Radio call (ext) | Communicate schedule/priority changes (aircraft); adjust staffing | Schedule changes, state of aircraft updates | Confirmation |
| Fuel consortium (5) | Supply aircraft fuel | Ensure jets have correct fuel load to reach destination | Radio call (ext) | Communicate schedule/priority changes; adjust staffing | (shared) | (shared) |
| Customer service, Southwest (4) | Register and deal with complaints and customers | Successfully help the customer with any issue | External chatbot, call support | Crash due to HIGH volume; increase staff availability | Handle minor issues through chatbot / AI call agent | Complex situations |
| Concession vendors (4) | Sell food | Provide customers with resources to improve experience | (none) | Restock | (none noted) | (orange, blank) |
| Hotels and transport (4) | Host passengers needing a hotel room, get them to and from the airport if possible | Provide a comfortable stay | External call/text/email, website/app | Book all available rooms | See what hotels and amount of rooms are available; booking rooms | (none noted) |
| KC community | (no notes) | | | | | |

### Passenger types ("Customers by type", 1C)
Passenger on the last flight of the day; Southwest loyalty flyers; international passengers; medical-assistance passengers; wheelchair users; passengers with disabilities; connecting passengers; unaccompanied minors; terminating passengers; originating passengers.

- **Activities and goals:** get to the flight on time; get privileges like accommodation if the flight is cancelled due to airline fault; fly with points / be treated differently; go through immigration and get into the country; get help from cabin crew (safety); get help with the flight (avoid unnecessary stress); go to the next gate on time; get help from crew members (travel safely); wait for the flight (rest, go to the gate); go through TSA and find the gate (get to destination).
- **Touchpoints:** Email / Text / App; verbal (announcements, call, word of mouth); chat bot.
- **Needs:** book hotel; be up to date with the changing schedule; change/reschedule flight; contact customer service; get a refund or points if possible; rent a car; get certain benefits if eligible; seek help from airport staff (unaccompanied minors, wheelchair, people with disabilities).
- **AI:** simple redirection workflow/support.
- **Human:** face-to-face contact.

## 4. What this means for our design

- **The class agent list is the baseline.** Our earlier proposal (weather, aircraft, crew, passengers, hotels, communications, compliance, maintenance) maps onto it:
  - Weather/ATC sensing becomes an input to the Orchestrator and the Aircraft/Route agent.
  - Crew becomes part of Scheduling (personnel).
  - Hotels become part of Customer Service.
- **Compliance/Safety gives a score.** That fits a deterministic rule engine that scores every recommendation before a human sees it.
- **Communications has three audiences:** internal, contractors/vendors and airport management. Passenger communication sits with Customer Service.
- **The green/orange split is the decision-rights matrix.** AI generates, recommends, detects and books within limits. Humans authorize, approve, confirm, fix, and handle complex and face-to-face situations.
- **"NO gen AI" for flying.** Pilots and the flight deck are outside the system.
