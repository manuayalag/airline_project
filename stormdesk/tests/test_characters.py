"""Characters, thoughts, shared state and approval notifications read the stored run, not hand-written text."""

import pytest

from stormdesk.agents.runtime import explain_run
from stormdesk.core import store
from stormdesk.scenario.case import Case
from stormdesk.ui import characters, notify
from stormdesk.ui.data import load_run
from stormdesk.workflow import catalog as C


@pytest.fixture(scope="module")
def run(built):
    case = Case().run()
    notes, briefs, _ = explain_run(case, "fixture")
    return load_run(store.save_run(case, mode="test", label="characters", notes=notes, briefs=briefs))


def _cycle(run, eid):
    ev = next(e for e in run.events if e["event_id"] == eid)
    return ev, run.messages[run.messages.event_id == eid].sort_values("n"), run.steps[run.steps.event_id == eid]


def test_every_agent_has_a_thought_that_comes_from_its_note_or_tasks(run):
    ev, msgs, steps = _cycle(run, "E16")
    for k in set(msgs.sender) | set(msgs.receiver):
        t = characters.thought(k, run, ev, steps)
        assert t["head"].strip() and t["kind"] in {"note", "task", "wait", "idle"}
    note_agents = set(run.notes[run.notes.event_id == "E16"].agent)
    for a in note_agents:
        assert characters.thought(a, run, ev, steps)["kind"] == "note"


def test_character_layers_draw_one_body_per_character_and_bubbles_for_speakers(run):
    ev, msgs, _ = _cycle(run, "E16")
    ls = {l.id: l for l in characters.layers(msgs, 3, {"orchestrator"}, run, ev, "finance")}
    assert {"char_body", "char_head", "char_thoughts", "char_ring"} <= set(ls)
    assert len(ls["char_thoughts"].data) <= 4 and all(b["text"] for b in ls["char_thoughts"].data)


def test_shared_state_diff_is_measured(run):
    ev, _, _ = _cycle(run, "E16")
    rows = {r["name"]: r for r in characters.state_rows(run, ev)}
    assert rows["State version"]["changed"] and rows["State version"]["now"] == run.snapshot("E16")["state_version"]
    first = characters.state_rows(run, run.events[0])
    assert not any(r["changed"] for r in first)


def test_notifications_only_for_the_owner_of_the_request(run):
    got = {role: len(notify.requests_for(run, "E20", role)[0]) for role in ("coo", "finance_legal", "crew", "maintenance")}
    assert got["coo"] >= 1 and got["finance_legal"] >= 1
    steps = run.steps[(run.steps.event_id == "E20") & run.steps.tier.isin(["T2", "T3"])]
    assert sum(got.values()) <= len(steps)


def test_workflow_page_maps_every_task_to_a_stage():
    from stormdesk.ui.workflow_page import STAGE_OF
    assert set(STAGE_OF.values()) == {s.number for s in C.STAGES if s.tasks}
