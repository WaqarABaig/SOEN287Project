"""Saving and loading OpenLab's data as JSON files.

The course doesn't use SQL databases, so the data lives in three files:

    data/labs.json      the labs, their tests and prices (read only)
    data/users.json     every account: customers and labs
    data/requests.json  every test request, from every customer

The first time the app runs, these are copied from data/seed/. Deleting
them (or running reset_data.py) puts the sample data back.
"""
import json
import os
import shutil
import threading

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
SEED_DIR = os.path.join(DATA_DIR, "seed")
FILES = ("labs", "users", "requests")

# Flask can answer two requests at the same time (one thread each). Without
# a lock, two requests could read the file, both add a request, and the
# second save would erase the first one. The lock makes one wait for the other.
_lock = threading.Lock()


def _path(name):
    return os.path.join(DATA_DIR, f"{name}.json")


def ensure_data_files():
    """Copies any missing data file from data/seed/. Called once at start-up."""
    for name in FILES:
        if not os.path.exists(_path(name)):
            shutil.copy(os.path.join(SEED_DIR, f"{name}.json"), _path(name))


def reset_data():
    """Puts every data file back to the sample data."""
    with _lock:
        for name in FILES:
            shutil.copy(os.path.join(SEED_DIR, f"{name}.json"), _path(name))


def _read(name):
    with open(_path(name), encoding="utf-8") as f:
        return json.load(f)


def _write(name, data):
    """Saves a list as JSON without ever leaving a half-written file.

    It writes to a temporary file first, then swaps it in with os.replace,
    which happens in one step. If the app crashed in the middle of writing,
    the old file would still be complete.
    """
    temp = _path(name) + ".tmp"
    with open(temp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    os.replace(temp, _path(name))


# ---------- Labs (read only) ----------

def load_labs():
    return _read("labs")


def find_lab(lab_id):
    """The lab with this id, or None. next(..., None) returns the first match."""
    return next((lab for lab in load_labs() if lab["id"] == lab_id), None)


# ---------- Users ----------

def load_users():
    return _read("users")


def find_user_by_id(user_id):
    return next((u for u in load_users() if u["id"] == user_id), None)


def find_user_by_email(email):
    email = email.strip().lower()
    return next((u for u in load_users() if u["email"] == email), None)


def add_user(user):
    """Saves a new account and returns it with its new id."""
    with _lock:
        users = _read("users")
        user["id"] = max((u["id"] for u in users), default=0) + 1
        users.append(user)
        _write("users", users)
    return user


# ---------- Requests ----------

def load_requests():
    return _read("requests")


def find_request(request_id):
    return next((r for r in load_requests() if r["id"] == request_id), None)


def add_request(new_request):
    """Saves a new request and returns it with its new id."""
    with _lock:
        requests = _read("requests")
        new_request["id"] = max((r["id"] for r in requests), default=1000) + 1
        requests.append(new_request)
        _write("requests", requests)
    return new_request


def update_request(request_id, changes):
    """Copies every field in `changes` onto the saved request.

    Returns the updated request, or None if it no longer exists.
    """
    with _lock:
        requests = _read("requests")
        for r in requests:
            if r["id"] == request_id:
                r.update(changes)
                _write("requests", requests)
                return r
    return None


def delete_request(request_id):
    with _lock:
        requests = _read("requests")
        remaining = [r for r in requests if r["id"] != request_id]
        _write("requests", remaining)
        return len(remaining) != len(requests)
