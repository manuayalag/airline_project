"""Render the workflow catalog into ORG_WORKFLOW_MAP.md (Mermaid diagrams + tables) and a JSON export.

Run: python -m stormdesk.workflow.render
"""

from __future__ import annotations

import json
from dataclasses import asdict

from stormdesk import config
from stormdesk.workflow import catalog as C

OUT_MD = config.PROJECT_ROOT / "ORG_WORKFLOW_MAP.md"
OUT_JSON = config.REPORTS_DIR / "workflow_catalog.json"


def _id(key: str) -> str:
    return key.replace("-", "_")


def southwest_org() -> str:
    """Public executive team (verified) and the departments below it (placement partly inferred)."""
    return "\n".join([
        "flowchart TD",
        '  CEO["CEO<br/>Bob Jordan"]',
        '  COO["COO<br/>Andrew Watterson<br/>Accountable Executive, safety and security"]',
        '  CFO["CFO<br/>Tom Doxey"]',
        '  CCO["Chief Commercial Officer<br/>Justin Jones"]',
        '  CCB["Chief Customer and Brand Officer<br/>Tony Roach"]',
        '  CIO["CIO<br/>Lauren Woods"]',
        '  CLO["Chief Legal Officer<br/>Jeff Novota"]',
        "  CEO --> COO & CFO & CCO & CCB & CIO & CLO",
        '  NOC["Network Operations Control<br/>dispatch, crew scheduling, MX control,<br/>meteorology, customer service desk"]',
        '  FO["Flight Operations<br/>pilots, training, crew scheduling"]',
        '  IF["Inflight<br/>flight attendants"]',
        '  GO["Ground Operations<br/>ramp, bags, provisioning"]',
        '  TO["Technical Operations<br/>mechanics, engineering"]',
        '  SS["Safety and Security<br/>SMS, SeMS"]',
        '  NP["Network Planning"]',
        '  SC["Supply Chain Management<br/>purchasing, materials, fuel"]',
        '  CSS["Customer Support and Services"]',
        '  PPL["People"]',
        "  COO --> NOC & FO & IF & GO & TO & SS",
        "  COO -.-> NP",
        "  CFO -.-> SC",
        "  CCB -.-> CSS & PPL",
        "  classDef verified fill:#E1F0E8,stroke:#1D7650,color:#16212C",
        "  classDef inferred fill:#FFFFFF,stroke:#56626F,stroke-dasharray:4 3,color:#16212C",
        "  class CEO,COO,CFO,CCO,CCB,CIO,CLO verified",
        "  class NOC,FO,IF,GO,TO,SS,NP,SC,CSS,PPL inferred",
    ])


def stormdesk_org(include_proposed: bool = True) -> str:
    c = C.catalog(include_proposed)
    lines = ["flowchart TD",
             '  CEO["CEO<br/>informed only"]:::human',
             '  COO["COO<br/>decides"]:::human',
             '  EVP["EVP(s)"]:::human',
             '  ORCH["Orchestrator<br/>the only hub, cannot approve"]:::ai',
             "  CEO --> COO & EVP",
             "  COO <-->|options / decision| ORCH",
             '  COMMS["Communications<br/>across all departments"]:::ai',
             "  ORCH --> COMMS"]
    for dept in C.DEPARTMENTS:
        agents = [a for a in c["agents"] if a.department == dept and not a.parent]
        if not agents:
            continue
        d = _id(dept.replace(" / ", "_").replace(" ", "_"))
        lines.append(f'  subgraph {d}["{dept}"]')
        for a in agents:
            cls = "new" if a.proposed else "ai"
            lines.append(f'    {_id(a.key)}["{a.name}"]:::{cls}')
            for s in c["agents"]:
                if s.parent == a.key:
                    lines.append(f'    {_id(s.key)}["{s.name}<br/>sub-agent"]:::sub')
                    lines.append(f"    {_id(a.key)} --> {_id(s.key)}")
        lines.append("  end")
        for a in agents:
            lines.append(f"  ORCH --> {_id(a.key)}")
    lines += ["  classDef human fill:#FBEADA,stroke:#A9560C,color:#16212C",
              "  classDef ai fill:#E1F0E8,stroke:#1D7650,stroke-width:2px,color:#16212C",
              "  classDef sub fill:#FFFFFF,stroke:#1D7650,color:#16212C",
              "  classDef new fill:#FFFFFF,stroke:#1D7650,stroke-width:2px,stroke-dasharray:5 4,color:#16212C"]
    return "\n".join(lines)


def escalation_ladder() -> str:
    lines = ["flowchart LR"]
    for l in C.LEVELS:
        lines.append(f'  {l.key}["Level {l.number}: {l.name}<br/>{l.scenario_time}<br/>cycle every {l.heartbeat_min} min"]')
    keys = [l.key for l in C.LEVELS]
    for a, b in zip(keys, keys[1:]):
        nxt = next(l for l in C.LEVELS if l.key == b)
        lines.append(f'  {a} -->|"{nxt.trigger}"| {b}')
    return "\n".join(lines)


def process_flow() -> str:
    """The nine-stage decision cycle, from the sources to the employee and back."""
    s = {x.number: x for x in C.STAGES}
    return "\n".join([
        "flowchart LR",
        '  subgraph SRC["Sources"]',
        '    W["Weather<br/>NWS, METAR/TAF, lightning"]',
        '    F["FAA<br/>NAS Status, ATCSCC, EDCTs"]',
        '    O["Southwest systems<br/>schedule, crew, MX, pax"]',
        '    A["Airport and social<br/>notices, rumors"]',
        "  end",
        *[f'  S{n}["{n}. {s[n].name}<br/>{s[n].owner}"]' for n in range(1, 10)],
        "  W & F & O & A --> S1",
        "  S1 --> S2 --> S3 --> S4 --> S5",
        '  S5 -->|"BLOCKED: repair, max 2 rounds"| S4',
        '  S5 -->|"clean plan"| S6',
        '  S6 -->|"COO chooses"| S7 --> S8 --> S9',
        '  S9 -->|"next event or heartbeat"| S1',
        '  S6 -.->|"human-only calls"| H["Dispatcher + captain, mechanic,<br/>crew member, FAA"]',
        "  classDef human fill:#FBEADA,stroke:#A9560C,color:#16212C",
        "  classDef code fill:#E5E9F2,stroke:#3C4E74,color:#16212C",
        "  classDef ai fill:#E1F0E8,stroke:#1D7650,color:#16212C",
        "  class H human",
        "  class S1 code",
        "  class S2,S3,S4,S5,S6,S7,S8,S9 ai",
    ])


def ground_stop_sequence() -> str:
    """One cycle at Level 2, from the FAA event down to the employee who does the work."""
    return "\n".join([
        "sequenceDiagram",
        "  autonumber",
        "  participant FAA as FAA / weather",
        "  participant EM as Event Monitor (code)",
        "  participant OR as Orchestrator",
        "  participant AG as Department agents",
        "  participant CP as Compliance & Safety",
        "  participant COO as COO",
        "  participant DIR as Directors",
        "  participant MGR as Managers",
        "  participant EMP as Employees",
        "  participant CO as Communications",
        "  FAA->>EM: Ground stop MCI 12:20, lightning within 5 mi",
        "  EM->>OR: Event, new state version (OR-01)",
        "  OR->>AG: Delegate impact assessment (OR-02)",
        "  Note over AG: Maintenance MX-02 → Aircraft AR-01/AR-03 → Crew SC-01/SC-02 → Customer CS-01/CS-04 → Finance FI-01",
        "  AG-->>OR: Proposals",
        "  OR->>CP: Combined plan",
        "  CP-->>OR: Score 0-100, blocks (CP-02), clocks (CP-04)",
        "  alt plan BLOCKED",
        "    OR->>AG: Critique, fix and resubmit (max 2 rounds)",
        "  end",
        "  OR->>COO: 2-3 options with cost and expiry (OR-04)",
        "  COO-->>OR: Choose option B, reason code",
        "  OR->>DIR: Approval requests (AR-01 NOC, SC-02 crew, CS-05 hotels)",
        "  DIR-->>MGR: Approved actions",
        "  MGR->>EMP: Tasks: crew assignments with ack (SC-03), rebooking (CS-03), gates (AR-04)",
        "  EMP-->>MGR: Acknowledged within 15 min",
        "  OR->>CO: Plan version changed",
        "  CO->>DIR: Drafts for staff, vendors, airport (CO-01, CO-02)",
        "  DIR-->>CO: Comms lead approves (CO-03)",
        "  CO->>EMP: One consistent message",
    ])


def _md_table(header: list[str], rows: list[list[str]]) -> str:
    out = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    out += ["| " + " | ".join(r) + " |" for r in rows]
    return "\n".join(out)


def render_markdown(include_proposed: bool = True) -> str:
    c = C.catalog(include_proposed)
    roles = {r.key: r for r in c["roles"]}
    agents = {a.key: a for a in c["agents"]}
    level_names = {l.key: l.name for l in c["levels"]}
    tiers = {t: sum(1 for x in c["tasks"] if x.tier == t) for t in C.TIERS}

    parts = [
        "# STORMDESK: Organization and workflow map",
        "",
        "*Generated from `stormdesk/stormdesk/workflow/catalog.py` by `python -m stormdesk.workflow.render`. "
        "Edit the catalog, not this file. Benchmark: [research/06](research/06_airline_irops_process_benchmark.md).*",
        "",
        f"**{len(c['agents'])} agents** ({sum(1 for a in c['agents'] if a.parent)} sub-agents, "
        f"{sum(1 for a in c['agents'] if a.proposed)} proposed) · **{len(c['tasks'])} tasks** "
        f"(T0 {tiers['T0']} · T1 {tiers['T1']} · T2 {tiers['T2']} · T3 {tiers['T3']}) · "
        f"**{len(c['levels'])} escalation levels** · **{len(c['roles'])} human roles**.",
        "",
        "## 0. The workflow: what happens every time something changes",
        "Every event (forecast, FAA program, lightning, an airborne problem, a rumor) runs the same nine stages. "
        "The worked example is [CASE_RUN.md](CASE_RUN.md): the MCI storm solved step by step.",
        "",
        "```mermaid", process_flow(), "```",
        "",
        _md_table(["Stage", "Owner", "What happens", "Catalog tasks", "Done when"],
                  [[f"{s.number}. {s.name}", s.owner, s.does, ", ".join(s.tasks) or "-", s.exit] for s in C.STAGES]),
        "",
        "**Where events come from**",
        "",
        _md_table(["Source", "Detects", "In the prototype"], [[x.name, x.detects, x.prototype] for x in C.SOURCES]),
        "",
        "## 1. Southwest's organization (the customer)",
        "Green boxes are the published executive team ([leadership page](https://investors.southwest.com/company-information/leadership-team)). "
        "Dashed boxes and dashed links are where the department most likely sits; Southwest does not publish this level.",
        "",
        "```mermaid", southwest_org(), "```",
        "",
        "## 2. STORMDESK on top of that organization",
        "One Orchestrator beside the COO. One agent per department column (Operations has two). "
        "Dashed boxes are the proposed agents.",
        "",
        "```mermaid", stormdesk_org(include_proposed), "```",
        "",
        "## 3. Escalation levels",
        "Like Delta's four-level IROPS playbook, each level is decided in advance: what triggers it, how often the "
        "cycle runs and who joins the IROPS bridge (United and Southwest run this as one room; here it is the shared state).",
        "",
        "```mermaid", escalation_ladder(), "```",
        "",
        _md_table(["Level", "Trigger", "Cycle", "On the bridge"],
                  [[f"{l.number} {l.name}", l.trigger, f"{l.heartbeat_min} min",
                    ", ".join(roles[r].title for r in l.bridge)] for l in c["levels"]]),
        "",
        "## 4. One cycle at Level 2 (Ground Stop), from the FAA to the employee",
        "",
        "```mermaid", ground_stop_sequence(), "```",
        "",
        "## 5. Every task",
        "Tier T0 runs automatically, T1 runs and expires on its own, T2 waits for the named approver, "
        "T3 has no tool at all.",
    ]
    for key, tasks in C.tasks_by_agent(include_proposed).items():
        a = agents[key]
        tag = " (proposed)" if a.proposed else " (sub-agent)" if a.parent else ""
        parts += ["", f"### {a.name}{tag}", a.mission, "",
                  _md_table(["ID", "Task", "Trigger", "Tool", "Tier", "Approver", "Deadline", "Output", "Levels"],
                            [[t.id, t.name, t.trigger, f"`{t.tool}`" if t.tool else "none",
                              t.tier, roles[t.approver].title if t.approver else "-", t.deadline, t.output,
                              ", ".join(level_names[x] for x in t.levels)] for t in tasks])]
    parts += ["", "## 6. Approval matrix: what lands on each person", "",
              _md_table(["Approver", "Level", "Department", "T2 approves", "T3 human only"],
                        [[roles[r].title, roles[r].level, roles[r].department,
                          ", ".join(f"{t.id} {t.name}" for t in ts if t.tier == C.T2) or "-",
                          ", ".join(f"{t.id} {t.name}" for t in ts if t.tier == C.T3) or "-"]
                         for r, ts in C.approval_matrix(include_proposed).items()]),
              "",
              "## 7. Agent activity by level", "",
              _md_table(["Agent"] + [l.name for l in c["levels"]],
                        [[a.name] + [str(sum(1 for t in C.tasks_by_agent(include_proposed).get(a.key, [])
                                             if l.key in t.levels)) for l in c["levels"]]
                         for a in c["agents"]]),
              "",
              "Numbers are how many of the agent's tasks can run at that level.",
              ""]
    return "\n".join(parts)


def export_json(include_proposed: bool = True) -> dict:
    c = C.catalog(include_proposed)
    out = {k: [asdict(x) for x in v] for k, v in c.items()}
    out["stages"] = [asdict(s) for s in C.STAGES]
    out["sources"] = [asdict(s) for s in C.SOURCES]
    return out


def main() -> None:
    problems = C.validate()
    if problems:
        raise SystemExit("Catalog problems:\n" + "\n".join(problems))
    OUT_MD.write_text(render_markdown(), encoding="utf-8")
    config.REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(export_json(), indent=2), encoding="utf-8")
    print(f"Wrote {OUT_MD.name} and {OUT_JSON.relative_to(config.REPO_ROOT)}")


if __name__ == "__main__":
    main()
