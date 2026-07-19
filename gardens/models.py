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
