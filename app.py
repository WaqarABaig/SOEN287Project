"""OpenLab: a marketplace where people pay labs to run one-off tests.

Run it with:  python app.py   (then open http://127.0.0.1:5000)

The file is organised in sections:
    1. Setup and settings
    2. Things every page and template can use
    3. Public pages (no sign-in needed)
    4. Accounts: register, sign in, sign out
    5. Customer pages: request a test, My requests
    6. Lab portal
    7. Error pages
"""
import os
import secrets
from datetime import date, timedelta

from flask import Flask, abort, flash, g, redirect, render_template, request, url_for

import auth
import storage
import validation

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

"""OpenLab keeps 12% of each quote; the lab receives the rest."""
FEE_PERCENT = 12

STATUS_LABELS = {
    "requested": "Waiting for quote",
    "quoted": "Quoted",
    "accepted": "Accepted",
    "in_progress": "In progress",
    "delivered": "Results delivered",
    "declined": "Declined",
}

"""Tabs on My requests and the lab portal: each tab shows some statuses"""
CUSTOMER_TABS = [
    ("waiting", "WAITING", ["requested"]),
    ("quotes", "QUOTES", ["quoted"]),
    ("active", "IN PROGRESS", ["accepted", "in_progress"]),
    ("closed", "CLOSED", ["delivered", "declined"]),
]
LAB_TABS = [
    ("new", "TO QUOTE", ["requested"]),
    ("waiting", "WAITING", ["quoted"]),
    ("active", "TO RUN", ["accepted", "in_progress"]),
    ("closed", "CLOSED", ["delivered", "declined"]),
]

CATEGORY_IMAGES = {
    "mechanical": "mechanical.png",
    "materials": "material.png",
    "microscopy": "microscope.png",
    "thermal": "temperature.png",
    "electrical": "electrical.png",
    "surface": "surface.png",
}


"""2. Things every page and template can use"""

CATEGORIES = {
    "mechanical": "Mechanical testing",
    "materials": "Materials analysis",
    "microscopy": "Microscopy & imaging",
    "thermal": "Thermal analysis",
    "electrical": "Electrical testing",
    "surface": "Surface & coatings",
}


@app.before_request
def before_every_request():
    """Runs before every route: loads the signed-in user into g.user, and
    checks the CSRF token on every form that changes something (POST)."""
    auth.load_current_user()
    if request.method == "POST":
        auth.check_csrf()


"""csrf_token() is a global so the macros in macros.html can use it too"""
app.jinja_env.globals["csrf_token"] = auth.csrf_token


@app.context_processor
def template_helpers():
    """Everything returned here can be used in every template."""
    return {
        "CATEGORIES": CATEGORIES,
        "STATUS_LABELS": STATUS_LABELS,
        "FEE_PERCENT": FEE_PERCENT,
    }


@app.template_filter("money")
def money(cents):
    """{{ 123456 | money }} shows $1,234.56. Money is stored in cents."""
    if cents is None:
        return "—"
    return f"${cents // 100:,}.{cents % 100:02d}"


@app.template_filter("money_short")
def money_short(cents):
    """{{ 9000 | money_short }} shows $90 (no cents when there are none)."""
    return f"${cents // 100:,}" if cents % 100 == 0 else money(cents)


@app.template_filter("nice_date")
def nice_date(iso_text):
    """{{ "2026-12-14" | nice_date }} shows Dec 14, 2026."""
    try:
        d = date.fromisoformat(iso_text)
    except (TypeError, ValueError):
        return iso_text or "—"
    return f"{d.strftime('%b')} {d.day}, {d.year}"


def fee_for(cents):
    return round(cents * FEE_PERCENT / 100)


@app.template_filter("lab_share")
def lab_share(cents):
    """What the lab receives from a quote: the price minus OpenLab's fee."""
    return cents - fee_for(cents)


def starting_price(lab):
    return min(test["from_cents"] for test in lab["tests"])


def fastest_days(lab):
    return min(test["days"] for test in lab["tests"])


def lab_card(lab):
    """The values a lab card shows, used by the home page and the catalogue."""
    return {**lab, "from_cents": starting_price(lab), "fastest_days": fastest_days(lab)}


def tabs_with_counts(tabs, requests):
    return [
        {"key": key, "label": label, "statuses": statuses,
         "count": sum(1 for r in requests if r["status"] in statuses)}
        for key, label, statuses in tabs
    ]


def pick_tab_and_request(tabs, requests, selected_id=None):
    """Which tab and which request a list page shows, from ?tab= and ?id=.

    ?id= only ever matches a request from `requests`, which is already
    limited to this user's own. Typing someone else's id shows nothing.
    """
    if selected_id is None:
        """type=int: "abc" becomes None instead of crashing."""
        selected_id = request.args.get("id", type=int)
    selected = next((r for r in requests if r["id"] == selected_id), None)
    tab_keys = [t["key"] for t in tabs]
    if selected:
        tab = next(t for t in tabs if selected["status"] in t["statuses"])
    elif request.args.get("tab") in tab_keys:
        tab = next(t for t in tabs if t["key"] == request.args["tab"])
    else:
        """The first tab with something in it"""
        tab = next((t for t in tabs if t["count"]), tabs[0])
    shown = sorted((r for r in requests if r["status"] in tab["statuses"]),
                   key=lambda r: r["received"], reverse=True)
    return tab, shown, selected


"""3. Public pages"""

@app.route("/")
def home():
    labs = storage.load_labs()
    """For each test type: how many labs offer it, and the lowest price"""
    types = []
    for key, name in CATEGORIES.items():
        prices = [t["from_cents"] for lab in labs for t in lab["tests"] if t["category"] == key]
        lab_count = sum(1 for lab in labs if key in lab["categories"])
        types.append({"key": key, "name": name, "image": CATEGORY_IMAGES[key],
                      "lab_count": lab_count, "from_cents": min(prices) if prices else None})
    featured = [lab_card(lab) for lab in labs if lab["id"] in ("northshore", "atwater", "rivesud")]
    return render_template("home.html", types=types, featured=featured, lab_count=len(labs))


@app.route("/labs")
def labs():
    cards = [lab_card(lab) for lab in storage.load_labs()]
    """?category=thermal (from the home page) ticks that box when the page loads"""
    chosen = request.args.getlist("category")
    return render_template("labs.html", labs=cards, chosen=chosen, query=request.args.get("q", ""))


@app.route("/labs/<lab_id>")
def lab_page(lab_id):
    lab = storage.find_lab(lab_id)
    if lab is None:
        abort(404)
    return render_template("lab.html", lab=lab_card(lab))


"""4. Accounts"""

@app.route("/register", methods=["GET", "POST"])
def register():
    if g.user:
        return redirect(url_for("home"))
    next_page = request.args.get("next", "")
    values, errors = {}, {}

    if request.method == "POST":
        values, password, errors = validation.validate_registration(
            request.form, lambda email: storage.find_user_by_email(email) is not None)
        if not errors:
            """The password is hashed: only the hash is ever saved."""
            user = storage.add_user({
                "role": "customer",
                "name": values["name"],
                "email": values["email"],
                "organization": values["organization"],
                "lab_id": None,
                "password_hash": auth.hash_password(password),
            })
            auth.log_in(user)
            flash(f"Welcome to OpenLab, {user['name']}.")
            """Post/Redirect/Get: refreshing the next page won't resubmit the form"""
            return redirect(next_page if auth.is_safe_next(next_page) else url_for("dashboard"))

    return render_template("register.html", values=values, errors=errors, next_page=next_page)


def sign_in_page(role):
    """Customer sign-in (/login) and lab sign-in (/lab/login) work the same
    way, so both routes use this function."""
    if g.user:
        return redirect(url_for("portal" if g.user["role"] == "lab" else "dashboard"))
    next_page = request.args.get("next", "")
    values, errors, form_error = {}, {}, None

    if request.method == "POST":
        values, password, errors = validation.validate_login(request.form)
        if not errors:
            user = storage.find_user_by_email(values["email"])
            """The same message for a wrong email and a wrong password, so the
            page doesn't reveal which emails have accounts
            """
            if user is None or not auth.check_password(password, user["password_hash"]):
                form_error = "Email or password is incorrect."
            elif user["role"] != role:
                form_error = ("This is a customer account. Sign in on the customer page."
                              if role == "lab" else
                              "This is a lab account. Sign in through the lab portal.")
            else:
                auth.log_in(user)
                fallback = url_for("portal" if role == "lab" else "dashboard")
                return redirect(next_page if auth.is_safe_next(next_page) else fallback)

    template = "lab_login.html" if role == "lab" else "login.html"
    return render_template(template, values=values, errors=errors, form_error=form_error,
                           next_page=next_page, lab_edition=(role == "lab"))


@app.route("/login", methods=["GET", "POST"])
def login():
    return sign_in_page("customer")


@app.route("/lab/login", methods=["GET", "POST"])
def lab_login():
    return sign_in_page("lab")


@app.route("/logout", methods=["POST"])
def logout():
    """POST only (with the CSRF token), so another site can't sign you out
    with a link or an <img> tag
    """
    was_lab = g.user is not None and g.user["role"] == "lab"
    auth.log_out()
    flash("You're signed out.")
    return redirect(url_for("lab_login" if was_lab else "home"))


"""5. Customer pages"""

def own_request_or_404(request_id):
    """The signed-in customer's request with this id.

    If the request belongs to someone else, the answer is 404, exactly as
    if it didn't exist, so ids can't be probed.
    """
    req = storage.find_request(request_id)
    if req is None or req["customer_id"] != g.user["id"]:
        abort(404)
    return req


@app.route("/labs/<lab_id>/request", methods=["GET", "POST"])
@auth.login_required("customer")
def new_request(lab_id):
    lab = storage.find_lab(lab_id)
    if lab is None:
        abort(404)
    values = {"quantity": "1", "organization": g.user.get("organization", "")}
    errors = {}

    if request.method == "POST":
        values, clean, errors = validation.validate_request(request.form, lab)
        if not errors:
            """customer_id always comes from the session, never from the form."""
            saved = storage.add_request({
                **clean,
                "lab_id": lab["id"],
                "customer_id": g.user["id"],
                "status": "requested",
                "received": date.today().isoformat(),
                "quote": None,
                "note": "",
                "results": "",
                "declined_by": None,
                "decline_reason": "",
            })
            flash(f"Request sent to {lab['name']}. You'll see the quote here once the lab replies.")
            return redirect(url_for("dashboard", id=saved["id"]))

    return render_template("request_form.html", lab=lab, values=values, errors=errors,
                           editing=None, earliest=(date.today() + timedelta(days=1)).isoformat())


@app.route("/requests/<int:request_id>/edit", methods=["GET", "POST"])
@auth.login_required("customer")
def edit_request(request_id):
    req = own_request_or_404(request_id)
    lab = storage.find_lab(req["lab_id"])
    if req["status"] != "requested" or lab is None:
        flash("This request can no longer be changed: the lab has already replied.")
        return redirect(url_for("dashboard", id=request_id))

    test_index = next((i for i, t in enumerate(lab["tests"]) if t["name"] == req["method"]), 0)
    values = {
        "test": str(test_index),
        "material": req["material"],
        "quantity": str(req["quantity"]),
        "deadline": req["deadline"],
        "budget": f"{req['budget_cents'] / 100:.2f}" if req["budget_cents"] else "",
        "organization": req["organization"],
        "details": req["details"],
    }
    errors = {}

    if request.method == "POST":
        values, clean, errors = validation.validate_request(request.form, lab)
        if not errors:
            storage.update_request(request_id, clean)
            flash("Your changes were saved.")
            return redirect(url_for("dashboard", id=request_id))

    return render_template("request_form.html", lab=lab, values=values, errors=errors,
                           editing=req, earliest=(date.today() + timedelta(days=1)).isoformat())


@app.route("/requests/<int:request_id>/withdraw", methods=["POST"])
@auth.login_required("customer")
def withdraw_request(request_id):
    req = own_request_or_404(request_id)
    if req["status"] != "requested":
        flash("This request can no longer be withdrawn: the lab has already replied.")
        return redirect(url_for("dashboard", id=request_id))
    storage.delete_request(request_id)
    flash(f'Your request for "{req["method"]}" was withdrawn.')
    return redirect(url_for("dashboard", tab="waiting"))


@app.route("/requests/<int:request_id>/accept", methods=["POST"])
@auth.login_required("customer")
def accept_quote(request_id):
    req = own_request_or_404(request_id)
    if req["status"] != "quoted":
        flash("There's no quote to accept on this request.")
        return redirect(url_for("dashboard", id=request_id))
    storage.update_request(request_id, {"status": "accepted", "accepted_on": date.today().isoformat()})
    flash("Quote accepted. Send your sample using the instructions below.")
    return redirect(url_for("dashboard", id=request_id))


@app.route("/requests/<int:request_id>/decline", methods=["POST"])
@auth.login_required("customer")
def decline_quote(request_id):
    req = own_request_or_404(request_id)
    if req["status"] != "quoted":
        flash("There's no quote to decline on this request.")
        return redirect(url_for("dashboard", id=request_id))
    storage.update_request(request_id, {"status": "declined", "declined_by": "customer",
                                        "decline_reason": "The customer declined the quote."})
    flash("You declined the quote. The lab has been told.")
    return redirect(url_for("dashboard", id=request_id))


@app.route("/dashboard")
@auth.login_required("customer")
def dashboard():
    """Only this customer's requests, never anyone else's"""
    mine = [r for r in storage.load_requests() if r["customer_id"] == g.user["id"]]
    tabs = tabs_with_counts(CUSTOMER_TABS, mine)
    tab, shown, selected = pick_tab_and_request(tabs, mine)
    labs = {lab["id"]: lab for lab in storage.load_labs()}
    return render_template("dashboard.html", tabs=tabs, tab=tab, shown=shown,
                           selected=selected, labs=labs, has_any=bool(mine))


"""6. Lab portal"""

def lab_request_or_404(request_id):
    """A request sent to the signed-in lab, or 404 for any other lab's."""
    req = storage.find_request(request_id)
    if req is None or req["lab_id"] != g.user["lab_id"]:
        abort(404)
    return req


def render_portal(selected_id=None, form_values=None, form_errors=None, status=200):
    """Only requests sent to this lab"""
    inbox = [r for r in storage.load_requests() if r["lab_id"] == g.user["lab_id"]]
    tabs = tabs_with_counts(LAB_TABS, inbox)
    tab, shown, selected = pick_tab_and_request(tabs, inbox, selected_id)
    customers = {u["id"]: u for u in storage.load_users()}
    return render_template("portal.html", lab=storage.find_lab(g.user["lab_id"]), tabs=tabs, tab=tab,
                           shown=shown, selected=selected, customers=customers,
                           values=form_values or {}, errors=form_errors or {}, lab_edition=True), status


@app.route("/portal")
@auth.login_required("lab")
def portal():
    return render_portal()


@app.route("/portal/requests/<int:request_id>/quote", methods=["POST"])
@auth.login_required("lab")
def send_quote(request_id):
    req = lab_request_or_404(request_id)
    if req["status"] != "requested":
        flash("This request has already been answered.")
        return redirect(url_for("portal", id=request_id))
    values, clean, errors = validation.validate_quote(request.form)
    if errors:
        return portal_with_errors(request_id, values, errors)
    storage.update_request(request_id, {**clean, "status": "quoted"})
    flash(f"Quote of {money(clean['quote']['total_cents'])} sent.")
    return redirect(url_for("portal", id=request_id))


@app.route("/portal/requests/<int:request_id>/decline", methods=["POST"])
@auth.login_required("lab")
def decline_request(request_id):
    req = lab_request_or_404(request_id)
    if req["status"] != "requested":
        flash("This request has already been answered.")
        return redirect(url_for("portal", id=request_id))
    values, errors = validation.validate_decline(request.form)
    if errors:
        return portal_with_errors(request_id, values, errors)
    storage.update_request(request_id, {"status": "declined", "declined_by": "lab",
                                        "decline_reason": values["reason"]})
    flash("Request declined. The customer has been told.")
    return redirect(url_for("portal", id=request_id))


@app.route("/portal/requests/<int:request_id>/start", methods=["POST"])
@auth.login_required("lab")
def start_request(request_id):
    req = lab_request_or_404(request_id)
    if req["status"] != "accepted":
        flash("Only accepted requests can be started.")
        return redirect(url_for("portal", id=request_id))
    storage.update_request(request_id, {"status": "in_progress"})
    flash("Marked as in progress.")
    return redirect(url_for("portal", id=request_id))


@app.route("/portal/requests/<int:request_id>/deliver", methods=["POST"])
@auth.login_required("lab")
def deliver_results(request_id):
    req = lab_request_or_404(request_id)
    if req["status"] != "in_progress":
        flash("Results can only be delivered for a test in progress.")
        return redirect(url_for("portal", id=request_id))
    values, errors = validation.validate_results(request.form)
    if errors:
        return portal_with_errors(request_id, values, errors)
    storage.update_request(request_id, {"status": "delivered", "results": values["results"]})
    flash("Results delivered. The customer can see them now.")
    return redirect(url_for("portal", id=request_id))


def portal_with_errors(request_id, values, errors):
    """Shows the portal again on this request, with the form's messages.

    Invalid input re-renders the page (no redirect), so the typed values
    and messages are still there.
    Status 400 tells the browser the form had a problem.
    """
    return render_portal(request_id, values, errors, status=400)


@app.route("/portal/reset", methods=["POST"])
@auth.login_required("lab")
def reset_demo_data():
    storage.reset_data()
    auth.log_out()
    flash("Demo data reset. Sign in again.")
    return redirect(url_for("lab_login"))


"""7. Error pages"""

"""The app never shows Python's error page to visitors: every error becomes
a normal page with the site's header and a way back.
"""

ERRORS = {
    400: ("Something was wrong with that request", "Go back, reload the page and try again."),
    403: ("Not available to this account", "This page is for a different kind of account."),
    404: ("Page not found", "This page doesn't exist, or you don't have access to it."),
    405: ("That didn't work", "This address can't be used that way."),
    413: ("Too large", "What you sent is too big. Try something smaller."),
    500: ("Something went wrong on our side", "Try again in a moment."),
}


@app.errorhandler(400)
@app.errorhandler(403)
@app.errorhandler(404)
@app.errorhandler(405)
@app.errorhandler(413)
@app.errorhandler(500)
def error_page(error):
    code = getattr(error, "code", 500)
    title, message = ERRORS.get(code, ERRORS[500])
    """A specific message given with abort(400, description=...) wins"""
    description = getattr(error, "description", "")
    if code == 400 and description and "browser (or proxy)" not in description:
        message = description
    return render_template("error.html", code=code, title=title, message=message), code


if __name__ == "__main__":
    """Debug mode only when asked for (FLASK_DEBUG=1): it shows code to
    anyone who triggers an error, so it must never be on in production.
    """
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1")
