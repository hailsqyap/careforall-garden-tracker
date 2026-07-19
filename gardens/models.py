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
