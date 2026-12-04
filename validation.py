"""Server-side checks for every form.

The browser's checks (and any JavaScript) only help the user: anyone can send
a POST request without using the form at all. So every value is checked here
again before it's used or saved.

Each function takes the submitted form and returns two things:
    values  the cleaned-up values, to save or to put back in the form
    errors  a dict of field name -> message; empty means everything is valid
"""
import re
from datetime import date, timedelta

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[a-z]{2,}$", re.IGNORECASE)
"""Digits, then optionally a dot and one or two more digits: 400, 400.5, 400.50"""
MONEY_PATTERN = re.compile(r"^\d+(\.\d{1,2})?$")
"""$100,000, in cents."""
MAX_PRICE_CENTS = 100_000 * 100


def text(form, name):
    """A text field, with spaces trimmed. .get() with a default never fails,
    even if the field is missing from the request."""
    return form.get(name, "").strip()


def whole_number(value):
    """The value as an int, or None. "2.5", "abc" and "" all give None."""
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def dollars_to_cents(value):
    """Reads an amount like "1,250" or "$450.50" and returns it in cents.

    Returns None if it isn't a valid amount. Money is kept as whole cents,
    never as a decimal, so the math is always exact.
    """
    cleaned = re.sub(r"[$,\s]", "", value)
    if not MONEY_PATTERN.match(cleaned):
        return None
    whole, _, fraction = cleaned.partition(".")
    cents = int(whole) * 100 + int(fraction.ljust(2, "0") or 0)
    if cents <= 0 or cents > MAX_PRICE_CENTS:
        return None
    return cents


def check_length(errors, field, value, low, high, label):
    if not value:
        errors[field] = f"Enter {label}."
    elif len(value) < low or len(value) > high:
        errors[field] = f"Use {low} to {high} characters."


"""Accounts"""

def validate_registration(form, email_taken):
    """email_taken: a function that says whether an email already has an account."""
    values = {
        "name": text(form, "name"),
        "organization": text(form, "organization"),
        "email": text(form, "email").lower(),
    }
    password = form.get("password", "")
    confirm = form.get("confirm", "")
    errors = {}

    check_length(errors, "name", values["name"], 2, 80, "your name")
    if len(values["organization"]) > 100:
        errors["organization"] = "Use 100 characters or fewer."
    if not values["email"]:
        errors["email"] = "Enter your email."
    elif len(values["email"]) > 120 or not EMAIL_PATTERN.match(values["email"]):
        errors["email"] = "Enter a valid email address."
    elif email_taken(values["email"]):
        errors["email"] = "An account with this email already exists. Sign in instead."
    if len(password) < 8:
        errors["password"] = "Use at least 8 characters."
    elif len(password) > 128:
        errors["password"] = "Use 128 characters or fewer."
    elif not re.search(r"[a-z]", password, re.IGNORECASE) or not re.search(r"\d", password):
        errors["password"] = "Use at least one letter and one number."
    if confirm != password:
        errors["confirm"] = "The passwords don't match."

    return values, password, errors


def validate_login(form):
    values = {"email": text(form, "email").lower()}
    password = form.get("password", "")
    errors = {}
    if not values["email"]:
        errors["email"] = "Enter your email."
    elif not EMAIL_PATTERN.match(values["email"]):
        errors["email"] = "Enter a valid email address."
    if not password:
        errors["password"] = "Enter your password."
    return values, password, errors


"""Requests (customers)"""

def validate_request(form, lab):
    """Checks a new or edited request for this lab.

    The test is sent as its position in the lab's list ("0", "1", ...). The
    server looks the test up itself, so a customer can't invent a test, or
    send a different price: prices always come from labs.json.
    """
    values = {
        "test": form.get("test", ""),
        "material": text(form, "material"),
        "quantity": text(form, "quantity"),
        "deadline": text(form, "deadline"),
        "budget": text(form, "budget"),
        "organization": text(form, "organization"),
        "details": text(form, "details"),
    }
    errors = {}

    index = whole_number(values["test"])
    if index is None or not 0 <= index < len(lab["tests"]):
        errors["test"] = "Choose a test."

    check_length(errors, "material", values["material"], 1, 120, 'the material, e.g. "PETG, 3D printed"')

    quantity = whole_number(values["quantity"])
    if quantity is None or not 1 <= quantity <= 100:
        errors["quantity"] = "Enter a whole number of samples from 1 to 100."

    earliest = date.today() + timedelta(days=1)
    try:
        deadline = date.fromisoformat(values["deadline"])
    except ValueError:
        deadline = None
    if deadline is None:
        errors["deadline"] = "Choose the date you need results by."
    elif deadline < earliest:
        errors["deadline"] = "Choose a date from tomorrow on."
    elif deadline > date.today() + timedelta(days=365 * 2):
        errors["deadline"] = "Choose a date within the next two years."

    budget_cents = None
    if values["budget"]:
        budget_cents = dollars_to_cents(values["budget"])
        if budget_cents is None:
            errors["budget"] = "Enter an amount like 400 or 400.00, or leave it empty."

    if len(values["organization"]) > 100:
        errors["organization"] = "Use 100 characters or fewer."

    if len(values["details"]) < 20:
        errors["details"] = "Write at least 20 characters so the lab knows what you need."
    elif len(values["details"]) > 2000:
        errors["details"] = "Use 2000 characters or fewer."

    if errors:
        return values, None, errors

    test = lab["tests"][index]
    clean = {
        "category": test["category"],
        "method": test["name"],
        "material": values["material"],
        "quantity": quantity,
        "deadline": deadline.isoformat(),
        "budget_cents": budget_cents,
        "organization": values["organization"],
        "details": values["details"],
    }
    return values, clean, errors


"""Lab portal"""

def validate_quote(form):
    values = {"price": text(form, "price"), "days": text(form, "days"), "note": text(form, "note")}
    errors = {}
    cents = dollars_to_cents(values["price"]) if values["price"] else None
    if cents is None:
        errors["price"] = "Enter a price like 450 or 1,250.00 (up to $100,000)."
    days = whole_number(values["days"])
    if days is None or not 1 <= days <= 120:
        errors["days"] = "Enter a whole number of days from 1 to 120."
    if len(values["note"]) > 1000:
        errors["note"] = "Use 1000 characters or fewer."
    clean = None if errors else {"quote": {"total_cents": cents, "days": days}, "note": values["note"]}
    return values, clean, errors


def validate_decline(form):
    values = {"reason": text(form, "reason")}
    errors = {}
    if len(values["reason"]) > 500:
        errors["reason"] = "Use 500 characters or fewer."
    return values, errors


def validate_results(form):
    values = {"results": text(form, "results")}
    errors = {}
    if len(values["results"]) < 20:
        errors["results"] = "Write at least 20 characters of results."
    elif len(values["results"]) > 5000:
        errors["results"] = "Use 5000 characters or fewer."
    return values, errors
