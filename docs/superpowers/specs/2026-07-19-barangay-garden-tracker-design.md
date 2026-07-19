# CareforAll Barangay Garden Tracker — Design Spec

Date: 2026-07-19
Status: Approved by user, pending final read-through

## 1. Purpose

A minimal, mobile-first web app that helps Philippine barangays plan, execute, track, and improve
food-resilience/urban-garden projects. It is an **internal operations tool** for Garden Leads, LGU
Officials, and CareforAll Staff — not a public-facing marketing site. It doubles as a proof engine
for grants, CSR, and government partnerships by making garden activity and impact (harvest kg,
participation, status) visible and reportable.

Design principles: keep everything as simple as possible; only track fields barangay leads/farmers
can easily measure; low-bandwidth, mobile-friendly forms; MVP scope, extensible later.

## 2. Stack

**Django + SQLite (dev) → PostgreSQL (pilot) + server-rendered templates.**

Chosen over a Node/Next.js SPA or a hand-rolled Node/Express + template stack because:
- Django's built-in `auth` + `django.contrib.admin` cover most of the CareforAll Staff back-office
  needs (user creation, role assignment) with minimal custom code, leaving effort for the actual
  garden-tracking logic instead of auth/admin boilerplate.
- Server-rendered forms mean no JS bundle to download over a barangay's mobile data — directly
  serves the low-bandwidth/mobile-friendly requirement.
- One deployable app (not a separate frontend + API service), which matters since a hosting target
  wasn't fixed at design time; SQLite→Postgres is a one-line settings change.

Deployment target was undecided at design time (local dev now, hosting later — e.g., Render,
Railway, or Fly.io, all of which support this stack without changes).

## 3. Project structure

Single Django project (`careforall_garden`), single app (`gardens`):

```
careforall_garden/
├── manage.py
├── careforall_garden/       # settings, urls, wsgi
└── gardens/
    ├── models.py
    ├── permissions.py        # role-check decorators/mixins
    ├── status.py              # garden status computation
    ├── management/commands/seed_demo_data.py
    ├── views/                 # split by concern: auth, barangay, garden, logs, dashboards
    ├── forms.py
    ├── templates/gardens/     # server-rendered HTML, mobile-first CSS, no JS framework
    └── urls.py
```

No separate JSON/REST API layer for v1 — views render and accept forms directly. Django REST
Framework can be layered on top later without restructuring, if a mobile app or external
integration is ever needed.

## 4. Data model

```python
class LGU(models.Model):
    name = models.CharField(max_length=200)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

class Barangay(models.Model):
    name = models.CharField(max_length=200)
    city_municipality = models.CharField(max_length=200)
    province = models.CharField(max_length=200)
    lgu = models.ForeignKey(LGU, on_delete=models.PROTECT, related_name="barangays")
    contact_person = models.CharField(max_length=200, blank=True)   # Garden Lead-editable
    notes = models.TextField(blank=True)                              # Garden Lead-editable
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

class User(AbstractUser):
    ROLE_CHOICES = [("barangay", "Garden Lead"), ("lgu", "LGU Official"), ("staff", "CareforAll Staff")]
    role = models.CharField(max_length=10, choices=ROLE_CHOICES)
    barangay = models.ForeignKey(Barangay, null=True, blank=True, on_delete=models.SET_NULL)  # role=barangay
    lgu = models.ForeignKey(LGU, null=True, blank=True, on_delete=models.SET_NULL)             # role=lgu
    # role=staff: both null; staff has unscoped access

class GardenSite(models.Model):
    STATUS_CHOICES = [("active", "Active"), ("inactive", "Inactive")]  # manual operational status
    barangay = models.ForeignKey(Barangay, on_delete=models.CASCADE, related_name="garden_sites")
    name = models.CharField(max_length=200)
    location_description = models.TextField(blank=True)
    land_area_sqm = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default="active")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

class PlantingLog(models.Model):
    garden_site = models.ForeignKey(GardenSite, on_delete=models.CASCADE, related_name="planting_logs")
    crop_name = models.CharField(max_length=100)
    date_planted = models.DateField()
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

class HarvestLog(models.Model):
    USE_CASE_CHOICES = [("household_consumption", "Household consumption"), ("sold", "Sold"), ("shared_free", "Shared free")]
    garden_site = models.ForeignKey(GardenSite, on_delete=models.CASCADE, related_name="harvest_logs")
    crop_name = models.CharField(max_length=100)
    harvest_date = models.DateField()
    quantity_kg = models.DecimalField(max_digits=8, decimal_places=2)
    use_case = models.CharField(max_length=25, choices=USE_CASE_CHOICES)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

class ParticipationLog(models.Model):
    ACTIVITY_CHOICES = [("planting", "Planting"), ("harvesting", "Harvesting"), ("maintenance", "Maintenance"), ("training", "Training")]
    garden_site = models.ForeignKey(GardenSite, on_delete=models.CASCADE, related_name="participation_logs")
    date = models.DateField()
    num_people_involved = models.PositiveSmallIntegerField()
    activity_type = models.CharField(max_length=15, choices=ACTIVITY_CHOICES)
    created_at = models.DateTimeField(auto_now_add=True)

class SimpleIssue(models.Model):
    ISSUE_CHOICES = [("pest", "Pest"), ("water_problem", "Water problem"), ("tools_problem", "Tools problem"), ("other", "Other")]
    SEVERITY_CHOICES = [("low", "Low"), ("medium", "Medium"), ("high", "High")]
    STATUS_CHOICES = [("open", "Open"), ("resolved", "Resolved")]
    garden_site = models.ForeignKey(GardenSite, on_delete=models.CASCADE, related_name="issues")
    date = models.DateField()
    issue_type = models.CharField(max_length=15, choices=ISSUE_CHOICES)
    severity = models.CharField(max_length=6, choices=SEVERITY_CHOICES)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default="open")
    created_at = models.DateTimeField(auto_now_add=True)
```

Decisions baked in (confirmed with user):
- **No `Plot` model.** Whole `GardenSite` is treated as one unit for v1.
- **`LGU` is its own table**, not a free-text string — `Barangay.lgu` and `User.lgu` are FKs. This
  keeps LGU-level grouping/filtering reliable (no string-matching typos like "Q.C." vs. "Quezon City").
- **`GardenSite.status` (active/inactive, manually set) is distinct from the computed
  thriving/at_risk/inactive/new health status** (Section 5). They answer different questions —
  "does this garden still operate" vs. "how healthy is its recent activity" — and are labeled
  separately in the UI (e.g., "Operational: Active" vs. a colored health badge).
- **Barangay profile editing is scoped**: Garden Leads can edit only `contact_person` and `notes`.
  `name`, `city_municipality`, `province`, and `lgu` are staff-managed only, since LGU dashboards
  key off those fields and a typo would silently break a barangay's own LGU grouping.
- Recent-activity thresholds (30/60 days, Section 5) are **fixed constants in code**, not a
  configurable admin setting, for v1 simplicity.

## 5. Automated garden status logic

Computed on read, not stored, so it's always accurate without a scheduled job:

```python
def compute_garden_status(garden_site, today=None):
    today = today or date.today()

    has_recent_planting_or_harvest = (
        garden_site.planting_logs.filter(date_planted__gte=today - timedelta(days=30)).exists()
        or garden_site.harvest_logs.filter(harvest_date__gte=today - timedelta(days=30)).exists()
    )
    if has_recent_planting_or_harvest:
        return "thriving"

    has_any_recent_log = (
        garden_site.planting_logs.filter(date_planted__gte=today - timedelta(days=60)).exists()
        or garden_site.harvest_logs.filter(harvest_date__gte=today - timedelta(days=60)).exists()
        or garden_site.participation_logs.filter(date__gte=today - timedelta(days=60)).exists()
        or garden_site.issues.filter(date__gte=today - timedelta(days=60)).exists()
    )
    if has_any_recent_log:
        return "at_risk"

    return "inactive"
```

Edge cases resolved during design:
- **Brand-new `GardenSite` with zero logs**: displayed as a fourth state, **"new"** (not
  "inactive"), when `created_at` is within the last 14 days and there are zero logs of any kind.
  This is a display-layer relabeling only — the underlying query logic is unchanged.
- **`at_risk` window is bounded at 60 days** (same as the inactive cutoff), so the three
  computed states are mutually exclusive and exhaustive. Without this bound, a participation log
  from 6+ months ago would keep a garden "at_risk" forever instead of decaying to "inactive."
- Badge colors: thriving = green, at_risk = orange/yellow, inactive = gray, new = light gray/blue.

## 6. Roles & permissions

Three roles via `User.role`: **Garden Lead** (`barangay`), **LGU Official** (`lgu`), **CareforAll
Staff** (`staff`). Enforcement is two layers, applied at the view/queryset level — never relying on
hidden nav links as the actual security boundary:

1. **Role gating**: every route requires login; role-specific route groups (e.g., `/admin/*`) use
   `barangay_required` / `lgu_required` / `staff_required` decorators/mixins in `permissions.py`.
   A Garden Lead or LGU Official hitting a staff-only or write-only URL directly gets 403.
2. **Row-level scoping**: within a role-gated view, querysets are filtered to the user's own scope
   (`garden_site.barangay == request.user.barangay` for Garden Leads;
   `barangay.lgu == request.user.lgu` for LGU Officials). Guessing another barangay's/LGU's object
   ID returns 404 (not 403, to avoid confirming the ID exists).

Permissions summary:
- **Garden Lead**: full read/write on their own barangay's `GardenSite` and all four log types.
  Can edit `Barangay.contact_person`/`notes` only (see Section 4).
- **LGU Official**: read-only across all barangays under their LGU. No write views/POST endpoints
  are reachable for this role at all.
- **CareforAll Staff**: unscoped read/write everywhere, plus the only role that can create `User`
  accounts, assign roles, and create/edit `LGU` and `Barangay` records.

Login redirect (`/` → dashboard) sends each role straight to their own dashboard.

## 7. Screens & navigation

```
/login/                          # all roles

# Garden Lead
/dashboard/
/barangay/profile/                # view + edit contact_person/notes only
/gardens/                         # list of their garden sites
/gardens/new/
/gardens/<id>/                    # detail: recent logs, open issues, "Add" buttons
/gardens/<id>/planting/new/
/gardens/<id>/harvest/new/
/gardens/<id>/participation/new/
/gardens/<id>/issue/new/

# LGU Official — read-only
/dashboard/
/barangays/
/barangays/<id>/
/gardens/<id>/

# CareforAll Staff
/dashboard/
/admin/barangays/
/admin/barangays/<id>/gardens/
/admin/users/
/admin/lgus/
```

Nav, per role (3–4 items, everything reachable in 1–2 taps):
- **Garden Lead**: Dashboard · Gardens · Barangay Profile
- **LGU Official**: Dashboard · Barangays
- **Staff**: Dashboard · Barangays · Users

Each log form (planting/harvest/participation/issue) is 3–5 fields, garden pre-selected via URL
when reached from a garden's detail page, date defaults to today, dropdowns use native `<select>`
(best low-bandwidth/mobile support, no JS widget). Submit redirects to garden detail with a success
message.

No founder/about/mission page — this is an internal tool, not a marketing surface for the org.

## 8. Dashboards

Aggregation via Django ORM (`Sum`, `Count`, filtered querysets); no separate analytics layer.

**Garden Lead** (own barangay): active garden count; status-count summary (thriving/at_risk/
inactive/new); total harvest kg (last 30d, 90d); top 3 crops by harvest kg; participation activity
count (last 30d).

**LGU Official** (own LGU): barangays with ≥1 active garden; total garden sites; status-count
summary across barangays; total harvest kg by crop (last 90d); table of barangays with no activity
in 60+ days.

**CareforAll Staff** (system-wide): total barangays onboarded; total garden sites; status
distribution; total harvest kg and total log count; table of barangays with no activity in 60+ days.

Since status is computed in Python per garden (Section 5), LGU/Staff status-count aggregation
iterates garden sites in Python rather than a SQL `GROUP BY`. Acceptable at MVP scale (a pilot with
a handful of barangays); would need revisiting only if a single dashboard were loading hundreds of
garden sites.

Charts are HTML `<table>`s and CSS-only bar charts (`<div>` with `width: {percentage}%`) — no
charting JS library, consistent with low-bandwidth constraints.

## 9. Branding & UI

Source: CareforAll Brand Book & Project Details PDF (uploaded to project folder), distinct from the
zeroco2.eco reference site (used for *layout* inspiration only — hero photography, floating
info-cards, warm minimal backgrounds — not for its green color palette, which is zeroco2's own, not
CareforAll's).

**Approach: branded but lightweight** (confirmed with user, chosen over full brand immersion or a
purely utilitarian UI) — real CareforAll colors, the logo, and CSS-only header-band/circle-badge
motifs echoing the brand book, but **no textured background images or photo collages** in the app
itself, to keep pages fast on rural mobile data.

Palette (extracted from the brand book, pages 1 and 24):
| Token | Value | Use |
|---|---|---|
| Charcoal-green | `~#3F4A3D` | Headline text, header bar background |
| Coral/salmon | `~#F2836B` | Primary accent, buttons, wordmark logo |
| Golden yellow | `~#F0A83C` | Secondary accent, at_risk-adjacent highlights |
| Sage/olive green | `~#A8AE8C` | Section-header bands, circle badges |
| Warm cream | `~#F0E6DA` | Page background |

Two logo assets exist: a hand-lettered coral "careforAll" wordmark (header/footer lockup) and a
circular lightbulb badge (small app icon/avatar use). Footer includes: logo, contact info
(careforallphilippines@gmail.com, Instagram @careforallph), and the legal line "CareforAll
Foundation Inc. SEC Registered in the Philippines" — per the brand book's general notes. No "Be a
Donor" CTA, no Projects/News pages, no founder/about content — those belong to CareforAll's public
marketing site, not this internal tool.

## 10. Testing approach

Focused on the two areas where bugs are costly and easy to introduce silently:

1. **Access control tests** — for each role × each URL group, assert expected 200/403/404. Highest
   value here: broken scoping looks fine in manual testing (as staff, everything works) but
   silently leaks data for other roles.
2. **Status computation tests** — `compute_garden_status()` boundary cases: exactly 30 days ago,
   exactly 60 days ago, zero logs (new vs. inactive), participation-only activity, etc. Pure
   function, fixture objects only, no DB mocking needed.

Dashboards and forms get lighter integration coverage (hit each dashboard URL, check numbers
against hand-computed fixtures) rather than exhaustive unit tests — the arithmetic is simple; the
real risk is scoping, already covered by #1.

## 11. Local setup & seed data

```
git clone <repo>
cd careforall_garden
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser   # first CareforAll Staff account
python manage.py runserver
```

SQLite by default; `DATABASE_URL` env var switches to Postgres once a hosting target is chosen.

`python manage.py seed_demo_data` creates one real LGU ("Valenzuela City"), one real Barangay, and
the **MRF Balangkas** garden site (CareforAll's actual pilot site, per the brand book) with a few
realistic log entries — truthful demo data suitable for showing LGU/donor contacts, not throwaway
placeholders.

## 12. Explicitly out of scope for v1

Per user's original spec: detailed inventory, per-household data, complex alerts, configurable
status thresholds, a separate `Plot` sub-entity, a public/marketing-facing site (founder bio,
donor CTAs, Projects/News pages), and a JSON/REST API layer.
