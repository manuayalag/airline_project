"""UI smoke test without a server: the app's default page renders a stored run with no exception.
The full browser test (every page x viewport, axe accessibility, user tasks) is `python -m stormdesk.ui.ux_test`."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from stormdesk.agents.runtime import explain_run
from stormdesk.core import store
from stormdesk.scenario.case import Case

APP = Path(__file__).resolve().parents[1] / "stormdesk" / "ui" / "app.py"


@pytest.fixture(scope="module")
def stored_run(built):
    case = Case().run()
    notes, briefs, rt = explain_run(case, "fixture")
    return store.save_run(case, mode="test", label="ui smoke", notes=notes, briefs=briefs)


def test_live_demo_renders(stored_run):
    at = AppTest.from_file(str(APP), default_timeout=180)
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    assert at.title[0].value.startswith("The storm, the airport")
    assert any("Departures board" in m.value for m in at.markdown)


def test_key_moment_jump_changes_level(stored_run):
    at = AppTest.from_file(str(APP), default_timeout=180)
    at.run()
    jump = next(s for s in at.sidebar.selectbox if s.label == "Jump to a key moment")
    jump.set_value("E14").run()
    assert not at.exception
    assert any("Ground Stop" in m.value for m in at.sidebar.markdown)
    assert any("no departures toward Kansas City" in m.value for m in at.markdown)
