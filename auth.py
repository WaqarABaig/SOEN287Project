"""Passwords, sign-in sessions and the checks that protect pages.

OpenLab uses session-based authentication (Chapter 9.3): after signing in,
Flask's `session` remembers the user's id in a signed cookie. The user can
read that cookie but can't change it, because it's signed with SECRET_KEY,
which only the server knows. Only the id and role go in the session, never
a password.
"""
import bcrypt
from flask import g, session

import storage


"""Passwords (bcrypt, as in the slides)"""

def hash_password(plaintext):
    """bcrypt is slow on purpose (2^12 rounds) and adds a random salt, so
    two people with the same password get different hashes."""
    salt = bcrypt.gensalt(rounds=12)
    return bcrypt.hashpw(plaintext.encode(), salt).decode("utf-8")


def check_password(plaintext, hashed):
    return bcrypt.checkpw(plaintext.encode(), hashed.encode("utf-8"))


"""Signing in and out"""

def log_in(user):
    """Starts a fresh session for this user.

    session.clear() first, so nothing from before signing in carries over
    (someone else's half-finished session on a shared computer, for example).
    """
    session.clear()
    session["user_id"] = user["id"]
    session["role"] = user["role"]
    """Survives closing the browser (7 days, set in app.py)."""
    session.permanent = True


def load_current_user():
    """Runs before every request (see app.py) and puts the signed-in user in
    g.user, or None. `g` holds values for the current request only."""
    user_id = session.get("user_id")
    g.user = storage.find_user_by_id(user_id) if user_id is not None else None
    """The account was deleted, or the data was reset: forget the session"""
    if user_id is not None and g.user is None:
        session.clear()


"""Where to go after signing in"""

def is_safe_next(target):
    """Only follow ?next= addresses on this site (prevents an open redirect).

    "/dashboard" is fine. "https://evil.com", "//evil.com" (a browser reads
    that as another site) and "javascript:..." are not.
    """
    return (
        bool(target)
        and target.startswith("/")
        and not target.startswith("//")
        and "\\" not in target
    )
