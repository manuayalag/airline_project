# STORMDESK — Designing a scalable autonomous organization (Week 14)

*Draft v1, 2026-10-28. Code: `stormdesk/stormdesk/scale/hierarchy.py` (tested). Related: [ORG_WORKFLOW_MAP.md](ORG_WORKFLOW_MAP.md), plan §4.3.*

## 1. From one station to the network
| Scale | Agents | Who writes plans | When |
|---|---|---|---|
| One station in IROPS (today) | 1 Orchestrator + department agents | The Orchestrator | Always |
| Two or more stations at once | 1 **Network Orchestrator** + 1 **Station Orchestrator** per station, each with that station's agent views | The Network Orchestrator only | Opened automatically when two stations are above Level 0 |
| A second airline | Same core, a new carrier pack | Each airline's own Network Orchestrator | New contract |

```mermaid
flowchart TD
  COO["COO"]:::human
  NET["Network Orchestrator<br/>single writer"]:::ai
  MCI["Station Orchestrator MCI"]:::ai
  DEN["Station Orchestrator DEN"]:::ai
  POOL["Shared resources<br/>reserves, aircraft, hotels contracts"]:::code
  GATE["Approval Gate + Audit"]:::code
  COO <--> NET
  NET --> MCI & DEN
  MCI -- requests --> NET
  DEN -- requests --> NET
  NET -- joint arbitration --> POOL
  NET -- approval requests --> GATE
  classDef human fill:#FBEADA,stroke:#A9560C,color:#16212C
  classDef ai fill:#E1F0E8,stroke:#1D7650,color:#16212C
  classDef code fill:#E5E9F2,stroke:#3C4E74,color:#16212C
```

## 2. The single-writer rule
Station orchestrators plan their station and **request** shared resources. Only the Network Orchestrator decides who gets a shared resource and only it sends approval requests. That keeps one version of the truth and one audit trail, which is what Southwest lacked in December 2022 when stations, the NOC and crew scheduling did not share a picture.

**Demonstration (synthetic DEN requests, real MCI flights):** MCI and DEN both need reserve flight-attendant teams based at MCI.
- First come, first served between stations: 3 flights covered; the MCI flight with three unaccompanied minors is left without a crew.
- Joint arbitration by the Network Orchestrator: 4 flights covered, the minors' flight included; value 695 vs 384 (passengers protected × priority).

## 3. How autonomy grows with trust
| Stage | What the agents may do alone | Evidence required to move up |
|---|---|---|
| Shadow | Read, analyze, recommend (T0) | Recommendation usefulness judged by NOC reviewers |
| Advisory (pilot) | T0 + reversible actions that expire (T1: hotel holds, message drafts) | Acceptance rate, zero safety incidents, audit completeness |
| Delegated (later) | Selected T2 actions become T1 by named policy (e.g. hotel holds under a spend cap) | Months of acceptance > threshold for that action type, sign-off by the accountable executive |
| Never | T3: flight release and diversion, airworthiness, fatigue calls, airport closure | — |

Promotion is per action type, recorded in the catalog (tier change = a reviewed code change), never decided by an agent.

## 4. Operating cadence
- **Levels 0-4** set the cycle frequency (30 / 15 min) and who joins the bridge.
- **Every cycle:** detect → classify → assess → plan → check → decide → execute → communicate → monitor.
- **After every event:** after-action report from the audit log; acceptance and override rates by role; playbook thresholds recalibrated in the simulator.

## 5. What scales and what does not
| Scales with code | Needs people |
|---|---|
| Rules, scores and solvers per station | Accountable decisions (COO, directors) |
| Carrier packs for new airlines | Union agreements, regulatory interpretation |
| Simulation and calibration | Trust: moving an action to a higher autonomy stage |
