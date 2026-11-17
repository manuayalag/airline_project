"""Sign-in screen, session handling and the page guard for the Streamlit app.

The session lives in st.session_state and, so that a page reload keeps you signed in, in a random-token cookie (only the
token's hash is stored on the server). The cookie is written with a tiny script through st.html and read back with
st.context.cookies. Roles and permissions come from stormdesk.auth.access.
"""

from __future__ import annotations

from html import escape

import streamlit as st

from stormdesk.auth import access, store
from stormdesk.ui import theme
from stormdesk.ui.theme import bz, chip, html


def current_user() -> dict | None:
    """The signed-in user, re-read from the database every run (role changes and disabled accounts apply at once)."""
    u = st.session_state.get("user")
    if u is None:
        token = st.context.cookies.get(store.COOKIE)
        u = store.user_from_token(token)
        if u:
            st.session_state["user"], st.session_state["token"] = u, token
    if u is None:
        return None
    fresh = store.get_public(u["username"])
    if fresh is None:
        sign_out(rerun=False)
        return None
    st.session_state["user"] = fresh
    return fresh


def _cookie_script() -> None:
    """Apply a pending cookie change (set after sign-in, cleared after sign-out)."""
    token = st.session_state.pop("_set_cookie", None)
    if token:
        st.html(f"<script>document.cookie='{store.COOKIE}={token}; path=/; max-age={store.SESSION_S}; SameSite=Strict';</script>",
                unsafe_allow_javascript=True)
    elif st.session_state.pop("_clear_cookie", False):
        st.html(f"<script>document.cookie='{store.COOKIE}=; path=/; max-age=0; SameSite=Strict';</script>", unsafe_allow_javascript=True)


def sign_in(user: dict) -> None:
    token = store.new_session(user["username"])
    st.session_state.update({"user": user, "token": token, "_set_cookie": token, "_moment": 0, "_live_started": True,
                             "tour_step": 0, "tour_open": not user["onboarded"]})
    st.rerun()


def sign_out(rerun: bool = True) -> None:
    store.end_session(st.session_state.get("token"))
    for k in list(st.session_state.keys()):
        del st.session_state[k]
    st.session_state["_clear_cookie"] = True
    if rerun:
        st.rerun()


def pending_cookie() -> None:
    _cookie_script()


def login_page() -> None:
    theme.inject()
    html("<div style='height:6vh'></div>")
    left, mid, right = st.columns([1, 1.6, 1])
    with mid:
        html(bz("<div class='kicker'>STORMDESK</div><div class='big'>Sign in</div>"
                "<div class='lead'>Each person sees only what they need to act on. Pick your account.</div>", "rise"))
        with st.form("login", clear_on_submit=False):
            username = st.text_input("Username", autocomplete="username")
            password = st.text_input("Password", type="password", autocomplete="current-password")
            go = st.form_submit_button("Sign in", type="primary", width="stretch", icon=":material/login:")
        if go:
            user, why = store.authenticate(username, password)
            if user:
                sign_in(user)
            st.error(why, icon=":material/lock:")
        import os
        from stormdesk.llm.provider import load_env
        load_env()
        if os.environ.get("STORMDESK_DEMO_LOGIN", "on") != "off":
            html("<div class='sec' style='margin-top:18px'>Demo accounts, one click (class demo)</div>")
            cols = st.columns(2)
            demo_roles = [(u, r) for u, (_, r) in store.DEMO.items() if u != "admin"]
            for i, (u, r) in enumerate(demo_roles):
                ro = access.ROLES[r]
                with cols[i % 2]:
                    if st.button(ro.title, key=f"demo_{u}", width="stretch", help=ro.blurb):
                        user = store.login_as_demo(u)
                        if user:
                            sign_in(user)
            st.caption("The Administrator account needs its password (see data/admin_password.txt on first run).")


def user_box(user: dict) -> None:
    """Sidebar block: who is signed in, the role, tour and sign out."""
    r = access.ROLES[user["role"]]
    with st.sidebar:
        html(bz(f"<div class='card-n'>{escape(user['name'])}</div><div class='card-d'>{escape(r.title)}</div>"
                f"<div class='card-d' style='color:#A9B6C9'>{escape(r.blurb)}</div>", "", "margin:6px 0"))
        c1, c2 = st.columns(2)
        if c1.button("Tour", icon=":material/tour:", key="tour_btn", width="stretch", help="Replay the onboarding"):
            st.session_state.update({"tour_open": True, "tour_step": 0})
            st.rerun()
        if c2.button("Sign out", icon=":material/logout:", key="signout_btn", width="stretch"):
            sign_out()


def require(page: str) -> dict:
    """Page guard: stop the page if the signed-in role may not open it (the menu already hides it; this blocks URLs)."""
    u = current_user()
    if u is None or not access.can_view(u["role"], page):
        st.error("Your role does not include this page.", icon=":material/block:")
        st.stop()
    return u
