"""Agents on the 3D map: every sender and receiver has a position, and each role follows only its own messages."""

import pytest

from stormdesk.agents.runtime import explain_run
from stormdesk.auth import access
from stormdesk.core import store
from stormdesk.scenario.case import Case
from stormdesk.ui import agent_map
from stormdesk.ui.data import load_run


@pytest.fixture(scope="module")
def run(built):
    case = Case().run()
    notes, briefs, _ = explain_run(case, "fixture")
    rid = store.save_run(case, mode="test", label="agent map", notes=notes, briefs=briefs)
    return load_run(rid)


def test_every_sender_and_receiver_has_an_anchor(run):
    keys = set(run.messages.sender) | set(run.messages.receiver)
    anchors = agent_map.anchors()
    missing = [k for k in keys if k not in anchors]
    assert not missing, missing


def test_anchors_are_valid_coordinates_near_mci(run):
    for k, (lon, lat, z) in agent_map.anchors().items():
        assert -94.80 < lon < -94.65 and 39.25 < lat < 39.35, k
        assert z >= 0


def test_agents_hover_above_people_and_the_orchestrator_is_the_highest_agent():
    a = agent_map.anchors()
    agents = [k for k in a if agent_map.kind(k) == "agent"]
    humans = [k for k in a if agent_map.kind(k) == "human"]
    assert max(a[k][2] for k in humans) < min(a[k][2] for k in agents)
    assert a["orchestrator"][2] == max(a[k][2] for k in agents)


def test_each_node_has_a_distinct_position():
    pts = [tuple(v) for v in agent_map.anchors().values()]
    assert len(pts) == len(set(pts))


def test_wide_roles_follow_every_message_scoped_roles_only_theirs(run):
    msgs = run.messages[run.messages.event_id == "E16"].sort_values("n")
    assert len(agent_map.visible_messages(msgs, "coo")) == len(msgs)
    r = access.ROLES["crew"]
    mine = (set(r.agents) - {"orchestrator"}) | set(r.approvals)
    for ev in run.messages.event_id.unique():                       # across the whole run
        m = run.messages[run.messages.event_id == ev]
        crew = agent_map.visible_messages(m, "crew")
        assert all(row.sender in mine or row.receiver in mine for row in crew.itertuples())
        assert len(crew) <= len(m)
    everything = [agent_map.visible_messages(run.messages, k) for k in ("crew", "finance_legal", "maintenance")]
    assert all(len(e) < len(run.messages) for e in everything)       # nobody scoped sees the whole conversation
    fin = agent_map.visible_messages(msgs, "finance_legal")
    assert any("finance" in (row.sender, row.receiver) for row in fin.itertuples())
    assert not any("crew_legality" in (row.sender, row.receiver) or "customer_service" in (row.sender, row.receiver) for row in fin.itertuples())


def test_hub_and_spoke_specialists_never_message_each_other(run):
    """The design rule the map makes visible: agents talk to the Orchestrator, never to one another."""
    agents = {a for a in agent_map.AGENT_KEYS if a != "orchestrator"}
    bad = run.messages[run.messages.sender.isin(agents) & run.messages.receiver.isin(agents)]
    assert bad.empty, bad[["sender", "receiver", "summary"]].head()


def test_layers_build_for_every_message_count(run):
    msgs = run.messages[run.messages.event_id == "E16"].sort_values("n")
    for upto in (0, 1, len(msgs)):
        ls = agent_map.layers(msgs, upto, {"orchestrator"})
        assert [l.id for l in ls] == ["agent_stems", "agent_msgs", "agent_nodes", "agent_labels"]


def test_only_the_orchestrator_asks_people_and_people_answer_to_the_gate(run):
    """No specialist messages a person directly; every approval request comes from the Orchestrator and every
    human decision goes to the Approval Gate (single writer plus a checked path)."""
    m = run.messages
    specialists = {a for a in agent_map.AGENT_KEYS if a != "orchestrator"}
    assert m[m.sender.isin(specialists) & m.receiver.isin(agent_map.ROLE_KEYS)].empty
    asks = m[m.type == "ApprovalRequest"]
    assert set(asks.sender) == {"orchestrator"} and asks.receiver.isin(agent_map.ROLE_KEYS).all()
    decisions = m[m.type == "Decision"]
    assert set(decisions.receiver) == {"gate"} and decisions.sender.isin(agent_map.ROLE_KEYS).all()
    assert len(asks) == len(decisions)
