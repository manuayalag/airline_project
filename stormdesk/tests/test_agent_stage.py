"""Agents at work (ui/agent_stage.py): the 2D stage keeps the design rules of the map and stays legible."""

import math

import pytest

from stormdesk.ui import agent_map, agent_stage


@pytest.fixture(scope="module")
def run(built):
    from stormdesk.agents.runtime import explain_run
    from stormdesk.core import store
    from stormdesk.scenario.case import Case
    from stormdesk.ui.data import load_run
    case = Case().run()
    notes, briefs, _ = explain_run(case, "fixture")
    return load_run(store.save_run(case, mode="test", label="agent stage", notes=notes, briefs=briefs))


def _payload(rv):
    eid = "E16" if "E16" in set(rv.messages.event_id) else rv.messages.event_id.iloc[-1]
    msgs = rv.messages[rv.messages.event_id == eid].sort_values("n")
    keys = {"orchestrator"} | {a.key for a in agent_map.C.AGENTS}
    return agent_stage.payload(msgs, keys, eid, "admin", True), msgs


def test_layout_rules(run):
    data, msgs = _payload(run)
    st = {s["k"]: s for s in data["stations"]}
    assert st["orchestrator"]["p"] == list(agent_stage.HUB)                      # the hub sits in the middle
    assert all(s["p"][1] < 160 for s in data["stations"] if s["kind"] == "human")   # people on the top rail
    assert all(s["p"][1] > 160 for s in data["stations"] if s["kind"] == "agent")   # agents below it
    pts = [s["p"] for s in data["stations"]]
    closest = min(math.dist(a, b) for i, a in enumerate(pts) for b in pts[i + 1:])
    assert closest >= 80, f"two stations {closest:.0f} px apart: labels would overlap"
    assert all(0 <= x <= agent_stage.W and 0 <= y <= agent_stage.H for x, y in pts)
    for m in data["msgs"]:                                                         # every message has both ends drawn
        assert m["from"] in st and m["to"] in st
    assert len(data["msgs"]) == len(msgs)


def test_signature_changes_with_the_cycle(run):
    data, msgs = _payload(run)
    keys = {"orchestrator"}
    other = agent_stage.payload(msgs.iloc[:3], keys, "OTHER", "admin", True)
    assert other["sig"] != data["sig"]


def test_motion_is_optional():
    assert "prefers-reduced-motion" in agent_stage._CSS and "prefers-reduced-motion" in agent_stage._JS
    assert "aria-label" in agent_stage._HTML and "aria-live" in agent_stage._HTML


def test_ring_is_grouped_by_department(run):
    data, _ = _payload(run)
    assert [g["name"] for g in data["groups"]] == ["Operations", "Passengers", "Control"]
    st = {s["k"]: s for s in data["stations"]}
    assert all(st[k].get("oncall") for k in ("finance", "legal", "logistics") if k in st)
    assert not st["aircraft_route"].get("oncall") and not st["compliance"].get("oncall")
