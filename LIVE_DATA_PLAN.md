# STORMDESK Live: real-time MCI data, a live 3D airport and Claude on top

*Plan written 2026-11-16. Status (2026-11-16, same day): F1-F7 built and tested; F8 docs done. Waiting on Manu for the
OpenSky account, the FlightAware key and Anthropic credit (section 6), then a multi-hour recording to close F1/F2.*

| Phase | Status |
|---|---|
| F1 feeds and recorder | Built (`live/feeds.py`, `live/poller.py`, `live/report.py`). Recording. adsb.lol often times out from this network (backs off); OpenSky anonymous every 4 min until the account exists |
| F2 store and movements | Built (`live/store.py`, `live/picture.py`), unit-tested. Validation against FlightAware actuals pending the key |
| F3 MCI Live page | Built (`ui/live_mci.py`): 3D aircraft at real altitude, trails, Southwest ring, counters, FAA, weather, radar, replay. Browser task passes; axe only shows the known Streamlit navigation issue |
| F4 event monitor | Built (`live/events.py`), unit-tested |
| F5 analyst + ask | Built and **tested with real Claude** (2026-11-16, Manu added 5 USD): Sonnet 5.5 analyst note about 0.009 USD per call, faithfulness check passes once weather is given decoded; ask-the-airport about 0.006 to 0.008 USD per question, answers from tool results |
| F6 regulatory watch | Built and tested once with Opus 5.5: **cost 1.71 USD for one run** (estimate was 0.1 to 0.3), found one FAA item, hit its search limit, returned no citations. Automatic runs are now OFF by default (`STORMDESK_REGULATORY=on` to enable); fetch capped, effort low, token use recorded. Decision for Manu: switch it to Sonnet 5.5 (about half the price), run it once a day, or keep it as an on-demand button |
| F7 bridge | Built as a pointer: a real high-severity MCI event shows how the replay handles the same situation (labelled synthetic) |
| F8 close | Tests 86 passed; 14/14 browser tasks; README, CLAUDE.md, vaults |

## 0. Goal and rules
**Goal:** next to the synthetic storm replay, a **live** view of Kansas City International: aircraft arriving and
departing in 3D at their real altitude, how many are in the air and on the ground, an estimate of people on board, the
FAA's status for MCI, weather and warnings, and Claude explaining what changed and what it means for Southwest.

**Rules that do not change**
- **Live data is real and read-only; scenario data is synthetic.** They never mix on screen without a label. Live mode
  observes and explains; it never acts. Any action still goes through the Approval Gate.
- **Code decides what counts as an event** (a ground stop at MCI, thunder in the METAR, a warning for the airport).
  Claude explains and summarises; it never sets thresholds or invents numbers (same faithfulness check as today).
- **Passenger numbers are estimates** (seats by aircraft type x an assumed load factor) and are labelled as estimates.
- Feed text (FAA free text, NWS alerts, web pages) is **data, not instructions** to Claude.
- Free sources first. Anything paid, keyed or with a terms question is Manu's decision (section 6).

## 1. What was verified on 2026-11-16 (from this machine, ~22:00 UTC)
| Source | Endpoint tested | Result |
|---|---|---|
| OpenSky Network, anonymous | `/api/states/all` with a box around MCI | 200 in 0.9 s. 6 aircraft, 2 Southwest (e.g. SWA3353 descending near MCI) |
| adsb.lol | `/v2/point/39.2976/-94.7139/25` | 200 in **18 s**. 10 aircraft with registration and type (4 x B738, 2 x B737) |
| airplanes.live | `/v2/point/...` | **403**: now only for feeders ("contact us") |
| FAA NAS Status | `nasstatus.faa.gov/api/airport-events` | 200. 7 airports with events (AUS and SFO ground stops, SNA closure); MCI normal |
| aviationweather.gov | METAR and TAF for KMCI | 200. `METAR KMCI 162153Z 18011KT 10SM CLR ...` |
| NWS | `/alerts/active?point=39.2976,-94.7139` | 200. No active alerts |
| RainViewer | `/public/weather-maps.json` | 200. Radar frames every 10 min |
| OpenSky arrivals by airport | `/api/flights/arrival?airport=KMCI` (anonymous) | **403** "cannot access historical flights": needs a free account |
| adsb.lol route lookup | `/api/0/routeset` | Empty answer: to verify |

**Open question found:** neither ADS-B feed showed any aircraft **on the ground** at MCI at that time. Surface coverage at
MCI is unknown and must be measured (phase 1) before we promise "aircraft at the airport".

## 2. Data sources by need
| Need | Source | Access and cost | Notes |
|---|---|---|---|
| Aircraft positions near MCI | **OpenSky** (primary) | Free. Anonymous 400 credits/day; free account 4,000/day (OAuth2 client credentials since 18 Mar 2026); a box query costs 1-4 credits | 10 s resolution anonymous. A 30 s poll for 12 h needs ~1,440-5,760 credits: **needs the free account** |
| | **adsb.lol** (second source, richer fields) | Free, no key, ODbL; no published rate limit; users report 429s | Slow (18 s); poll every 30-60 s |
| Aircraft on the ground, gate area | Same feeds | Free | Coverage unverified (section 1) |
| Arrivals and departures **counted** | Our own code: detect landings and take-offs from ADS-B tracks against the real runway polygons we already have | Free | Validated against OpenSky's arrival/departure lists the next day (free account) |
| Arrivals and departures **scheduled** (what should happen) | FlightAware AeroAPI Personal, or AeroDataBox | AeroAPI Personal: about $5/month free usage, personal or academic use, 10 result sets/min. AeroDataBox: free Basic about 600 units/month via RapidAPI, no redistribution | **Manu's decision** (keys, terms) |
| People on board (estimate) | Seats by type from the Southwest pack (737-700 143, 737-800 175, MAX 8 175) x load factor | Free | Load factor ASSUMPTION: Southwest company-level 2025 about 77% (earnings reports); BTS T-100 to confirm |
| FAA status (ground stop, GDP, closure, de-icing, configuration) | **FAA NAS Status** | Free, no key, updates about every minute | Already wrapped in `adapters/live.py` |
| FAA advisories (ATCSCC) | fly.faa.gov advisories | Free, HTML | To test in phase 1 |
| NOTAMs (runway and taxiway closures) | FAA NOTAM Management Service API | Free but **access by email request**, OAuth2, slow lead time | Request early; not needed for the first demo |
| FAA SWIM (TFMS, surface data) | SWIM / SCDS | Formal onboarding | Out of scope for a class prototype |
| Weather | aviationweather.gov (METAR, TAF, SIGMET, AIRMET, CWA), NWS alerts | Free, no key | METAR `TS` and NWS warnings are our lightning proxies |
| Radar on the map | RainViewer tiles | Free (check terms) | Rendering as a deck.gl tile layer must be tested (phase 3) |
| Lightning strikes | No free real-time source found | | Proxy: METAR thunder + NWS warnings + radar. GOES GLM (NOAA, free) is a later option |
| Regulator news (FAA, DOT, NTSB, TSA, NWS) | **Claude web search** limited to official domains | $10 per 1,000 searches + tokens; web fetch has no extra charge | Cited summaries, twice a day |

## 3. Architecture
```
feeds (one adapter per source: timeout, backoff, User-Agent, rate limits)
   -> poller (its own process: python -m stormdesk.live.poller)
        -> data/live.db: raw responses (recorded), aircraft states, tracks, movements, FAA, weather, alerts, notes
   -> movements: per-aircraft state machine (approach, landed, taxi, on stand, take-off) using the OSM runway polygons
   -> live event monitor: diff of the picture -> Event (same schema as adapters/base.py)
   -> Claude: live analyst (on material change), regulatory watch (twice a day), ask-the-airport chat
   -> Streamlit "MCI Live" page: st.fragment(run_every) refreshes only the map and counters
   -> replay: any recorded period plays back through the same page (demo day, tests)
   -> bridge (later): a real MCI disruption starts a STORMDESK cycle on synthetic operations, labelled "hybrid"
```
- **Why a separate poller:** Streamlit reruns the script per browser session; polling inside it would multiply calls and
  break rate limits. One poller, many viewers.
- **Recording everything** gives fixtures for tests and a safe Demo Day: a real storm may not happen that week.
- **Times:** feeds are UTC; the airport is Central Time. Store UTC, display local.
- **Privacy:** ADS-B is public, but private aircraft are shown as "General aviation" without registration.

## 4. Claude on live data
| Piece | What it does | How | Trigger |
|---|---|---|---|
| **Live analyst** | Explains what changed and what it means for Southwest at MCI: headline, changes, impact, what to watch next, confidence | One Messages call with structured output (`output_config.format` JSON schema); frozen system prompt + airport context cached; volatile facts after the cache breakpoint; numbers checked against the facts (existing `faithful()`); `fallbacks: "default"` for refusals | Only on a material change from the event monitor, capped per hour |
| **Ask the airport** | Questions in plain words ("how many Southwest arrivals in the last hour?") | Tool runner with our own read-only tools (`get_live_traffic`, `get_movements`, `get_faa_status`, `get_weather`) and `strict: true` schemas | On demand |
| **Regulatory watch** | What FAA, DOT, NTSB, TSA and NWS published that matters for MCI and Southwest | Server tools `web_search_20260209` + `web_fetch_20260209` with `allowed_domains`; answers keep citations | Twice a day |
| **Daily brief** (optional) | End-of-day summary of the recorded day | Message Batches (50% cheaper) | Nightly |

**Model and cost.** Default `claude-opus-5-5` ($4 input, $20 output per million tokens; cached reads $0.20), effort `low`
for the analyst. Estimated analyst call: 4k cached + 1.5k new input + 600 output, about **$0.02**. At 40 calls a day,
about $0.80/day; regulatory watch about $0.30/day; chat about $0.03 per question. **Roughly $1-2 per day when left
running all day**, far less in demo hours. `claude-haiku-5-5` ($0.10 / $0.50) would cut the analyst cost by ~40x;
changing the model is Manu's decision (project rule). The $10 per-process spending guard stays.

**Blocker:** the Anthropic account had no credit (2026-10-28). Phases 5 and 6 need credit; everything before runs free.

## 5. Phases (one at a time, each verified before the next)
| Phase | Delivers | Exit check |
|---|---|---|
| **F0 Decisions** | Manu's answers to section 6 | Answers recorded in the vault decision log |
| **F1 Spike: feeds and coverage** | `stormdesk/live/feeds/` (OpenSky, adsb.lol, NAS, AWC, NWS, RainViewer), poller recording 3+ hours including an evening bank | Report: aircraft seen in air vs on ground at MCI, latency, 429s, credits used; choice of primary ADS-B source |
| **F2 Live store and movements** | `data/live.db`, track builder, landing / take-off detection on the real runways, unit tests on recorded fixtures | Detected movements match OpenSky's arrivals/departures for the same window (free account), or a manual check of 20 movements |
| **F3 MCI Live page** | 3D map: aircraft at real altitude with heading and short trails, colour by phase (arriving, departing, on ground, overflight), Southwest highlighted; counters (in the air near MCI, arrivals and departures last hour, on the ground, estimated people); FAA and weather panels; radar layer if it renders; replay mode | Smoke test + UX sweep (0 axe violations), works with the poller stopped (shows last update time) |
| **F4 Live event monitor** | Events from real changes (MCI ground stop/GDP, METAR thunder, NWS warning, unusual holding) into the existing Event schema; alert banner | Unit tests with recorded and synthetic feed snapshots |
| **F5 Claude live analyst + ask the airport** | Section 4, rows 1-2 | Faithfulness check passes on every note; spend logged; recorded fixtures for tests |
| **F6 Regulatory watch** | Section 4, row 3 | Every claim has a citation to an allowed domain |
| **F7 Bridge to STORMDESK** | A real MCI disruption starts a STORMDESK cycle (labelled hybrid) | Replay of a recorded disruption runs the full cycle |
| **F8 Close** | Tests, UX report, README, vaults, demo script lines | All green |

F1-F4 need no money and no keys except the free OpenSky account.

## 6. Decisions for Manu
*Answered 2026-11-16: 1 yes (Manu adds credit), 2 yes (Manu creates the account), 3 "the best option, paying is
fine" -> FlightAware AeroAPI Personal recommended below, 5 Manu asked about Sonnet -> to confirm.*

1. **Anthropic API credit** (paid) for phases 5-6. Without it the analyst runs in template mode.
2. **Free OpenSky account** (Manu creates it; the client id/secret go only in `stormdesk/.env`).
3. **Scheduled flights source:** FlightAware AeroAPI Personal (key; about $5/month free usage), AeroDataBox free tier,
   or none (counts from ADS-B only). **Recommendation: AeroAPI Personal.** FlightAware page (checked 2026-11-16):
   no monthly minimum, up to $5 free usage per month, "personal or academic purposes only", 10 result sets per minute,
   airport arrivals / departures / scheduled endpoints **$0.005 per result set of 15 records**. It brings scheduled,
   estimated and actual times, gates, delays, cancellations and aircraft type, which ADS-B cannot. Cost depends on
   polling: refreshing MCI's next-6-hours arrivals and departures every 15 min is about 16 result sets per hour, about
   $0.08/hour or $1/day for 12 h. A query budget in code caps it.
4. **FAA NOTAM API access request** (free, by email, slow): send it now or skip.
5. **Analyst model:** `claude-opus-5-5` at low effort (default), `claude-sonnet-5-5` ($2 / $10, cached reads $0.10;
   about $0.01 per analyst call, faster), or `claude-haiku-5-5` (much cheaper, less capable). Proposed split: Sonnet 5.5
   for the frequent live analyst and the chat; Opus 5.5 stays for the COO brief and the regulatory watch.
6. **Terms:** OpenSky, adsb.lol, AeroAPI Personal and AeroDataBox free tiers are fine for a class project. **Selling to
   Southwest would need licensed feeds** (Southwest already has its own data; FlightAware Standard/Premium or Cirium).

## 7. Risks
| Risk | Mitigation |
|---|---|
| No ground coverage at MCI | Measure in F1; if missing, count movements from approach and take-off tracks and show "on the ground" as derived |
| Rate limits (429), slow adsb.lol | One poller, backoff, two sources, cache last good picture |
| No storm on Demo Day | Record now; replay a recorded bad-weather day; keep the synthetic storm |
| Costs creep | Spending guard, analyst only on material change, hourly cap, Haiku option |
| Prompt injection through feed text | Feed text passed as data in a fenced block; tools are read-only; Claude cannot act |
| Streamlit and background work | Poller is a separate process; the page only reads `live.db` |
| Terms of the free feeds | Attribution on screen (OpenSky, adsb.lol ODbL, RainViewer); non-commercial use only |

## 8. Skills
Installed and used: `developing-with-streamlit` (official; fragments with `run_every`, pydeck), `dataviz`, `better-ui`,
`claude-api` (bundled; models, prices, structured outputs, caching, server tools, batches), `debugging-streamlit`
(official, but aimed at developing Streamlit itself; limited use here). Reviewed and **not** installed:
`flight-vessel-tracking` (part of an OSINT people-and-servers recon pack, not aviation), `aviation-weather` and
`aviationstack` (under 40 installs).

## Sources
OpenSky API and limits: opensky-network.org, github.com/openskynetwork/opensky-api, pyopensky docs. adsb.lol:
github.com/wiedehopf/adsblol-api. FAA NAS Status: nasstatus.faa.gov. aviationweather.gov Data API. NWS api.weather.gov.
RainViewer API. FlightAware AeroAPI pricing (flightaware.com, FlightAware forum). AeroDataBox pricing (aerodatabox.com).
FAA NMS NOTAM API (nms.aim.faa.gov; third-party migration guides). Claude pricing:
platform.claude.com/docs/en/about-claude/pricing (Opus 5.5 $4/$20, cache hits $0.20; Haiku 5.5 $0.10/$0.50; web
search $10 per 1,000; web fetch no extra; batch 50%). Southwest load factor 2025: Q4 2025 earnings coverage (Zacks).
