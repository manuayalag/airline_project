"""UI smoke test without a server: the app asks for a sign-in, and a signed-in user's default page renders a stored run
with no exception. The full browser test (every page x viewport, axe accessibility, user tasks, roles) is
`python -m stormdesk.ui.ux_test`."""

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


@pytest.fixture()
def users_db(tmp_path, monkeypatch):
    """A throw-away accounts database; the admin password is set so the real data/admin_password.txt is never touched."""
    monkeypatch.setenv("STORMDESK_USERS_DB", str(tmp_path / "users.db"))
    monkeypatch.setenv("STORMDESK_ADMIN_PASSWORD", "admin-pass-for-tests")
    monkeypatch.setenv("STORMDESK_DEMO_PASSWORD", "demo-pass-for-tests")


def signed_in(role_user: str = "observer", role: str = "observer") -> AppTest:
    at = AppTest.from_file(str(APP), default_timeout=180)
    at.session_state["user"] = {"username": role_user, "name": "Test user", "role": role, "onboarded": True}
    return at


def test_app_asks_for_sign_in(users_db, stored_run):
    at = AppTest.from_file(str(APP), default_timeout=180)
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    assert any(b.label == "Sign in" for b in at.button) or any("Sign in" in m.value for m in at.markdown)
    assert not any(s.label == "Jump to a key moment" for s in at.sidebar.selectbox)       # nothing of the app before sign-in


def test_live_demo_renders(users_db, stored_run):
    at = signed_in()
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    assert at.title[0].value.startswith("The storm, the airport")
    assert any("Departures board" in m.value for m in at.markdown)


def test_key_moment_jump_changes_level(users_db, stored_run):
    at = signed_in()
    at.run()
    jump = next(s for s in at.sidebar.selectbox if s.label == "Jump to a key moment")
    jump.set_value("E14").run()
    assert not at.exception
    assert any("Ground Stop" in m.value for m in at.sidebar.markdown)
    assert any("no departures toward Kansas City" in m.value for m in at.markdown)


def test_signed_in_user_of_a_scoped_role_lands_on_my_view(users_db, stored_run):
    at = signed_in("crew", "crew")
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    assert at.title[0].value == "My view"
