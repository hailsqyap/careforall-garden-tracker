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

    def test_zero_logs_created_exactly_14_days_ago_is_new(self):
        garden = self._make_garden(created_days_ago=14)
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
        self.assertEqual(compute_garden_status(garden, today=self.today), "at_risk")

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
