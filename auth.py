"""Passwords, sign-in sessions and the checks that protect pages.

OpenLab uses session-based authentication (Chapter 9.3): after signing in,
Flask's `session` remembers the user's id in a signed cookie. The user can
read that cookie but can't change it, because it's signed with SECRET_KEY,
which only the server knows. Only the id and role go in the session, never
a password.
"""
import secrets
from functools import wraps

import bcrypt
from flask import abort, flash, g, redirect, request, session, url_for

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


def log_out():
    session.clear()


def load_current_user():
    """Runs before every request (see app.py) and puts the signed-in user in
    g.user, or None. `g` holds values for the current request only."""
    user_id = session.get("user_id")
    g.user = storage.find_user_by_id(user_id) if user_id is not None else None
    """The account was deleted, or the data was reset: forget the session"""
    if user_id is not None and g.user is None:
        session.clear()


"""Protecting pages"""

def login_required(role):
    """A decorator for pages only one kind of account can see.

        @app.route("/dashboard")
        @login_required("customer")
        def dashboard(): ...

    Like @token_required in the slides, it's a closure: `decorated` remembers
    the page function `view` and runs the check before calling it.
    """
    def decorator(view):
        """@wraps keeps the function's name, which Flask uses for url_for."""
        @wraps(view)
        def decorated(*args, **kwargs):
            if g.user is None:
                flash("Please sign in to continue.")
                """Send them back here after signing in (?next=/the/page)"""
                login_page = "lab_login" if role == "lab" else "login"
                return redirect(url_for(login_page, next=request.full_path.rstrip("?")))
            if g.user["role"] != role:
                """Signed in, but as the wrong kind of account"""
                abort(403)
            return view(*args, **kwargs)
        return decorated
    return decorator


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


"""CSRF protection
The session cookie is sent automatically with every request to this site,
even one started by another site's hidden form ("cross-site request
forgery"). SameSite=Lax (set in app.py) already blocks most of that. As a
second layer, every form includes a random token that's also stored in the
session. Another site can't read the token, so it can't make a valid form.
"""

def csrf_token():
    """The current session's token, made the first time it's needed.
    Templates call this as {{ csrf_token() }} inside every POST form."""
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_hex(32)
    return session["csrf_token"]


def check_csrf():
    """Runs before every POST request (see app.py)."""
    sent = request.form.get("csrf_token", "")
    expected = session.get("csrf_token", "")
    """compare_digest takes the same time whether the first or last character
    differs, so an attacker can't guess the token one character at a time
    """
    if not expected or not secrets.compare_digest(sent, expected):
        abort(400, description="This form expired. Go back, reload the page and try again.")
