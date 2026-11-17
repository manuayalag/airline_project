# STORMDESK report: 2026-11-17, "Nov 13 ground stop" scenario in the Simulator

Audience: Manu and the Nov 17 check-in guests.

## What happened on 2026-11-13 (public sources, read 2026-11-17)
- Nationwide FAA ground stop after a communications failure: about 4 h 25 min (CNBC: issued about 4 p.m. ET, lifted 8:15 p.m. ET; Wikipedia: 20:54 to 01:15 UTC). Cause stated by Sean Duffy: an overloaded router on the FTI network; root cause still under investigation as of Nov 16.
- Numbers disagree between sources (Nov 13: "nearly 8,000 cancellations" per Wikipedia, "more than 10,000 flights disrupted" per CNBC; Nov 15: about 2,100 cancellations and 9,400 delays per FlightAware via Wikipedia). Neither page mentions Southwest at MCI. CNN could not be read (HTTP 451).
- Sources: https://www.cnbc.com/2026/11/13/faa-ground-stop.html, https://en.wikipedia.org/wiki/2026_FAA_nationwide_ground_stop

## Change
Simulator has a **Nov 13 ground stop** button (and **Back to the case**). It sets: stop at 14:00 for 270 min, no extension signal, 30 min inbound delay, 0 lightning closures. All sliders keep working afterwards. A notice says it is inspired by the event and is not a reconstruction. Files: `ui/simulator.py`.

## Result of the model with those values (synthetic flights, modelled costs)
| | Case (storm) | Nov 13 preset |
|---|---|---|
| Reactive NOC cancelled / late cancels | 40 / 10 | 11 / 11 |
| STORMDESK cancelled / late cancels | 41 / 6 | 18 / 6 |
| Cost, reactive vs STORMDESK (USD, modelled) | 11,594 vs 11,220 | 639,480 vs 421,044 |

Reading: with a long stop and no weather, STORMDESK cancels more flights earlier (18 vs 11) and avoids late cancellations (6 vs 11) and modelled cost (about 218k USD less). This is one run of a model, not a forecast, and it does not represent what happened to Southwest.

## Limits
Stop start is capped at 14:00 by the control (real: about 15:54 ET); flights, crews and passengers are synthetic; nothing is known about MCI that day. Option B (real MCI history for Nov 13 from OpenSky or FlightAware) was not built and its availability was not verified.
