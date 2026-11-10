"""The storm case runs end to end and keeps the system's guarantees."""

import pytest

from stormdesk.scenario.case import Case
from stormdesk.workflow import gate as G


@pytest.fixture(scope="module")
def case(built):
    return Case().run()


def test_every_event_is_handled(case):
    assert {s.event_id for s in case.steps} == set(case.t["timeline"].event_id)


def test_humans_keep_the_safety_calls(case):
    t3 = [s for s in case.steps if s.tier == "T3"]
    assert t3 and all(s.status == G.REFUSED for s in t3)                    # the AI never executes a human-only task
    t2 = [s for s in case.steps if s.tier == "T2"]
    assert all(s.status in (G.APPROVED, G.REJECTED) and "simulated" in s.decision for s in t2)
    assert not any(e.status == G.STALE for e in case.gate.audit)


def test_coo_options(case):
    a, b, c = case.options
    assert a["pcs_status"] == "BLOCKED"                                     # waiting it out breaks crew duty limits
    assert b["pcs_status"] == "OK" and c["pcs_status"] == "OK"
    assert b["pax_on_cancelled"] < c["pax_on_cancelled"]
    assert any(s.task_id == "OR-04" and "B." in s.decision for s in case.steps)


def test_final_plan_is_legal_and_known_facts_surface(case):
    sm = case.summary()
    assert sm["final_plan_status"] == "OK"
    text = " ".join(s.detail for s in case.steps)
    assert "F06 to CUN carries 2 unaccompanied minors" in text
    assert "A31: ranked diversion list" in text
    assert any(s.task_id == "AR-07" for s in case.steps)                     # Thursday first wave is planned
