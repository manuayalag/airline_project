"""Who can see what: roles, pages, areas, agents and data scopes. One table, used by the app, the pages and the tests.

Principle: a person sees what they must act on, plus the context needed to act. Everything else is hidden, not greyed out.
A role has pages (navigation), a perspective (the Stakeholders view it is locked to), the catalog roles whose approvals
it owns (Inbox), the agents and areas it may inspect on the map, and whether it may see money.
"""

from __future__ import annotations

from dataclasses import dataclass, field

# Page keys, in menu order, with their section, title and what the page is for (used by navigation and the Guide).
PAGES = {
    "live": ("Watch", "Live Demo", "The storm told event by event: board, agents, people."),
    "airport": ("Watch", "Airport 3D", "MCI in 3D with the agents above their areas and the messages they send."),
    "mci": ("Watch", "MCI Live (real data)", "Real aircraft, FAA status and weather around MCI right now."),
    "mine": ("Decide", "My view", "Only your numbers, your decisions and your agents."),
    "decision": ("Decide", "Decision Room", "The options for the COO and the rules check."),
    "inbox": ("Decide", "Approval Inbox", "What is waiting for you to approve."),
    "theory": ("Understand", "How it thinks", "The model behind the system, read from the code."),
    "workflow": ("Understand", "Workflow", "The nine stages every event goes through, with this cycle lit."),
    "simulator": ("Understand", "Simulator", "Design a storm and compare both control centers."),
    "insights": ("Understand", "Insights", "Priority and risk, passengers and hotels."),
    "evaluation": ("Understand", "Evaluation", "Results of 50 simulated storms."),
    "control": ("Operate", "Control Room", "The operations board."),
    "agents": ("Operate", "Agent Network", "Who talks to whom (graph)."),
    "assistant": ("Operate", "Passenger Assistant", "Chat with a disrupted passenger."),
    "audit": ("Operate", "Audit", "Who asked, who approved, why."),
    "run": ("Operate", "Run the system", "Re-run the storm case."),
    "users": ("Admin", "Users and roles", "Create users, change roles, reset passwords."),
    "guide": ("Help", "Guide", "How the platform works, glossary and your first mission."),
}
SECTION_ORDER = ["Watch", "Decide", "Understand", "Operate", "Admin", "Help"]


@dataclass(frozen=True)
class Role:
    key: str
    title: str
    blurb: str                       # one sentence shown on the login screen and in the onboarding
    pages: tuple[str, ...]
    perspective: str | None = None   # key of stakeholders.PERSPECTIVES this role is locked to (None = may choose)
    approvals: tuple[str, ...] = ()  # catalog role keys whose Inbox items it owns
    agents: tuple[str, ...] = ()     # agents it may inspect on the map ("*" = all)
    areas: tuple[str, ...] = ()      # map areas it sees detail for ("*" = all)
    money: bool = False
    all_perspectives: bool = False
    mission: tuple[str, ...] = field(default_factory=tuple)   # first mission, one line each


ROLES: dict[str, Role] = {r.key: r for r in [
    Role("admin", "Administrator", "Manages users and sees everything.", tuple(PAGES), None, (), ("*",), ("*",), True, True,
         ("Open Users and roles and look at the accounts.", "Open Audit and find who approved what.",
          "Sign out and sign in as another role to see what they see.")),
    Role("observer", "Observer (instructor or guest)", "Sees every perspective, read only. Cannot approve anything.",
         ("live", "airport", "mci", "mine", "theory", "workflow", "simulator", "evaluation", "guide"), None, (), ("*",), ("*",), True, True,
         ("Press Play on Live Demo and follow the story.", "Open Airport 3D and step through the agents' messages.",
          "In My view, switch perspective to see what each person sees.")),
    Role("coo", "COO / Network Operations duty director", "Gets one brief and the decisions only you can make.",
         ("live", "mine", "airport", "decision", "inbox", "mci", "theory", "workflow", "guide"), "COO", ("coo", "ceo", "evp"), ("*",), ("*",), True, False,
         ("Open Decision Room and compare the three options. One is blocked: see why.",
          "Open My view and read the brief.", "Open Airport 3D and watch how the agents report to the Orchestrator.")),
    Role("network_ops", "Network operations", "Which flights go, which wait, which divert.",
         ("mine", "airport", "mci", "inbox", "guide"), "Network operations", ("noc_director", "chief_dispatcher", "dispatcher_captain", "faa"),
         ("orchestrator", "aircraft_route", "compliance"), ("Airspace and runways", "Ramp"), False, False,
         ("Open My view: departures left, ramp, flights held.", "Open Approval Inbox and find the human-only diversion call.",
          "Open MCI Live and compare the real airport with the storm replay.")),
    Role("crew", "Crew scheduling", "Who runs out of legal duty time and who covers them.",
         ("mine", "inbox", "airport", "guide"), "Crew scheduling", ("crew_scheduler", "crew_sched_director", "crew_member"),
         ("orchestrator", "crew_legality", "scheduling"), ("Crews",), False, False,
         ("Open My view and find the crews over their limit.", "Open Approval Inbox: reserve crews waiting for you.")),
    Role("maintenance", "Maintenance control", "Aircraft that could be stuck past a maintenance deadline.",
         ("mine", "inbox", "guide"), "Maintenance control", ("mx_control", "mx_supervisor", "certified_mechanic"),
         ("orchestrator", "maintenance"), ("Maintenance",), False, False,
         ("Open My view and read the maintenance watch.", "Open Approval Inbox.")),
    Role("customer_service", "Customer service", "Who has no seat yet, vulnerable passengers first.",
         ("mine", "inbox", "assistant", "airport", "guide"), "Customer service", ("cs_supervisor", "cs_director", "cs_agent"),
         ("orchestrator", "customer_service", "passenger_assistant"), ("Southwest gates, Concourse B", "Passengers and public messages"),
         False, False,
         ("Open My view: who is protected and who is not.", "Open Passenger Assistant and try to get a $500 voucher.")),
    Role("communications", "Communications", "What to tell passengers, staff and the public, and when.",
         ("mine", "inbox", "mci", "guide"), "Communications", ("comms_lead", "corporate_comms"),
         ("orchestrator", "communications"), ("Passengers and public messages",), False, False,
         ("Open Approval Inbox: drafts waiting for your approval.", "Open My view: what must be announced now.")),
    Role("station", "Station and ramp (MCI)", "The ramp, the gates and the people on the ground.",
         ("mine", "airport", "mci", "inbox", "guide"), "Station and ramp (MCI)", ("station_leader", "ramp_supervisor", "safety_manager"),
         ("orchestrator", "compliance", "logistics"), ("Ramp", "Southwest gates, Concourse B", "Hotels and ground transport"), False, False,
         ("Open Airport 3D and click a gate.", "Open My view: ramp, gates and hotel rooms.")),
    Role("finance_legal", "Finance and legal", "Money committed and anything with legal exposure.",
         ("mine", "inbox", "evaluation", "guide"), "Finance and legal", ("finance_director", "budget_manager", "counsel", "counsel_lead"),
         ("orchestrator", "finance", "legal"), ("Money",), True, False,
         ("Open My view: money committed so far.", "Open Evaluation: delay and hotel cost, STORMDESK against a reactive NOC.")),
]}

DEFAULT_PAGE = {"admin": "live", "observer": "live", "coo": "mine"}      # first page after login (else "mine")


def role(key: str) -> Role:
    return ROLES[key]


def pages_for(role_key: str) -> list[str]:
    allowed = set(ROLES[role_key].pages)
    return [p for p in PAGES if p in allowed]


def can_view(role_key: str, page: str) -> bool:
    return page in ROLES[role_key].pages


def landing(role_key: str) -> str:
    pg = DEFAULT_PAGE.get(role_key, "mine")
    return pg if can_view(role_key, pg) else pages_for(role_key)[0]


def sees_agent(role_key: str, agent: str) -> bool:
    a = ROLES[role_key].agents
    return "*" in a or agent in a


def sees_area(role_key: str, area: str) -> bool:
    a = ROLES[role_key].areas
    return "*" in a or area in a


def owns_approval(role_key: str, approver: str) -> bool:
    r = ROLES[role_key]
    return role_key in ("admin", "observer") or approver in r.approvals


def wide(role_key: str) -> bool:
    """Roles that see the whole picture (all agents and messages) rather than their own slice."""
    return "*" in ROLES[role_key].agents
