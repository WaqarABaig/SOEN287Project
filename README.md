# OpenLab

A marketplace where engineers, researchers and startups pay labs to run one-off tests they can't do themselves. Customers browse labs, send a request and get a fixed quote. Labs answer from their own portal.

SOEN 287 course project, Fall 2026.

- **Team (solo):** Waqar Abbas Baig
- **Tech stack:** HTML5, CSS, JavaScript (front end) · Python with Flask, Jinja2 templates (back end) · bcrypt (password hashing) · JSON files (storage)

## Features

**Public (no sign-in)**
- Home page with a test type directory and featured labs
- Labs marketplace with live filtering, search and sorting in JavaScript
- A page for every lab, with its tests, prices, instruments and sample instructions

**Customers**
- Register and sign in (passwords hashed with bcrypt)
- Request a test from any lab
- My requests dashboard: edit or withdraw a request before it's quoted, accept or decline a quote, see results (create, read, update, delete)

**Labs**
- Separate lab sign-in
- An inbox of requests sent to that lab only
- Send quotes with a live fee and payout preview, decline requests, mark tests in progress, deliver results

## Setup and run

You need Python 3.10 or later.

```bash
# 1. Create and turn on a virtual environment
python -m venv venv
source venv/bin/activate          # macOS / Linux
venv\Scripts\activate             # Windows

# 2. Install Flask and bcrypt
pip install -r requirements.txt

# 3. Set a secret key (signs the session cookies). Use your own random value:
python -c "import secrets; print(secrets.token_hex(32))"
export SECRET_KEY="paste-the-value-here"          # macOS / Linux
$env:SECRET_KEY="paste-the-value-here"            # Windows PowerShell

# 4. Run it
python app.py
```

Then open http://127.0.0.1:5000.

Without `SECRET_KEY`, the app still runs with a temporary key, but everyone is signed out whenever it restarts. Debug mode is off unless you set `FLASK_DEBUG=1`, which should only ever be used on your own computer.

### Deployed site URL
To access it online, go on https://waqar613.pythonanywhere.com/

## Demo accounts

| Who | Email | Password | Sign in at |
|-----|-------|----------|------------|
| Customer | waqarbaig@gmail.com | openlab-demo | /login |
| Customer | sam@example.com | openlab-demo | /login |
| Customer | priya@example.com | openlab-demo | /login |
| Lab | atwater@example.com | openlab-lab-demo | /lab/login |
| Lab | northshore@example.com | openlab-lab-demo | /lab/login |

You can also create your own customer account at /register.

To put the sample data back, run `python reset_data.py`, or use **Reset demo data** in the lab portal.

## Project structure

```
app.py            Flask app: settings and every route
auth.py           Password hashing, sessions, @login_required, CSRF tokens
storage.py        Reading and writing the JSON files
validation.py     Server-side checks for every form
reset_data.py     Puts the sample data back
templates/        Jinja2 templates; base.html holds the shared header and footer
static/css/       Stylesheets: home.css (base), pages.css (shared), one per page
static/js/        header.js (menu), labs.js (live filtering), forms.js (form helpers)
static/images/    Logos, test type images, hero video
data/seed/        Sample labs, accounts and requests (committed)
data/*.json       The live data, copied from seed/ on first run (not committed)
```

## Data model

**users.json:** `id`, `role` (`customer` or `lab`), `name`, `email`, `organization`, `lab_id` (labs only), `password_hash` (bcrypt)

**requests.json:** `id`, `lab_id`, `customer_id`, `status` (`requested` → `quoted` → `accepted` → `in_progress` → `delivered`, or `declined`), `category`, `method`, `material`, `quantity`, `deadline`, `budget_cents`, `organization`, `details`, `received`, `quote` (`total_cents`, `days`), `note`, `results`, `declined_by`, `decline_reason`

**labs.json:** `id`, `type`, `city`, `name`, `summary`, `categories`, `instruments`, `tests` (`name`, `category`, `from_cents`, `days`), `sample_instructions`

Money is always stored in whole cents.

## Security

- **Authentication:** session-based. After signing in, Flask's signed session cookie holds only the user's id and role. It's `HttpOnly` and `SameSite=Lax`, and the secret key comes from an environment variable.
- **Passwords:** hashed with bcrypt (12 rounds, random salt). Wrong email and wrong password give the same message.
- **Per-user isolation:** every list is filtered by the signed-in user on the server, so another user's requests never appear. Editing or acting on another user's request (or another lab's) answers 404, as if it didn't exist.
- **Server-side validation:** every form is checked in `validation.py` before anything is saved. Invalid input shows the form again with messages. Prices and test names always come from the server's data, never from the form.
- **Cross-site scripting:** Jinja2 escapes every `{{ value }}`, and labs.js only uses `textContent`.
- **CSRF:** every POST form carries a random token stored in the session, on top of `SameSite=Lax`.
- **Open redirect:** `?next=` after sign-in is only followed for paths on this site.
- **No crashes on bad input:** missing or malformed values, wrong ids and oversized requests all get a proper error page.

## Limitations and future work

- Payments are simulated; nothing is charged.
- PDF attachments (spec sheets, result reports) aren't supported yet.
- Labs can't edit their own profile, tests or prices; they're set in `data/seed/labs.json`.
- JSON files are fine at this size. A real product with many users would need a database.
