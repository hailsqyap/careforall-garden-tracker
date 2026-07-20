# CareforAll Barangay Garden Tracker

A minimal web app for barangay Garden Leads, LGU Officials, and CareforAll Staff to plan,
log, and track urban garden activity — planting, harvests, participation, and issues —
with automated garden health status and role-scoped dashboards.

## Local setup

    git clone <repo>
    cd careforall_garden
    python -m venv venv && source venv/bin/activate
    pip install -r requirements.txt
    python manage.py migrate
    python manage.py createsuperuser   # creates your first CareforAll Staff account
    python manage.py runserver

Visit http://127.0.0.1:8000/ and log in with the superuser account you just created.

From there, use the "Users" section (CareforAll Staff nav) to create Garden Lead and LGU
Official accounts, and "Barangays" to onboard real barangays and garden sites.

## Demo data

To load a realistic demo dataset (CareforAll's actual Valenzuela City / Balangkas / MRF
Balangkas Garden pilot site, with sample logs):

    python manage.py seed_demo_data

This also creates two demo accounts (username / password):

- `lead_balangkas` / `careforall2026` — Garden Lead
- `lgu_valenzuela` / `careforall2026` — LGU Official

Change or remove these demo accounts before any real deployment.

## Running tests

    python manage.py test

## Database

SQLite is used by default (`db.sqlite3`, created automatically on first `migrate`) — no setup
required for local development. Switching to PostgreSQL for a hosted deployment only requires
updating the `DATABASES` setting in `careforall_garden/settings.py`; no application code changes
are needed.
