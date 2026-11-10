"""The workflow catalog is coherent and the approval gate enforces it."""

import re

import pytest

from stormdesk import config
from stormdesk.workflow import catalog as C
from stormdesk.workflow import gate as G


@pytest.mark.parametrize("include_proposed", [True, False])
def test_catalog_is_coherent(include_proposed):
    assert C.validate(include_proposed) == []


def test_proposed_agents_can_be_dropped():
    core = C.catalog(include_proposed=False)
    assert {a.key for a in core["agents"]} >= {"orchestrator", "customer_service", "aircraft_route", "scheduling",
                                               "communications", "compliance", "maintenance"}
    assert not any(t.id[:2] in ("FI", "LG", "LE") for t in core["tasks"])


def test_class_agent_tools_exist_in_agent_specs():
    specs = (config.PROJECT_ROOT / "AGENT_SPECS.md").read_text(encoding="utf-8")
    named = set(re.findall(r"`([a-z_]+)\(", specs))
    for t in C.catalog(include_proposed=False)["tasks"]:
        if t.tool:
            assert t.tool in named, f"{t.id} uses {t.tool}, which AGENT_SPECS.md does not define"


def test_flight_safety_calls_are_human_only():
    t3 = {t.id: t.approver for t in C.TASKS if t.tier == C.T3}
    assert t3["AR-06"] == "dispatcher_captain"
    assert t3["MX-05"] == "certified_mechanic"
    assert t3["SC-06"] == "crew_member"


def test_gate_tiers():
    g = G.Gate()
    assert g.submit("CP-01", "compliance", {}, 0, "2026-10-07T11:15").status == G.EXECUTED       # T0
    assert g.state_version == 0                                                                   # reads do not bump
    assert g.submit("CS-04", "customer_service", {"rooms": 20}, 0, "2026-10-07T12:25").status == G.EXECUTED  # T1
    assert g.state_version == 1
    req = g.submit("AR-01", "aircraft_route", {"cancel": ["F41"]}, 1, "2026-10-07T12:30", "2026-10-07T12:50")
    assert req.status == G.PENDING and req.approver == "noc_director"
    assert g.submit("AR-06", "aircraft_route", {}, 1, "2026-10-07T12:31").status == G.REFUSED  # T3


def test_gate_rejects_wrong_agent_stale_state_and_wrong_approver():
    g = G.Gate(state_version=5)
    assert g.submit("AR-01", "customer_service", {}, 5, "2026-10-07T12:00").status == G.REJECTED
    assert g.submit("AR-01", "aircraft_route", {}, 4, "2026-10-07T12:00").status == G.STALE
    req = g.submit("CS-07", "customer_service", {}, 5, "2026-10-07T12:00")
    with pytest.raises(PermissionError):
        g.decide(req.id, True, "coo", "ok", "2026-10-07T12:05")
    assert g.decide(req.id, True, "cs_supervisor", "policy", "2026-10-07T12:05").status == G.APPROVED
    assert g.state_version == 6


def test_gate_expires_late_decisions_and_logs_everything():
    g = G.Gate()
    a = g.submit("SC-03", "scheduling", {"crew": "C29"}, 0, "2026-10-07T12:30", "2026-10-07T12:45")
    b = g.submit("OR-04", "orchestrator", {"option": "B"}, 0, "2026-10-07T12:30", "2026-10-07T13:30")
    assert [r.id for r in g.expire("2026-10-07T12:50")] == [a.id]
    assert g.pending("coo") == [b]
    assert g.decide(b.id, False, "coo", "prefer option A", "2026-10-07T12:55").status == G.REJECTED
    assert [e.status for e in g.audit] == [G.PENDING, G.PENDING, G.EXPIRED, G.REJECTED]
