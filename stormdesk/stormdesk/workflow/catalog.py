"""Workflow catalog: the single source of truth for who does what.

Agents, human roles, escalation levels and every task an agent can perform, with its authority tier and
its human approver. ORG_WORKFLOW_MAP.md, the system-map page and the approval gate are all built from
this file, so a change here changes all of them.

Tiers (AGENT_SPECS §0.1):
  T0 read only, automatic · T1 reversible, executes and logs, expires on its own
  T2 a named human approves · T3 human only, the AI has no tool for it

`proposed=True` marks the three agents added after the org-chart board (Finance, Logistics, Legal).
The team has not yet decided whether to present them; `catalog(include_proposed=False)` drops them.
"""

from __future__ import annotations

from dataclasses import dataclass, field

T0, T1, T2, T3 = "T0", "T1", "T2", "T3"
TIERS = (T0, T1, T2, T3)


@dataclass(frozen=True)
class Agent:
    key: str
    name: str
    department: str          # column on the class org-chart board, or "Executive" / "All"
    parent: str | None = None  # set for sub-agents
    proposed: bool = False
    mission: str = ""


@dataclass(frozen=True)
class Role:
    key: str
    title: str
    department: str
    level: str               # Executive | Director | Manager | Employee | External
    verified: bool = False   # True only when a public Southwest source names the role


@dataclass(frozen=True)
class Level:
    key: str
    number: int
    name: str
    trigger: str
    heartbeat_min: int
    bridge: tuple[str, ...]  # role keys that join the IROPS bridge at this level
    scenario_time: str       # when it happens in the MCI keynote scenario


@dataclass(frozen=True)
class Task:
    id: str
    agent: str
    name: str
    trigger: str
    tool: str | None         # None for T3: the AI has no tool
    tier: str
    approver: str | None     # role key; required for T2 and T3
    deadline: str            # SLA or the clock that bounds the task
    output: str
    levels: tuple[str, ...]  # escalation levels where the task runs
    escalate_if: str = ""


DEPARTMENTS = ("Customer Service", "Maintenance", "Finance", "Logistics", "Operations", "Legal", "Safety / Security")

AGENTS = (
    Agent("orchestrator", "Orchestrator", "Executive",
          mission="One shared picture; delegates, merges proposals and ranks 2-3 options for the COO"),
    Agent("customer_service", "Customer Service", "Customer Service",
          mission="A seat, hotel, transport or refund for every passenger, vulnerable first"),
    Agent("passenger_assistant", "Passenger Assistant", "Customer Service", parent="customer_service",
          mission="Chats with passengers; reversible offers only; hands hard cases to people"),
    Agent("maintenance", "Maintenance", "Maintenance",
          mission="Keeps aircraft airworthy and inside maintenance deadlines"),
    Agent("finance", "Finance", "Finance", proposed=True,
          mission="Puts the cost of each option in front of the COO; flags spending over the limit"),
    Agent("logistics", "Logistics", "Logistics", proposed=True,
          mission="Fuel, parts, catering and ground supplies where and when they are needed"),
    Agent("aircraft_route", "Aircraft & Route Planning", "Operations",
          mission="Which flights to protect, hold, consolidate or cancel; aircraft in place for tomorrow"),
    Agent("scheduling", "Scheduling", "Operations",
          mission="A legal, rested workforce on every plan: crews, ground staff, vendor staff"),
    Agent("crew_legality", "Crew Legality", "Operations", parent="scheduling",
          mission="Explains each crew's legal duty countdown from the official calculator"),
    Agent("legal", "Legal", "Legal", proposed=True,
          mission="Flags legal risk in gray areas; never lifts a compliance block"),
    Agent("compliance", "Compliance & Safety", "Safety / Security",
          mission="Scores every plan 0-100 against the rules; can block, never approve"),
    Agent("communications", "Communications", "All",
          mission="One truth for employees, vendors, airport management, CBP and TSA"),
)

ROLES = (
    # Executive row of the board. COO as Accountable Executive: Southwest Safety & Security Commitment 2026.
    Role("ceo", "CEO", "Executive", "Executive", verified=True),
    Role("coo", "COO / Network Operations duty director", "Executive", "Executive", verified=True),
    Role("evp", "EVP (department executives)", "Executive", "Executive"),
    # Directors
    Role("cs_director", "Director, Customer Support", "Customer Service", "Director"),
    Role("mx_control", "Director, Maintenance Control", "Maintenance", "Director"),
    Role("finance_director", "CFO / Finance director", "Finance", "Director"),
    Role("supply_chain_director", "Director, Supply Chain", "Logistics", "Director"),
    Role("noc_director", "Director, Network Operations Control", "Operations", "Director"),
    Role("crew_sched_director", "Director, Crew Scheduling", "Operations", "Director"),
    Role("counsel_lead", "Chief Legal Officer's team (regulatory counsel)", "Legal", "Director"),
    Role("safety_director", "Director, Safety (SMS)", "Safety / Security", "Director"),
    Role("comms_lead", "Communications lead", "All", "Director"),
    # Managers
    Role("cs_supervisor", "Customer service supervisor", "Customer Service", "Manager"),
    Role("mx_supervisor", "Station maintenance supervisor", "Maintenance", "Manager"),
    Role("budget_manager", "Budget manager", "Finance", "Manager"),
    Role("provisioning_manager", "Materials, fuel and provisioning managers", "Logistics", "Manager"),
    Role("chief_dispatcher", "Chief dispatcher", "Operations", "Manager"),
    Role("crew_scheduler", "Crew scheduling manager", "Operations", "Manager"),
    Role("ramp_supervisor", "Ramp supervisor", "Operations", "Manager"),
    Role("station_leader", "Southwest at MCI station leadership", "Operations", "Manager"),
    Role("counsel", "Counsel on duty", "Legal", "Manager"),
    Role("safety_manager", "Safety programs and security managers", "Safety / Security", "Manager"),
    # Employees who hold human-only decisions
    Role("dispatcher_captain", "Dispatcher + captain", "Operations", "Employee", verified=True),
    Role("certified_mechanic", "Certified mechanic", "Maintenance", "Employee", verified=True),
    Role("crew_member", "The crew member", "Operations", "Employee", verified=True),
    Role("cs_agent", "Customer service / gate agent", "Customer Service", "Employee"),
    Role("corporate_comms", "Southwest corporate communications", "All", "Director"),
    # External
    Role("faa", "FAA (ATC / Command Center)", "External", "External", verified=True),
)

LEVELS = (
    Level("watch", 0, "Watch", "Severe-storm forecast for MCI within 12 h", 30,
          ("noc_director", "mx_control"), "Day 2 06:00-11:00"),
    Level("gdp", 1, "Ground Delay Program", "FAA issues a GDP / EDCTs for MCI", 15,
          ("noc_director", "crew_sched_director", "mx_control", "cs_director", "station_leader"), "Day 2 11:15"),
    Level("ground_stop", 2, "Ground Stop", "FAA ground stop at MCI; lightning stops the ramp", 15,
          ("coo", "noc_director", "crew_sched_director", "mx_control", "cs_director", "station_leader", "comms_lead"),
          "Day 2 12:20"),
    Level("closure_risk", 3, "Closure risk", "Probability of extension high or a 12-36 h closure is possible", 15,
          ("coo", "evp", "noc_director", "crew_sched_director", "mx_control", "cs_director", "station_leader",
           "comms_lead", "finance_director", "safety_director"), "Day 2 afternoon"),
    Level("recovery", 4, "Recovery", "Airport reopens; rebuild the network and Thursday's first wave", 30,
          ("coo", "noc_director", "crew_sched_director", "mx_control", "cs_director", "station_leader", "comms_lead"),
          "Day 2 night - Day 3 05:00"),
)

_ALL = tuple(l.key for l in LEVELS)
_FROM_GDP = ("gdp", "ground_stop", "closure_risk", "recovery")

TASKS = (
    # ---- Orchestrator
    Task("OR-01", "orchestrator", "Detect a phase change", "New event or heartbeat", "state_get_events", T0, None,
         "Within 1 min of the event", "Phase + what changed", _ALL),
    Task("OR-02", "orchestrator", "Delegate impact assessment", "Phase change or new event", "delegate", T0, None,
         "Within 2 min", "Delegations to affected agents", _ALL),
    Task("OR-03", "orchestrator", "Merge proposals into 2-3 options", "All proposals and the compliance report in",
         "whatif_run", T0, None, "Within 10 min of the event", "Options with metrics and expiry times", _ALL,
         "Confidence < 0.6 or a specialist reports missing inputs"),
    Task("OR-04", "orchestrator", "Ask the COO to choose an option", "Options ready", "request_approval", T2, "coo",
         "Before the earliest option expires", "Decision with reason code", _FROM_GDP, "Deadline under 30 min"),
    Task("OR-05", "orchestrator", "Publish the sitrep", "Every cycle", "brief_publish", T1, None,
         "Every heartbeat", "5-line sitrep on the dashboard", _ALL),
    Task("OR-06", "orchestrator", "Recommend moving to the closure plan", "POE high or COO asks", "request_approval", T2,
         "coo", "Before crews and hotels run out", "Closure plan approved or rejected", ("ground_stop", "closure_risk")),
    Task("OR-07", "orchestrator", "Declare a ground stop or close the airport", "-", None, T3, "faa",
         "-", "Human only: FAA and airport, COO for Southwest", ("ground_stop", "closure_risk")),
    Task("OR-08", "orchestrator", "Write the after-action report", "Recovery complete", "brief_publish", T1, None,
         "Day 3", "Report from the audit log", ("recovery",)),

    # ---- Maintenance
    Task("MX-01", "maintenance", "Publish must-fly-by times", "Storm forecast", "mx_deadlines", T0, None,
         "Before the storm window opens", "Deadline per aircraft", ("watch", "gdp")),
    Task("MX-02", "maintenance", "Flag aircraft that would be grounded at MCI", "Deadline inside the storm window",
         "mx_status", T0, None, "Every cycle", "AOG risk list", _ALL, "Deadline in the window with no ferry plan"),
    Task("MX-03", "maintenance", "Queue lightning or hail inspection", "Strike or hail report", "mx_work_order_draft", T1,
         None, "Before the aircraft's next departure", "Draft work order", ("ground_stop", "closure_risk", "recovery"),
         "Inspections exceed technicians before the first wave"),
    Task("MX-04", "maintenance", "Request a ferry to a hangar base", "Deadline at risk", "mx_ferry_request", T2,
         "mx_control", "Before the deadline minus ferry time", "Ferry request", ("watch", "gdp", "recovery")),
    Task("MX-05", "maintenance", "Sign off an aircraft as airworthy", "-", None, T3, "certified_mechanic", "-",
         "Human only", _ALL),

    # ---- Aircraft & Route
    Task("AR-01", "aircraft_route", "Propose proactive cancellations and consolidations",
         "Forecast or GDP rate cut", "solver_cancel_consolidate", T2, "noc_director",
         "Before crews and passengers report", "Cancellation set, round trips first", ("watch", "gdp", "ground_stop")),
    Task("AR-02", "aircraft_route", "Rank flights for GDP slot substitution", "GDP issued", "solver_slot_substitution",
         T2, "noc_director", "Before the FAA substitution window", "Slot ranking", ("gdp",)),
    Task("AR-03", "aircraft_route", "Propose holds, tail swaps and repositioning", "Rotation break", "ac_submit_plan",
         T2, "noc_director", "Before the affected departure", "Aircraft plan", _FROM_GDP),
    Task("AR-04", "aircraft_route", "Recommend gate assignments", "Gate conflict or ground stop", "ac_submit_plan", T2,
         "ramp_supervisor", "Before arrival", "Gate plan", _FROM_GDP),
    Task("AR-05", "aircraft_route", "Rank diversion airports for airborne flights", "Inbound flight cannot land",
         "diversion_options", T0, None, "Immediately", "Ranked diversion list (advisory)", ("gdp", "ground_stop"),
         "Always: sent straight to dispatch + captain"),
    Task("AR-06", "aircraft_route", "Release, dispatch or divert a flight", "-", None, T3, "dispatcher_captain", "-",
         "Human only", _ALL),
    Task("AR-07", "aircraft_route", "Plan Thursday's first wave", "Closure risk or recovery", "ac_submit_plan", T2, "coo",
         "Aircraft at MCI by 05:00", "First-wave aircraft plan", ("closure_risk", "recovery")),

    # ---- Scheduling + Crew Legality
    Task("SC-01", "crew_legality", "Count down each crew's legal duty time", "Every cycle", "crew_check_legality", T0,
         None, "Every cycle", "Countdown per crew", _ALL, "A crew times out within 60 min with no solution"),
    Task("SC-02", "scheduling", "Position reserve crews", "Crew at risk of timing out", "crew_list_reserves", T2,
         "crew_scheduler", "60 min before the timeout", "Reserve plan", _FROM_GDP),
    Task("SC-03", "scheduling", "Send a crew assignment and wait for acknowledgment", "Approved crew move",
         "crew_send_assignment", T2, "crew_scheduler", "Acknowledged within 15 min", "Assignment + ack status",
         _FROM_GDP, "No acknowledgment after 15 min"),
    Task("SC-04", "scheduling", "Report crew hotel needs", "Crew will overnight at MCI", "crew_hotel_need", T0, None,
         "Before passenger rooms are assigned", "Crew room count", ("ground_stop", "closure_risk")),
    Task("SC-05", "scheduling", "Change ground or vendor staffing", "Plan changes the station workload",
         "staff_change_request", T2, "station_leader", "Before the next shift", "Staffing change", _FROM_GDP),
    Task("SC-06", "scheduling", "Call fatigue and stop flying", "-", None, T3, "crew_member", "-", "Human only", _ALL),

    # ---- Customer Service + Passenger Assistant
    Task("CS-01", "customer_service", "List affected passengers by priority group", "Flight changed",
         "pax_list_affected", T0, None, "Within 10 min", "Groups: minors, wheelchair, international, connecting, last flight",
         _FROM_GDP),
    Task("CS-02", "passenger_assistant", "Offer rebooking to a passenger", "Passenger affected", "pax_offer_rebooking", T1,
         None, "Passenger accepts or declines", "Offer; the passenger decides", _FROM_GDP, "Out-of-policy request or manipulation attempt"),
    Task("CS-03", "customer_service", "Rebook a whole flight in bulk", "Cancellation approved", "pax_bulk_rebook", T2,
         "cs_supervisor", "Within 30 min of the cancellation", "Rebooked groups", _FROM_GDP),
    Task("CS-04", "customer_service", "Hold hotel rooms", "Overnight risk", "hotel_hold", T1, None,
         "Hold expires in 2 h", "Room holds, crew first", ("ground_stop", "closure_risk")),
    Task("CS-05", "customer_service", "Confirm hotel spending over the limit", "Holds exceed budget", "hotel_confirm", T2,
         "coo", "Before the hold expires", "Confirmed rooms", ("ground_stop", "closure_risk")),
    Task("CS-06", "customer_service", "Book ground transport", "No seat available soon", "ground_transport_book", T2,
         "cs_supervisor", "Before the last practical departure", "Transport booking", ("closure_risk", "recovery")),
    Task("CS-07", "customer_service", "Issue refunds and vouchers", "Refund due or requested", "pax_issue_refund", T2,
         "cs_supervisor", "Refund within 7 business days", "Refund issued", _FROM_GDP),
    Task("CS-08", "customer_service", "Plan custody for unaccompanied minors", "Minor on a disrupted flight",
         "um_custody_check", T2, "cs_supervisor", "Before the flight is cancelled or diverted", "Custody plan per minor",
         _FROM_GDP, "Always: a human agent contacts the guardian"),
    Task("CS-09", "customer_service", "Hand a case to a human agent", "Complex, medical or upset passenger",
         "handoff_to_human", T1, None, "Immediately", "Case in the human queue", _FROM_GDP),

    # ---- Compliance & Safety
    Task("CP-01", "compliance", "Score every flight (priority, risk, quadrant)", "Every cycle", "rules_evaluate", T0, None,
         "Every cycle", "FPS, FRS and quadrant per flight", _ALL),
    Task("CP-02", "compliance", "Score and block plans", "Combined plan ready", "rules_evaluate", T0, None,
         "Before the COO sees the plan", "PCS 0-100; BLOCKED if any rule fails", _ALL),
    Task("CP-03", "compliance", "Classify each delay's cause", "Flight delayed or cancelled", "cause_classify", T0, None,
         "Before passenger messages go out", "Controllable or weather, with evidence", _FROM_GDP),
    Task("CP-04", "compliance", "Watch the clocks", "Every cycle", "clocks_status", T0, None, "Continuous",
         "Alerts: tarmac 2 h / 3 h, 30-min notice, crew timeout, maintenance deadline", _ALL,
         "Any clock crosses its threshold"),
    Task("CP-05", "compliance", "Change a rule or a score weight", "-", None, T3, "safety_director", "-",
         "Human only", _ALL),

    # ---- Communications
    Task("CO-01", "communications", "Draft messages per audience", "Plan version approved", "comms_draft", T1, None,
         "Within 10 min of the decision", "Drafts for staff, vendors, airport, CBP, TSA", _ALL),
    Task("CO-02", "communications", "Check every message against the current plan", "Drafts ready",
         "comms_check_consistency", T0, None, "Before sending", "Consistency report", _ALL),
    Task("CO-03", "communications", "Send mass messages", "Drafts consistent", "comms_send", T2, "comms_lead",
         "Passengers told within 30 min (14 CFR 259.8)", "Messages sent", _ALL, "The 30-min rule is at risk"),
    Task("CO-04", "communications", "Correct a rumor", "Conflicting information spotted", "comms_rumor_check", T2,
         "comms_lead", "Within 15 min", "Correction sent", _FROM_GDP),
    Task("CO-05", "communications", "Speak to the media or the public", "-", None, T3, "corporate_comms", "-",
         "Human only", _ALL),

    # ---- Finance (proposed)
    Task("FI-01", "finance", "Cost each option", "Options being built", "cost_estimate", T0, None,
         "Before options go to the COO", "Cost per option: block minutes, hotels, meals, refunds", _FROM_GDP),
    Task("FI-02", "finance", "Flag spending over the limit", "Option or holds exceed the limit", "cost_limit_check", T0,
         None, "Immediately", "Alert + approval request for the finance director", ("ground_stop", "closure_risk")),
    Task("FI-03", "finance", "Approve spending over the limit", "Alert from FI-02", "request_approval", T2,
         "finance_director", "Before the hold expires", "Spending approved or rejected", ("ground_stop", "closure_risk")),
    Task("FI-04", "finance", "Keep the event cost ledger", "Every approved action", "cost_ledger_update", T1, None,
         "Every cycle", "Running cost of the event", _FROM_GDP),

    # ---- Logistics (proposed)
    Task("LG-01", "logistics", "Check fuel supply at MCI and diversion airports", "Storm forecast or diversion risk",
         "fuel_supply_status", T0, None, "Before the storm window", "Fuel availability", ("watch", "gdp")),
    Task("LG-02", "logistics", "Change catering and provisioning schedules", "Flights cancelled or retimed",
         "vendor_schedule_change", T2, "provisioning_manager", "Before the next vendor cutoff", "Vendor change request",
         _FROM_GDP),
    Task("LG-03", "logistics", "Source and move parts for maintenance", "Maintenance needs a part",
         "parts_transfer_request", T2, "supply_chain_director", "Before the aircraft's deadline", "Part shipment",
         ("watch", "ground_stop", "recovery")),
    Task("LG-04", "logistics", "Supply stranded people at the airport", "Overnight with passengers in the terminal",
         "terminal_supply_request", T2, "station_leader", "Before midnight", "Cots, water, food orders",
         ("closure_risk",)),

    # ---- Legal (proposed)
    Task("LE-01", "legal", "Flag legal risk in a plan", "Plan touches refunds, minors, international or labor rules",
         "legal_risk_scan", T0, None, "Before the COO sees the plan", "Risk notes (cannot lift a block)", _FROM_GDP),
    Task("LE-02", "legal", "Review a gray-area case", "Flagged case", "request_approval", T2, "counsel",
         "Within 30 min", "Counsel decision", _FROM_GDP),
    Task("LE-03", "legal", "Check labor-contract rules on crew and staff moves", "Crew or staff change proposed",
         "labor_rule_check", T0, None, "Before the move is approved", "Contract issues found", _FROM_GDP),
)


@dataclass(frozen=True)
class Source:
    name: str
    detects: str
    prototype: str           # how the prototype gets it today


@dataclass(frozen=True)
class Stage:
    number: int
    name: str
    owner: str               # who runs the stage
    does: str
    tasks: tuple[str, ...]   # catalog task ids used in this stage
    exit: str                # what must be true to move on


# Where events come from. Live adapters are in stormdesk/adapters/live.py.
SOURCES = (
    Source("NWS alerts and forecasts", "Severe-thunderstorm watches and warnings, forecast confidence", "Live adapter ready (free); keynote forecasts replayed"),
    Source("Aviation weather (METAR, TAF, SIGMET)", "Conditions and forecasts at MCI and diversion airports", "Live adapter ready (free)"),
    Source("FAA NAS Status", "Ground Delay Programs, ground stops, airport delays", "Live adapter ready (free); keynote GDP and ground stop replayed"),
    Source("FAA ATCSCC advisories and CDM / EDCTs", "Arrival rates, slot times, probability of extension", "Synthetic (Southwest's CDM link is not available)"),
    Source("Airport lightning detection", "Strikes within 3 and 5 miles; ramp all-clear", "Synthetic"),
    Source("Flight tracking", "Airborne flights such as A31: position, fuel, delay", "Keynote; FlightAware adapter stub (paid, needs team approval)"),
    Source("Southwest operational systems", "Schedule, aircraft, crew duty, maintenance, passengers, hotels", "Class files + synthetic data in SQLite"),
    Source("Airport operations and social media", "Airport notices; rumors such as 'the airport is closing'", "Synthetic"),
)

# The decision cycle every event goes through. Section 4 of ORG_WORKFLOW_MAP.md shows one cycle at Level 2.
STAGES = (
    Stage(1, "Detect", "Event Monitor (code)", "Reads every source, timestamps the event and writes a new state version.",
          (), "Event recorded with its source"),
    Stage(2, "Classify", "Orchestrator", "Sets the escalation level, the cycle frequency and who joins the bridge.",
          ("OR-01",), "Level confirmed"),
    Stage(3, "Assess", "Affected agents, in parallel", "Each agent measures what is at risk in its department.",
          ("OR-02", "MX-01", "MX-02", "CP-01", "SC-01", "CS-01", "LG-01"), "Impact known for aircraft, crews, passengers, supplies"),
    Stage(4, "Plan", "Agents, in dependency order", "Maintenance, then aircraft, then crew, then passengers and supplies.",
          ("AR-01", "AR-02", "AR-03", "SC-02", "SC-04", "CS-03", "CS-04", "LG-02"), "Each agent has a proposal"),
    Stage(5, "Check", "Compliance & Safety, Legal, Finance", "Score the combined plan, flag legal risk, cost it. "
          "A blocked plan goes back to the agents for repair, at most 2 rounds.", ("CP-02", "LE-01", "FI-01"),
          "No blocking violation"),
    Stage(6, "Decide", "Orchestrator → COO", "2-3 options with cost, compliance and expiry time. Human-only calls go "
          "straight to their owners.", ("OR-03", "OR-04", "AR-06"), "A named human chose, with a reason"),
    Stage(7, "Execute", "Approval Gate → Directors → Managers → employees", "Only approved actions run; crews must "
          "acknowledge within 15 min.", ("SC-03", "CS-03", "AR-04"), "Actions done and acknowledged"),
    Stage(8, "Communicate", "Communications", "One message per audience from the approved plan version.",
          ("CO-01", "CO-02", "CO-03", "CO-04"), "Everyone told, inside the 30-minute rule"),
    Stage(9, "Monitor", "Compliance & Safety, Orchestrator", "Watch the clocks and wait for the next event or heartbeat.",
          ("CP-04", "OR-05"), "Next event → back to stage 1"),
)


def catalog(include_proposed: bool = True) -> dict:
    """Agents, roles, levels and tasks, optionally without the proposed agents and their tasks."""
    agents = tuple(a for a in AGENTS if include_proposed or not a.proposed)
    keys = {a.key for a in agents}
    return {"agents": agents, "roles": ROLES, "levels": LEVELS,
            "tasks": tuple(t for t in TASKS if t.agent in keys)}


def validate(include_proposed: bool = True) -> list[str]:
    """Consistency problems; an empty list means the catalog is coherent."""
    c = catalog(include_proposed)
    agents = {a.key: a for a in c["agents"]}
    roles = {r.key for r in c["roles"]}
    levels = {l.key for l in c["levels"]}
    problems = []
    for a in agents.values():
        if a.parent and a.parent not in agents:
            problems.append(f"{a.key}: parent {a.parent} missing")
    ids = [t.id for t in c["tasks"]]
    problems += [f"duplicate task id {i}" for i in sorted({i for i in ids if ids.count(i) > 1})]
    for t in c["tasks"]:
        if t.tier not in TIERS:
            problems.append(f"{t.id}: unknown tier {t.tier}")
        if t.agent not in agents:
            problems.append(f"{t.id}: unknown agent {t.agent}")
        if t.tier in (T2, T3) and t.approver not in roles:
            problems.append(f"{t.id}: {t.tier} needs a known approver, got {t.approver}")
        if t.tier in (T0, T1) and t.approver is not None:
            problems.append(f"{t.id}: {t.tier} must not name an approver")
        if (t.tier == T3) != (t.tool is None):
            problems.append(f"{t.id}: T3 tasks have no tool, and only T3 tasks")
        if not set(t.levels) <= levels:
            problems.append(f"{t.id}: unknown level in {t.levels}")
    for l in c["levels"]:
        if not set(l.bridge) <= roles:
            problems.append(f"level {l.key}: unknown bridge role")
    task_ids = {t.id for t in TASKS}
    for s in STAGES:
        problems += [f"stage {s.name}: unknown task {x}" for x in s.tasks if x not in task_ids]
    return problems


def tasks_by_agent(include_proposed: bool = True) -> dict[str, list[Task]]:
    out: dict[str, list[Task]] = {}
    for t in catalog(include_proposed)["tasks"]:
        out.setdefault(t.agent, []).append(t)
    return out


def approval_matrix(include_proposed: bool = True) -> dict[str, list[Task]]:
    """Approver role -> the T2/T3 tasks that land on that person."""
    out: dict[str, list[Task]] = {}
    for t in catalog(include_proposed)["tasks"]:
        if t.approver:
            out.setdefault(t.approver, []).append(t)
    return out
