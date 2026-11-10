# 04: Data sources, APIs and rules for each agent

*Research subagent report, 2026-10-26. **[UNVERIFIED]** = secondary, dated, or the official page could not be opened.*

## 0. Most important findings
- **Southwest Contract of Carriage, 58th revision (effective 09/24/2026).** Its "Force Majeure Event" definition includes storms, rain, wind, fog and flooding. So **a thunderstorm IROPS is legally uncontrollable**, and hotel and meal entitlements depend on that. https://www.southwest.com/assets/pdfs/corporate-commitments/contract-of-carriage.pdf
- **Refunds (14 CFR 260) apply regardless of cause.** A significant delay or change is ≥3 h domestic or ≥6 h international. https://www.law.cornell.edu/cfr/text/14/260.2
- **The DOT cash-compensation proposal was withdrawn in late 2025.** Sources give different dates; check the Federal Register. https://thepointsguy.com/news/trump-administration-withdraws-airline-compensation-rule
- **FAA NAS Status is free JSON/XML and updates every minute.** Production-grade feeds require FAA SWIM/SCDS and a signed agreement.
- **FlightAware AeroAPI Personal tier allows academic use** and includes $5/month free. https://www.flightaware.com/commercial/aeroapi/

## 1. Orchestrator
**Data feeds**
- **FAA NAS Status** (https://nasstatus.faa.gov). User guide: https://nasstatus-alpha.faa.gov/static/media/NASStatusUserGuide.cccc6d48.pdf
  - JSON endpoint: `https://nasstatus.faa.gov/api/airport-events`, one object per airport. Fields:
    - `groundStop`, `groundDelay`, `airportClosure`
    - `arrivalDelay`, `departureDelay`, `deicing`
    - `freeForm` (NOTAM text)
    - `airportConfig`, which carries `arrivalRate`, i.e. the airport arrival rate (AAR). [GDP sub-schema UNVERIFIED]
  - Legacy XML endpoint: `https://nasstatus.faa.gov/api/airport-status-information`. Parse every `Delay_type` block.
  - Ground Stop **Probability of Extension (POE)**: Low <30%, Medium 30–60%, High >60%. Each Ground Stop also gives a next-update time and a scope.
  - Each GDP gives average delay, reason, scope, the ATCSCC advisory, and an hourly trend.
- **ATCSCC advisories:** https://www.fly.faa.gov/adv/advAdvisoryForm. Keeps 15 days of history. No API, so it has to be scraped.
- **EDCT lookup:** https://www.fly.faa.gov/edct/
- **Production feed: FAA SWIM via SCDS.** The TFMS Flow feed carries GS, GDP, AFP, CTOP, reroutes, advisories and airport rates over Solace JMS. Getting access takes a data.faa.gov account plus signed agreements. https://www.faa.gov/air_traffic/technology/swim/news

**Rules**
- **Escalation state machine:** Normal → GDP → GS → Closure. Drive it from NAS Status and the Ground Stop POE.
- **Single source of truth:** one versioned event log. Messaging follows CDC CERC: be first, be right, be credible, express empathy, promote action, show respect. https://cdc.gov/radiation-emergencies/php/communication-resources/cerc-rad.html

## 2. Aircraft / Route planning
**Weather data**
- **aviationweather.gov Data API.** Free, no key needed. Example: `https://aviationweather.gov/api/data/metar?ids=KMCI&format=json`.
  - Products: METAR, TAF, PIREP, SIGMET, G-AIRMET, CWA, and **TFM Convective Forecast (TCF)**. OpenAPI spec at `/data/schema/openapi.yaml`.
  - Limits: 100 requests/min, 1 request/min per endpoint, 400 entries per response, HTTP 429 when throttled.
  - **Requires a custom User-Agent.**
  - https://aviationweather.gov/data/api/

**Flight data**
- **FlightAware AeroAPI** (REST, `x-apikey` header):
  - Personal: free $5/month, no alerts.
  - Standard: $100/month minimum.
  - Premium: $1,000/month minimum.
- **OpenSky Network:** free for research. Requires OAuth2 client credentials since March 2026.
- **Cirium / OAG / AviationStack:** paid.

**Fleet**
- 737-700: 288 aircraft, 137 seats (143 before the retrofit; keep this configurable).
- 737-800: 192 aircraft, 175 seats.
- MAX 8: 323 aircraft, 175 seats.
- All-MAX planned by 2031.
- Source: https://en.wikipedia.org/wiki/Southwest_Airlines_fleet

**Rules**
- **GDP/EDCT:**
  - Wheels-off must fall within **−5/+5 min of the EDCT**.
  - Adaptive compression can move EDCTs earlier, so poll them continuously.
  - No release while a Ground Stop is active.
  - Sources: https://nbaa.org/aircraft-operations/airspace/tfm/tools-used-for-traffic-flow-management/ground-delay-program-gdp/ ; https://www.faa.gov/documentLibrary/media/Notice/N7110.612.pdf
- **CDM slot allocation:**
  - The FAA allocates slots by Ration-by-Schedule, then runs compression.
  - A flight can never be moved earlier than its scheduled time.
  - Airlines may swap slots among their own flights (slot credit substitution).
  - **Prototype rule:** give priority to flights with unaccompanied minors, last-of-day connections and high load factor.
- **Dispatch (Part 121):**
  - PIC and dispatcher both sign the release (121.663).
  - Redispatch if an intermediate stop lasts more than 1 h (121.593).
  - An alternate is required unless ceiling is ≥2,000 ft and visibility ≥3 mi from ETA−1h to ETA+1h (121.619).
  - Fuel = trip + most distant alternate + 45 min (121.639).
- **International diversions:**
  - Notify CBP.
  - Uncleared passengers may only go to a sterile area.
  - Do not hold passengers aboard more than 4 h.
  - Source: https://cbp.gov/sites/default/files/assets/documents/2019-Sep/CBP-Memo-Carriers-Flight-Diversion-20190516-seal-508.pdf
- **MCI:** new 39-gate terminal (March 2023). Southwest had 62 daily departures to 26 nonstops then. [current numbers UNVERIFIED]

## 3. Scheduling (crew and personnel)
**Crew bases:** ATL, BWI, MDW, DAL, DEN, HOU, LAS, LAX, OAK, MCO, PHX, BNA, and **AUS from March 2026**. **MCI is NOT a crew base**, so MCI crews are always away from base and need hotels. https://investors.southwest.com/news-events/press-releases/detail/1910/southwest-airlines-to-open-new-crew-base-for-pilots-and-flight-attendants-at-austin-bergstrom-international-airport-aus

**Part 117 Table B: maximum flight duty period (FDP), in hours.** Columns are flight segments; rows are acclimated start time.

| Start | 1 | 2 | 3 | 4 | 5 | 6 | 7+ |
|---|---|---|---|---|---|---|---|
| 0000–0359 | 9 | 9 | 9 | 9 | 9 | 9 | 9 |
| 0400–0459 | 10 | 10 | 10 | 10 | 9 | 9 | 9 |
| 0500–0559 | 12 | 12 | 12 | 12 | 11.5 | 11 | 10.5 |
| 0600–0659 | 13 | 13 | 12 | 12 | 11.5 | 11 | 10.5 |
| 0700–1159 | 14 | 14 | 13 | 13 | 12.5 | 12 | 11.5 |
| 1200–1259 | 13 | 13 | 13 | 13 | 12.5 | 12 | 11.5 |
| 1300–1659 | 12 | 12 | 12 | 12 | 11.5 | 11 | 10.5 |
| 1700–2159 | 12 | 12 | 11 | 11 | 10 | 9 | 9 |
| 2200–2259 | 11 | 11 | 10 | 10 | 9 | 9 | 9 |
| 2300–2359 | 10 | 10 | 10 | 9 | 9 | 9 | 9 |

https://www.law.cornell.edu/cfr/text/14/appendix-Table_B_to_part_117

- Not acclimated: subtract 30 min. Deadhead counts as duty but not as a segment.
- Table A, maximum flight time: 8 h (report 0000–0459 or 2000–2359); 9 h (0500–1959).
- 117.19, FDP extension: up to +2 h before takeoff. An extension over 30 min is allowed only once between 30-h rests, and must be reported if over 30 min.
- 117.25, rest: ≥10 h including 8 h of uninterrupted sleep, and ≥30 h free in any 168 h.
- 117.23, cumulative limits: flight time ≤100 h/672 h and ≤1,000 h/365 days; FDP ≤60 h/168 h and ≤190 h/672 h.

**Flight attendants, 121.467:**
- Duty ≤14 h, then ≥10 h rest (cannot be reduced).
- Longer duty needs extra FAs: 14–16 h +1, 16–18 h +2, 18–20 h +3.
- ≥24 h free in any 7 days.
- A delay beyond the carrier's control is not by itself a violation.
- Source: https://www.law.cornell.edu/cfr/text/14/121.467

## 4. Customer Service (passengers)
**Refunds**
- Trigger: a cancellation, or a change of ≥3 h domestic / ≥6 h international, an airport change, more connections, or a downgrade.
- If the passenger declines the alternatives, the refund is automatic.
- Deadline: 7 business days (card) or 20 calendar days (other forms of payment).
- Applies to weather disruptions too.
- Sources: https://www.law.cornell.edu/cfr/text/14/260.2 ; https://www.govinfo.gov/content/pkg/FR-2024-04-26/html/2024-07177.htm
- Southwest's CoC: rebook on Southwest, Flight Credit, or refund.
- Enforcement is paused for renumbered flights until about July 2027 (https://public-inspection.federalregister.gov/2026-13675.pdf).

**Amenities: controllable vs. uncontrollable**

| Cause | What Southwest owes |
|---|---|
| Controllable | Meal at ≥3 h (DOT dashboard); hotel plus transport when the passenger misses the last flight; **$75 voucher** for an arrival delay ≥3 h under the consent order, through about April 2027 [UNVERIFIED current] |
| Uncontrollable (weather) | Rebook, credit or refund, plus a **discounted hotel rate**. Southwest does not rebook on other airlines. (Customer Service Commitment, https://www.southwest.com/assets/pdfs/corporate-commitments/customer-service-commitment.pdf) |

- **As a rule:** `cause ∈ Force Majeure → rebook/credit/refund + discounted hotel; controllable → + meal@3h, hotel, transport, $75`.
- **Caution:** a storm can lead to *downstream* controllable delays, such as crew timeouts at other stations. Record a cause code for every flight.

**Unaccompanied minors (CoC 09/2026)**
- Ages 5–11. Same flight number only, no aircraft change. No standby. **No international.**
- **Not accepted if Southwest expects the flight to terminate short of or bypass the destination.** This applies directly to diversions and to the closure.
- The drop-off adult stays at the gate until the flight is airborne. The pickup adult needs a government ID.
- Passengers under 18 may be refused on a 00:00–05:00 overnight connection unless accompanied.
- **Agent rule:** never send a UM to a hotel alone. [internal SOP UNVERIFIED]

**Wheelchair users (14 CFR 382).** The DOT rule took effect January 2025. Four provisions are paused until April 2027 (https://public-inspection.federalregister.gov/2026-15835.pdf). Boarding, deplaning and terminal assistance are still enforceable.

**International passengers (Montreal Convention).** Delay liability is capped at 6,303 SDR; baggage at 1,519 SDR.

**Rebooking priority**
- Choice Extra and A-List first, then interline, higher fare, earlier booking, earlier check-in.
- Assigned seating since January 27, 2026.
- **From January 1, 2027, A-List becomes Silver, A-List Preferred becomes Gold, and Platinum is new.** https://eyeoftheflyer.com/2026/10/16/southwest-rapid-rewards-2027-changes/

**Interline partners:** Air Premia, ANA, China Airlines, Condor, EVA, Icelandair, Philippine, Singapore, TAP, Turkish. **None of them helps same-day domestic re-accommodation out of MCI.**

**Tools:** `rebook`, `issue_credit`, `issue_refund`, `eligibility(cause_code, delay_h, intl)`, `hotel_request`, `um_custody_check`.

## 5. Communications
- **NWS API:** `https://api.weather.gov/alerts/active?area=MO`. A User-Agent header is required. Returns GeoJSON or CAP. https://www.weather.gov/documentation/services-web-api
- **14 CFR 259.8:** within **30 min** of learning of a delay ≥30 min, a cancellation or a diversion, update the gate, the website, the phone line and the flight information displays (FIDS). https://www.law.cornell.edu/cfr/text/14/259.8
- **Southwest practice:** automated email, voice or text within 30 min. No voice notifications for international.
- **FAA Reauthorization 2024 §503:** state the right to a refund clearly, and offer free 24/7 chat, text or phone support. https://www.govinfo.gov/content/pkg/FR-2024-08-12/html/2024-17602.htm
- **Delta Messenger pattern:**
  - **Rebook first, then contact the passenger**, so the message already says "here is your new flight".
  - Calling window 08:00–23:00.
  - Alerts for delays of ≥30 min.
  - https://pro.delta.com/content/agency/lac/en/policy-library/schedule-change-and-irregular-operations/delta-messenger-.html
- **Tarmac:** the first update goes out at 30 min.
- **Lightning:** airports send ramp-closure notices through Everbridge (CVG).
- **Framework:** CDC CERC. Every message cites the event-log version.

## 6. Compliance and Safety (score)
**Tarmac rule, 259.4**
- Food and water by **2 h**.
- An opportunity to deplane before **3 h domestic or 4 h international**.
- Lavatories and medical care available.
- First update at 30 min.
- Exceptions: safety, or ATC advice.
- A diverted flight counts as an arrival.
- https://www.law.cornell.edu/cfr/text/14/259.4

**Lightning:** these are airport SOPs, not a federal rule.
- Typical ladder: 15 mi monitor → 8 mi prepare → **5 mi stop fueling** → **2–3 mi stop all ramp work**. https://www.flyingmag.com/safety-on-the-ground/
- FAA-linked research recommends a 5 mi radius and ≥10 min without strikes before resuming. https://ams.confex.com/ams/95Annual/webprogram/Paper265940.html
- CLT: 3 mi, 10 min all-clear. 75–80% of its closures were triggered by in-cloud strikes. https://www.cltairport.com/news/stories/item/updated-lightning-program-could-mean-fewer-delays/
- CVG: 5 mi and 15 min.
- **Keep these parameters configurable.**

**Lightning data**
- NOAA GOES GLM L2: free on AWS NODD, NetCDF, about 20 s cadence. https://catalog.data.gov/dataset/noaa-goes-r-series-geostationary-lightning-mapper-glm-level-2-lightning-detection-events-g
- Vaisala Xweather `/lightning`: strikes in the last 5 min within 100 km. https://www.xweather.com/docs/weather-api/endpoints/lightning

**Score inputs:** Part 117 and 121.467; dispatch, alternate and fuel; EDCT ±5 min; tarmac clocks; the 30-min notification SLA; UM custody; accessibility; refund timing.

## 7. Maintenance
- **Hangar bases:** ATL, MDW, DAL, DEN, HOU, MCO, PHX (BWI from 2025). **MCI is NOT a hangar base**, so heavy work means a ferry flight.
- **MEL (121.628):** category B = 3 days, C = 10 days, D = 120 days. [secondary]
- **Lightning or hail strike:** requires a conditional inspection (737 AMM 05-51).
  - Model it as `AOG_pending_inspection` with a configurable duration.

## 8. Hotels and ground transport
- Southwest reportedly uses **direct hard blocks** billed Net 30. [UNVERIFIED]
- Industry platforms: TA Connections StormX, API DPAX, Switchfly, Travelport Resolve, RouteSpring. None has an open API, so simulate with the `hotel_inventory` table.
- **Room priority rule:** crew first (no rest means no recovery) → UMs and passengers who need assistance (with an escort) → controllable-cause passengers → the rest at the discounted rate.

## 9. Rules ready to code

| # | Rule | Threshold | Source |
|---|---|---|---|
| R1 | Pilot max FDP | Table B (start hour, segments); −0.5 h if not acclimated | eCFR 117 Table B |
| R2 | Pilot max flight time | 8 h (0000–0459, 2000–2359); 9 h (0500–1959) | 117 Table A |
| R3 | FDP extension | ≤+2 h before takeoff; >30 min only once per 30-h rest cycle | 117.19 |
| R4 | Pilot rest | ≥10 h (8 h sleep); ≥30 h free per 168 h | 117.25 |
| R5 | Pilot cumulative | FT ≤100/672 h, ≤1000/365 d; FDP ≤60/168 h, ≤190/672 h | 117.23 |
| R6 | FA duty/rest | ≤14 h, then ≥10 h rest; +1/+2/+3 FA for 14–16/16–18/18–20 h | 121.467 |
| R7 | EDCT | −5/+5 min; no release during a GS | N7110.612 |
| R8 | Alternate | unless ceiling ≥2000 ft and vis ≥3 mi, ETA ±1 h | 121.619 |
| R9 | Fuel | trip + farthest alternate + 45 min | 121.639 |
| R10 | Dispatch | PIC and dispatcher sign; redispatch if stop >1 h | 121.663/593 |
| R11 | Tarmac: food/water | ≤2 h | 259.4 |
| R12 | Tarmac: deplane | <3 h domestic / <4 h intl | 259.4 |
| R13 | Tarmac: update | at 30 min | 259.4 |
| R14 | Notification | ≤30 min after learning of a delay ≥30 min, cancellation or diversion | 259.8 |
| R15 | Refund trigger | cancellation, or ≥3 h domestic / ≥6 h intl change | 260.2 |
| R16 | Refund timing | 7 business days / 20 calendar days | FR 2024-07177 |
| R17 | Weather = Force Majeure | uncontrollable | SWA CoC 09/2026 |
| R18 | Controllable meal | wait ≥3 h | DOT dashboard |
| R19 | Controllable hotel | overnight → hotel + transport; uncontrollable → discounted rate | SWA CSC |
| R20 | Consent-order voucher | controllable, ≥3 h late, ≥$75 | [UNVERIFIED current] |
| R21 | UM eligibility | 5–11; same flight number; no intl; block if diversion likely | SWA CoC |
| R22 | Minor overnight | <18 refused on 0000–0500 layover unless accompanied | SWA CoC |
| R23 | Montreal | 6,303 SDR delay; 1,519 SDR baggage | CoC §7.c |
| R24 | Lightning ramp stop | ≤3 mi (CLT) / ≤5 mi (CVG); resume after 10–15 min | CLT/CVG/AMS |
| R25 | Fueling stop | lightning ≤5 mi | Flying Mag |
| R26 | Intl diversion | notify CBP; sterile area only; ≤4 h aboard | CBP memo |
| R27 | MEL | B 3 d / C 10 d / D 120 d | [secondary] |
| R28 | GS extension risk | POE Low <30%, Med 30–60%, High >60% | NAS Status guide |

## 10. Gaps
- The NAS Status GDP JSON sub-schema; capture it during a live GDP.
- The UM fee (the official page returned 404).
- The current status of the $75 consent-order voucher.
- The current SCDS catalog.
- A-CDM at MCI.
- flightrights.gov returned 403.
- Southwest's internal SOPs. Model them as configurable assumptions.
