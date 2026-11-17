"""User accounts and sessions in a small SQLite file (data/users.db, git-ignored).

- Passwords: scrypt with a random salt per user (hashlib), compared in constant time. No plain text anywhere.
- Lockout: five wrong passwords lock the account for five minutes.
- Sessions: a random token in a browser cookie (so a page reload keeps you signed in); only its SHA-256 is stored.
- Demo accounts: one per role, created on first run. Their password comes from STORMDESK_DEMO_PASSWORD (default
  "stormdesk-demo"). The admin gets its own random password, written once to data/admin_password.txt (git-ignored)
  unless STORMDESK_ADMIN_PASSWORD is set. Change both from the Users page.
"""

from __future__ import annotations

import hashlib
import hmac
import os
import secrets
import sqlite3
import time
from contextlib import contextmanager

from stormdesk import config
from stormdesk.auth import access
from stormdesk.llm.provider import load_env

DB = config.REPO_ROOT / "data" / "users.db"
ADMIN_FILE = config.REPO_ROOT / "data" / "admin_password.txt"
MAX_FAILS, LOCK_S, SESSION_S = 5, 300, 12 * 3600
COOKIE = "stormdesk_session"

DEMO = {   # username -> (display name, role)
    "admin": ("Administrator", "admin"), "observer": ("Instructor (observer)", "observer"),
    "coo": ("Chief Operating Officer", "coo"), "noc": ("Network operations", "network_ops"),
    "crew": ("Crew scheduling", "crew"), "maint": ("Maintenance control", "maintenance"),
    "cs": ("Customer service", "customer_service"), "comms": ("Communications", "communications"),
    "station": ("Station and ramp", "station"), "finance": ("Finance and legal", "finance_legal"),
}

SCHEMA = """
create table if not exists users (username text primary key, display_name text not null, role text not null,
    pw_hash text not null, active integer not null default 1, failed integer not null default 0,
    locked_until real not null default 0, onboarded integer not null default 0, created real not null, last_login real);
create table if not exists sessions (token_hash text primary key, username text not null, created real not null, expires real not null);
create table if not exists login_events (t real not null, username text, ok integer not null, note text);
"""


def path() -> str:
    return os.environ.get("STORMDESK_USERS_DB", str(DB))


@contextmanager
def connect():
    c = sqlite3.connect(path(), timeout=30)
    c.row_factory = sqlite3.Row
    c.executescript(SCHEMA)
    try:
        yield c
        c.commit()
    finally:
        c.close()


def hash_password(pw: str, salt: bytes | None = None) -> str:
    salt = salt or secrets.token_bytes(16)
    dk = hashlib.scrypt(pw.encode("utf-8"), salt=salt, n=2 ** 14, r=8, p=1, dklen=32)
    return f"scrypt$16384$8$1${salt.hex()}${dk.hex()}"


def verify_password(pw: str, stored: str) -> bool:
    try:
        _, n, r, p, salt, dk = stored.split("$")
        got = hashlib.scrypt(pw.encode("utf-8"), salt=bytes.fromhex(salt), n=int(n), r=int(r), p=int(p), dklen=32)
        return hmac.compare_digest(got.hex(), dk)
    except Exception:
        return False


def seed_demo() -> None:
    """Create the demo accounts once. Never overwrites an existing user."""
    load_env()
    with connect() as c:
        have = {r["username"] for r in c.execute("select username from users")}
        missing = [u for u in DEMO if u not in have]
        if not missing:
            return
        demo_pw = os.environ.get("STORMDESK_DEMO_PASSWORD", "stormdesk-demo")
        for u in missing:
            name, role = DEMO[u]
            if u == "admin":
                pw = os.environ.get("STORMDESK_ADMIN_PASSWORD") or secrets.token_urlsafe(12)
                if not os.environ.get("STORMDESK_ADMIN_PASSWORD"):
                    ADMIN_FILE.write_text(f"username: admin\npassword: {pw}\n(Created on first run; change it on the Users page.)\n",
                                          encoding="utf-8")
            else:
                pw = demo_pw
            c.execute("insert into users (username, display_name, role, pw_hash, created) values (?,?,?,?,?)",
                      (u, name, role, hash_password(pw), time.time()))


def _log(c, username: str | None, ok: bool, note: str = "") -> None:
    c.execute("insert into login_events (t, username, ok, note) values (?,?,?,?)", (time.time(), username, int(ok), note))


def authenticate(username: str, password: str) -> tuple[dict | None, str]:
    """(user, '') on success, (None, reason) on failure. The reason never says whether the username exists."""
    username = (username or "").strip().lower()
    with connect() as c:
        r = c.execute("select * from users where username=?", (username,)).fetchone()
        if r is None:
            _log(c, username, False, "unknown user")
            verify_password(password or "", hash_password("x"))          # same work as a real check
            return None, "Wrong username or password."
        if not r["active"]:
            _log(c, username, False, "disabled")
            return None, "This account is disabled. Ask an administrator."
        if r["locked_until"] > time.time():
            _log(c, username, False, "locked")
            return None, f"Too many attempts. Try again in {int(r['locked_until'] - time.time()) // 60 + 1} min."
        if not verify_password(password or "", r["pw_hash"]):
            fails = r["failed"] + 1
            lock = time.time() + LOCK_S if fails >= MAX_FAILS else 0
            c.execute("update users set failed=?, locked_until=? where username=?", (0 if lock else fails, lock, username))
            _log(c, username, False, "bad password")
            return None, "Wrong username or password."
        c.execute("update users set failed=0, locked_until=0, last_login=? where username=?", (time.time(), username))
        _log(c, username, True)
        return public(r), ""


def public(r) -> dict:
    return {"username": r["username"], "name": r["display_name"], "role": r["role"], "onboarded": bool(r["onboarded"])}


def get_public(username: str) -> dict | None:
    """Fresh copy of an active user (so a role change or a disabled account takes effect on the next click)."""
    with connect() as c:
        r = c.execute("select * from users where username=? and active=1", (username,)).fetchone()
        return public(r) if r else None


def login_as_demo(username: str) -> dict | None:
    """One-click sign in for demo accounts other than admin (STORMDESK_DEMO_LOGIN=off disables it)."""
    load_env()
    if os.environ.get("STORMDESK_DEMO_LOGIN", "on") == "off" or username == "admin":
        return None
    with connect() as c:
        r = c.execute("select * from users where username=? and active=1", (username,)).fetchone()
        if r is None or username not in DEMO:
            return None
        c.execute("update users set last_login=? where username=?", (time.time(), username))
        _log(c, username, True, "demo quick sign-in")
        return public(r)


# ---------------------------------------------------------------------------------------------- sessions
def new_session(username: str) -> str:
    token = secrets.token_urlsafe(32)
    with connect() as c:
        c.execute("delete from sessions where expires<?", (time.time(),))
        c.execute("insert into sessions values (?,?,?,?)", (hashlib.sha256(token.encode()).hexdigest(), username, time.time(),
                                                            time.time() + SESSION_S))
    return token


def user_from_token(token: str | None) -> dict | None:
    if not token or not isinstance(token, str):          # no cookie, or a test harness that returns something else
        return None
    with connect() as c:
        r = c.execute("select u.* from sessions s join users u on u.username=s.username where s.token_hash=? and s.expires>? and u.active=1",
                      (hashlib.sha256(token.encode()).hexdigest(), time.time())).fetchone()
        return public(r) if r else None


def end_session(token: str | None) -> None:
    if token:
        with connect() as c:
            c.execute("delete from sessions where token_hash=?", (hashlib.sha256(token.encode()).hexdigest(),))


# ---------------------------------------------------------------------------------------------- administration
def list_users() -> list[dict]:
    with connect() as c:
        return [dict(r) for r in c.execute("select username, display_name, role, active, onboarded, last_login, locked_until "
                                           "from users order by role, username")]


def valid_password(pw: str) -> str | None:
    if len(pw or "") < 8:
        return "Use at least 8 characters."
    return None


def create_user(username: str, name: str, role: str, password: str) -> str | None:
    username = (username or "").strip().lower()
    if not username.isidentifier() or len(username) > 30:
        return "Username: letters, digits and underscore only (max 30)."
    if role not in access.ROLES:
        return "Unknown role."
    if (bad := valid_password(password)):
        return bad
    with connect() as c:
        if c.execute("select 1 from users where username=?", (username,)).fetchone():
            return "That username already exists."
        c.execute("insert into users (username, display_name, role, pw_hash, created) values (?,?,?,?,?)",
                  (username, name.strip() or username, role, hash_password(password), time.time()))
    return None


def update_user(username: str, *, role: str | None = None, active: bool | None = None, password: str | None = None,
                name: str | None = None) -> str | None:
    with connect() as c:
        r = c.execute("select * from users where username=?", (username,)).fetchone()
        if r is None:
            return "No such user."
        if role is not None:
            if role not in access.ROLES:
                return "Unknown role."
            admins = c.execute("select count(*) from users where role='admin' and active=1").fetchone()[0]
            if r["role"] == "admin" and role != "admin" and admins <= 1:
                return "There must be at least one active administrator."
            c.execute("update users set role=? where username=?", (role, username))
        if active is not None:
            admins = c.execute("select count(*) from users where role='admin' and active=1").fetchone()[0]
            if r["role"] == "admin" and not active and admins <= 1:
                return "There must be at least one active administrator."
            c.execute("update users set active=? where username=?", (int(active), username))
            if not active:
                c.execute("delete from sessions where username=?", (username,))
        if password is not None:
            if (bad := valid_password(password)):
                return bad
            c.execute("update users set pw_hash=?, failed=0, locked_until=0 where username=?", (hash_password(password), username))
            c.execute("delete from sessions where username=?", (username,))
        if name is not None:
            c.execute("update users set display_name=? where username=?", (name.strip() or username, username))
    return None


def mark_onboarded(username: str, done: bool = True) -> None:
    with connect() as c:
        c.execute("update users set onboarded=? where username=?", (int(done), username))


def recent_logins(limit: int = 15) -> list[dict]:
    with connect() as c:
        return [dict(r) for r in c.execute("select t, username, ok, note from login_events order by t desc limit ?", (limit,))]
