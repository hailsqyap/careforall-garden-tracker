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
