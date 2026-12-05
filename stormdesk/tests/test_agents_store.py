"""Agent notes are faithful to the facts, degrade gracefully without an LLM, and every run is stored."""

import pytest

from stormdesk.agents import runtime as R
from stormdesk.core import store
from stormdesk.llm.provider import Budget, BudgetExceeded, FixtureProvider
from stormdesk.scenario.case import Case
from stormdesk.llm import provider


def test_faithfulness_check():
    facts = {"detail": "Cancel 26 departures; 102 crew rooms; F31 diverted", "numbers": {"pcs": 93.6}}
    assert R.faithful({"headline": "26 flights cancelled", "explanation": "Crews get 102 rooms.", "risks": [], "asks": []}, facts)
    assert R.faithful({"headline": "Compliance 93.6", "explanation": "", "risks": [], "asks": []}, facts)
    assert not R.faithful({"headline": "30 flights cancelled", "explanation": "", "risks": [], "asks": []}, facts)
    # COO briefs use other keys; an invented number there must be rejected too
    brief = {"sitrep": "26 flights cancelled", "recommendation": "Hold.", "decisions_needed": [], "watch_items": [], "conflicts": []}
    assert R.faithful(brief, facts)
    assert not R.faithful({**brief, "sitrep": "999 passengers waiting"}, facts)
    assert not R.faithful({**brief, "watch_items": ["Cancel 888 more"]}, facts)


def test_budget_guard_stops_live_calls():
    b = Budget(cap_usd=0.01)
    b.add({"cost_usd": 0.02})
    with pytest.raises(BudgetExceeded):
        b.check()


@pytest.fixture(scope="module")
def run(built, tmp_path_factory):
    case = Case().run()
    with pytest.MonkeyPatch.context() as mp:                      # degraded mode: no recorded answers at all
        mp.setattr(provider, "FIXTURES_DIR", tmp_path_factory.mktemp("no_fixtures"))
        notes, briefs, rt = R.explain_run(case, "fixture")
    run_id = store.save_run(case, mode="test", label="pytest", llm_calls=rt.calls, notes=notes, briefs=briefs)
    return case, notes, briefs, run_id


def test_degraded_mode_covers_every_agent_and_event(run):
    case, notes, briefs, _ = run
    events = {s.event_id for s in case.steps}
    assert set(briefs) == events
    acting = {(s.event_id, s.agent) for s in case.steps if s.agent != "orchestrator"}
    assert {(n.event_id, n.agent) for n in notes} == acting
    assert all(n.faithful for n in notes)


def test_run_is_stored_with_messages_and_snapshots(run):
    case, notes, briefs, run_id = run
    steps = store.load(run_id, "steps")
    msgs = store.load(run_id, "messages")
    snaps = store.load(run_id, "snapshots")
    assert len(steps) == len(case.steps)
    assert {"Event", "Delegation", "Proposal", "ApprovalRequest", "Decision"} <= set(msgs.type)
    assert len(snaps) == len({s.event_id for s in case.steps})
    assert len(store.load(run_id, "notes")) == len(notes)
    assert set(store.load(run_id, "briefs").event_id) == set(briefs)
