"""Scale design: station orchestrators request, the network orchestrator alone arbitrates and writes."""

from stormdesk.scale.hierarchy import NetworkOrchestrator, arbitrate, demo, first_come, Request


def test_joint_arbitration_never_worse_than_first_come():
    d = demo()
    assert d["hierarchy_active"]
    assert d["joint"]["value"] >= d["first_come"]["value"]
    assert d["gain"] > 0                                   # the demo conflict is resolved better by the single writer


def test_each_resource_serves_one_request():
    reqs = [Request("A", f"r{i}", "reserve_crew", 10 + i, frozenset({"X", "Y"}), i) for i in range(4)]
    out = arbitrate(reqs, ["X", "Y"])
    assert sorted(out["assignment"].values()) == ["X", "Y"]
    assert set(out["assignment"]) == {"r2", "r3"}         # the two highest-value requests


def test_single_writer_submits_to_gate():
    d = demo()
    assert d["writer"] == "network_orchestrator"
    assert len(d["approval_requests"]) == len(d["joint"]["assignment"])
