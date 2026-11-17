"""Accounts, sessions and the role/permission table. Uses a temp database; no network."""

import time

import pytest

from stormdesk.auth import access, store
from stormdesk.workflow import catalog as C


@pytest.fixture()
def db(tmp_path, monkeypatch):
    monkeypatch.setenv("STORMDESK_USERS_DB", str(tmp_path / "users.db"))
    monkeypatch.setenv("STORMDESK_DEMO_PASSWORD", "demo-pass-1")
    monkeypatch.setenv("STORMDESK_ADMIN_PASSWORD", "admin-pass-1")
    monkeypatch.setenv("STORMDESK_DEMO_LOGIN", "on")
    store.seed_demo()
    return tmp_path


def test_password_hashing_is_salted_and_verifies():
    a, b = store.hash_password("correct horse"), store.hash_password("correct horse")
    assert a != b and "correct horse" not in a
    assert store.verify_password("correct horse", a) and not store.verify_password("wrong", a)
    assert not store.verify_password("x", "garbage")


def test_seed_creates_one_account_per_role_and_never_overwrites(db):
    users = {u["username"]: u for u in store.list_users()}
    assert {u["role"] for u in users.values()} == set(access.ROLES)
    store.update_user("coo", password="changed-pass-9")
    store.seed_demo()                                                  # second run must not reset it
    assert store.authenticate("coo", "changed-pass-9")[0] is not None


def test_login_success_and_failures_do_not_reveal_which_part_was_wrong(db):
    ok, _ = store.authenticate("admin", "admin-pass-1")
    assert ok and ok["role"] == "admin"
    _, why_user = store.authenticate("nobody", "whatever")
    _, why_pw = store.authenticate("admin", "nope")
    assert why_user == why_pw == "Wrong username or password."


def test_five_wrong_passwords_lock_the_account(db):
    for _ in range(store.MAX_FAILS):
        assert store.authenticate("crew", "bad")[0] is None
    user, why = store.authenticate("crew", "demo-pass-1")              # even the right password is refused while locked
    assert user is None and "Too many attempts" in why


def test_disabled_user_cannot_sign_in_and_loses_sessions(db):
    token = store.new_session("cs")
    assert store.user_from_token(token)["username"] == "cs"
    assert store.update_user("cs", active=False) is None
    assert store.user_from_token(token) is None
    assert store.authenticate("cs", "demo-pass-1")[0] is None


def test_session_token_roundtrip_expiry_and_logout(db):
    token = store.new_session("noc")
    assert store.user_from_token(token)["role"] == "network_ops"
    assert store.user_from_token("not-a-token") is None and store.user_from_token(None) is None
    store.end_session(token)
    assert store.user_from_token(token) is None
    t2 = store.new_session("noc")
    with store.connect() as c:
        c.execute("update sessions set expires=?", (time.time() - 1,))
    assert store.user_from_token(t2) is None


def test_tokens_are_stored_hashed(db):
    token = store.new_session("coo")
    with store.connect() as c:
        stored = [r[0] for r in c.execute("select token_hash from sessions")]
    assert token not in stored and len(stored[0]) == 64


def test_cannot_remove_the_last_administrator(db):
    assert "at least one" in store.update_user("admin", role="coo")
    assert "at least one" in store.update_user("admin", active=False)
    assert store.create_user("boss2", "Second admin", "admin", "long-enough-1") is None
    assert store.update_user("admin", role="coo") is None


def test_create_user_validation(db):
    assert store.create_user("new_user", "New", "crew", "short") == "Use at least 8 characters."
    assert store.create_user("bad name!", "X", "crew", "long-enough-1")
    assert store.create_user("new_user", "New", "wizard", "long-enough-1") == "Unknown role."
    assert store.create_user("new_user", "New", "crew", "long-enough-1") is None
    assert "already exists" in store.create_user("new_user", "Again", "crew", "long-enough-1")


def test_demo_quick_login_never_admin_and_can_be_switched_off(db, monkeypatch):
    assert store.login_as_demo("coo")["role"] == "coo"
    assert store.login_as_demo("admin") is None
    monkeypatch.setenv("STORMDESK_DEMO_LOGIN", "off")
    assert store.login_as_demo("coo") is None


# ------------------------------------------------------------------------------------------- permission table
def test_every_role_has_valid_pages_and_a_landing_page():
    for key, r in access.ROLES.items():
        assert set(r.pages) <= set(access.PAGES), key
        assert access.landing(key) in r.pages
        assert "guide" in r.pages                                       # everyone can reopen the onboarding
        assert r.mission and r.blurb


def test_only_admin_sees_users_audit_and_run():
    for key in access.ROLES:
        for page in ("users", "audit", "run"):
            assert access.can_view(key, page) == (key == "admin"), (key, page)


def test_only_coo_and_admin_see_the_decision_room():
    assert {k for k in access.ROLES if access.can_view(k, "decision")} == {"coo"} | {"admin"}


def test_money_only_for_finance_coo_admin_observer():
    assert {k for k, r in access.ROLES.items() if r.money} == {"admin", "observer", "coo", "finance_legal"}


def test_observer_cannot_approve_and_roles_own_only_their_approvals():
    assert access.owns_approval("observer", "coo")                      # may look
    assert access.ROLES["observer"].approvals == ()                     # but owns none
    assert access.owns_approval("crew", "crew_scheduler") and not access.owns_approval("crew", "coo")
    assert not access.owns_approval("maintenance", "comms_lead")


def test_approval_roles_exist_in_the_catalog():
    keys = {r.key for r in C.ROLES}
    for key, r in access.ROLES.items():
        assert set(r.approvals) <= keys, (key, set(r.approvals) - keys)


def test_scoped_roles_see_their_agents_but_not_others():
    assert access.sees_agent("crew", "crew_legality") and not access.sees_agent("crew", "finance")
    assert access.sees_agent("coo", "finance") and access.wide("coo") and not access.wide("crew")
    assert all(a in {x.key for x in C.AGENTS} for a in access.ROLES["crew"].agents)


def test_token_that_is_not_a_string_is_not_a_session(db):
    assert store.user_from_token(object()) is None
    assert store.user_from_token(b"bytes") is None
    assert store.user_from_token("") is None
