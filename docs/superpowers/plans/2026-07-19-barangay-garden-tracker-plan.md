# CareforAll Barangay Garden Tracker Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the CareforAll Barangay Garden Tracker MVP — a Django server-rendered web app with three roles (Garden Lead, LGU Official, CareforAll Staff), garden/log tracking, automated garden health status, and role-scoped dashboards.

**Architecture:** Single Django project (`careforall_garden`) containing one app (`gardens`). Server-rendered templates, no JS framework, SQLite for dev. Views split by concern into `gardens/views/{auth,dashboards,garden,logs,barangay,staff}.py`. Role-based access enforced via decorators (`gardens/permissions.py`) plus per-view queryset scoping.

**Tech Stack:** Python 3, Django 5.1, SQLite (dev), plain CSS (no framework), Django's built-in test runner (`manage.py test`).

## Global Constraints

- No `Plot` sub-entity — `GardenSite` is the smallest unit (per spec Section 4).
- `LGU` is its own model/table, not a free-text field (per spec Section 4).
- Garden status thresholds are fixed constants: 30 days (thriving), 60 days (at_risk cutoff / inactive), 14 days (new-garden grace window) — not configurable (per spec Section 5).
- Role labels shown to users: "Garden Lead", "LGU Official", "CareforAll Staff" — internal `role` field values stay short codes: `barangay`, `lgu`, `staff` (per spec Section 6 and user's rename request).
- Every role-restricted view enforces both (a) role gating via decorator and (b) row-level queryset scoping — never relying on hidden nav links alone (per spec Section 6).
- No founder/about/donor/marketing content anywhere in the app (per user instruction).
- Branded-but-lightweight visual style: real CareforAll colors + logo wordmark + CSS-only header bands, no texture images or photo collages (per spec Section 9).
- Palette: charcoal-green `#3F4A3D`, coral `#F2836B`, gold `#F0A83C`, sage `#A8AE8C`, cream `#F0E6DA` (per spec Section 9).
- No separate JSON/REST API layer for v1 (per spec Section 3).
- TIME_ZONE must be `Asia/Manila` so date-based status logic and log dates match Philippines local time, not UTC.

---

## File Structure

```
careforall_garden/                      # Django project settings package
├── manage.py
├── requirements.txt
├── careforall_garden/
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
└── gardens/                             # the one Django app
    ├── models.py
    ├── admin.py
    ├── permissions.py                   # role decorators
    ├── status.py                        # compute_garden_status()
    ├── forms.py
    ├── urls.py
    ├── views/
    │   ├── __init__.py
    │   ├── auth.py                      # login, logout, root dispatcher
    │   ├── dashboards.py                # dashboard_barangay/lgu/staff
    │   ├── garden.py                    # garden list/detail/new
    │   ├── logs.py                      # planting/harvest/participation/issue new
    │   ├── barangay.py                  # profile, LGU-official read-only views
    │   └── staff.py                     # LGU/Barangay/GardenSite/User admin views
    ├── management/commands/seed_demo_data.py
    ├── templates/gardens/               # one .html per view, extends base.html
    ├── static/gardens/css/style.css
    └── tests/
        ├── __init__.py
        ├── test_models.py
        ├── test_status.py
        ├── test_permissions.py
        ├── test_garden_lead_views.py
        ├── test_lgu_views.py
        ├── test_staff_views.py
        └── test_dashboards.py
```

---

## Task 1: Project scaffolding + core models (LGU, Barangay, User)

**Files:**
- Create: `manage.py`, `careforall_garden/settings.py`, `careforall_garden/urls.py`, `careforall_garden/wsgi.py` (via `django-admin startproject`)
- Create: `gardens/` app files (via `python manage.py startapp gardens`)
- Modify: `careforall_garden/settings.py`
- Modify: `gardens/models.py`
- Modify: `gardens/admin.py`
- Delete: `gardens/tests.py` (default stub)
- Create: `gardens/tests/__init__.py`, `gardens/tests/test_models.py`
- Create: `requirements.txt`

**Interfaces:**
- Produces: `gardens.models.LGU`, `gardens.models.Barangay`, `gardens.models.User` (with `User.ROLE_BARANGAY`, `User.ROLE_LGU`, `User.ROLE_STAFF` constants and `role`/`barangay`/`lgu` fields) — every later task's models/views/tests import these.

- [ ] **Step 1: Scaffold the Django project and app**

```bash
python3 -m venv venv
source venv/bin/activate
pip install "Django>=5.1,<5.2"
pip freeze > requirements.txt
django-admin startproject careforall_garden .
python manage.py startapp gardens
rm gardens/tests.py
mkdir -p gardens/tests
touch gardens/tests/__init__.py
```

- [ ] **Step 2: Configure settings.py**

In `careforall_garden/settings.py`, add `"gardens"` to `INSTALLED_APPS`:

```python
INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "gardens",
]
```

Change the default `TIME_ZONE` line to:

```python
TIME_ZONE = "Asia/Manila"
```

Add this line anywhere below `INSTALLED_APPS` (order doesn't matter, but it must be set before the first migration):

```python
AUTH_USER_MODEL = "gardens.User"
```

- [ ] **Step 3: Write the model code**

Create `gardens/models.py`:

```python
from django.contrib.auth.models import AbstractUser
from django.db import models


class LGU(models.Model):
    name = models.CharField(max_length=200)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name


class Barangay(models.Model):
    name = models.CharField(max_length=200)
    city_municipality = models.CharField(max_length=200)
    province = models.CharField(max_length=200)
    lgu = models.ForeignKey(LGU, on_delete=models.PROTECT, related_name="barangays")
    contact_person = models.CharField(max_length=200, blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.name}, {self.city_municipality}"


class User(AbstractUser):
    ROLE_BARANGAY = "barangay"
    ROLE_LGU = "lgu"
    ROLE_STAFF = "staff"
    ROLE_CHOICES = [
        (ROLE_BARANGAY, "Garden Lead"),
        (ROLE_LGU, "LGU Official"),
        (ROLE_STAFF, "CareforAll Staff"),
    ]

    # Defaults to staff so `createsuperuser` (which doesn't prompt for this
    # field) produces a usable CareforAll Staff account out of the box.
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default=ROLE_STAFF, blank=True)
    barangay = models.ForeignKey(Barangay, null=True, blank=True, on_delete=models.SET_NULL, related_name="users")
    lgu = models.ForeignKey(LGU, null=True, blank=True, on_delete=models.SET_NULL, related_name="users")

    def __str__(self):
        return self.username
```

- [ ] **Step 4: Create and apply migrations**

```bash
python manage.py makemigrations gardens
python manage.py migrate
```

Expected: two migrations created (initial + none needed for User since it's included in the first `makemigrations` run); `migrate` completes with no errors.

- [ ] **Step 5: Write model tests**

Create `gardens/tests/test_models.py`:

```python
from django.db.models import ProtectedError
from django.test import TestCase

from gardens.models import LGU, Barangay, User


class LGUModelTests(TestCase):
    def test_str_returns_name(self):
        lgu = LGU.objects.create(name="Valenzuela City")
        self.assertEqual(str(lgu), "Valenzuela City")


class BarangayModelTests(TestCase):
    def test_str_includes_name_and_city(self):
        lgu = LGU.objects.create(name="Valenzuela City")
        barangay = Barangay.objects.create(
            name="Balangkas", city_municipality="Valenzuela City", province="Metro Manila", lgu=lgu
        )
        self.assertEqual(str(barangay), "Balangkas, Valenzuela City")

    def test_deleting_lgu_with_barangays_is_protected(self):
        lgu = LGU.objects.create(name="Valenzuela City")
        Barangay.objects.create(
            name="Balangkas", city_municipality="Valenzuela City", province="Metro Manila", lgu=lgu
        )
        with self.assertRaises(ProtectedError):
            lgu.delete()


class UserModelTests(TestCase):
    def test_garden_lead_role_choice_label(self):
        user = User.objects.create_user(username="lead1", password="pass12345", role=User.ROLE_BARANGAY)
        self.assertEqual(user.get_role_display(), "Garden Lead")

    def test_default_role_is_staff(self):
        user = User.objects.create_user(username="autostaff", password="pass12345")
        self.assertEqual(user.role, User.ROLE_STAFF)

    def test_user_without_barangay_or_lgu_is_valid_for_staff_role(self):
        user = User.objects.create_user(username="staff1", password="pass12345", role=User.ROLE_STAFF)
        self.assertIsNone(user.barangay)
        self.assertIsNone(user.lgu)
```

- [ ] **Step 6: Run tests, verify pass**

Run: `python manage.py test gardens.tests.test_models -v 2`
Expected: `OK` with 5 tests passing.

- [ ] **Step 7: Register models in admin**

Create `gardens/admin.py`:

```python
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from gardens.models import LGU, Barangay, User


admin.site.register(LGU)
admin.site.register(Barangay)
admin.site.register(User, UserAdmin)
```

- [ ] **Step 8: Commit**

```bash
git add manage.py requirements.txt careforall_garden gardens .gitignore
git commit -m "feat: scaffold Django project with LGU, Barangay, and custom User models"
```

---

## Task 2: GardenSite model

**Files:**
- Modify: `gardens/models.py` (append)
- Modify: `gardens/admin.py` (append)
- Create: `gardens/tests/test_gardensite_model.py`

**Interfaces:**
- Consumes: `gardens.models.Barangay` (Task 1)
- Produces: `gardens.models.GardenSite` with `barangay` FK, `name`, `location_description`, `land_area_sqm`, `status` (`active`/`inactive`), `created_at`, `updated_at` — used by every later garden/log/dashboard task.

- [ ] **Step 1: Write the failing test**

Create `gardens/tests/test_gardensite_model.py`:

```python
from django.test import TestCase

from gardens.models import LGU, Barangay, GardenSite


class GardenSiteModelTests(TestCase):
    def setUp(self):
        self.lgu = LGU.objects.create(name="Valenzuela City")
        self.barangay = Barangay.objects.create(
            name="Balangkas", city_municipality="Valenzuela City", province="Metro Manila", lgu=self.lgu
        )

    def test_str_returns_name(self):
        garden = GardenSite.objects.create(barangay=self.barangay, name="MRF Balangkas Garden")
        self.assertEqual(str(garden), "MRF Balangkas Garden")

    def test_default_status_is_active(self):
        garden = GardenSite.objects.create(barangay=self.barangay, name="MRF Balangkas Garden")
        self.assertEqual(garden.status, "active")

    def test_land_area_sqm_is_optional(self):
        garden = GardenSite.objects.create(barangay=self.barangay, name="MRF Balangkas Garden")
        self.assertIsNone(garden.land_area_sqm)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python manage.py test gardens.tests.test_gardensite_model -v 2`
Expected: FAIL with `ImportError: cannot import name 'GardenSite'`

- [ ] **Step 3: Add the model**

Append to `gardens/models.py`:

```python
class GardenSite(models.Model):
    STATUS_ACTIVE = "active"
    STATUS_INACTIVE = "inactive"
    STATUS_CHOICES = [
        (STATUS_ACTIVE, "Active"),
        (STATUS_INACTIVE, "Inactive"),
    ]

    barangay = models.ForeignKey(Barangay, on_delete=models.CASCADE, related_name="garden_sites")
    name = models.CharField(max_length=200)
    location_description = models.TextField(blank=True)
    land_area_sqm = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=STATUS_ACTIVE)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name
```

- [ ] **Step 4: Migrate**

```bash
python manage.py makemigrations gardens
python manage.py migrate
```

- [ ] **Step 5: Run tests, verify pass**

Run: `python manage.py test gardens.tests.test_gardensite_model -v 2`
Expected: `OK` with 3 tests passing.

- [ ] **Step 6: Register in admin**

Append to `gardens/admin.py`:

```python
from gardens.models import GardenSite

admin.site.register(GardenSite)
```

(Note: merge this import into the existing `from gardens.models import ...` line rather than adding a second import line.)

- [ ] **Step 7: Commit**

```bash
git add gardens/models.py gardens/admin.py gardens/migrations gardens/tests/test_gardensite_model.py
git commit -m "feat: add GardenSite model"
```

---

## Task 3: Log models (PlantingLog, HarvestLog, ParticipationLog, SimpleIssue)

**Files:**
- Modify: `gardens/models.py` (append)
- Modify: `gardens/admin.py` (append)
- Create: `gardens/tests/test_log_models.py`

**Interfaces:**
- Consumes: `gardens.models.GardenSite` (Task 2)
- Produces: `gardens.models.PlantingLog`, `HarvestLog`, `ParticipationLog`, `SimpleIssue`, each with a `garden_site` FK and `related_name` (`planting_logs`, `harvest_logs`, `participation_logs`, `issues`) — used directly by `gardens/status.py` (Task 4) and all log-form/dashboard tasks.

- [ ] **Step 1: Write the failing tests**

Create `gardens/tests/test_log_models.py`:

```python
from datetime import date

from django.test import TestCase

from gardens.models import LGU, Barangay, GardenSite, PlantingLog, HarvestLog, ParticipationLog, SimpleIssue


class LogModelTests(TestCase):
    def setUp(self):
        lgu = LGU.objects.create(name="Valenzuela City")
        barangay = Barangay.objects.create(
            name="Balangkas", city_municipality="Valenzuela City", province="Metro Manila", lgu=lgu
        )
        self.garden = GardenSite.objects.create(barangay=barangay, name="MRF Balangkas Garden")

    def test_planting_log_related_name(self):
        PlantingLog.objects.create(garden_site=self.garden, crop_name="Pechay", date_planted=date(2026, 6, 1))
        self.assertEqual(self.garden.planting_logs.count(), 1)

    def test_harvest_log_use_case_choice(self):
        harvest = HarvestLog.objects.create(
            garden_site=self.garden,
            crop_name="Pechay",
            harvest_date=date(2026, 7, 1),
            quantity_kg=5,
            use_case=HarvestLog.USE_HOUSEHOLD_CONSUMPTION,
        )
        self.assertEqual(harvest.get_use_case_display(), "Household consumption")

    def test_participation_log_related_name(self):
        ParticipationLog.objects.create(
            garden_site=self.garden, date=date(2026, 7, 1), num_people_involved=6, activity_type=ParticipationLog.ACTIVITY_MAINTENANCE
        )
        self.assertEqual(self.garden.participation_logs.count(), 1)

    def test_simple_issue_defaults_to_open(self):
        issue = SimpleIssue.objects.create(
            garden_site=self.garden, date=date(2026, 7, 1), issue_type=SimpleIssue.ISSUE_PEST, severity=SimpleIssue.SEVERITY_HIGH
        )
        self.assertEqual(issue.status, SimpleIssue.STATUS_OPEN)
        self.assertEqual(self.garden.issues.count(), 1)
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python manage.py test gardens.tests.test_log_models -v 2`
Expected: FAIL with `ImportError: cannot import name 'PlantingLog'`

- [ ] **Step 3: Add the models**

Append to `gardens/models.py`:

```python
class PlantingLog(models.Model):
    garden_site = models.ForeignKey(GardenSite, on_delete=models.CASCADE, related_name="planting_logs")
    crop_name = models.CharField(max_length=100)
    date_planted = models.DateField()
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.crop_name} planted {self.date_planted}"


class HarvestLog(models.Model):
    USE_HOUSEHOLD_CONSUMPTION = "household_consumption"
    USE_SOLD = "sold"
    USE_SHARED_FREE = "shared_free"
    USE_CASE_CHOICES = [
        (USE_HOUSEHOLD_CONSUMPTION, "Household consumption"),
        (USE_SOLD, "Sold"),
        (USE_SHARED_FREE, "Shared free"),
    ]

    garden_site = models.ForeignKey(GardenSite, on_delete=models.CASCADE, related_name="harvest_logs")
    crop_name = models.CharField(max_length=100)
    harvest_date = models.DateField()
    quantity_kg = models.DecimalField(max_digits=8, decimal_places=2)
    use_case = models.CharField(max_length=25, choices=USE_CASE_CHOICES)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.crop_name} harvest {self.harvest_date}"


class ParticipationLog(models.Model):
    ACTIVITY_PLANTING = "planting"
    ACTIVITY_HARVESTING = "harvesting"
    ACTIVITY_MAINTENANCE = "maintenance"
    ACTIVITY_TRAINING = "training"
    ACTIVITY_CHOICES = [
        (ACTIVITY_PLANTING, "Planting"),
        (ACTIVITY_HARVESTING, "Harvesting"),
        (ACTIVITY_MAINTENANCE, "Maintenance"),
        (ACTIVITY_TRAINING, "Training"),
    ]

    garden_site = models.ForeignKey(GardenSite, on_delete=models.CASCADE, related_name="participation_logs")
    date = models.DateField()
    num_people_involved = models.PositiveSmallIntegerField()
    activity_type = models.CharField(max_length=15, choices=ACTIVITY_CHOICES)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.get_activity_type_display()} on {self.date}"


class SimpleIssue(models.Model):
    ISSUE_PEST = "pest"
    ISSUE_WATER_PROBLEM = "water_problem"
    ISSUE_TOOLS_PROBLEM = "tools_problem"
    ISSUE_OTHER = "other"
    ISSUE_CHOICES = [
        (ISSUE_PEST, "Pest"),
        (ISSUE_WATER_PROBLEM, "Water problem"),
        (ISSUE_TOOLS_PROBLEM, "Tools problem"),
        (ISSUE_OTHER, "Other"),
    ]

    SEVERITY_LOW = "low"
    SEVERITY_MEDIUM = "medium"
    SEVERITY_HIGH = "high"
    SEVERITY_CHOICES = [
        (SEVERITY_LOW, "Low"),
        (SEVERITY_MEDIUM, "Medium"),
        (SEVERITY_HIGH, "High"),
    ]

    STATUS_OPEN = "open"
    STATUS_RESOLVED = "resolved"
    STATUS_CHOICES = [
        (STATUS_OPEN, "Open"),
        (STATUS_RESOLVED, "Resolved"),
    ]

    garden_site = models.ForeignKey(GardenSite, on_delete=models.CASCADE, related_name="issues")
    date = models.DateField()
    issue_type = models.CharField(max_length=15, choices=ISSUE_CHOICES)
    severity = models.CharField(max_length=6, choices=SEVERITY_CHOICES)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=STATUS_OPEN)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.get_issue_type_display()} ({self.get_severity_display()}) on {self.date}"
```

- [ ] **Step 4: Migrate**

```bash
python manage.py makemigrations gardens
python manage.py migrate
```

- [ ] **Step 5: Run tests, verify pass**

Run: `python manage.py test gardens.tests.test_log_models -v 2`
Expected: `OK` with 4 tests passing.

- [ ] **Step 6: Register in admin**

Update the import line and registrations in `gardens/admin.py` to:

```python
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from gardens.models import LGU, Barangay, User, GardenSite, PlantingLog, HarvestLog, ParticipationLog, SimpleIssue

admin.site.register(LGU)
admin.site.register(Barangay)
admin.site.register(User, UserAdmin)
admin.site.register(GardenSite)
admin.site.register(PlantingLog)
admin.site.register(HarvestLog)
admin.site.register(ParticipationLog)
admin.site.register(SimpleIssue)
```

- [ ] **Step 7: Commit**

```bash
git add gardens/models.py gardens/admin.py gardens/migrations gardens/tests/test_log_models.py
git commit -m "feat: add PlantingLog, HarvestLog, ParticipationLog, SimpleIssue models"
```

---

## Task 4: Garden status computation

**Files:**
- Create: `gardens/status.py`
- Create: `gardens/tests/test_status.py`

**Interfaces:**
- Consumes: `gardens.models.GardenSite` and its related logs (Task 2, Task 3)
- Produces: `compute_garden_status(garden_site, today=None) -> str`, returning one of `"thriving"`, `"at_risk"`, `"inactive"`, `"new"`. Every dashboard task (14, 16, 20) and garden-detail templates call this.

- [ ] **Step 1: Write the failing tests**

Create `gardens/tests/test_status.py`:

```python
from datetime import date, timedelta

from django.test import TestCase

from gardens.models import LGU, Barangay, GardenSite, PlantingLog, HarvestLog, ParticipationLog, SimpleIssue
from gardens.status import compute_garden_status


class ComputeGardenStatusTests(TestCase):
    def setUp(self):
        lgu = LGU.objects.create(name="Valenzuela City")
        self.barangay = Barangay.objects.create(
            name="Balangkas", city_municipality="Valenzuela City", province="Metro Manila", lgu=lgu
        )
        self.today = date(2026, 7, 19)

    def _make_garden(self, created_days_ago=100):
        garden = GardenSite.objects.create(barangay=self.barangay, name="MRF Balangkas Garden")
        created_at = self.today - timedelta(days=created_days_ago)
        GardenSite.objects.filter(pk=garden.pk).update(created_at=created_at)
        garden.refresh_from_db()
        return garden

    def test_zero_logs_and_recently_created_is_new(self):
        garden = self._make_garden(created_days_ago=5)
        self.assertEqual(compute_garden_status(garden, today=self.today), "new")

    def test_zero_logs_and_old_creation_is_inactive(self):
        garden = self._make_garden(created_days_ago=15)
        self.assertEqual(compute_garden_status(garden, today=self.today), "inactive")

    def test_planting_exactly_30_days_ago_is_thriving(self):
        garden = self._make_garden()
        PlantingLog.objects.create(garden_site=garden, crop_name="Pechay", date_planted=self.today - timedelta(days=30))
        self.assertEqual(compute_garden_status(garden, today=self.today), "thriving")

    def test_harvest_31_days_ago_alone_is_not_thriving(self):
        garden = self._make_garden()
        HarvestLog.objects.create(
            garden_site=garden, crop_name="Pechay", harvest_date=self.today - timedelta(days=31),
            quantity_kg=5, use_case=HarvestLog.USE_HOUSEHOLD_CONSUMPTION,
        )
        self.assertNotEqual(compute_garden_status(garden, today=self.today), "thriving")

    def test_participation_45_days_ago_with_no_recent_planting_is_at_risk(self):
        garden = self._make_garden()
        ParticipationLog.objects.create(
            garden_site=garden, date=self.today - timedelta(days=45), num_people_involved=4,
            activity_type=ParticipationLog.ACTIVITY_MAINTENANCE,
        )
        self.assertEqual(compute_garden_status(garden, today=self.today), "at_risk")

    def test_issue_exactly_60_days_ago_is_at_risk(self):
        garden = self._make_garden()
        SimpleIssue.objects.create(
            garden_site=garden, date=self.today - timedelta(days=60),
            issue_type=SimpleIssue.ISSUE_PEST, severity=SimpleIssue.SEVERITY_LOW,
        )
        self.assertEqual(compute_garden_status(garden, today=self.today), "at_risk")

    def test_only_logs_older_than_60_days_is_inactive(self):
        garden = self._make_garden()
        SimpleIssue.objects.create(
            garden_site=garden, date=self.today - timedelta(days=61),
            issue_type=SimpleIssue.ISSUE_PEST, severity=SimpleIssue.SEVERITY_LOW,
        )
        self.assertEqual(compute_garden_status(garden, today=self.today), "inactive")
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python manage.py test gardens.tests.test_status -v 2`
Expected: FAIL with `ModuleNotFoundError: No module named 'gardens.status'`

- [ ] **Step 3: Implement the status function**

Create `gardens/status.py`:

```python
from datetime import timedelta

from django.utils import timezone

NEW_GARDEN_WINDOW_DAYS = 14
THRIVING_WINDOW_DAYS = 30
AT_RISK_WINDOW_DAYS = 60

STATUS_THRIVING = "thriving"
STATUS_AT_RISK = "at_risk"
STATUS_INACTIVE = "inactive"
STATUS_NEW = "new"


def compute_garden_status(garden_site, today=None):
    """Returns one of STATUS_THRIVING, STATUS_AT_RISK, STATUS_INACTIVE, STATUS_NEW."""
    today = today or timezone.localdate()

    has_any_log_ever = (
        garden_site.planting_logs.exists()
        or garden_site.harvest_logs.exists()
        or garden_site.participation_logs.exists()
        or garden_site.issues.exists()
    )
    if not has_any_log_ever:
        created_date = timezone.localtime(garden_site.created_at).date()
        if created_date >= today - timedelta(days=NEW_GARDEN_WINDOW_DAYS):
            return STATUS_NEW
        return STATUS_INACTIVE

    has_recent_planting_or_harvest = (
        garden_site.planting_logs.filter(date_planted__gte=today - timedelta(days=THRIVING_WINDOW_DAYS)).exists()
        or garden_site.harvest_logs.filter(harvest_date__gte=today - timedelta(days=THRIVING_WINDOW_DAYS)).exists()
    )
    if has_recent_planting_or_harvest:
        return STATUS_THRIVING

    has_any_recent_log = (
        garden_site.planting_logs.filter(date_planted__gte=today - timedelta(days=AT_RISK_WINDOW_DAYS)).exists()
        or garden_site.harvest_logs.filter(harvest_date__gte=today - timedelta(days=AT_RISK_WINDOW_DAYS)).exists()
        or garden_site.participation_logs.filter(date__gte=today - timedelta(days=AT_RISK_WINDOW_DAYS)).exists()
        or garden_site.issues.filter(date__gte=today - timedelta(days=AT_RISK_WINDOW_DAYS)).exists()
    )
    if has_any_recent_log:
        return STATUS_AT_RISK

    return STATUS_INACTIVE
```

- [ ] **Step 4: Run tests, verify pass**

Run: `python manage.py test gardens.tests.test_status -v 2`
Expected: `OK` with 7 tests passing.

- [ ] **Step 5: Commit**

```bash
git add gardens/status.py gardens/tests/test_status.py
git commit -m "feat: add automated garden status computation"
```

---

## Task 5: Role permission decorators

**Files:**
- Create: `gardens/permissions.py`
- Create: `gardens/tests/test_permissions.py`

**Interfaces:**
- Consumes: `gardens.models.User` role constants (Task 1)
- Produces: `barangay_required`, `lgu_required`, `staff_required` view decorators — used by every view in Tasks 7–20. Each: requires login (redirects to `login` named URL if anonymous), then raises `django.core.exceptions.PermissionDenied` (→ HTTP 403) if `request.user.role` doesn't match.

- [ ] **Step 1: Write the failing tests**

Create `gardens/tests/test_permissions.py`:

```python
from django.core.exceptions import PermissionDenied
from django.http import HttpResponse
from django.test import RequestFactory, TestCase

from gardens.models import User
from gardens.permissions import barangay_required, lgu_required, staff_required


@barangay_required
def _dummy_barangay_view(request):
    return HttpResponse("ok")


@lgu_required
def _dummy_lgu_view(request):
    return HttpResponse("ok")


@staff_required
def _dummy_staff_view(request):
    return HttpResponse("ok")


class RoleDecoratorTests(TestCase):
    def setUp(self):
        self.factory = RequestFactory()
        self.garden_lead = User.objects.create_user(username="lead1", password="pass12345", role=User.ROLE_BARANGAY)
        self.lgu_official = User.objects.create_user(username="lgu1", password="pass12345", role=User.ROLE_LGU)
        self.staff = User.objects.create_user(username="staff1", password="pass12345", role=User.ROLE_STAFF)

    def test_barangay_required_allows_garden_lead(self):
        request = self.factory.get("/")
        request.user = self.garden_lead
        response = _dummy_barangay_view(request)
        self.assertEqual(response.status_code, 200)

    def test_barangay_required_denies_lgu_official(self):
        request = self.factory.get("/")
        request.user = self.lgu_official
        with self.assertRaises(PermissionDenied):
            _dummy_barangay_view(request)

    def test_lgu_required_denies_garden_lead(self):
        request = self.factory.get("/")
        request.user = self.garden_lead
        with self.assertRaises(PermissionDenied):
            _dummy_lgu_view(request)

    def test_staff_required_allows_staff(self):
        request = self.factory.get("/")
        request.user = self.staff
        response = _dummy_staff_view(request)
        self.assertEqual(response.status_code, 200)

    def test_staff_required_denies_garden_lead(self):
        request = self.factory.get("/")
        request.user = self.garden_lead
        with self.assertRaises(PermissionDenied):
            _dummy_staff_view(request)

    def test_unauthenticated_request_redirects_to_login(self):
        from django.contrib.auth.models import AnonymousUser

        request = self.factory.get("/")
        request.user = AnonymousUser()
        response = _dummy_barangay_view(request)
        self.assertEqual(response.status_code, 302)
        # No custom LOGIN_URL is configured yet (that happens in Task 6 once
        # the login view/URL exists) — Django's built-in default applies.
        self.assertIn("/accounts/login/", response.url)
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python manage.py test gardens.tests.test_permissions -v 2`
Expected: FAIL with `ModuleNotFoundError: No module named 'gardens.permissions'`

- [ ] **Step 3: Implement the decorators**

Create `gardens/permissions.py`:

```python
from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied

from gardens.models import User


def _role_required(role):
    def decorator(view_func):
        @login_required
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            if request.user.role != role:
                raise PermissionDenied
            return view_func(request, *args, **kwargs)

        return wrapper

    return decorator


barangay_required = _role_required(User.ROLE_BARANGAY)
lgu_required = _role_required(User.ROLE_LGU)
staff_required = _role_required(User.ROLE_STAFF)
```

- [ ] **Step 4: Run tests, verify pass**

Run: `python manage.py test gardens.tests.test_permissions -v 2`
Expected: `OK` with 6 tests passing. (No `LOGIN_URL` override yet — Task 6 adds `LOGIN_URL = "login"` once the login view/URL exists, which will change the redirect target for every `@login_required`-gated view app-wide.)

- [ ] **Step 5: Commit**

```bash
git add gardens/permissions.py gardens/tests/test_permissions.py
git commit -m "feat: add role-based permission decorators"
```

---

## Task 6: Base template, branded CSS, login/logout, root dispatcher, stub dashboards

**Files:**
- Create: `gardens/views/__init__.py` (empty), `gardens/views/auth.py`, `gardens/views/dashboards.py`
- Create: `gardens/urls.py`
- Modify: `careforall_garden/urls.py`
- Modify: `careforall_garden/settings.py` (add `LOGIN_URL`)
- Create: `gardens/templates/gardens/base.html`, `gardens/templates/gardens/login.html`, `gardens/templates/gardens/dashboard_barangay.html`, `gardens/templates/gardens/dashboard_lgu.html`, `gardens/templates/gardens/dashboard_staff.html`
- Create: `gardens/static/gardens/css/style.css`
- Create: `gardens/tests/test_auth_views.py`

**Interfaces:**
- Consumes: `gardens.permissions.{barangay_required,lgu_required,staff_required}` (Task 5), `gardens.models.User` (Task 1)
- Produces: named URLs `login`, `logout`, `root`, `dashboard_barangay`, `dashboard_lgu`, `dashboard_staff`; template `gardens/base.html` that every later template extends. **Note:** dashboard URL paths are `/dashboard/barangay/`, `/dashboard/lgu/`, `/dashboard/staff/` (one distinct view per role, rather than a single shared `/dashboard/` path) — simpler to test and no different in user-facing behavior, since users only ever reach these via nav links or the post-login redirect, never by typing the path.

- [ ] **Step 1: Write the branded stylesheet**

Create `gardens/static/gardens/css/style.css`:

```css
:root {
    --charcoal-green: #3F4A3D;
    --coral: #F2836B;
    --gold: #F0A83C;
    --sage: #A8AE8C;
    --cream: #F0E6DA;
    --text-dark: #2A2A28;
}

* { box-sizing: border-box; }

body {
    margin: 0;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Arial, sans-serif;
    background: var(--cream);
    color: var(--text-dark);
    line-height: 1.5;
}

.site-header { background: var(--charcoal-green); color: var(--cream); padding: 0.75rem 1rem; }
.site-header__inner { display: flex; align-items: baseline; gap: 0.5rem; }
.logo-wordmark { font-weight: 700; font-style: italic; color: var(--coral); font-size: 1.25rem; }
.app-name { font-size: 0.9rem; opacity: 0.85; }

.site-nav { display: flex; flex-wrap: wrap; align-items: center; gap: 0.75rem; margin-top: 0.5rem; }
.site-nav a, .site-nav button {
    color: var(--cream); text-decoration: none; background: none; border: none;
    font: inherit; padding: 0.4rem 0.6rem; border-radius: 0.3rem; cursor: pointer;
}
.site-nav a:hover, .site-nav button:hover { background: rgba(255, 255, 255, 0.15); }
.logout-form { margin: 0; }

.site-main { max-width: 640px; margin: 0 auto; padding: 1rem; }

.site-footer {
    max-width: 640px; margin: 2rem auto 0; padding: 1rem;
    font-size: 0.8rem; color: var(--text-dark); border-top: 1px solid var(--sage);
}
.site-footer__logo { color: var(--coral); font-weight: 700; font-style: italic; margin-bottom: 0.25rem; }
.site-footer__legal { opacity: 0.7; }

.messages { list-style: none; padding: 0; }
.message { padding: 0.6rem 0.8rem; border-radius: 0.3rem; margin-bottom: 0.75rem; }
.message--success { background: var(--sage); color: var(--charcoal-green); }
.message--error { background: #E8A0A0; color: #5A1F1F; }

.card { background: #fff; border-radius: 0.5rem; padding: 1rem; margin-bottom: 1rem; box-shadow: 0 1px 3px rgba(0, 0, 0, 0.08); }

.section-band {
    background: var(--sage); color: var(--charcoal-green); font-weight: 700;
    text-transform: uppercase; letter-spacing: 0.03em; padding: 0.5rem 0.75rem;
    border-radius: 0.3rem; margin: 1.5rem 0 0.75rem; font-size: 0.85rem;
}

.badge { display: inline-block; padding: 0.2rem 0.6rem; border-radius: 1rem; font-size: 0.75rem; font-weight: 600; }
.badge--thriving { background: #CFE8D8; color: #1F5D34; }
.badge--at_risk { background: #FBE3B8; color: #8A5A00; }
.badge--inactive { background: #E3E3E0; color: #6B6B66; }
.badge--new { background: #D9E6F2; color: #2A5580; }

form p { margin: 0 0 0.9rem; display: flex; flex-direction: column; gap: 0.25rem; }
label { font-weight: 600; font-size: 0.9rem; }
input, select, textarea { padding: 0.6rem; border: 1px solid #ccc; border-radius: 0.3rem; font-size: 1rem; width: 100%; }

.btn {
    display: inline-block; background: var(--coral); color: #fff; border: none;
    padding: 0.6rem 1.1rem; border-radius: 0.4rem; font-size: 1rem; font-weight: 600;
    text-decoration: none; cursor: pointer;
}
.btn:hover { opacity: 0.9; }
.btn--secondary { background: var(--sage); color: var(--charcoal-green); }

.stat-grid { display: flex; flex-wrap: wrap; gap: 0.75rem; }
.stat-tile { background: #fff; border-radius: 0.5rem; padding: 0.75rem 1rem; flex: 1 1 120px; box-shadow: 0 1px 3px rgba(0, 0, 0, 0.08); }
.stat-tile__value { font-size: 1.5rem; font-weight: 700; color: var(--charcoal-green); }
.stat-tile__label { font-size: 0.8rem; color: #6B6B66; }

.bar-row { display: flex; align-items: center; gap: 0.5rem; margin-bottom: 0.5rem; }
.bar-label { flex: 0 0 90px; font-size: 0.85rem; }
.bar-track { flex: 1; background: #EDEDE8; border-radius: 0.3rem; height: 0.9rem; overflow: hidden; }
.bar-fill { background: var(--coral); height: 100%; }
.bar-value { flex: 0 0 70px; font-size: 0.85rem; text-align: right; }

table { width: 100%; border-collapse: collapse; margin-bottom: 1rem; }
th, td { text-align: left; padding: 0.5rem; border-bottom: 1px solid #E3E3E0; font-size: 0.9rem; }
```

- [ ] **Step 2: Write the base template**

Create `gardens/templates/gardens/base.html`:

```html
{% load static %}
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{% block title %}CareforAll Garden Tracker{% endblock %}</title>
    <link rel="stylesheet" href="{% static 'gardens/css/style.css' %}">
</head>
<body>
    <header class="site-header">
        <div class="site-header__inner">
            <span class="logo-wordmark">careforAll</span>
            <span class="app-name">Garden Tracker</span>
        </div>
        {% if user.is_authenticated %}
        <nav class="site-nav">
            {% if user.role == "barangay" %}
                <a href="{% url 'dashboard_barangay' %}">Dashboard</a>
            {% elif user.role == "lgu" %}
                <a href="{% url 'dashboard_lgu' %}">Dashboard</a>
            {% elif user.role == "staff" %}
                <a href="{% url 'dashboard_staff' %}">Dashboard</a>
            {% endif %}
            <form method="post" action="{% url 'logout' %}" class="logout-form">
                {% csrf_token %}
                <button type="submit">Log out</button>
            </form>
        </nav>
        {% endif %}
    </header>

    <main class="site-main">
        {% if messages %}
            <ul class="messages">
                {% for message in messages %}
                    <li class="message message--{{ message.tags }}">{{ message }}</li>
                {% endfor %}
            </ul>
        {% endif %}
        {% block content %}{% endblock %}
    </main>

    <footer class="site-footer">
        <p class="site-footer__logo">careforAll</p>
        <p>careforallphilippines@gmail.com &middot; Instagram @careforallph</p>
        <p class="site-footer__legal">CareforAll Foundation Inc. SEC Registered in the Philippines</p>
    </footer>
</body>
</html>
```

Note: each role's nav block above only has its "Dashboard" link for now, since only the dashboard URLs exist at this point in the build. Tasks 7, 12, 14, 16, and 18 each modify one of these `{% if %}`/`{% elif %}` branches directly (a plain string replacement, shown in that task's own steps) to add one more link once its URL exists — no template block-inheritance indirection needed, since `base.html` is the leaf template for navigation, not itself extended by another nav layer.

The header's `<span class="logo-wordmark">careforAll</span>` is a CSS-styled text wordmark, not an image file — no logo PNG/SVG was exported from the brand book PDF into the repo. If/when an actual logo asset is added, drop it at `gardens/static/gardens/img/logo.png` and swap the `<span>` for an `<img>` tag; the CSS class can stay as a styling hook either way.

- [ ] **Step 3: Write the auth views**

Create `gardens/views/__init__.py` (empty file).

Create `gardens/views/auth.py`:

```python
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render

from gardens.models import User

_DASHBOARD_URL_NAMES = {
    User.ROLE_BARANGAY: "dashboard_barangay",
    User.ROLE_LGU: "dashboard_lgu",
    User.ROLE_STAFF: "dashboard_staff",
}


def login_view(request):
    error = None
    if request.method == "POST":
        username = request.POST.get("username", "")
        password = request.POST.get("password", "")
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            return redirect(_DASHBOARD_URL_NAMES[user.role])
        error = "Incorrect username or password."
    return render(request, "gardens/login.html", {"error": error})


@login_required
def logout_view(request):
    if request.method == "POST":
        logout(request)
        return redirect("login")
    return redirect("root")


def root_view(request):
    if not request.user.is_authenticated:
        return redirect("login")
    return redirect(_DASHBOARD_URL_NAMES[request.user.role])
```

- [ ] **Step 4: Write the stub dashboard views**

Create `gardens/views/dashboards.py`:

```python
from django.shortcuts import render

from gardens.permissions import barangay_required, lgu_required, staff_required


@barangay_required
def dashboard_barangay(request):
    return render(request, "gardens/dashboard_barangay.html", {})


@lgu_required
def dashboard_lgu(request):
    return render(request, "gardens/dashboard_lgu.html", {})


@staff_required
def dashboard_staff(request):
    return render(request, "gardens/dashboard_staff.html", {})
```

(These bodies are replaced with real aggregation logic in Tasks 14, 16, and 20 — same file, same function names, so nothing that depends on them changes.)

- [ ] **Step 5: Write templates**

Create `gardens/templates/gardens/login.html`:

```html
{% extends "gardens/base.html" %}
{% block title %}Log in – CareforAll Garden Tracker{% endblock %}
{% block content %}
<div class="card">
    <h1>Log in</h1>
    {% if error %}<p class="message message--error">{{ error }}</p>{% endif %}
    <form method="post">
        {% csrf_token %}
        <p>
            <label for="id_username">Username</label>
            <input type="text" id="id_username" name="username" required autofocus>
        </p>
        <p>
            <label for="id_password">Password</label>
            <input type="password" id="id_password" name="password" required>
        </p>
        <button class="btn" type="submit">Log in</button>
    </form>
</div>
{% endblock %}
```

Create `gardens/templates/gardens/dashboard_barangay.html`:

```html
{% extends "gardens/base.html" %}
{% block title %}Dashboard – CareforAll Garden Tracker{% endblock %}
{% block content %}
<h1>Garden Lead Dashboard</h1>
<p>Coming soon.</p>
{% endblock %}
```

Create `gardens/templates/gardens/dashboard_lgu.html`:

```html
{% extends "gardens/base.html" %}
{% block title %}Dashboard – CareforAll Garden Tracker{% endblock %}
{% block content %}
<h1>LGU Official Dashboard</h1>
<p>Coming soon.</p>
{% endblock %}
```

Create `gardens/templates/gardens/dashboard_staff.html`:

```html
{% extends "gardens/base.html" %}
{% block title %}Dashboard – CareforAll Garden Tracker{% endblock %}
{% block content %}
<h1>CareforAll Staff Dashboard</h1>
<p>Coming soon.</p>
{% endblock %}
```

- [ ] **Step 6: Wire up URLs**

Create `gardens/urls.py`:

```python
from django.urls import path

from gardens.views import auth, dashboards

urlpatterns = [
    path("", auth.root_view, name="root"),
    path("login/", auth.login_view, name="login"),
    path("logout/", auth.logout_view, name="logout"),
    path("dashboard/barangay/", dashboards.dashboard_barangay, name="dashboard_barangay"),
    path("dashboard/lgu/", dashboards.dashboard_lgu, name="dashboard_lgu"),
    path("dashboard/staff/", dashboards.dashboard_staff, name="dashboard_staff"),
]
```

Modify `careforall_garden/urls.py` to:

```python
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("gardens.urls")),
]
```

- [ ] **Step 7: Set LOGIN_URL**

In `careforall_garden/settings.py`, add:

```python
LOGIN_URL = "login"
```

This changes the redirect target for every `@login_required`/role-decorated view (Task 5) from Django's default `/accounts/login/` to our real `/login/` page.

- [ ] **Step 8: Write the failing tests, then verify against the implementation**

Create `gardens/tests/test_auth_views.py`:

```python
from django.test import TestCase
from django.urls import reverse

from gardens.models import User


class LoginViewTests(TestCase):
    def setUp(self):
        self.garden_lead = User.objects.create_user(username="lead1", password="pass12345", role=User.ROLE_BARANGAY)
        self.lgu_official = User.objects.create_user(username="lgu1", password="pass12345", role=User.ROLE_LGU)
        self.staff = User.objects.create_user(username="staff1", password="pass12345", role=User.ROLE_STAFF)

    def test_login_page_renders(self):
        response = self.client.get(reverse("login"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Log in")

    def test_garden_lead_login_redirects_to_barangay_dashboard(self):
        response = self.client.post(reverse("login"), {"username": "lead1", "password": "pass12345"})
        self.assertRedirects(response, reverse("dashboard_barangay"))

    def test_lgu_official_login_redirects_to_lgu_dashboard(self):
        response = self.client.post(reverse("login"), {"username": "lgu1", "password": "pass12345"})
        self.assertRedirects(response, reverse("dashboard_lgu"))

    def test_staff_login_redirects_to_staff_dashboard(self):
        response = self.client.post(reverse("login"), {"username": "staff1", "password": "pass12345"})
        self.assertRedirects(response, reverse("dashboard_staff"))

    def test_invalid_credentials_shows_error_and_does_not_log_in(self):
        response = self.client.post(reverse("login"), {"username": "lead1", "password": "wrongpass"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Incorrect username or password.")
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_logout_clears_session(self):
        self.client.login(username="lead1", password="pass12345")
        response = self.client.post(reverse("logout"))
        self.assertRedirects(response, reverse("login"))
        self.assertNotIn("_auth_user_id", self.client.session)


class RootViewTests(TestCase):
    def setUp(self):
        self.garden_lead = User.objects.create_user(username="lead1", password="pass12345", role=User.ROLE_BARANGAY)

    def test_unauthenticated_root_redirects_to_login(self):
        response = self.client.get(reverse("root"))
        self.assertRedirects(response, reverse("login"))

    def test_authenticated_root_redirects_to_own_dashboard(self):
        self.client.login(username="lead1", password="pass12345")
        response = self.client.get(reverse("root"))
        self.assertRedirects(response, reverse("dashboard_barangay"))
```

Run: `python manage.py test gardens.tests.test_auth_views -v 2`
Expected: `OK` with 8 tests passing.

- [ ] **Step 9: Commit**

```bash
git add gardens/views gardens/urls.py careforall_garden/urls.py careforall_garden/settings.py gardens/templates gardens/static gardens/tests/test_auth_views.py
git commit -m "feat: add branded base template, login/logout, and stub dashboards"
```

---

## Task 7: Garden Lead — garden list, create, and detail views

**Files:**
- Create: `gardens/forms.py`
- Create: `gardens/views/garden.py`
- Modify: `gardens/urls.py` (append)
- Modify: `gardens/templates/gardens/base.html` (override `nav_extra` block for `barangay` role)
- Create: `gardens/templates/gardens/garden_list.html`, `gardens/templates/gardens/garden_form.html`, `gardens/templates/gardens/garden_detail.html`
- Create: `gardens/tests/test_garden_lead_views.py`

**Interfaces:**
- Consumes: `gardens.permissions.barangay_required` (Task 5), `gardens.status.compute_garden_status` (Task 4), `gardens.models.GardenSite/User` (Tasks 1–2)
- Produces: named URLs `garden_list`, `garden_new`, `garden_detail` (shared by Garden Lead, LGU Official, and Staff — permission logic branches internally by role); `GardenSiteForm`. Tasks 8–11 (log forms) modify `garden_detail.html` to add their "+ Add" buttons; Task 14 (LGU) and Task 17 (Staff) reuse `garden_detail` with their own scoping branch already included here.

- [ ] **Step 1: Write the forms module**

Create `gardens/forms.py`:

```python
from django import forms

from gardens.models import GardenSite


class GardenSiteForm(forms.ModelForm):
    class Meta:
        model = GardenSite
        fields = ["name", "location_description", "land_area_sqm", "status"]
```

- [ ] **Step 2: Write the failing tests**

Create `gardens/tests/test_garden_lead_views.py`:

```python
from django.test import TestCase
from django.urls import reverse

from gardens.models import LGU, Barangay, GardenSite, User


class GardenLeadViewsTests(TestCase):
    def setUp(self):
        self.lgu = LGU.objects.create(name="Valenzuela City")
        self.barangay = Barangay.objects.create(
            name="Balangkas", city_municipality="Valenzuela City", province="Metro Manila", lgu=self.lgu
        )
        self.other_barangay = Barangay.objects.create(
            name="Other Barangay", city_municipality="Valenzuela City", province="Metro Manila", lgu=self.lgu
        )
        self.garden = GardenSite.objects.create(barangay=self.barangay, name="MRF Balangkas Garden")
        self.other_garden = GardenSite.objects.create(barangay=self.other_barangay, name="Other Garden")

        User.objects.create_user(username="lead1", password="pass12345", role=User.ROLE_BARANGAY, barangay=self.barangay)
        User.objects.create_user(username="lgu1", password="pass12345", role=User.ROLE_LGU, lgu=self.lgu)
        self.client.login(username="lead1", password="pass12345")

    def test_garden_list_only_shows_own_barangay_gardens(self):
        response = self.client.get(reverse("garden_list"))
        self.assertContains(response, "MRF Balangkas Garden")
        self.assertNotContains(response, "Other Garden")

    def test_garden_new_creates_garden_scoped_to_own_barangay(self):
        response = self.client.post(
            reverse("garden_new"), {"name": "New Garden", "location_description": "", "status": "active"}
        )
        garden = GardenSite.objects.get(name="New Garden")
        self.assertEqual(garden.barangay, self.barangay)
        self.assertRedirects(response, reverse("garden_detail", args=[garden.pk]))

    def test_garden_detail_accessible_for_own_barangay(self):
        response = self.client.get(reverse("garden_detail", args=[self.garden.pk]))
        self.assertEqual(response.status_code, 200)

    def test_garden_detail_404_for_other_barangays_garden(self):
        response = self.client.get(reverse("garden_detail", args=[self.other_garden.pk]))
        self.assertEqual(response.status_code, 404)

    def test_lgu_official_cannot_reach_garden_new(self):
        self.client.logout()
        self.client.login(username="lgu1", password="pass12345")
        response = self.client.post(reverse("garden_new"), {"name": "X", "status": "active"})
        self.assertEqual(response.status_code, 403)

    def test_unauthenticated_redirects_to_login(self):
        self.client.logout()
        response = self.client.get(reverse("garden_list"))
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.url.startswith(reverse("login")))
```

- [ ] **Step 3: Run tests to verify they fail**

Run: `python manage.py test gardens.tests.test_garden_lead_views -v 2`
Expected: FAIL with `ModuleNotFoundError: No module named 'gardens.views.garden'` (or `NoReverseMatch` once views exist but URLs don't yet — proceed to Steps 4–6 together, then re-run).

- [ ] **Step 4: Write the views**

Create `gardens/views/garden.py`:

```python
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render

from gardens.forms import GardenSiteForm
from gardens.models import GardenSite, SimpleIssue, User
from gardens.permissions import barangay_required
from gardens.status import compute_garden_status


@barangay_required
def garden_list(request):
    gardens = GardenSite.objects.filter(barangay=request.user.barangay).order_by("name")
    gardens_with_status = [(g, compute_garden_status(g)) for g in gardens]
    return render(request, "gardens/garden_list.html", {"gardens_with_status": gardens_with_status})


@barangay_required
def garden_new(request):
    if request.method == "POST":
        form = GardenSiteForm(request.POST)
        if form.is_valid():
            garden = form.save(commit=False)
            garden.barangay = request.user.barangay
            garden.save()
            messages.success(request, f'"{garden.name}" was added.')
            return redirect("garden_detail", pk=garden.pk)
    else:
        form = GardenSiteForm()
    return render(request, "gardens/garden_form.html", {"form": form})


@login_required
def garden_detail(request, pk):
    if request.user.role == User.ROLE_BARANGAY:
        garden = get_object_or_404(GardenSite, pk=pk, barangay=request.user.barangay)
    elif request.user.role == User.ROLE_LGU:
        garden = get_object_or_404(GardenSite, pk=pk, barangay__lgu=request.user.lgu)
    else:
        garden = get_object_or_404(GardenSite, pk=pk)

    context = {
        "garden": garden,
        "computed_status": compute_garden_status(garden),
        "planting_logs": garden.planting_logs.order_by("-date_planted")[:5],
        "harvest_logs": garden.harvest_logs.order_by("-harvest_date")[:5],
        "participation_logs": garden.participation_logs.order_by("-date")[:5],
        "open_issues": garden.issues.filter(status=SimpleIssue.STATUS_OPEN).order_by("-date"),
        # Log-creation buttons are Garden Lead-only: staff manage barangay/garden
        # *setup* (Task 17) but not day-to-day logging, and the log-creation
        # views (Tasks 8–11) are gated to role=barangay only — showing these
        # buttons to staff would 403 when clicked.
        "can_edit": request.user.role == User.ROLE_BARANGAY,
    }
    return render(request, "gardens/garden_detail.html", context)
```

- [ ] **Step 5: Wire up URLs**

Append to `gardens/urls.py` imports and `urlpatterns`:

```python
from gardens.views import auth, dashboards, garden

urlpatterns = [
    path("", auth.root_view, name="root"),
    path("login/", auth.login_view, name="login"),
    path("logout/", auth.logout_view, name="logout"),
    path("dashboard/barangay/", dashboards.dashboard_barangay, name="dashboard_barangay"),
    path("dashboard/lgu/", dashboards.dashboard_lgu, name="dashboard_lgu"),
    path("dashboard/staff/", dashboards.dashboard_staff, name="dashboard_staff"),
    path("gardens/", garden.garden_list, name="garden_list"),
    path("gardens/new/", garden.garden_new, name="garden_new"),
    path("gardens/<int:pk>/", garden.garden_detail, name="garden_detail"),
]
```

- [ ] **Step 6: Write templates**

Create `gardens/templates/gardens/garden_list.html`:

```html
{% extends "gardens/base.html" %}
{% block title %}Gardens – CareforAll Garden Tracker{% endblock %}
{% block content %}
<h1>Your Gardens</h1>
<a class="btn" href="{% url 'garden_new' %}">+ Add new garden</a>
{% for garden, status in gardens_with_status %}
<div class="card">
    <a href="{% url 'garden_detail' pk=garden.pk %}"><strong>{{ garden.name }}</strong></a>
    <span class="badge badge--{{ status }}">{{ status }}</span>
</div>
{% empty %}
<p>No garden sites yet.</p>
{% endfor %}
{% endblock %}
```

Create `gardens/templates/gardens/garden_form.html`:

```html
{% extends "gardens/base.html" %}
{% block title %}Add Garden – CareforAll Garden Tracker{% endblock %}
{% block content %}
<h1>Add a garden site</h1>
<form method="post">
    {% csrf_token %}
    {{ form.as_p }}
    <button class="btn" type="submit">Save</button>
</form>
{% endblock %}
```

Create `gardens/templates/gardens/garden_detail.html`:

```html
{% extends "gardens/base.html" %}
{% block title %}{{ garden.name }} – CareforAll Garden Tracker{% endblock %}
{% block content %}
<h1>{{ garden.name }} <span class="badge badge--{{ computed_status }}">{{ computed_status }}</span></h1>
<p>{{ garden.location_description }}</p>
<p>Operational status: {{ garden.get_status_display }}</p>
{% if garden.land_area_sqm %}<p>Land area: {{ garden.land_area_sqm }} sqm</p>{% endif %}

<div class="section-band">Recent plantings</div>
{% for log in planting_logs %}
<div class="card">{{ log.crop_name }} — planted {{ log.date_planted }}</div>
{% empty %}<p>No planting logs yet.</p>{% endfor %}

<div class="section-band">Recent harvests</div>
{% for log in harvest_logs %}
<div class="card">{{ log.crop_name }} — {{ log.quantity_kg }} kg on {{ log.harvest_date }} ({{ log.get_use_case_display }})</div>
{% empty %}<p>No harvest logs yet.</p>{% endfor %}

<div class="section-band">Recent activity</div>
{% for log in participation_logs %}
<div class="card">{{ log.get_activity_type_display }} on {{ log.date }} — {{ log.num_people_involved }} people</div>
{% empty %}<p>No participation logs yet.</p>{% endfor %}

<div class="section-band">Open issues</div>
{% for issue in open_issues %}
<div class="card">{{ issue.get_issue_type_display }} ({{ issue.get_severity_display }}) reported {{ issue.date }}</div>
{% empty %}<p>No open issues.</p>{% endfor %}
{% endblock %}
```

- [ ] **Step 7: Add Garden Lead nav link**

Modify `gardens/templates/gardens/base.html` — replace this line:

```html
            {% if user.role == "barangay" %}
                <a href="{% url 'dashboard_barangay' %}">Dashboard</a>
            {% elif user.role == "lgu" %}
```

with:

```html
            {% if user.role == "barangay" %}
                <a href="{% url 'dashboard_barangay' %}">Dashboard</a>
                <a href="{% url 'garden_list' %}">Gardens</a>
            {% elif user.role == "lgu" %}
```

- [ ] **Step 8: Run tests, verify pass**

Run: `python manage.py test gardens.tests.test_garden_lead_views -v 2`
Expected: `OK` with 6 tests passing.

- [ ] **Step 9: Commit**

```bash
git add gardens/forms.py gardens/views/garden.py gardens/urls.py gardens/templates gardens/tests/test_garden_lead_views.py
git commit -m "feat: add Garden Lead garden list, create, and detail views"
```

---

## Task 8: Planting log form

**Files:**
- Modify: `gardens/forms.py` (append `PlantingLogForm`)
- Create: `gardens/views/logs.py`
- Modify: `gardens/urls.py` (append)
- Modify: `gardens/templates/gardens/garden_detail.html` (add "+ Log planting" button)
- Create: `gardens/templates/gardens/log_form.html` (generic — reused as-is by Tasks 9–11)
- Create: `gardens/tests/test_planting_log_views.py`

**Interfaces:**
- Consumes: `gardens.permissions.barangay_required` (Task 5), `gardens.models.GardenSite/PlantingLog` (Tasks 2–3)
- Produces: named URL `planting_new`; `gardens/templates/gardens/log_form.html`, a generic form template Tasks 9–11 reuse without modification (only their own view/form/urls differ).

- [ ] **Step 1: Write the failing tests**

Create `gardens/tests/test_planting_log_views.py`:

```python
from datetime import date

from django.test import TestCase
from django.urls import reverse

from gardens.models import LGU, Barangay, GardenSite, User


class PlantingLogViewTests(TestCase):
    def setUp(self):
        lgu = LGU.objects.create(name="Valenzuela City")
        self.barangay = Barangay.objects.create(
            name="Balangkas", city_municipality="Valenzuela City", province="Metro Manila", lgu=lgu
        )
        other_barangay = Barangay.objects.create(
            name="Other Barangay", city_municipality="Valenzuela City", province="Metro Manila", lgu=lgu
        )
        self.garden = GardenSite.objects.create(barangay=self.barangay, name="MRF Balangkas Garden")
        self.other_garden = GardenSite.objects.create(barangay=other_barangay, name="Other Garden")
        User.objects.create_user(username="lead1", password="pass12345", role=User.ROLE_BARANGAY, barangay=self.barangay)
        self.client.login(username="lead1", password="pass12345")

    def test_creates_planting_log_for_own_garden(self):
        response = self.client.post(
            reverse("planting_new", args=[self.garden.pk]),
            {"crop_name": "Pechay", "date_planted": date(2026, 7, 1), "notes": ""},
        )
        self.assertRedirects(response, reverse("garden_detail", args=[self.garden.pk]))
        self.assertEqual(self.garden.planting_logs.count(), 1)
        self.assertEqual(self.garden.planting_logs.first().crop_name, "Pechay")

    def test_cannot_log_planting_for_other_barangays_garden(self):
        response = self.client.post(
            reverse("planting_new", args=[self.other_garden.pk]),
            {"crop_name": "Pechay", "date_planted": date(2026, 7, 1), "notes": ""},
        )
        self.assertEqual(response.status_code, 404)

    def test_form_renders(self):
        response = self.client.get(reverse("planting_new", args=[self.garden.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Log a planting")
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python manage.py test gardens.tests.test_planting_log_views -v 2`
Expected: FAIL with `NoReverseMatch` for `planting_new`.

- [ ] **Step 3: Add the form**

Append to `gardens/forms.py`:

```python
from gardens.models import PlantingLog


class PlantingLogForm(forms.ModelForm):
    class Meta:
        model = PlantingLog
        fields = ["crop_name", "date_planted", "notes"]
        widgets = {"date_planted": forms.DateInput(attrs={"type": "date"})}
```

(Merge the `from gardens.models import ...` line with the existing one at the top of the file rather than adding a duplicate import.)

- [ ] **Step 4: Write the view**

Create `gardens/views/logs.py`:

```python
from datetime import date

from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render

from gardens.forms import PlantingLogForm
from gardens.models import GardenSite
from gardens.permissions import barangay_required


@barangay_required
def planting_new(request, garden_pk):
    garden = get_object_or_404(GardenSite, pk=garden_pk, barangay=request.user.barangay)
    if request.method == "POST":
        form = PlantingLogForm(request.POST)
        if form.is_valid():
            log = form.save(commit=False)
            log.garden_site = garden
            log.save()
            messages.success(request, f"Logged planting: {log.crop_name}.")
            return redirect("garden_detail", pk=garden.pk)
    else:
        form = PlantingLogForm(initial={"date_planted": date.today()})
    return render(request, "gardens/log_form.html", {"form": form, "garden": garden, "title": "Log a planting"})
```

- [ ] **Step 5: Wire up the URL**

Append to `gardens/urls.py` (import `logs` alongside the existing imports, add path):

```python
from gardens.views import auth, dashboards, garden, logs

# ...(existing paths unchanged, then add:)
    path("gardens/<int:garden_pk>/planting/new/", logs.planting_new, name="planting_new"),
```

- [ ] **Step 6: Write the generic log form template**

Create `gardens/templates/gardens/log_form.html`:

```html
{% extends "gardens/base.html" %}
{% block title %}{{ title }} – CareforAll Garden Tracker{% endblock %}
{% block content %}
<h1>{{ title }}</h1>
<p>Garden: {{ garden.name }}</p>
<form method="post">
    {% csrf_token %}
    {{ form.as_p }}
    <button class="btn" type="submit">Save</button>
</form>
{% endblock %}
```

- [ ] **Step 7: Add the "+ Log planting" button**

Modify `gardens/templates/gardens/garden_detail.html` — replace:

```html
<div class="section-band">Recent plantings</div>
{% for log in planting_logs %}
```

with:

```html
<div class="section-band">Recent plantings</div>
{% if can_edit %}<a class="btn" href="{% url 'planting_new' garden_pk=garden.pk %}">+ Log planting</a>{% endif %}
{% for log in planting_logs %}
```

- [ ] **Step 8: Run tests, verify pass**

Run: `python manage.py test gardens.tests.test_planting_log_views -v 2`
Expected: `OK` with 3 tests passing.

- [ ] **Step 9: Commit**

```bash
git add gardens/forms.py gardens/views/logs.py gardens/urls.py gardens/templates gardens/tests/test_planting_log_views.py
git commit -m "feat: add planting log form"
```

---

## Task 9: Harvest log form

**Files:**
- Modify: `gardens/forms.py` (append `HarvestLogForm`)
- Modify: `gardens/views/logs.py` (append `harvest_new`)
- Modify: `gardens/urls.py` (append)
- Modify: `gardens/templates/gardens/garden_detail.html` (add "+ Log harvest" button)
- Create: `gardens/tests/test_harvest_log_views.py`

**Interfaces:**
- Consumes: same as Task 8, plus `gardens.models.HarvestLog` (Task 3), reuses `gardens/templates/gardens/log_form.html` (Task 8) unmodified.
- Produces: named URL `harvest_new`.

- [ ] **Step 1: Write the failing tests**

Create `gardens/tests/test_harvest_log_views.py`:

```python
from datetime import date
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse

from gardens.models import LGU, Barangay, GardenSite, HarvestLog, User


class HarvestLogViewTests(TestCase):
    def setUp(self):
        lgu = LGU.objects.create(name="Valenzuela City")
        self.barangay = Barangay.objects.create(
            name="Balangkas", city_municipality="Valenzuela City", province="Metro Manila", lgu=lgu
        )
        self.garden = GardenSite.objects.create(barangay=self.barangay, name="MRF Balangkas Garden")
        User.objects.create_user(username="lead1", password="pass12345", role=User.ROLE_BARANGAY, barangay=self.barangay)
        self.client.login(username="lead1", password="pass12345")

    def test_creates_harvest_log(self):
        response = self.client.post(
            reverse("harvest_new", args=[self.garden.pk]),
            {
                "crop_name": "Pechay", "harvest_date": date(2026, 7, 1), "quantity_kg": "5.5",
                "use_case": HarvestLog.USE_HOUSEHOLD_CONSUMPTION, "notes": "",
            },
        )
        self.assertRedirects(response, reverse("garden_detail", args=[self.garden.pk]))
        log = self.garden.harvest_logs.get()
        self.assertEqual(log.quantity_kg, Decimal("5.5"))
        self.assertEqual(log.use_case, HarvestLog.USE_HOUSEHOLD_CONSUMPTION)

    def test_form_renders(self):
        response = self.client.get(reverse("harvest_new", args=[self.garden.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Log a harvest")
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python manage.py test gardens.tests.test_harvest_log_views -v 2`
Expected: FAIL with `NoReverseMatch` for `harvest_new`.

- [ ] **Step 3: Add the form**

Append to `gardens/forms.py` (merge the model import with the existing import line):

```python
from gardens.models import HarvestLog


class HarvestLogForm(forms.ModelForm):
    class Meta:
        model = HarvestLog
        fields = ["crop_name", "harvest_date", "quantity_kg", "use_case", "notes"]
        widgets = {"harvest_date": forms.DateInput(attrs={"type": "date"})}
```

- [ ] **Step 4: Add the view**

Append to `gardens/views/logs.py` (merge the form import with the existing import line):

```python
from gardens.forms import HarvestLogForm


@barangay_required
def harvest_new(request, garden_pk):
    garden = get_object_or_404(GardenSite, pk=garden_pk, barangay=request.user.barangay)
    if request.method == "POST":
        form = HarvestLogForm(request.POST)
        if form.is_valid():
            log = form.save(commit=False)
            log.garden_site = garden
            log.save()
            messages.success(request, f"Logged harvest: {log.crop_name}.")
            return redirect("garden_detail", pk=garden.pk)
    else:
        form = HarvestLogForm(initial={"harvest_date": date.today()})
    return render(request, "gardens/log_form.html", {"form": form, "garden": garden, "title": "Log a harvest"})
```

- [ ] **Step 5: Wire up the URL**

Append to `gardens/urls.py` `urlpatterns`:

```python
    path("gardens/<int:garden_pk>/harvest/new/", logs.harvest_new, name="harvest_new"),
```

- [ ] **Step 6: Add the "+ Log harvest" button**

Modify `gardens/templates/gardens/garden_detail.html` — replace:

```html
<div class="section-band">Recent harvests</div>
{% for log in harvest_logs %}
```

with:

```html
<div class="section-band">Recent harvests</div>
{% if can_edit %}<a class="btn" href="{% url 'harvest_new' garden_pk=garden.pk %}">+ Log harvest</a>{% endif %}
{% for log in harvest_logs %}
```

- [ ] **Step 7: Run tests, verify pass**

Run: `python manage.py test gardens.tests.test_harvest_log_views -v 2`
Expected: `OK` with 2 tests passing.

- [ ] **Step 8: Commit**

```bash
git add gardens/forms.py gardens/views/logs.py gardens/urls.py gardens/templates gardens/tests/test_harvest_log_views.py
git commit -m "feat: add harvest log form"
```

---

## Task 10: Participation log form

**Files:**
- Modify: `gardens/forms.py` (append `ParticipationLogForm`)
- Modify: `gardens/views/logs.py` (append `participation_new`)
- Modify: `gardens/urls.py` (append)
- Modify: `gardens/templates/gardens/garden_detail.html` (add "+ Log activity" button)
- Create: `gardens/tests/test_participation_log_views.py`

**Interfaces:**
- Consumes: same as Task 8, plus `gardens.models.ParticipationLog` (Task 3).
- Produces: named URL `participation_new`.

- [ ] **Step 1: Write the failing tests**

Create `gardens/tests/test_participation_log_views.py`:

```python
from datetime import date

from django.test import TestCase
from django.urls import reverse

from gardens.models import LGU, Barangay, GardenSite, ParticipationLog, User


class ParticipationLogViewTests(TestCase):
    def setUp(self):
        lgu = LGU.objects.create(name="Valenzuela City")
        self.barangay = Barangay.objects.create(
            name="Balangkas", city_municipality="Valenzuela City", province="Metro Manila", lgu=lgu
        )
        self.garden = GardenSite.objects.create(barangay=self.barangay, name="MRF Balangkas Garden")
        User.objects.create_user(username="lead1", password="pass12345", role=User.ROLE_BARANGAY, barangay=self.barangay)
        self.client.login(username="lead1", password="pass12345")

    def test_creates_participation_log(self):
        response = self.client.post(
            reverse("participation_new", args=[self.garden.pk]),
            {"date": date(2026, 7, 1), "num_people_involved": 6, "activity_type": ParticipationLog.ACTIVITY_MAINTENANCE},
        )
        self.assertRedirects(response, reverse("garden_detail", args=[self.garden.pk]))
        log = self.garden.participation_logs.get()
        self.assertEqual(log.num_people_involved, 6)

    def test_form_renders(self):
        response = self.client.get(reverse("participation_new", args=[self.garden.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Log activity")
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python manage.py test gardens.tests.test_participation_log_views -v 2`
Expected: FAIL with `NoReverseMatch` for `participation_new`.

- [ ] **Step 3: Add the form**

Append to `gardens/forms.py`:

```python
from gardens.models import ParticipationLog


class ParticipationLogForm(forms.ModelForm):
    class Meta:
        model = ParticipationLog
        fields = ["date", "activity_type", "num_people_involved"]
        widgets = {"date": forms.DateInput(attrs={"type": "date"})}
```

- [ ] **Step 4: Add the view**

Append to `gardens/views/logs.py`:

```python
from gardens.forms import ParticipationLogForm


@barangay_required
def participation_new(request, garden_pk):
    garden = get_object_or_404(GardenSite, pk=garden_pk, barangay=request.user.barangay)
    if request.method == "POST":
        form = ParticipationLogForm(request.POST)
        if form.is_valid():
            log = form.save(commit=False)
            log.garden_site = garden
            log.save()
            messages.success(request, "Logged activity.")
            return redirect("garden_detail", pk=garden.pk)
    else:
        form = ParticipationLogForm(initial={"date": date.today()})
    return render(request, "gardens/log_form.html", {"form": form, "garden": garden, "title": "Log activity"})
```

- [ ] **Step 5: Wire up the URL**

Append to `gardens/urls.py` `urlpatterns`:

```python
    path("gardens/<int:garden_pk>/participation/new/", logs.participation_new, name="participation_new"),
```

- [ ] **Step 6: Add the "+ Log activity" button**

Modify `gardens/templates/gardens/garden_detail.html` — replace:

```html
<div class="section-band">Recent activity</div>
{% for log in participation_logs %}
```

with:

```html
<div class="section-band">Recent activity</div>
{% if can_edit %}<a class="btn" href="{% url 'participation_new' garden_pk=garden.pk %}">+ Log activity</a>{% endif %}
{% for log in participation_logs %}
```

- [ ] **Step 7: Run tests, verify pass**

Run: `python manage.py test gardens.tests.test_participation_log_views -v 2`
Expected: `OK` with 2 tests passing.

- [ ] **Step 8: Commit**

```bash
git add gardens/forms.py gardens/views/logs.py gardens/urls.py gardens/templates gardens/tests/test_participation_log_views.py
git commit -m "feat: add participation log form"
```

---

## Task 11: Issue log form

**Files:**
- Modify: `gardens/forms.py` (append `SimpleIssueForm`)
- Modify: `gardens/views/logs.py` (append `issue_new`)
- Modify: `gardens/urls.py` (append)
- Modify: `gardens/templates/gardens/garden_detail.html` (add "+ Report problem" button)
- Create: `gardens/tests/test_issue_log_views.py`

**Interfaces:**
- Consumes: same as Task 8, plus `gardens.models.SimpleIssue` (Task 3).
- Produces: named URL `issue_new`.

Design note: the creation form only collects `date`, `issue_type`, `severity` (3 fields, matching the "3–5 short fields" mobile constraint) — `status` is not exposed on creation and always defaults to `SimpleIssue.STATUS_OPEN`, per `SimpleIssue`'s model default. Marking an issue resolved is out of scope for this MVP task list (not requested in the spec's screens); it can be added later as a small follow-up if needed.

- [ ] **Step 1: Write the failing tests**

Create `gardens/tests/test_issue_log_views.py`:

```python
from datetime import date

from django.test import TestCase
from django.urls import reverse

from gardens.models import LGU, Barangay, GardenSite, SimpleIssue, User


class IssueLogViewTests(TestCase):
    def setUp(self):
        lgu = LGU.objects.create(name="Valenzuela City")
        self.barangay = Barangay.objects.create(
            name="Balangkas", city_municipality="Valenzuela City", province="Metro Manila", lgu=lgu
        )
        self.garden = GardenSite.objects.create(barangay=self.barangay, name="MRF Balangkas Garden")
        User.objects.create_user(username="lead1", password="pass12345", role=User.ROLE_BARANGAY, barangay=self.barangay)
        self.client.login(username="lead1", password="pass12345")

    def test_creates_issue_defaulting_to_open(self):
        response = self.client.post(
            reverse("issue_new", args=[self.garden.pk]),
            {"date": date(2026, 7, 1), "issue_type": SimpleIssue.ISSUE_PEST, "severity": SimpleIssue.SEVERITY_HIGH},
        )
        self.assertRedirects(response, reverse("garden_detail", args=[self.garden.pk]))
        issue = self.garden.issues.get()
        self.assertEqual(issue.status, SimpleIssue.STATUS_OPEN)

    def test_form_renders(self):
        response = self.client.get(reverse("issue_new", args=[self.garden.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Report a problem")
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python manage.py test gardens.tests.test_issue_log_views -v 2`
Expected: FAIL with `NoReverseMatch` for `issue_new`.

- [ ] **Step 3: Add the form**

Append to `gardens/forms.py`:

```python
from gardens.models import SimpleIssue


class SimpleIssueForm(forms.ModelForm):
    class Meta:
        model = SimpleIssue
        fields = ["date", "issue_type", "severity"]
        widgets = {"date": forms.DateInput(attrs={"type": "date"})}
```

- [ ] **Step 4: Add the view**

Append to `gardens/views/logs.py`:

```python
from gardens.forms import SimpleIssueForm


@barangay_required
def issue_new(request, garden_pk):
    garden = get_object_or_404(GardenSite, pk=garden_pk, barangay=request.user.barangay)
    if request.method == "POST":
        form = SimpleIssueForm(request.POST)
        if form.is_valid():
            issue = form.save(commit=False)
            issue.garden_site = garden
            issue.save()
            messages.success(request, "Problem reported.")
            return redirect("garden_detail", pk=garden.pk)
    else:
        form = SimpleIssueForm(initial={"date": date.today()})
    return render(request, "gardens/log_form.html", {"form": form, "garden": garden, "title": "Report a problem"})
```

- [ ] **Step 5: Wire up the URL**

Append to `gardens/urls.py` `urlpatterns`:

```python
    path("gardens/<int:garden_pk>/issue/new/", logs.issue_new, name="issue_new"),
```

- [ ] **Step 6: Add the "+ Report problem" button**

Modify `gardens/templates/gardens/garden_detail.html` — replace:

```html
<div class="section-band">Open issues</div>
{% for issue in open_issues %}
```

with:

```html
<div class="section-band">Open issues</div>
{% if can_edit %}<a class="btn" href="{% url 'issue_new' garden_pk=garden.pk %}">+ Report problem</a>{% endif %}
{% for issue in open_issues %}
```

- [ ] **Step 7: Run tests, verify pass**

Run: `python manage.py test gardens.tests.test_issue_log_views -v 2`
Expected: `OK` with 2 tests passing.

- [ ] **Step 8: Commit**

```bash
git add gardens/forms.py gardens/views/logs.py gardens/urls.py gardens/templates gardens/tests/test_issue_log_views.py
git commit -m "feat: add issue log form"
```

---

## Task 12: Barangay profile (Garden Lead view/edit)

**Files:**
- Modify: `gardens/forms.py` (append `BarangayProfileForm`)
- Create: `gardens/views/barangay.py`
- Modify: `gardens/urls.py` (append)
- Modify: `gardens/templates/gardens/base.html` (add "Barangay Profile" nav link)
- Create: `gardens/templates/gardens/barangay_profile.html`
- Create: `gardens/tests/test_barangay_profile_views.py`

**Interfaces:**
- Consumes: `gardens.permissions.barangay_required` (Task 5), `gardens.models.Barangay` (Task 1)
- Produces: named URL `barangay_profile`. Enforces the spec's scoped-editing decision: only `contact_person`/`notes` are editable by a Garden Lead; `name`/`city_municipality`/`province`/`lgu` are staff-managed only (Task 16).

- [ ] **Step 1: Write the failing tests**

Create `gardens/tests/test_barangay_profile_views.py`:

```python
from django.test import TestCase
from django.urls import reverse

from gardens.models import LGU, Barangay, User


class BarangayProfileViewTests(TestCase):
    def setUp(self):
        self.lgu = LGU.objects.create(name="Valenzuela City")
        self.barangay = Barangay.objects.create(
            name="Balangkas", city_municipality="Valenzuela City", province="Metro Manila", lgu=self.lgu
        )
        User.objects.create_user(username="lead1", password="pass12345", role=User.ROLE_BARANGAY, barangay=self.barangay)
        self.client.login(username="lead1", password="pass12345")

    def test_profile_page_renders_barangay_details(self):
        response = self.client.get(reverse("barangay_profile"))
        self.assertContains(response, "Balangkas")
        self.assertContains(response, "Valenzuela City")

    def test_can_update_contact_person_and_notes(self):
        self.client.post(reverse("barangay_profile"), {"contact_person": "Aling Nena", "notes": "Meets every Saturday"})
        self.barangay.refresh_from_db()
        self.assertEqual(self.barangay.contact_person, "Aling Nena")
        self.assertEqual(self.barangay.notes, "Meets every Saturday")

    def test_cannot_change_name_city_province_or_lgu_via_tampered_post(self):
        other_lgu = LGU.objects.create(name="Marikina City")
        self.client.post(
            reverse("barangay_profile"),
            {
                "contact_person": "Aling Nena", "notes": "",
                "name": "Hacked Name", "city_municipality": "Hacked City",
                "province": "Hacked Province", "lgu": other_lgu.pk,
            },
        )
        self.barangay.refresh_from_db()
        self.assertEqual(self.barangay.name, "Balangkas")
        self.assertEqual(self.barangay.city_municipality, "Valenzuela City")
        self.assertEqual(self.barangay.lgu, self.lgu)
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python manage.py test gardens.tests.test_barangay_profile_views -v 2`
Expected: FAIL with `NoReverseMatch` for `barangay_profile`.

- [ ] **Step 3: Add the form**

Append to `gardens/forms.py`:

```python
class BarangayProfileForm(forms.ModelForm):
    class Meta:
        model = Barangay
        fields = ["contact_person", "notes"]
```

(Add `Barangay` to the existing `from gardens.models import ...` line.)

- [ ] **Step 4: Add the view**

Create `gardens/views/barangay.py`:

```python
from django.contrib import messages
from django.shortcuts import redirect, render

from gardens.forms import BarangayProfileForm
from gardens.permissions import barangay_required


@barangay_required
def barangay_profile(request):
    barangay = request.user.barangay
    if request.method == "POST":
        form = BarangayProfileForm(request.POST, instance=barangay)
        if form.is_valid():
            form.save()
            messages.success(request, "Barangay profile updated.")
            return redirect("barangay_profile")
    else:
        form = BarangayProfileForm(instance=barangay)
    return render(request, "gardens/barangay_profile.html", {"form": form, "barangay": barangay})
```

- [ ] **Step 5: Wire up the URL**

In `gardens/urls.py`, add `barangay` to the views import and append to `urlpatterns`:

```python
from gardens.views import auth, barangay, dashboards, garden, logs

# ...
    path("barangay/profile/", barangay.barangay_profile, name="barangay_profile"),
```

- [ ] **Step 6: Write the template**

Create `gardens/templates/gardens/barangay_profile.html`:

```html
{% extends "gardens/base.html" %}
{% block title %}Barangay Profile – CareforAll Garden Tracker{% endblock %}
{% block content %}
<h1>{{ barangay.name }}</h1>
<p>{{ barangay.city_municipality }}, {{ barangay.province }}</p>
<p>LGU: {{ barangay.lgu.name }}</p>
<form method="post">
    {% csrf_token %}
    {{ form.as_p }}
    <button class="btn" type="submit">Save</button>
</form>
{% endblock %}
```

- [ ] **Step 7: Add the nav link**

Modify `gardens/templates/gardens/base.html` — replace:

```html
            {% if user.role == "barangay" %}
                <a href="{% url 'dashboard_barangay' %}">Dashboard</a>
                <a href="{% url 'garden_list' %}">Gardens</a>
            {% elif user.role == "lgu" %}
```

with:

```html
            {% if user.role == "barangay" %}
                <a href="{% url 'dashboard_barangay' %}">Dashboard</a>
                <a href="{% url 'garden_list' %}">Gardens</a>
                <a href="{% url 'barangay_profile' %}">Barangay Profile</a>
            {% elif user.role == "lgu" %}
```

- [ ] **Step 8: Run tests, verify pass**

Run: `python manage.py test gardens.tests.test_barangay_profile_views -v 2`
Expected: `OK` with 3 tests passing.

- [ ] **Step 9: Commit**

```bash
git add gardens/forms.py gardens/views/barangay.py gardens/urls.py gardens/templates gardens/tests/test_barangay_profile_views.py
git commit -m "feat: add Garden Lead barangay profile view"
```

---

## Task 13: Garden Lead dashboard

**Files:**
- Modify: `gardens/views/dashboards.py` (replace `dashboard_barangay` body)
- Modify: `gardens/templates/gardens/dashboard_barangay.html` (replace stub content)
- Create: `gardens/tests/test_dashboards.py`

**Interfaces:**
- Consumes: `gardens.status.compute_garden_status` (Task 4), `gardens.models.GardenSite/HarvestLog/ParticipationLog` (Tasks 2–3)
- Produces: `dashboard_barangay` view context keys `active_garden_count`, `status_counts` (dict-like, keys `thriving`/`at_risk`/`inactive`/`new`), `harvest_30d`, `harvest_90d`, `top_crops` (list of `{crop_name, total, percent}`), `participation_30d` — same shape reused by Task 15 (LGU) and Task 19 (Staff) dashboards, scoped differently.

- [ ] **Step 1: Write the failing tests**

Create `gardens/tests/test_dashboards.py`:

```python
from datetime import date, timedelta

from django.test import TestCase
from django.urls import reverse

from gardens.models import LGU, Barangay, GardenSite, HarvestLog, ParticipationLog, User


class BarangayDashboardTests(TestCase):
    def setUp(self):
        lgu = LGU.objects.create(name="Valenzuela City")
        self.barangay = Barangay.objects.create(
            name="Balangkas", city_municipality="Valenzuela City", province="Metro Manila", lgu=lgu
        )
        self.garden = GardenSite.objects.create(barangay=self.barangay, name="MRF Balangkas Garden")
        User.objects.create_user(username="lead1", password="pass12345", role=User.ROLE_BARANGAY, barangay=self.barangay)
        self.client.login(username="lead1", password="pass12345")
        self.today = date.today()

    def test_dashboard_shows_active_garden_count(self):
        response = self.client.get(reverse("dashboard_barangay"))
        self.assertEqual(response.context["active_garden_count"], 1)

    def test_dashboard_sums_harvest_30_and_90_days(self):
        HarvestLog.objects.create(
            garden_site=self.garden, crop_name="Pechay", harvest_date=self.today - timedelta(days=5),
            quantity_kg=10, use_case=HarvestLog.USE_HOUSEHOLD_CONSUMPTION,
        )
        HarvestLog.objects.create(
            garden_site=self.garden, crop_name="Pechay", harvest_date=self.today - timedelta(days=100),
            quantity_kg=999, use_case=HarvestLog.USE_HOUSEHOLD_CONSUMPTION,
        )
        response = self.client.get(reverse("dashboard_barangay"))
        self.assertEqual(response.context["harvest_30d"], 10)
        self.assertEqual(response.context["harvest_90d"], 10)

    def test_dashboard_counts_participation_last_30_days(self):
        ParticipationLog.objects.create(
            garden_site=self.garden, date=self.today - timedelta(days=2), num_people_involved=5,
            activity_type=ParticipationLog.ACTIVITY_MAINTENANCE,
        )
        response = self.client.get(reverse("dashboard_barangay"))
        self.assertEqual(response.context["participation_30d"], 1)

    def test_top_crops_ordered_by_total_kg_descending(self):
        HarvestLog.objects.create(
            garden_site=self.garden, crop_name="Pechay", harvest_date=self.today, quantity_kg=3, use_case=HarvestLog.USE_SOLD
        )
        HarvestLog.objects.create(
            garden_site=self.garden, crop_name="Kangkong", harvest_date=self.today, quantity_kg=8, use_case=HarvestLog.USE_SOLD
        )
        response = self.client.get(reverse("dashboard_barangay"))
        crop_names = [c["crop_name"] for c in response.context["top_crops"]]
        self.assertEqual(crop_names, ["Kangkong", "Pechay"])
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python manage.py test gardens.tests.test_dashboards -v 2`
Expected: FAIL — `active_garden_count` (etc.) missing from context (stub view passes an empty `{}`).

- [ ] **Step 3: Implement the aggregation**

Replace the `dashboard_barangay` function body in `gardens/views/dashboards.py` (keep the other stub functions and imports as-is, just add these new imports and replace this one function):

```python
from collections import Counter
from datetime import timedelta

from django.db.models import Sum
from django.shortcuts import render
from django.utils import timezone

from gardens.models import GardenSite, HarvestLog, ParticipationLog
from gardens.permissions import barangay_required, lgu_required, staff_required
from gardens.status import compute_garden_status


@barangay_required
def dashboard_barangay(request):
    today = timezone.localdate()
    garden_sites = GardenSite.objects.filter(barangay=request.user.barangay)

    status_counts = Counter(compute_garden_status(g, today=today) for g in garden_sites)

    harvest_logs = HarvestLog.objects.filter(garden_site__in=garden_sites)
    harvest_30d = harvest_logs.filter(harvest_date__gte=today - timedelta(days=30)).aggregate(total=Sum("quantity_kg"))["total"] or 0
    harvest_90d = harvest_logs.filter(harvest_date__gte=today - timedelta(days=90)).aggregate(total=Sum("quantity_kg"))["total"] or 0

    top_crops_qs = harvest_logs.values("crop_name").annotate(total=Sum("quantity_kg")).order_by("-total")[:3]
    max_total = max((c["total"] for c in top_crops_qs), default=0)
    top_crops = [
        {"crop_name": c["crop_name"], "total": c["total"], "percent": int((c["total"] / max_total) * 100) if max_total else 0}
        for c in top_crops_qs
    ]

    participation_30d = ParticipationLog.objects.filter(
        garden_site__in=garden_sites, date__gte=today - timedelta(days=30)
    ).count()

    context = {
        "active_garden_count": garden_sites.filter(status=GardenSite.STATUS_ACTIVE).count(),
        "status_counts": status_counts,
        "harvest_30d": harvest_30d,
        "harvest_90d": harvest_90d,
        "top_crops": top_crops,
        "participation_30d": participation_30d,
    }
    return render(request, "gardens/dashboard_barangay.html", context)
```

- [ ] **Step 4: Replace the dashboard template**

Replace the contents of `gardens/templates/gardens/dashboard_barangay.html`:

```html
{% extends "gardens/base.html" %}
{% block title %}Dashboard – CareforAll Garden Tracker{% endblock %}
{% block content %}
<h1>{{ request.user.barangay.name }} Dashboard</h1>

<div class="stat-grid">
    <div class="stat-tile"><div class="stat-tile__value">{{ active_garden_count }}</div><div class="stat-tile__label">Active gardens</div></div>
    <div class="stat-tile"><div class="stat-tile__value">{{ status_counts.thriving }}</div><div class="stat-tile__label">Thriving</div></div>
    <div class="stat-tile"><div class="stat-tile__value">{{ status_counts.at_risk }}</div><div class="stat-tile__label">At risk</div></div>
    <div class="stat-tile"><div class="stat-tile__value">{{ status_counts.inactive }}</div><div class="stat-tile__label">Inactive</div></div>
</div>

<div class="section-band">Harvest (kg)</div>
<div class="stat-grid">
    <div class="stat-tile"><div class="stat-tile__value">{{ harvest_30d }}</div><div class="stat-tile__label">Last 30 days</div></div>
    <div class="stat-tile"><div class="stat-tile__value">{{ harvest_90d }}</div><div class="stat-tile__label">Last 90 days</div></div>
</div>

<div class="section-band">Top crops (by harvest kg)</div>
{% for crop in top_crops %}
<div class="bar-row">
    <span class="bar-label">{{ crop.crop_name }}</span>
    <div class="bar-track"><div class="bar-fill" style="width: {{ crop.percent }}%;"></div></div>
    <span class="bar-value">{{ crop.total }} kg</span>
</div>
{% empty %}<p>No harvests logged yet.</p>{% endfor %}

<div class="section-band">Participation</div>
<p>{{ participation_30d }} activities in the last 30 days</p>
{% endblock %}
```

- [ ] **Step 5: Run tests, verify pass**

Run: `python manage.py test gardens.tests.test_dashboards -v 2`
Expected: `OK` with 4 tests passing.

- [ ] **Step 6: Commit**

```bash
git add gardens/views/dashboards.py gardens/templates/gardens/dashboard_barangay.html gardens/tests/test_dashboards.py
git commit -m "feat: implement Garden Lead dashboard aggregations"
```

---

## Task 14: LGU Official — read-only barangay & garden views

**Files:**
- Modify: `gardens/views/barangay.py` (append `lgu_barangay_list`, `lgu_barangay_detail`)
- Modify: `gardens/urls.py` (append)
- Modify: `gardens/templates/gardens/base.html` (add "Barangays" nav link for `lgu` role)
- Create: `gardens/templates/gardens/lgu_barangay_list.html`, `gardens/templates/gardens/lgu_barangay_detail.html`
- Create: `gardens/tests/test_lgu_views.py`

**Interfaces:**
- Consumes: `gardens.permissions.lgu_required` (Task 5), `gardens.status.compute_garden_status` (Task 4), the shared `garden_detail` view's existing LGU-scoping branch (Task 7)
- Produces: named URLs `lgu_barangay_list`, `lgu_barangay_detail`.

- [ ] **Step 1: Write the failing tests**

Create `gardens/tests/test_lgu_views.py`:

```python
from django.test import TestCase
from django.urls import reverse

from gardens.models import LGU, Barangay, GardenSite, User


class LGUOfficialViewsTests(TestCase):
    def setUp(self):
        self.lgu = LGU.objects.create(name="Valenzuela City")
        other_lgu = LGU.objects.create(name="Marikina City")
        self.barangay = Barangay.objects.create(
            name="Balangkas", city_municipality="Valenzuela City", province="Metro Manila", lgu=self.lgu
        )
        self.other_lgu_barangay = Barangay.objects.create(
            name="Other LGU Barangay", city_municipality="Marikina City", province="Metro Manila", lgu=other_lgu
        )
        self.garden = GardenSite.objects.create(barangay=self.barangay, name="MRF Balangkas Garden")
        self.other_lgu_garden = GardenSite.objects.create(barangay=self.other_lgu_barangay, name="Other LGU Garden")
        User.objects.create_user(username="lgu1", password="pass12345", role=User.ROLE_LGU, lgu=self.lgu)
        self.client.login(username="lgu1", password="pass12345")

    def test_barangay_list_only_shows_own_lgu(self):
        response = self.client.get(reverse("lgu_barangay_list"))
        self.assertContains(response, "Balangkas")
        self.assertNotContains(response, "Other LGU Barangay")

    def test_barangay_detail_404_for_other_lgu(self):
        response = self.client.get(reverse("lgu_barangay_detail", args=[self.other_lgu_barangay.pk]))
        self.assertEqual(response.status_code, 404)

    def test_garden_detail_read_only_hides_add_buttons(self):
        response = self.client.get(reverse("garden_detail", args=[self.garden.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "+ Log planting")

    def test_garden_detail_404_for_garden_outside_own_lgu(self):
        response = self.client.get(reverse("garden_detail", args=[self.other_lgu_garden.pk]))
        self.assertEqual(response.status_code, 404)

    def test_cannot_post_to_planting_new(self):
        response = self.client.post(reverse("planting_new", args=[self.garden.pk]), {"crop_name": "X"})
        self.assertEqual(response.status_code, 403)
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python manage.py test gardens.tests.test_lgu_views -v 2`
Expected: FAIL with `NoReverseMatch` for `lgu_barangay_list`.

- [ ] **Step 3: Add the views**

Append to `gardens/views/barangay.py` (add these imports to the existing import block):

```python
from django.shortcuts import get_object_or_404

from gardens.models import Barangay
from gardens.permissions import lgu_required
from gardens.status import compute_garden_status


@lgu_required
def lgu_barangay_list(request):
    barangays = Barangay.objects.filter(lgu=request.user.lgu).order_by("name")
    return render(request, "gardens/lgu_barangay_list.html", {"barangays": barangays})


@lgu_required
def lgu_barangay_detail(request, pk):
    barangay = get_object_or_404(Barangay, pk=pk, lgu=request.user.lgu)
    gardens = barangay.garden_sites.order_by("name")
    gardens_with_status = [(g, compute_garden_status(g)) for g in gardens]
    return render(
        request, "gardens/lgu_barangay_detail.html", {"barangay": barangay, "gardens_with_status": gardens_with_status}
    )
```

- [ ] **Step 4: Wire up URLs**

Append to `gardens/urls.py` `urlpatterns`:

```python
    path("barangays/", barangay.lgu_barangay_list, name="lgu_barangay_list"),
    path("barangays/<int:pk>/", barangay.lgu_barangay_detail, name="lgu_barangay_detail"),
```

- [ ] **Step 5: Write templates**

Create `gardens/templates/gardens/lgu_barangay_list.html`:

```html
{% extends "gardens/base.html" %}
{% block title %}Barangays – CareforAll Garden Tracker{% endblock %}
{% block content %}
<h1>Barangays</h1>
{% for barangay in barangays %}
<div class="card">
    <a href="{% url 'lgu_barangay_detail' pk=barangay.pk %}"><strong>{{ barangay.name }}</strong></a>
    — {{ barangay.city_municipality }}
</div>
{% empty %}<p>No barangays yet.</p>{% endfor %}
{% endblock %}
```

Create `gardens/templates/gardens/lgu_barangay_detail.html`:

```html
{% extends "gardens/base.html" %}
{% block title %}{{ barangay.name }} – CareforAll Garden Tracker{% endblock %}
{% block content %}
<h1>{{ barangay.name }}</h1>
<p>{{ barangay.city_municipality }}, {{ barangay.province }}</p>
{% for garden, status in gardens_with_status %}
<div class="card">
    <a href="{% url 'garden_detail' pk=garden.pk %}"><strong>{{ garden.name }}</strong></a>
    <span class="badge badge--{{ status }}">{{ status }}</span>
</div>
{% empty %}<p>No garden sites yet.</p>{% endfor %}
{% endblock %}
```

- [ ] **Step 6: Add the nav link**

Modify `gardens/templates/gardens/base.html` — replace:

```html
            {% elif user.role == "lgu" %}
                <a href="{% url 'dashboard_lgu' %}">Dashboard</a>
            {% elif user.role == "staff" %}
```

with:

```html
            {% elif user.role == "lgu" %}
                <a href="{% url 'dashboard_lgu' %}">Dashboard</a>
                <a href="{% url 'lgu_barangay_list' %}">Barangays</a>
            {% elif user.role == "staff" %}
```

- [ ] **Step 7: Run tests, verify pass**

Run: `python manage.py test gardens.tests.test_lgu_views -v 2`
Expected: `OK` with 5 tests passing.

- [ ] **Step 8: Commit**

```bash
git add gardens/views/barangay.py gardens/urls.py gardens/templates gardens/tests/test_lgu_views.py
git commit -m "feat: add LGU Official read-only barangay and garden views"
```

---

## Task 15: LGU dashboard

**Files:**
- Modify: `gardens/views/dashboards.py` (replace `dashboard_lgu` body)
- Modify: `gardens/templates/gardens/dashboard_lgu.html` (replace stub content)
- Modify: `gardens/tests/test_dashboards.py` (append `LGUDashboardTests`)

**Interfaces:**
- Consumes: `gardens.status.{compute_garden_status,STATUS_INACTIVE}` (Task 4), `gardens.models.Barangay/GardenSite/HarvestLog` (Tasks 1–3)
- Produces: `dashboard_lgu` view context keys `barangays_with_active_garden`, `total_garden_sites`, `status_counts`, `harvest_by_crop` (list of `{crop_name, total, percent}`, last 90 days), `inactive_barangays` (list of `Barangay` objects with zero recent activity).

- [ ] **Step 1: Write the failing tests**

Append to `gardens/tests/test_dashboards.py`:

```python
class LGUDashboardTests(TestCase):
    def setUp(self):
        self.lgu = LGU.objects.create(name="Valenzuela City")
        self.active_barangay = Barangay.objects.create(
            name="Balangkas", city_municipality="Valenzuela City", province="Metro Manila", lgu=self.lgu
        )
        self.quiet_barangay = Barangay.objects.create(
            name="Quiet Barangay", city_municipality="Valenzuela City", province="Metro Manila", lgu=self.lgu
        )
        self.active_garden = GardenSite.objects.create(barangay=self.active_barangay, name="MRF Balangkas Garden")
        quiet_garden = GardenSite.objects.create(barangay=self.quiet_barangay, name="Quiet Garden")
        GardenSite.objects.filter(pk=quiet_garden.pk).update(created_at=date.today() - timedelta(days=100))
        User.objects.create_user(username="lgu1", password="pass12345", role=User.ROLE_LGU, lgu=self.lgu)
        self.client.login(username="lgu1", password="pass12345")
        self.today = date.today()

    def test_total_garden_sites(self):
        response = self.client.get(reverse("dashboard_lgu"))
        self.assertEqual(response.context["total_garden_sites"], 2)

    def test_flags_barangay_with_no_recent_activity(self):
        response = self.client.get(reverse("dashboard_lgu"))
        names = [b.name for b in response.context["inactive_barangays"]]
        self.assertIn("Quiet Barangay", names)
        self.assertNotIn("Balangkas", names)

    def test_harvest_by_crop_last_90_days(self):
        HarvestLog.objects.create(
            garden_site=self.active_garden, crop_name="Pechay", harvest_date=self.today, quantity_kg=7, use_case=HarvestLog.USE_SOLD
        )
        response = self.client.get(reverse("dashboard_lgu"))
        self.assertEqual(response.context["harvest_by_crop"][0]["crop_name"], "Pechay")
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python manage.py test gardens.tests.test_dashboards.LGUDashboardTests -v 2`
Expected: FAIL — expected context keys missing (stub view passes an empty `{}`).

- [ ] **Step 3: Implement the aggregation**

Replace the `dashboard_lgu` function body in `gardens/views/dashboards.py` (add these imports alongside the existing ones):

```python
from gardens.models import Barangay
from gardens.status import STATUS_INACTIVE, compute_garden_status


@lgu_required
def dashboard_lgu(request):
    today = timezone.localdate()
    barangays = Barangay.objects.filter(lgu=request.user.lgu)
    garden_sites = GardenSite.objects.filter(barangay__in=barangays)

    status_by_garden = {g.pk: compute_garden_status(g, today=today) for g in garden_sites}
    status_counts = Counter(status_by_garden.values())

    barangays_with_active_garden = barangays.filter(garden_sites__status=GardenSite.STATUS_ACTIVE).distinct().count()

    harvest_logs = HarvestLog.objects.filter(garden_site__in=garden_sites)
    harvest_90d_qs = (
        harvest_logs.filter(harvest_date__gte=today - timedelta(days=90))
        .values("crop_name").annotate(total=Sum("quantity_kg")).order_by("-total")
    )
    max_total = max((c["total"] for c in harvest_90d_qs), default=0)
    harvest_by_crop = [
        {"crop_name": c["crop_name"], "total": c["total"], "percent": int((c["total"] / max_total) * 100) if max_total else 0}
        for c in harvest_90d_qs
    ]

    inactive_barangays = [
        b for b in barangays if all(status_by_garden[g.pk] == STATUS_INACTIVE for g in b.garden_sites.all())
    ]

    context = {
        "barangays_with_active_garden": barangays_with_active_garden,
        "total_garden_sites": garden_sites.count(),
        "status_counts": status_counts,
        "harvest_by_crop": harvest_by_crop,
        "inactive_barangays": inactive_barangays,
    }
    return render(request, "gardens/dashboard_lgu.html", context)
```

Note: `all(...)` over an empty sequence is `True` in Python, so a barangay with zero garden sites is automatically included in `inactive_barangays` without needing a separate zero-gardens check — matching the spec's "barangays with no activity" intent.

- [ ] **Step 4: Replace the dashboard template**

Replace the contents of `gardens/templates/gardens/dashboard_lgu.html`:

```html
{% extends "gardens/base.html" %}
{% block title %}Dashboard – CareforAll Garden Tracker{% endblock %}
{% block content %}
<h1>{{ request.user.lgu.name }} Dashboard</h1>

<div class="stat-grid">
    <div class="stat-tile"><div class="stat-tile__value">{{ barangays_with_active_garden }}</div><div class="stat-tile__label">Barangays with active garden</div></div>
    <div class="stat-tile"><div class="stat-tile__value">{{ total_garden_sites }}</div><div class="stat-tile__label">Total garden sites</div></div>
    <div class="stat-tile"><div class="stat-tile__value">{{ status_counts.thriving }}</div><div class="stat-tile__label">Thriving</div></div>
    <div class="stat-tile"><div class="stat-tile__value">{{ status_counts.at_risk }}</div><div class="stat-tile__label">At risk</div></div>
</div>

<div class="section-band">Harvest by crop (last 90 days)</div>
{% for crop in harvest_by_crop %}
<div class="bar-row">
    <span class="bar-label">{{ crop.crop_name }}</span>
    <div class="bar-track"><div class="bar-fill" style="width: {{ crop.percent }}%;"></div></div>
    <span class="bar-value">{{ crop.total }} kg</span>
</div>
{% empty %}<p>No harvests logged yet.</p>{% endfor %}

<div class="section-band">Barangays with no activity in 60+ days</div>
<table>
<thead><tr><th>Barangay</th><th>City/Municipality</th></tr></thead>
<tbody>
{% for barangay in inactive_barangays %}
<tr><td>{{ barangay.name }}</td><td>{{ barangay.city_municipality }}</td></tr>
{% empty %}<tr><td colspan="2">All barangays have recent activity.</td></tr>{% endfor %}
</tbody>
</table>
{% endblock %}
```

- [ ] **Step 5: Run tests, verify pass**

Run: `python manage.py test gardens.tests.test_dashboards -v 2`
Expected: `OK` with 7 tests passing (4 from Task 13 + 3 new).

- [ ] **Step 6: Commit**

```bash
git add gardens/views/dashboards.py gardens/templates/gardens/dashboard_lgu.html gardens/tests/test_dashboards.py
git commit -m "feat: implement LGU Official dashboard aggregations"
```

---

## Task 16: CareforAll Staff — LGU and Barangay management

**Files:**
- Modify: `gardens/forms.py` (append `LGUForm`, `BarangayForm`)
- Create: `gardens/views/staff.py`
- Modify: `gardens/urls.py` (append)
- Modify: `gardens/templates/gardens/base.html` (add "Barangays" nav link for `staff` role)
- Create: `gardens/templates/gardens/staff_lgu_list.html`, `gardens/templates/gardens/staff_barangay_list.html`, `gardens/templates/gardens/staff_barangay_form.html`
- Create: `gardens/tests/test_staff_views.py`

**Interfaces:**
- Consumes: `gardens.permissions.staff_required` (Task 5), `gardens.models.LGU/Barangay` (Task 1)
- Produces: named URLs `staff_lgu_list`, `staff_barangay_list`, `staff_barangay_new`. Task 17 adds a "Manage gardens" link into `staff_barangay_list.html` once its target URL exists.

- [ ] **Step 1: Write the failing tests**

Create `gardens/tests/test_staff_views.py`:

```python
from django.test import TestCase
from django.urls import reverse

from gardens.models import LGU, Barangay, User


class StaffLGUAndBarangayViewsTests(TestCase):
    def setUp(self):
        User.objects.create_user(username="staff1", password="pass12345", role=User.ROLE_STAFF)
        self.client.login(username="staff1", password="pass12345")

    def test_staff_can_create_lgu(self):
        response = self.client.post(reverse("staff_lgu_list"), {"name": "Valenzuela City"})
        self.assertRedirects(response, reverse("staff_lgu_list"))
        self.assertTrue(LGU.objects.filter(name="Valenzuela City").exists())

    def test_staff_can_create_barangay_assigned_to_lgu(self):
        lgu = LGU.objects.create(name="Valenzuela City")
        response = self.client.post(
            reverse("staff_barangay_new"),
            {"name": "Balangkas", "city_municipality": "Valenzuela City", "province": "Metro Manila", "lgu": lgu.pk},
        )
        barangay = Barangay.objects.get(name="Balangkas")
        self.assertEqual(barangay.lgu, lgu)
        self.assertRedirects(response, reverse("staff_barangay_list"))

    def test_non_staff_cannot_reach_staff_lgu_list(self):
        self.client.logout()
        User.objects.create_user(username="lead1", password="pass12345", role=User.ROLE_BARANGAY)
        self.client.login(username="lead1", password="pass12345")
        response = self.client.get(reverse("staff_lgu_list"))
        self.assertEqual(response.status_code, 403)
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python manage.py test gardens.tests.test_staff_views -v 2`
Expected: FAIL with `NoReverseMatch` for `staff_lgu_list`.

- [ ] **Step 3: Add the forms**

Append to `gardens/forms.py`:

```python
from gardens.models import LGU


class LGUForm(forms.ModelForm):
    class Meta:
        model = LGU
        fields = ["name"]


class BarangayForm(forms.ModelForm):
    class Meta:
        model = Barangay
        fields = ["name", "city_municipality", "province", "lgu"]
```

- [ ] **Step 4: Add the views**

Create `gardens/views/staff.py`:

```python
from django.contrib import messages
from django.shortcuts import redirect, render

from gardens.forms import BarangayForm, LGUForm
from gardens.models import LGU, Barangay
from gardens.permissions import staff_required


@staff_required
def staff_lgu_list(request):
    if request.method == "POST":
        form = LGUForm(request.POST)
        if form.is_valid():
            lgu = form.save()
            messages.success(request, f'"{lgu.name}" was added.')
            return redirect("staff_lgu_list")
    else:
        form = LGUForm()
    lgus = LGU.objects.order_by("name")
    return render(request, "gardens/staff_lgu_list.html", {"lgus": lgus, "form": form})


@staff_required
def staff_barangay_list(request):
    barangays = Barangay.objects.select_related("lgu").order_by("name")
    return render(request, "gardens/staff_barangay_list.html", {"barangays": barangays})


@staff_required
def staff_barangay_new(request):
    if request.method == "POST":
        form = BarangayForm(request.POST)
        if form.is_valid():
            barangay = form.save()
            messages.success(request, f'"{barangay.name}" was added.')
            return redirect("staff_barangay_list")
    else:
        form = BarangayForm()
    return render(request, "gardens/staff_barangay_form.html", {"form": form})
```

- [ ] **Step 5: Wire up URLs**

In `gardens/urls.py`, add `staff` to the views import and append to `urlpatterns`:

```python
from gardens.views import auth, barangay, dashboards, garden, logs, staff

# ...
    path("admin/lgus/", staff.staff_lgu_list, name="staff_lgu_list"),
    path("admin/barangays/", staff.staff_barangay_list, name="staff_barangay_list"),
    path("admin/barangays/new/", staff.staff_barangay_new, name="staff_barangay_new"),
```

- [ ] **Step 6: Write templates**

Create `gardens/templates/gardens/staff_lgu_list.html`:

```html
{% extends "gardens/base.html" %}
{% block title %}LGUs – CareforAll Garden Tracker{% endblock %}
{% block content %}
<h1>LGUs</h1>
<form method="post">
    {% csrf_token %}
    {{ form.as_p }}
    <button class="btn" type="submit">Add LGU</button>
</form>
{% for lgu in lgus %}
<div class="card">{{ lgu.name }}</div>
{% empty %}<p>No LGUs yet.</p>{% endfor %}
{% endblock %}
```

Create `gardens/templates/gardens/staff_barangay_list.html`:

```html
{% extends "gardens/base.html" %}
{% block title %}Barangays – CareforAll Garden Tracker{% endblock %}
{% block content %}
<h1>Barangays</h1>
<a class="btn" href="{% url 'staff_barangay_new' %}">+ Add barangay</a>
{% for barangay in barangays %}
<div class="card">
    <strong>{{ barangay.name }}</strong> — {{ barangay.city_municipality }} ({{ barangay.lgu.name }})
</div>
{% empty %}<p>No barangays yet.</p>{% endfor %}
{% endblock %}
```

Create `gardens/templates/gardens/staff_barangay_form.html`:

```html
{% extends "gardens/base.html" %}
{% block title %}Add Barangay – CareforAll Garden Tracker{% endblock %}
{% block content %}
<h1>Add a barangay</h1>
<form method="post">
    {% csrf_token %}
    {{ form.as_p }}
    <button class="btn" type="submit">Save</button>
</form>
{% endblock %}
```

- [ ] **Step 7: Add the nav link**

Modify `gardens/templates/gardens/base.html` — replace:

```html
            {% elif user.role == "staff" %}
                <a href="{% url 'dashboard_staff' %}">Dashboard</a>
            {% endif %}
```

with:

```html
            {% elif user.role == "staff" %}
                <a href="{% url 'dashboard_staff' %}">Dashboard</a>
                <a href="{% url 'staff_barangay_list' %}">Barangays</a>
            {% endif %}
```

- [ ] **Step 8: Run tests, verify pass**

Run: `python manage.py test gardens.tests.test_staff_views -v 2`
Expected: `OK` with 3 tests passing.

- [ ] **Step 9: Commit**

```bash
git add gardens/forms.py gardens/views/staff.py gardens/urls.py gardens/templates gardens/tests/test_staff_views.py
git commit -m "feat: add CareforAll Staff LGU and Barangay management"
```

---

## Task 17: CareforAll Staff — GardenSite management for any barangay

**Files:**
- Modify: `gardens/views/staff.py` (append `staff_barangay_gardens`)
- Modify: `gardens/urls.py` (append)
- Modify: `gardens/templates/gardens/staff_barangay_list.html` (add "Manage gardens" link)
- Create: `gardens/templates/gardens/staff_barangay_gardens.html`
- Modify: `gardens/tests/test_staff_views.py` (append tests)

**Interfaces:**
- Consumes: `gardens.forms.GardenSiteForm` (Task 7, reused as-is — staff doesn't need a barangay-picker field since the URL parameter already identifies which barangay's gardens are being managed), `gardens.permissions.staff_required` (Task 5)
- Produces: named URL `staff_barangay_gardens`.

- [ ] **Step 1: Write the failing tests**

Append to `gardens/tests/test_staff_views.py`:

```python
from gardens.models import GardenSite


class StaffGardenSiteViewsTests(TestCase):
    def setUp(self):
        self.lgu = LGU.objects.create(name="Valenzuela City")
        self.barangay = Barangay.objects.create(
            name="Balangkas", city_municipality="Valenzuela City", province="Metro Manila", lgu=self.lgu
        )
        self.garden = GardenSite.objects.create(barangay=self.barangay, name="MRF Balangkas Garden")
        User.objects.create_user(username="staff1", password="pass12345", role=User.ROLE_STAFF)
        self.client.login(username="staff1", password="pass12345")

    def test_staff_can_create_garden_site_for_any_barangay(self):
        response = self.client.post(
            reverse("staff_barangay_gardens", args=[self.barangay.pk]),
            {"name": "New Garden", "location_description": "", "status": "active"},
        )
        garden = GardenSite.objects.get(name="New Garden")
        self.assertEqual(garden.barangay, self.barangay)
        self.assertRedirects(response, reverse("staff_barangay_gardens", args=[self.barangay.pk]))

    def test_staff_garden_detail_hides_log_buttons(self):
        response = self.client.get(reverse("garden_detail", args=[self.garden.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "+ Log planting")
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python manage.py test gardens.tests.test_staff_views.StaffGardenSiteViewsTests -v 2`
Expected: FAIL with `NoReverseMatch` for `staff_barangay_gardens`.

- [ ] **Step 3: Add the view**

Append to `gardens/views/staff.py` (add these imports alongside the existing ones):

```python
from django.shortcuts import get_object_or_404

from gardens.forms import GardenSiteForm


@staff_required
def staff_barangay_gardens(request, pk):
    barangay = get_object_or_404(Barangay, pk=pk)
    if request.method == "POST":
        form = GardenSiteForm(request.POST)
        if form.is_valid():
            garden = form.save(commit=False)
            garden.barangay = barangay
            garden.save()
            messages.success(request, f'"{garden.name}" was added.')
            return redirect("staff_barangay_gardens", pk=barangay.pk)
    else:
        form = GardenSiteForm()
    gardens = barangay.garden_sites.order_by("name")
    return render(
        request, "gardens/staff_barangay_gardens.html", {"barangay": barangay, "gardens": gardens, "form": form}
    )
```

- [ ] **Step 4: Wire up the URL**

Append to `gardens/urls.py` `urlpatterns`:

```python
    path("admin/barangays/<int:pk>/gardens/", staff.staff_barangay_gardens, name="staff_barangay_gardens"),
```

- [ ] **Step 5: Write the template**

Create `gardens/templates/gardens/staff_barangay_gardens.html`:

```html
{% extends "gardens/base.html" %}
{% block title %}{{ barangay.name }} Gardens – CareforAll Garden Tracker{% endblock %}
{% block content %}
<h1>{{ barangay.name }} — Garden Sites</h1>
{% for garden in gardens %}
<div class="card"><a href="{% url 'garden_detail' pk=garden.pk %}"><strong>{{ garden.name }}</strong></a></div>
{% empty %}<p>No garden sites yet.</p>{% endfor %}

<div class="section-band">Add a garden site</div>
<form method="post">
    {% csrf_token %}
    {{ form.as_p }}
    <button class="btn" type="submit">Save</button>
</form>
{% endblock %}
```

- [ ] **Step 6: Add the "Manage gardens" link**

Modify `gardens/templates/gardens/staff_barangay_list.html` — replace:

```html
<div class="card">
    <strong>{{ barangay.name }}</strong> — {{ barangay.city_municipality }} ({{ barangay.lgu.name }})
</div>
```

with:

```html
<div class="card">
    <strong>{{ barangay.name }}</strong> — {{ barangay.city_municipality }} ({{ barangay.lgu.name }})
    <a href="{% url 'staff_barangay_gardens' pk=barangay.pk %}">Manage gardens</a>
</div>
```

- [ ] **Step 7: Run tests, verify pass**

Run: `python manage.py test gardens.tests.test_staff_views -v 2`
Expected: `OK` with 5 tests passing.

- [ ] **Step 8: Commit**

```bash
git add gardens/views/staff.py gardens/urls.py gardens/templates gardens/tests/test_staff_views.py
git commit -m "feat: add CareforAll Staff garden site management"
```

---

## Task 18: CareforAll Staff — user management

**Files:**
- Modify: `gardens/forms.py` (append `StaffUserCreationForm`)
- Modify: `gardens/views/staff.py` (append `staff_user_list`, `staff_user_new`, `staff_user_reset_password`)
- Modify: `gardens/urls.py` (append)
- Modify: `gardens/templates/gardens/base.html` (add "Users" nav link for `staff` role)
- Create: `gardens/templates/gardens/staff_user_list.html`, `gardens/templates/gardens/staff_user_form.html`, `gardens/templates/gardens/staff_user_reset_password.html`
- Modify: `gardens/tests/test_staff_views.py` (append tests)

**Interfaces:**
- Consumes: `django.contrib.auth.forms.{UserCreationForm,AdminPasswordChangeForm}` (Django built-ins, reused rather than hand-rolled per YAGNI), `gardens.models.User` (Task 1)
- Produces: named URLs `staff_user_list`, `staff_user_new`, `staff_user_reset_password`.

- [ ] **Step 1: Write the failing tests**

Append to `gardens/tests/test_staff_views.py`:

```python
class StaffUserManagementTests(TestCase):
    def setUp(self):
        User.objects.create_user(username="staff1", password="pass12345", role=User.ROLE_STAFF)
        self.client.login(username="staff1", password="pass12345")

    def test_creates_garden_lead_user_with_barangay(self):
        lgu = LGU.objects.create(name="Valenzuela City")
        barangay = Barangay.objects.create(
            name="Balangkas", city_municipality="Valenzuela City", province="Metro Manila", lgu=lgu
        )
        response = self.client.post(
            reverse("staff_user_new"),
            {
                "username": "newlead", "password1": "StrongPass123!", "password2": "StrongPass123!",
                "role": User.ROLE_BARANGAY, "barangay": barangay.pk, "lgu": "",
            },
        )
        self.assertRedirects(response, reverse("staff_user_list"))
        user = User.objects.get(username="newlead")
        self.assertEqual(user.role, User.ROLE_BARANGAY)
        self.assertEqual(user.barangay, barangay)

    def test_garden_lead_role_without_barangay_is_rejected(self):
        response = self.client.post(
            reverse("staff_user_new"),
            {
                "username": "badlead", "password1": "StrongPass123!", "password2": "StrongPass123!",
                "role": User.ROLE_BARANGAY,
            },
        )
        self.assertFalse(User.objects.filter(username="badlead").exists())
        self.assertContains(response, "Required for Garden Lead accounts.")

    def test_reset_password_changes_credentials(self):
        target = User.objects.create_user(username="lead1", password="oldpass123", role=User.ROLE_BARANGAY)
        response = self.client.post(
            reverse("staff_user_reset_password", args=[target.pk]),
            {"password1": "NewStrongPass456!", "password2": "NewStrongPass456!"},
        )
        self.assertRedirects(response, reverse("staff_user_list"))
        target.refresh_from_db()
        self.assertTrue(target.check_password("NewStrongPass456!"))
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python manage.py test gardens.tests.test_staff_views.StaffUserManagementTests -v 2`
Expected: FAIL with `NoReverseMatch` for `staff_user_new`.

- [ ] **Step 3: Add the form**

Append to `gardens/forms.py`:

```python
from django.contrib.auth.forms import UserCreationForm


class StaffUserCreationForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        fields = UserCreationForm.Meta.fields + ("role", "barangay", "lgu")

    def clean(self):
        cleaned_data = super().clean()
        role = cleaned_data.get("role")
        if role == User.ROLE_BARANGAY and not cleaned_data.get("barangay"):
            self.add_error("barangay", "Required for Garden Lead accounts.")
        if role == User.ROLE_LGU and not cleaned_data.get("lgu"):
            self.add_error("lgu", "Required for LGU Official accounts.")
        return cleaned_data
```

- [ ] **Step 4: Add the views**

Append to `gardens/views/staff.py` (add `User` to the existing `from gardens.models import LGU, Barangay` line, and add these new imports):

```python
from django.contrib.auth.forms import AdminPasswordChangeForm

from gardens.forms import StaffUserCreationForm


@staff_required
def staff_user_list(request):
    users = User.objects.order_by("username")
    return render(request, "gardens/staff_user_list.html", {"users": users})


@staff_required
def staff_user_new(request):
    if request.method == "POST":
        form = StaffUserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            messages.success(request, f'User "{user.username}" was created.')
            return redirect("staff_user_list")
    else:
        form = StaffUserCreationForm()
    return render(request, "gardens/staff_user_form.html", {"form": form})


@staff_required
def staff_user_reset_password(request, pk):
    target_user = get_object_or_404(User, pk=pk)
    if request.method == "POST":
        form = AdminPasswordChangeForm(target_user, request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, f'Password reset for "{target_user.username}".')
            return redirect("staff_user_list")
    else:
        form = AdminPasswordChangeForm(target_user)
    return render(request, "gardens/staff_user_reset_password.html", {"form": form, "target_user": target_user})
```

- [ ] **Step 5: Wire up URLs**

Append to `gardens/urls.py` `urlpatterns`:

```python
    path("admin/users/", staff.staff_user_list, name="staff_user_list"),
    path("admin/users/new/", staff.staff_user_new, name="staff_user_new"),
    path("admin/users/<int:pk>/reset-password/", staff.staff_user_reset_password, name="staff_user_reset_password"),
```

- [ ] **Step 6: Write templates**

Create `gardens/templates/gardens/staff_user_list.html`:

```html
{% extends "gardens/base.html" %}
{% block title %}Users – CareforAll Garden Tracker{% endblock %}
{% block content %}
<h1>Users</h1>
<a class="btn" href="{% url 'staff_user_new' %}">+ Create user</a>
<table>
<thead><tr><th>Username</th><th>Role</th><th>Scope</th><th></th></tr></thead>
<tbody>
{% for u in users %}
<tr>
    <td>{{ u.username }}</td>
    <td>{{ u.get_role_display }}</td>
    <td>{{ u.barangay|default:u.lgu|default:"—" }}</td>
    <td><a href="{% url 'staff_user_reset_password' pk=u.pk %}">Reset password</a></td>
</tr>
{% endfor %}
</tbody>
</table>
{% endblock %}
```

Create `gardens/templates/gardens/staff_user_form.html`:

```html
{% extends "gardens/base.html" %}
{% block title %}Create User – CareforAll Garden Tracker{% endblock %}
{% block content %}
<h1>Create a user</h1>
<form method="post">
    {% csrf_token %}
    {{ form.as_p }}
    <button class="btn" type="submit">Create</button>
</form>
{% endblock %}
```

Create `gardens/templates/gardens/staff_user_reset_password.html`:

```html
{% extends "gardens/base.html" %}
{% block title %}Reset Password – CareforAll Garden Tracker{% endblock %}
{% block content %}
<h1>Reset password for {{ target_user.username }}</h1>
<form method="post">
    {% csrf_token %}
    {{ form.as_p }}
    <button class="btn" type="submit">Reset password</button>
</form>
{% endblock %}
```

- [ ] **Step 7: Add the nav link**

Modify `gardens/templates/gardens/base.html` — replace:

```html
            {% elif user.role == "staff" %}
                <a href="{% url 'dashboard_staff' %}">Dashboard</a>
                <a href="{% url 'staff_barangay_list' %}">Barangays</a>
            {% endif %}
```

with:

```html
            {% elif user.role == "staff" %}
                <a href="{% url 'dashboard_staff' %}">Dashboard</a>
                <a href="{% url 'staff_barangay_list' %}">Barangays</a>
                <a href="{% url 'staff_user_list' %}">Users</a>
            {% endif %}
```

- [ ] **Step 8: Run tests, verify pass**

Run: `python manage.py test gardens.tests.test_staff_views -v 2`
Expected: `OK` with 8 tests passing (5 from Tasks 16–17 + 3 new).

- [ ] **Step 9: Commit**

```bash
git add gardens/forms.py gardens/views/staff.py gardens/urls.py gardens/templates gardens/tests/test_staff_views.py
git commit -m "feat: add CareforAll Staff user management"
```

---

## Task 19: CareforAll Staff dashboard

**Files:**
- Modify: `gardens/views/dashboards.py` (replace `dashboard_staff` body)
- Modify: `gardens/templates/gardens/dashboard_staff.html` (replace stub content)
- Modify: `gardens/tests/test_dashboards.py` (append `StaffDashboardTests`)

**Interfaces:**
- Consumes: same aggregation building blocks as Tasks 13/15, unscoped (system-wide) instead of per-barangay/per-LGU.
- Produces: `dashboard_staff` view context keys `total_barangays`, `total_garden_sites`, `status_counts`, `total_harvest_kg`, `total_log_count`, `inactive_barangays`.

- [ ] **Step 1: Write the failing tests**

Append to `gardens/tests/test_dashboards.py`:

```python
class StaffDashboardTests(TestCase):
    def setUp(self):
        lgu = LGU.objects.create(name="Valenzuela City")
        self.barangay = Barangay.objects.create(
            name="Balangkas", city_municipality="Valenzuela City", province="Metro Manila", lgu=lgu
        )
        self.garden = GardenSite.objects.create(barangay=self.barangay, name="MRF Balangkas Garden")
        User.objects.create_user(username="staff1", password="pass12345", role=User.ROLE_STAFF)
        self.client.login(username="staff1", password="pass12345")
        self.today = date.today()

    def test_system_wide_totals(self):
        response = self.client.get(reverse("dashboard_staff"))
        self.assertEqual(response.context["total_barangays"], 1)
        self.assertEqual(response.context["total_garden_sites"], 1)

    def test_total_harvest_and_log_count(self):
        HarvestLog.objects.create(
            garden_site=self.garden, crop_name="Pechay", harvest_date=self.today, quantity_kg=4, use_case=HarvestLog.USE_SOLD
        )
        response = self.client.get(reverse("dashboard_staff"))
        self.assertEqual(response.context["total_harvest_kg"], 4)
        self.assertEqual(response.context["total_log_count"], 1)

    def test_non_staff_denied(self):
        self.client.logout()
        User.objects.create_user(username="lead1", password="pass12345", role=User.ROLE_BARANGAY)
        self.client.login(username="lead1", password="pass12345")
        response = self.client.get(reverse("dashboard_staff"))
        self.assertEqual(response.status_code, 403)
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python manage.py test gardens.tests.test_dashboards.StaffDashboardTests -v 2`
Expected: FAIL — expected context keys missing (stub view passes an empty `{}`).

- [ ] **Step 3: Implement the aggregation**

Replace the `dashboard_staff` function body in `gardens/views/dashboards.py` (add these imports alongside the existing ones):

```python
from gardens.models import PlantingLog, SimpleIssue


@staff_required
def dashboard_staff(request):
    today = timezone.localdate()
    garden_sites = GardenSite.objects.all()
    barangays = Barangay.objects.all()

    status_by_garden = {g.pk: compute_garden_status(g, today=today) for g in garden_sites}
    status_counts = Counter(status_by_garden.values())

    total_harvest_kg = HarvestLog.objects.aggregate(total=Sum("quantity_kg"))["total"] or 0
    total_log_count = (
        PlantingLog.objects.count() + HarvestLog.objects.count()
        + ParticipationLog.objects.count() + SimpleIssue.objects.count()
    )

    inactive_barangays = [
        b for b in barangays if all(status_by_garden[g.pk] == STATUS_INACTIVE for g in b.garden_sites.all())
    ]

    context = {
        "total_barangays": barangays.count(),
        "total_garden_sites": garden_sites.count(),
        "status_counts": status_counts,
        "total_harvest_kg": total_harvest_kg,
        "total_log_count": total_log_count,
        "inactive_barangays": inactive_barangays,
    }
    return render(request, "gardens/dashboard_staff.html", context)
```

- [ ] **Step 4: Replace the dashboard template**

Replace the contents of `gardens/templates/gardens/dashboard_staff.html`:

```html
{% extends "gardens/base.html" %}
{% block title %}Dashboard – CareforAll Garden Tracker{% endblock %}
{% block content %}
<h1>CareforAll Staff Dashboard</h1>

<div class="stat-grid">
    <div class="stat-tile"><div class="stat-tile__value">{{ total_barangays }}</div><div class="stat-tile__label">Barangays onboarded</div></div>
    <div class="stat-tile"><div class="stat-tile__value">{{ total_garden_sites }}</div><div class="stat-tile__label">Garden sites</div></div>
    <div class="stat-tile"><div class="stat-tile__value">{{ status_counts.thriving }}</div><div class="stat-tile__label">Thriving</div></div>
    <div class="stat-tile"><div class="stat-tile__value">{{ status_counts.at_risk }}</div><div class="stat-tile__label">At risk</div></div>
    <div class="stat-tile"><div class="stat-tile__value">{{ total_harvest_kg }}</div><div class="stat-tile__label">Total harvest (kg)</div></div>
    <div class="stat-tile"><div class="stat-tile__value">{{ total_log_count }}</div><div class="stat-tile__label">Total logs recorded</div></div>
</div>

<div class="section-band">Barangays with no activity in 60+ days</div>
<table>
<thead><tr><th>Barangay</th><th>LGU</th></tr></thead>
<tbody>
{% for barangay in inactive_barangays %}
<tr><td>{{ barangay.name }}</td><td>{{ barangay.lgu.name }}</td></tr>
{% empty %}<tr><td colspan="2">All barangays have recent activity.</td></tr>{% endfor %}
</tbody>
</table>
{% endblock %}
```

- [ ] **Step 5: Run tests, verify pass**

Run: `python manage.py test gardens.tests.test_dashboards -v 2`
Expected: `OK` with 10 tests passing (7 from Tasks 13/15 + 3 new).

- [ ] **Step 6: Run the full test suite**

Run: `python manage.py test -v 2`
Expected: `OK` — every test written across Tasks 1–19 passes together.

- [ ] **Step 7: Commit**

```bash
git add gardens/views/dashboards.py gardens/templates/gardens/dashboard_staff.html gardens/tests/test_dashboards.py
git commit -m "feat: implement CareforAll Staff dashboard aggregations"
```

---

## Task 20: Seed demo data management command

**Files:**
- Create: `gardens/management/__init__.py`, `gardens/management/commands/__init__.py`, `gardens/management/commands/seed_demo_data.py`
- Create: `gardens/tests/test_seed_demo_data.py`

**Interfaces:**
- Consumes: all models (Tasks 1–3)
- Produces: `python manage.py seed_demo_data` — idempotent (safe to re-run), creates one real LGU ("Valenzuela City"), one real Barangay ("Balangkas"), and CareforAll's actual pilot site ("MRF Balangkas Garden") with sample logs, plus one Garden Lead and one LGU Official demo account.

- [ ] **Step 1: Write the failing tests**

Create empty `gardens/management/__init__.py` and `gardens/management/commands/__init__.py`.

Create `gardens/tests/test_seed_demo_data.py`:

```python
from django.core.management import call_command
from django.test import TestCase

from gardens.models import LGU, Barangay, GardenSite, User


class SeedDemoDataCommandTests(TestCase):
    def test_creates_expected_records(self):
        call_command("seed_demo_data")
        self.assertTrue(LGU.objects.filter(name="Valenzuela City").exists())
        self.assertTrue(Barangay.objects.filter(name="Balangkas").exists())
        self.assertTrue(GardenSite.objects.filter(name="MRF Balangkas Garden").exists())
        self.assertTrue(User.objects.filter(username="lead_balangkas", role=User.ROLE_BARANGAY).exists())
        self.assertTrue(User.objects.filter(username="lgu_valenzuela", role=User.ROLE_LGU).exists())

    def test_is_idempotent(self):
        call_command("seed_demo_data")
        call_command("seed_demo_data")
        self.assertEqual(GardenSite.objects.filter(name="MRF Balangkas Garden").count(), 1)
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python manage.py test gardens.tests.test_seed_demo_data -v 2`
Expected: FAIL with `CommandError: Unknown command: 'seed_demo_data'`.

- [ ] **Step 3: Write the command**

Create `gardens/management/commands/seed_demo_data.py`:

```python
from datetime import date, timedelta

from django.core.management.base import BaseCommand

from gardens.models import (
    LGU, Barangay, GardenSite, PlantingLog, HarvestLog, ParticipationLog, SimpleIssue, User,
)


class Command(BaseCommand):
    help = "Seeds one real LGU, barangay, and CareforAll's MRF Balangkas garden site with sample logs."

    def handle(self, *args, **options):
        today = date.today()

        lgu, _ = LGU.objects.get_or_create(name="Valenzuela City")
        barangay, _ = Barangay.objects.get_or_create(
            name="Balangkas",
            city_municipality="Valenzuela City",
            defaults={"province": "Metro Manila", "lgu": lgu},
        )
        garden, _ = GardenSite.objects.get_or_create(
            barangay=barangay,
            name="MRF Balangkas Garden",
            defaults={"location_description": "Materials Recovery Facility, Balangkas, Valenzuela City"},
        )

        PlantingLog.objects.get_or_create(
            garden_site=garden, crop_name="Pechay", date_planted=today - timedelta(days=20),
            defaults={"notes": "Planted in recycled-bottle beds."},
        )
        HarvestLog.objects.get_or_create(
            garden_site=garden, crop_name="Pechay", harvest_date=today - timedelta(days=3),
            defaults={"quantity_kg": 6.5, "use_case": HarvestLog.USE_HOUSEHOLD_CONSUMPTION},
        )
        ParticipationLog.objects.get_or_create(
            garden_site=garden, date=today - timedelta(days=5),
            defaults={"num_people_involved": 8, "activity_type": ParticipationLog.ACTIVITY_MAINTENANCE},
        )
        SimpleIssue.objects.get_or_create(
            garden_site=garden, date=today - timedelta(days=10),
            defaults={"issue_type": SimpleIssue.ISSUE_WATER_PROBLEM, "severity": SimpleIssue.SEVERITY_LOW},
        )

        if not User.objects.filter(username="lead_balangkas").exists():
            User.objects.create_user(
                username="lead_balangkas", password="careforall2026", role=User.ROLE_BARANGAY, barangay=barangay
            )
        if not User.objects.filter(username="lgu_valenzuela").exists():
            User.objects.create_user(username="lgu_valenzuela", password="careforall2026", role=User.ROLE_LGU, lgu=lgu)

        self.stdout.write(self.style.SUCCESS("Seeded demo data: Valenzuela City / Balangkas / MRF Balangkas Garden"))
```

- [ ] **Step 4: Run tests, verify pass**

Run: `python manage.py test gardens.tests.test_seed_demo_data -v 2`
Expected: `OK` with 2 tests passing.

- [ ] **Step 5: Commit**

```bash
git add gardens/management gardens/tests/test_seed_demo_data.py
git commit -m "feat: add seed_demo_data management command"
```

---

## Task 21: README with local setup instructions

**Files:**
- Create: `README.md`

**Interfaces:**
- Consumes: nothing (documentation only)
- Produces: setup instructions matching spec Section 11, covering install, migrate, superuser creation, demo data seeding, and running tests.

- [ ] **Step 1: Write the README**

Create `README.md`:

```markdown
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
```

- [ ] **Step 2: Verify the instructions by following them once**

From a clean checkout (or a fresh virtualenv), run every command in the README top to bottom and confirm:
- `pip install -r requirements.txt` succeeds
- `python manage.py migrate` applies all migrations from Tasks 1–3 with no errors
- `python manage.py runserver` serves the login page at `http://127.0.0.1:8000/`
- `python manage.py seed_demo_data` completes and the seeded Garden Lead account can log in and see "MRF Balangkas Garden" on their dashboard

- [ ] **Step 3: Commit**

```bash
git add README.md
git commit -m "docs: add local setup instructions"
```
