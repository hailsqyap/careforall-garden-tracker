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
