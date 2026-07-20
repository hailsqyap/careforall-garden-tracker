from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from gardens.models import (
    LGU, Barangay, GardenSite, PlantingLog, HarvestLog, ParticipationLog, SimpleIssue, User,
)


class Command(BaseCommand):
    help = "Seeds one real LGU, barangay, and CareforAll's MRF Balangkas garden site with sample logs."

    def handle(self, *args, **options):
        today = timezone.localdate()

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
            garden_site=garden, crop_name="Pechay",
            defaults={"date_planted": today - timedelta(days=20), "notes": "Planted in recycled-bottle beds."},
        )
        HarvestLog.objects.get_or_create(
            garden_site=garden, crop_name="Pechay", use_case=HarvestLog.USE_HOUSEHOLD_CONSUMPTION,
            defaults={"harvest_date": today - timedelta(days=3), "quantity_kg": 6.5},
        )
        ParticipationLog.objects.get_or_create(
            garden_site=garden, activity_type=ParticipationLog.ACTIVITY_MAINTENANCE,
            defaults={"date": today - timedelta(days=5), "num_people_involved": 8},
        )
        SimpleIssue.objects.get_or_create(
            garden_site=garden, issue_type=SimpleIssue.ISSUE_WATER_PROBLEM,
            defaults={"date": today - timedelta(days=10), "severity": SimpleIssue.SEVERITY_LOW},
        )

        if not User.objects.filter(username="lead_balangkas").exists():
            User.objects.create_user(
                username="lead_balangkas", password="careforall2026", role=User.ROLE_BARANGAY, barangay=barangay
            )
        if not User.objects.filter(username="lgu_valenzuela").exists():
            User.objects.create_user(username="lgu_valenzuela", password="careforall2026", role=User.ROLE_LGU, lgu=lgu)

        self.stdout.write(self.style.SUCCESS("Seeded demo data: Valenzuela City / Balangkas / MRF Balangkas Garden"))
