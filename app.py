"""OpenLab: a marketplace where people pay labs to run one-off tests.

Run it with:  python app.py   (then open http://127.0.0.1:5000)

The file is organised in sections:
    1. Setup and settings
    2. Things every page and template can use
    3. Public pages (no sign-in needed)
"""
import os
import secrets
from datetime import timedelta

from flask import Flask, render_template

import storage

"""1. Setup and settings"""

app = Flask(__name__)

"""The secret key signs the session cookie. It's read from an environment
variable, never written in the code, so it never ends up on GitHub.
Without one, a random key is made for this run only: everyone is signed
out when the app restarts, but nothing breaks.
"""
secret = os.environ.get("SECRET_KEY")
if not secret:
    print(" * SECRET_KEY is not set: using a temporary key (sessions reset when the app restarts).")
    secret = secrets.token_hex(32)
app.secret_key = secret

"""Session cookie and request settings:
SESSION_COOKIE_HTTPONLY: JavaScript can't read the session cookie (limits XSS damage).
SESSION_COOKIE_SAMESITE: the cookie isn't sent with forms posted from other sites (CSRF).
SESSION_COOKIE_SECURE: only send the cookie over HTTPS. Set SESSION_COOKIE_SECURE=1
    when the site runs on HTTPS; locally it's plain http, so it stays off.
PERMANENT_SESSION_LIFETIME: how long someone stays signed in.
MAX_CONTENT_LENGTH: refuse request bodies over 1 MB (Flask answers 413).
"""
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.environ.get("SESSION_COOKIE_SECURE") == "1",
    PERMANENT_SESSION_LIFETIME=timedelta(days=7),
    MAX_CONTENT_LENGTH=1024 * 1024,
)

storage.ensure_data_files()


"""2. Things every page and template can use"""

CATEGORIES = {
    "mechanical": "Mechanical testing",
    "materials": "Materials analysis",
    "microscopy": "Microscopy & imaging",
    "thermal": "Thermal analysis",
    "electrical": "Electrical testing",
    "surface": "Surface & coatings",
}


@app.context_processor
def template_helpers():
    """Everything returned here can be used in every template."""
    return {
        "CATEGORIES": CATEGORIES,
    }


"""3. Public pages"""

@app.route("/")
def home():
    """For now the home page is just the shared frame from base.html:
    the header and the footer. The page's own content comes next.
    """
    return render_template("base.html")


if __name__ == "__main__":
    """Debug mode only when asked for (FLASK_DEBUG=1): it shows code to
    anyone who triggers an error, so it must never be on in production.
    """
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1")
