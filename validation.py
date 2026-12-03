"""Server-side checks for every form.

The browser's checks (and any JavaScript) only help the user: anyone can send
a POST request without using the form at all. So every value is checked here
again before it's used or saved.

Each function takes the submitted form and returns two things:
    values  the cleaned-up values, to save or to put back in the form
    errors  a dict of field name -> message; empty means everything is valid
"""
import re

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[a-z]{2,}$", re.IGNORECASE)


def text(form, name):
    """A text field, with spaces trimmed. .get() with a default never fails,
    even if the field is missing from the request."""
    return form.get(name, "").strip()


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
